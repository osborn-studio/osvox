"""Independent enterprise backup HTTP surface; no agent execution imports."""

from dataclasses import dataclass

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import AuthService, Edition, Principal, require_principal
from .input_backup import (
    BackupConflict,
    BackupInput,
    BackupStore,
    BackupTooLarge,
    DeliveryPaused,
    Target,
)


@dataclass
class BackupAppContext:
    auth_service: AuthService
    backup_store: BackupStore
    targets: tuple[Target, ...]
    enabled: bool = False

    def __post_init__(self):
        if self.auth_service.edition is not Edition.ENTERPRISE:
            raise ValueError("backup service requires enterprise authentication")
        if len({(t.org_id, t.id) for t in self.targets}) != len(self.targets):
            raise ValueError("duplicate target configuration")

    def authorize_delivery(self, job: dict) -> bool:
        if not self.enabled:
            raise DeliveryPaused()
        user = self.auth_service.org_store.get_user(job["actor"])
        if not user or user["status"] != "active" or user["org_id"] != job["org"]:
            return False
        return any(
            t.org_id == job["org"]
            and t.id == job["target"]
            and t.version == job["version"]
            and t.chat_id == job["chat"]
            and self.allowed_user(t, job["actor"])
            for t in self.targets
        )

    def allowed_user(self, target, user_id):
        if user_id in target.allowed_users:
            return True
        login = getattr(self.auth_service, "feishu_login", None)
        return bool(
            login
            and target.id in login.settings.backup_target_ids
            and login.permits(user_id, target.org_id)
        )


def create_backup_app(
    context: BackupAppContext | None = None, *, lifespan=None, enable_feishu_login=False
) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.context = context
    from .feishu_login import login_router

    if enable_feishu_login:
        app.include_router(login_router())

    @app.middleware("http")
    async def protect_login_responses(request, call_next):
        login = getattr(request.app.state, "feishu_login", None)
        if login:
            from urllib.parse import urlsplit

            expected = urlsplit(login.settings.public_base_url)
            if request.headers.get("host", "") != expected.netloc:
                return JSONResponse(status_code=400, content={"detail": "INVALID_HOST"})
            if (
                request.url.path.startswith("/v1/auth/")
                and request.method == "POST"
                and request.headers.get("origin")
            ):
                return JSONResponse(status_code=403, content={"detail": "NATIVE_CLIENT_REQUIRED"})
        response = await call_next(request)
        if request.url.path.startswith("/v1/auth/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'"
            )
        return response

    def current_context(request: Request) -> BackupAppContext:
        return request.app.state.context

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        # Pydantic's default error includes input, possibly private transcript text.
        return JSONResponse(status_code=422, content={"detail": "INVALID_BACKUP_INPUT"})

    @app.get("/healthz")
    def health(request: Request, context: BackupAppContext = Depends(current_context)):
        runtime = getattr(request.app.state, "runtime", None)
        if context is None or (runtime is not None and runtime.failed.is_set()):
            return JSONResponse(
                status_code=503, content={"status": "worker_failed", "enabled": False}
            )
        return {"status": "ok", "enabled": context.enabled}

    @app.post("/v1/input-backups", status_code=202)
    def submit(
        value: BackupInput,
        principal: Principal = Depends(require_principal),
        context: BackupAppContext = Depends(current_context),
    ):
        if not context.enabled:
            raise HTTPException(503, "BACKUP_DISABLED")
        target = next(
            (t for t in context.targets if t.id == value.targetId and t.org_id == principal.org_id),
            None,
        )
        if target is None or not context.allowed_user(target, principal.user_id):
            raise HTTPException(403, "TARGET_DENIED")
        # Store keeps its own explicit principal/target guard.
        if principal.user_id not in target.allowed_users:
            from dataclasses import replace

            target = replace(target, allowed_users=target.allowed_users | {principal.user_id})
        user = context.auth_service.org_store.get_user(principal.user_id)
        if not user or user["org_id"] != principal.org_id or user["status"] != "active":
            raise HTTPException(403, "ACCOUNT_DISABLED")
        try:
            return context.backup_store.accept(
                principal.org_id, principal.user_id, value, target,
                sender_name=user["display_name"],
            )
        except BackupConflict:
            raise HTTPException(409, "EVENT_PAYLOAD_CONFLICT") from None
        except BackupTooLarge:
            raise HTTPException(413, "RENDERED_MESSAGE_TOO_LARGE") from None

    @app.get("/v1/input-backups/{event_id}")
    def status(
        event_id: str,
        principal: Principal = Depends(require_principal),
        context: BackupAppContext = Depends(current_context),
    ):
        value = context.backup_store.status(principal.org_id, principal.user_id, event_id)
        if value is None:
            raise HTTPException(404, "BACKUP_NOT_FOUND")
        return value

    return app
