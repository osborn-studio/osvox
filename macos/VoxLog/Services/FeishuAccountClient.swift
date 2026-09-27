import AppKit
import AuthenticationServices
import Foundation

struct FeishuAccountProfile: Codable, Sendable {
    let name: String
    let tenantKey: String
    let openId: String
    let userId: String?
    let orgId: String?
}

private enum FeishuAccountError: Error { case rejected }

private struct FeishuLoginStart: Decodable {
    let requestId: String
    let pollSecret: String
    let browserURL: URL
}
private struct FeishuLoginPoll: Decodable {
    let status: String
    let profile: FeishuAccountProfile?
}
private struct FeishuLoginResult: Decodable {
    let token: String?
    let profile: FeishuAccountProfile
    let targetIds: [String]
}

@MainActor @Observable
final class FeishuAccountClient {
    var endpoint = UserDefaults.standard.string(forKey: "vox_feishu_login_endpoint") ?? "http://127.0.0.1:8766"
    private(set) var profile: FeishuAccountProfile?
    private(set) var candidate: FeishuAccountProfile?
    private(set) var targetIDs: [String] = []
    private(set) var busy = false
    private(set) var status = ""
    private var attempt: FeishuLoginStart?
    private var origin: URL?
    private var generation = 0
    private var authentication: ASWebAuthenticationSession?
    private let presentation = FeishuAuthPresentation()
    private var completion: String?
    private var committing = false
    private var session: String?
    private let http: URLSession = {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 20
        return URLSession(configuration: config, delegate: AccountRedirectPolicy(), delegateQueue: nil)
    }()

    private func baseURL() throws -> URL {
        try InputBackupConfiguration(endpoint: endpoint, targetID: "login").endpoint
    }

    private func request(_ path: String, base: URL, token: String? = nil, body: [String: String]? = nil, method: String = "POST") async throws -> Data {
        var req = URLRequest(url: base.appendingPathComponent("v1/auth/feishu/" + path))
        req.httpMethod = method
        if let token { req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization") }
        if let body {
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
            req.httpBody = try JSONEncoder().encode(body)
        }
        let (data, response) = try await http.data(for: req)
        if (response as? HTTPURLResponse)?.statusCode == 401 { throw FeishuAccountError.rejected }
        guard let response = response as? HTTPURLResponse, response.statusCode == 200 else {
            throw InputBackupError.credential
        }
        return data
    }

    func begin() async {
        guard !committing else { return }
        cancel()
        busy = true
        let active = generation
        do {
            let base = try baseURL()
            let data = try await request("begin", base: base)
            let start = try JSONDecoder().decode(FeishuLoginStart.self, from: data)
            guard active == generation else { return }
            // Do not let a server response redirect the desktop to an arbitrary origin.
            guard start.browserURL.scheme == base.scheme, start.browserURL.host == base.host,
                  start.browserURL.port == base.port,
                  start.browserURL.path == "/v1/auth/feishu/browser" else { throw InputBackupError.configuration }
            origin = base
            attempt = start
            status = L("请用飞书扫码或确认登录。", "Scan with Feishu or confirm sign-in.")
            let auth = ASWebAuthenticationSession(url: start.browserURL, callbackURLScheme: "com.osborn.voxagent.auth") { [weak self] callback, error in
                Task { @MainActor in
                    guard let self, active == self.generation else { return }
                    guard error == nil, let callback else {
                        self.busy = false
                        self.status = L("登录已取消或未完成。", "Login cancelled or incomplete.")
                        return
                    }
                    await self.completeBrowser(callback, start: start, base: base, generation: active)
                }
            }
            auth.presentationContextProvider = presentation
            auth.prefersEphemeralWebBrowserSession = true
            authentication = auth
            guard auth.start() else { throw InputBackupError.configuration }

        } catch {
            guard active == generation else { return }
            busy = false
            if let networkError = error as? URLError,
               [.cannotConnectToHost, .cannotFindHost, .timedOut, .notConnectedToInternet].contains(networkError.code) {
                status = L(
                    "无法连接飞书登录服务。请先启动已配置的本机服务，或填写管理员提供的团队登录服务地址；服务连接成功后才会打开飞书扫码页面。",
                    "Cannot reach the Feishu sign-in service. Start your configured local service or enter your team's service URL. The Feishu sign-in page opens after the service connects."
                )
            } else {
                status = L("无法开始登录，请检查服务地址和飞书配置。", "Cannot start login. Check the service URL and Feishu configuration.")
            }
        }
    }

    private func completeBrowser(_ url: URL, start: FeishuLoginStart, base: URL, generation active: Int) async {
        do {
            guard url.scheme == "com.osborn.voxagent.auth", url.host == "login-complete",
                  let parts = URLComponents(url: url, resolvingAgainstBaseURL: false) else { throw InputBackupError.credential }
            let items = parts.queryItems ?? []
            guard items.filter({ $0.name == "requestId" }).count == 1,
                  items.first(where: { $0.name == "requestId" })?.value == start.requestId,
                  items.filter({ $0.name == "completion" }).count == 1,
                  let value = items.first(where: { $0.name == "completion" })?.value else { throw InputBackupError.credential }
            let data = try await request("poll", base: base, token: start.pollSecret,
                                         body: ["requestId": start.requestId, "completion": value])
            let result = try JSONDecoder().decode(FeishuLoginPoll.self, from: data)
            guard active == generation, result.status == "ready" else { throw InputBackupError.credential }
            completion = value
            candidate = result.profile
            busy = false
            status = L("请核对并确认下面的飞书账户。", "Confirm the Feishu account below.")
        } catch {
            guard active == generation else { return }
            busy = false
            status = L("登录未完成或已过期，请重试。", "Login failed or expired. Please retry.")
        }
    }

    func confirm(backup: InputBackupClient) async {
        guard let attempt, let base = origin, let completion, candidate != nil, !committing else { return }
        committing = true
        defer { committing = false }
        busy = true
        let active = generation
        do {
            let data = try await request("redeem", base: base, token: attempt.pollSecret, body: ["requestId": attempt.requestId, "completion": completion])
            let result = try JSONDecoder().decode(FeishuLoginResult.self, from: data)
            guard let token = result.token, token.hasPrefix("vox_sso_"), active == generation else { throw InputBackupError.credential }
            try backup.configure(nil)
            // Keychain may ask the OS for permission; never block the UI thread.
            let stored = try InputBackupClient.bindCredential(token, to: base)
            try await Task.detached {
                try KeychainService.save(key: InputBackupClient.credentialKey, value: stored)
            }.value
            guard active == generation else { return }
            session = token
            targetIDs = result.targetIds
            profile = result.profile
            candidate = nil
            self.attempt = nil
            UserDefaults.standard.set(base.absoluteString, forKey: "vox_feishu_login_endpoint")
            LoginSession.completeFeishuLogin(orgID: result.profile.orgId ?? "", name: result.profile.name)
            status = L("已登录并绑定飞书。可在下方启用输入备份。", "Signed in and linked to Feishu. Enable input backup below when ready.")
        } catch {
            status = L("登录未保存，请重新扫码；已有记录保留。", "Login could not be saved. Sign in again; existing records are retained.")
        }
        busy = false
    }

    func restore() async {
        guard profile == nil, !busy else { return }
        let active = generation
        busy = true
        defer { if active == generation { busy = false } }
        do {
            let base = try baseURL()
            let raw = await Task.detached { KeychainService.load(key: InputBackupClient.credentialKey) }.value
            guard active == generation, let raw, let token = InputBackupClient.credentialToken(raw, for: base), token.hasPrefix("vox_sso_") else { return }
            let data = try await request("me", base: base, token: token, method: "GET")
            let result = try JSONDecoder().decode(FeishuLoginResult.self, from: data)
            guard active == generation else { return }
            endpoint = base.absoluteString
            session = token; origin = base; profile = result.profile; targetIDs = result.targetIds
        } catch {
            guard active == generation else { return }
            if case FeishuAccountError.rejected = error {
                _ = await Task.detached { KeychainService.delete(key: InputBackupClient.credentialKey) }.value
            }
            status = L("请重新登录飞书。", "Please sign in with Feishu again.")
        }
    }

    func logout(backup: InputBackupClient) async {
        guard !committing else { return }
        cancel()
        busy = true
        do {
            try backup.configure(nil)
            let oldToken = session
            let base = origin
            let deleted = await Task.detached { KeychainService.delete(key: InputBackupClient.credentialKey) }.value
            guard deleted else { throw InputBackupError.credential }
            self.session = nil; profile = nil; targetIDs = []
            LoginSession.resetLogin()
            status = L("已退出；本机历史与待同步记录保留。", "Signed out; local history and pending records retained.")
            if let oldToken, let base {
                do { _ = try await request("logout", base: base, token: oldToken) }
                catch { status = L("本机已退出；服务器暂不可达，原会话将在有效期结束后失效。", "Signed out locally. Server unreachable; the old session remains valid until expiry.") }
            }
        } catch { status = L("备份已暂停，但本机凭据清理失败，请重试退出。", "Backup paused, but credential removal failed. Retry sign-out.") }
        busy = false
    }

    func cancel() {
        guard !committing else { return }
        generation += 1
        authentication?.cancel()
        authentication = nil
        completion = nil
        candidate = nil
        attempt = nil
        busy = false
    }
}

private final class AccountRedirectPolicy: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}

@MainActor
private final class FeishuAuthPresentation: NSObject, ASWebAuthenticationPresentationContextProviding {
    func presentationAnchor(for session: ASWebAuthenticationSession) -> ASPresentationAnchor {
        NSApp.keyWindow ?? NSApp.windows.first ?? ASPresentationAnchor()
    }
}
