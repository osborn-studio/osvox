import XCTest
@testable import VoxLog

@MainActor
final class FeishuRenewalTests: XCTestCase {
    private enum Path: CaseIterable { case renew, restore, legacy }

    @MainActor
    private final class Server {
        var stored: String?
        var requests: [String] = []
        var deletions = 0
        var reply: (Int, String)?
        var fallbackWorks = false
        var now = Date()
        let success = #"{"token":"vox_sso_new","refreshToken":"vox_refresh_test","expiresIn":10,"expiresAt":100,"refreshExpiresAt":200,"profile":{"name":"Alice","tenantKey":"team","openId":"ou_a","appId":"app","userId":"alice","orgId":"org"},"targetIds":[]}"#

        func prepare(_ path: Path) async throws -> FeishuAccountClient {
            let endpoint = "https://fixture.test"
            var envelope = ["origin": endpoint, "token": "vox_sso_test"]
            if path != .legacy { envelope["refreshToken"] = "vox_refresh_test" }
            stored = String(decoding: try JSONEncoder().encode(envelope), as: UTF8.self)
            let effects = FeishuAccountEffects(send: { request in
                let route = try XCTUnwrap(request.url?.lastPathComponent)
                self.requests.append(route)
                if route == "link-previous" { return (Data(#"{"sameIdentity":true}"#.utf8), 200) }
                if route == "me" && path != .legacy {
                    if self.fallbackWorks { return (Data(self.success.utf8), 200) }
                    return (Data(#"{"detail":"SESSION_EXPIRED"}"#.utf8), 401)
                }
                guard let (status, body) = self.reply else { throw URLError(.timedOut) }
                return (Data(body.utf8), status)
            }, load: { self.stored }, save: { self.stored = $0 }, delete: {
                self.deletions += 1
                self.stored = nil
                return true
            }, pauseBackup: {}, resetLogin: {}, completeLogin: { _ in },
               persistEndpoint: { _ in }, browser: { _, _ in nil }, now: { self.now })
            let client = FeishuAccountClient(conversations: FeishuConversationStore(), endpoint: endpoint, effects: effects)
            if path == .renew {
                // The short access lifetime forces the next check to renew.
                reply = (200, success)
                await client.restore()
                XCTAssertNotNil(client.profile)
                requests = []
                reply = nil
            }
            return client
        }
    }

    func testOnlyConfirmedExpiryOrDisablementDeletesTheStoredCredential() async throws {
        for path in Path.allCases {
            for body in [#"{"detail":"SESSION_EXPIRED"}"#, #"{"detail":{"code":"ACCOUNT_DISABLED"}}"#] {
                let server = Server()
                let client = try await server.prepare(path)
                server.reply = (401, body)
                await client.maintainSession()
                XCTAssertEqual(server.requests, [path == .legacy ? "me" : "renew"])
                XCTAssertEqual(server.deletions, 1)
                XCTAssertNil(server.stored)
                XCTAssertNil(client.profile)
                XCTAssertEqual(client.backupHold(), .signInExpired)
            }
        }
    }

    func testTemporaryFailuresKeepTheOriginalReasonEvenWhenFallbackAccessExpired() async throws {
        let cases: [((Int, String)?, FeishuRenewalProblem)] = [
            (nil, .unavailable),
            ((500, "private upstream text"), .refused(status: 500, code: nil)),
            ((503, #"{"detail":"MEMBERSHIP_CHECK_UNAVAILABLE"}"#), .refused(status: 503, code: "MEMBERSHIP_CHECK_UNAVAILABLE")),
            ((429, ""), .refused(status: 429, code: nil)),
            ((409, #"{"detail":"RENEWAL_IN_PROGRESS"}"#), .refused(status: 409, code: "RENEWAL_IN_PROGRESS"))
        ]
        for path in Path.allCases {
            for (reply, problem) in cases {
                let server = Server()
                let client = try await server.prepare(path)
                let before = server.stored
                server.reply = reply
                await client.maintainSession()
                let hold = InputBackupHoldReason.renewalRetrying(problem)
                XCTAssertEqual(client.backupHold(), hold)
                XCTAssertFalse(hold.needsAction)
                XCTAssertEqual(client.status, hold.label)
                XCTAssertFalse(client.status.contains("private upstream"))
                XCTAssertEqual(server.stored, before)
                XCTAssertEqual(server.deletions, 0)
                let requests = server.requests
                if path == .restore { XCTAssertEqual(requests, ["renew", "me"]) }
                await client.maintainSession()
                XCTAssertEqual(server.requests, requests, "respect the retry delay")
                server.now.addTimeInterval(61)
                server.reply = (200, server.success)
                await client.maintainSession()
                XCTAssertGreaterThan(server.requests.count, requests.count)
                XCTAssertNotNil(client.profile)
                XCTAssertEqual(client.backupHold(), .renewalRetrying(nil))
            }
        }
    }

    func testFallbackAccessDoesNotEraseRateLimitOrImmediatelyRenewAgain() async throws {
        let server = Server()
        let client = try await server.prepare(.restore)
        server.reply = (429, "")
        server.fallbackWorks = true
        await client.restore()
        XCTAssertNotNil(client.profile)
        _ = await client.ensureSession()
        XCTAssertEqual(server.requests, ["renew", "me"])
        XCTAssertEqual(client.backupHold(), .renewalRetrying(.refused(status: 429, code: nil)))
    }

    func testPermanentRefusalsStopUntilManualRetryWithoutDeletingCredentials() async throws {
        for path in Path.allCases {
            for status in [401, 403, 404, 410, 422] {
                let server = Server()
                let client = try await server.prepare(path)
                let before = server.stored
                server.reply = (status, #"{"detail":"PROXY_DENIED"}"#)
                await client.maintainSession()
                server.now.addTimeInterval(3600)
                await client.maintainSession()
                await client.restore()
                let usable = await client.ensureSession()
                XCTAssertFalse(usable)
                XCTAssertEqual(server.requests, [path == .legacy ? "me" : "renew"])
                XCTAssertEqual(server.stored, before)
                XCTAssertEqual(server.deletions, 0)
                XCTAssertEqual(client.backupHold(), .renewalStopped(status))
                XCTAssertTrue(client.backupHold().needsAction)
                XCTAssertEqual(client.status, client.backupHold().label)
                XCTAssertTrue(client.status.contains("HTTP \(status)"))
                XCTAssertFalse(client.status.contains("PROXY_DENIED"))

                server.reply = (200, server.success)
                await client.retrySignInCheck()
                XCTAssertNotNil(client.profile)
                XCTAssertFalse(client.renewalStopped)
                XCTAssertEqual(client.backupHold(), .renewalRetrying(nil))
                XCTAssertFalse(client.status.contains("HTTP"))
            }
        }
    }

    func testIncompleteRenewalReplyCannotEraseTheCredential() async throws {
        for path in [Path.renew, .restore] {
            let server = Server()
            let client = try await server.prepare(path)
            let before = server.stored
            server.reply = (200, server.success.replacingOccurrences(of: "refreshExpiresAt", with: "missing"))
            await client.maintainSession()
            XCTAssertEqual(client.backupHold(), .renewalStopped(nil))
            XCTAssertEqual(server.stored, before)
            XCTAssertEqual(server.deletions, 0)
        }
    }
}
