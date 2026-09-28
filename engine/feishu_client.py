"""Bounded discovery-only tenant client. No message endpoints or response logging."""

from collections import deque
from concurrent.futures import Future, TimeoutError
import re
import threading
import time

import httpx

CHAT_ID_PATTERN = r"^oc_[A-Za-z0-9]{1,253}$"

ORIGIN = "https://open.feishu.cn"


class DiscoveryError(Exception):
    """Only static diagnostic categories may cross this boundary."""

    def __init__(self, code):
        allowed = {
            "RATE_LIMITED",
            "DISCOVERY_BUSY",
            "DISCOVERY_BUDGET_EXCEEDED",
            "PERMISSION_DENIED",
            "UPSTREAM_UNAVAILABLE",
            "UPSTREAM_PROTOCOL_ERROR",
            "UPSTREAM_REJECTED",
            "PAGINATION_EXHAUSTED",
            "IDENTITY_MISMATCH",
        }
        self.code = code if code in allowed else "UPSTREAM_UNAVAILABLE"
        super().__init__(self.code)


class FeishuClient:
    def __init__(
        self, app_id, tenant, secret, *, transport=None, clock=time.monotonic, max_pages=20
    ):
        if type(max_pages) is not int or not 1 <= max_pages <= 20:
            raise ValueError("INVALID_PAGE_BUDGET")
        self.app_id, self.tenant, self.secret = app_id, tenant, secret
        self.clock, self.max_pages = clock, max_pages
        self.http = httpx.Client(
            transport=transport,
            trust_env=False,
            follow_redirects=False,
            timeout=10,
            limits=httpx.Limits(max_connections=1),
        )
        self.lock = threading.RLock()
        self.wire_lock = threading.Lock()
        self.token = None
        self.expires = 0
        self.blocked_until = 0
        # One client per application context, shared across users and endpoints.
        self.windows = {}

    def close(self):
        self.token = None
        self.http.close()

    def _reserve(self, endpoint):
        now = self.clock()
        if now < self.blocked_until:
            raise DiscoveryError("RATE_LIMITED")
        keys = [("app", self.app_id), ("tenant", self.tenant), ("endpoint", endpoint)]
        for key in keys:
            window = self.windows.setdefault(key, deque())
            while window and window[0] <= now - 60:
                window.popleft()
            # Conservative local budgets, not a claim of live tenant capacity.
            if len(window) >= 300 or sum(t > now - 1 for t in window) >= 20:
                raise DiscoveryError("RATE_LIMITED")
        for key in keys:
            self.windows[key].append(now)

    def _request(self, method, path, endpoint, *, deadline=None, **kwargs):
        remaining = min(10, deadline - self.clock()) if deadline is not None else 10
        if remaining <= 0:
            raise DiscoveryError("DISCOVERY_BUDGET_EXCEEDED")
        # httpx timeouts are per I/O phase, not a total deadline. One bounded
        # daemon worker covers slow headers/body too. If it outlives the caller,
        # all new work fails immediately until it exits: never queue more work.
        if not self.wire_lock.acquire(blocking=False):
            raise DiscoveryError("DISCOVERY_BUSY")
        result = Future()

        def perform():
            value, failure = None, None
            try:
                value = self._request_sync(method, path, endpoint, deadline=deadline, **kwargs)
            except DiscoveryError as error:
                failure = error.code
            except Exception:
                failure = "UPSTREAM_UNAVAILABLE"
            finally:
                self.wire_lock.release()
            result.set_result((value, failure))

        threading.Thread(target=perform, daemon=True, name="feishu-discovery").start()
        value, failure = None, None
        try:
            value, failure = result.result(timeout=remaining)
        except TimeoutError:
            failure = "DISCOVERY_BUDGET_EXCEEDED"
        if failure:
            raise DiscoveryError(failure)
        return value

    def _request_sync(self, method, path, endpoint, *, deadline=None, **kwargs):
        now = self.clock()
        if deadline is not None and now >= deadline:
            raise DiscoveryError("DISCOVERY_BUDGET_EXCEEDED")
        request_deadline = min(deadline, now + 10) if deadline is not None else now + 10
        self._reserve(endpoint)
        response, failure, status = None, None, 0
        headers = {**kwargs.pop("headers", {}), "Accept-Encoding": "identity"}
        try:
            with self.http.stream(
                method,
                ORIGIN + path,
                headers=headers,
                timeout=max(0.001, request_deadline - now),
                **kwargs,
            ) as stream:
                status = stream.status_code
                if status == 401:
                    self.token = None
                if status == 429:
                    self.blocked_until = self.clock() + 60
                    raise DiscoveryError("RATE_LIMITED")
                if status in (401, 403):
                    raise DiscoveryError("PERMISSION_DENIED")
                if status != 200 and not 400 <= status < 500:
                    raise DiscoveryError("UPSTREAM_UNAVAILABLE")
                if stream.headers.get("content-encoding", "identity").lower() != "identity":
                    raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
                body = bytearray()
                # MockTransport may supply an already buffered response; live responses
                # always use raw wire bytes, with compression explicitly forbidden.
                chunks = [stream.content] if stream.is_stream_consumed else stream.iter_raw()
                for chunk in chunks:
                    if self.clock() >= request_deadline:
                        raise DiscoveryError("DISCOVERY_BUDGET_EXCEEDED")
                    if len(body) + len(chunk) > 1_048_576:
                        raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
                    body.extend(chunk)
                if self.clock() >= request_deadline:
                    raise DiscoveryError("DISCOVERY_BUDGET_EXCEEDED")
                response = httpx.Response(status, content=bytes(body)).json()
        except DiscoveryError as error:
            failure = error.code
        except httpx.TransportError:
            failure = "UPSTREAM_UNAVAILABLE"
        except Exception:
            failure = "UPSTREAM_PROTOCOL_ERROR"
        # Raise outside handlers so no upstream exception/body survives in a chain.
        if failure:
            raise DiscoveryError(failure)
        if not isinstance(response, dict) or type(response.get("code")) is not int:
            raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
        if response["code"] in (230020, 99991400):
            self.blocked_until = self.clock() + 60
            raise DiscoveryError("RATE_LIMITED")
        if response["code"] in (99991661, 99991663):
            self.token = None
            raise DiscoveryError("PERMISSION_DENIED")
        if response["code"] in (230027, 99991672):
            raise DiscoveryError("PERMISSION_DENIED")
        if response["code"] != 0 or status != 200:
            raise DiscoveryError("UPSTREAM_REJECTED")
        return response

    def _token(self, deadline=None):
        if self.token and self.clock() < self.expires:
            return self.token
        secret = None
        try:
            secret = self.secret()
        except Exception:
            pass
        if not isinstance(secret, str) or not secret:
            raise DiscoveryError("UPSTREAM_UNAVAILABLE")
        data = self._request(
            "POST",
            "/open-apis/auth/v3/tenant_access_token/internal",
            "token",
            json={"app_id": self.app_id, "app_secret": secret},
            deadline=deadline,
        )
        token, expiry = data.get("tenant_access_token"), data.get("expire")
        if (
            not isinstance(token, str)
            or not token
            or len(token) > 8192
            or not token.isascii()
            or not token.isprintable()
            or any(c.isspace() for c in token)
            or type(expiry) is not int
            or not 60 < expiry <= 86400
        ):
            raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
        self.token, self.expires = token, self.clock() + expiry - 60
        return token

    def _pages(self, path, endpoint, params, deadline=None):
        if not self.lock.acquire(blocking=False):
            raise DiscoveryError("DISCOVERY_BUSY")
        try:
            token = self._token(deadline)
            items, seen = [], set()
            for _ in range(self.max_pages):
                result = self._request(
                    "GET",
                    path,
                    endpoint,
                    params=params,
                    deadline=deadline,
                    headers={"Authorization": "Bearer " + token},
                )
                data = result.get("data")
                if (
                    not isinstance(data, dict)
                    or type(data.get("has_more")) is not bool
                    or not isinstance(data.get("items"), list)
                    or len(data["items"]) > 100
                    or not all(isinstance(x, dict) for x in data["items"])
                ):
                    raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
                items.extend(data["items"])
                if not data["has_more"]:
                    return items
                cursor = data.get("page_token")
                if not isinstance(cursor, str) or not 0 < len(cursor) <= 4096 or cursor in seen:
                    raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
                seen.add(cursor)
                params["page_token"] = cursor
            raise DiscoveryError("PAGINATION_EXHAUSTED")

        finally:
            self.lock.release()

    def chats(self, *, deadline=None):
        return self._pages(
            "/open-apis/im/v1/chats",
            "chats",
            {"page_size": 50, "user_id_type": "open_id"},
            deadline,
        )

    def members(self, chat_id, *, deadline=None):
        if not isinstance(chat_id, str) or not re.fullmatch(CHAT_ID_PATTERN, chat_id):
            raise DiscoveryError("UPSTREAM_PROTOCOL_ERROR")
        return self._pages(
            f"/open-apis/im/v1/chats/{chat_id}/members",
            "members",
            {"page_size": 50, "member_id_type": "open_id"},
            deadline,
        )
