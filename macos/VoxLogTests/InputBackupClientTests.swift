import XCTest
@testable import VoxLog

@MainActor
final class InputBackupClientTests: XCTestCase {
    private func directory() throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        return url
    }

    func testQueueSurvivesRestartAndOnlyAcknowledgedEventIsRemoved() async throws {
        let dir = try directory()
        let config = try InputBackupConfiguration(endpoint: "https://backup.example.test", targetID: "archive")
        let first = InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("test-token", to: config.endpoint) })
        try first.enqueue(eventID: "event-1", text: "我想打通 Vox Agent 和飞书。", configuration: config)
        let restored = InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("test-token", to: config.endpoint) }, send: { request in
            let body = try JSONSerialization.jsonObject(with: request.httpBody!) as! [String: Any]
            XCTAssertEqual(body["eventId"] as? String, "event-1")
            return (Data(#"{"eventId":"event-1","status":"pending","messageId":null}"#.utf8), 202)
        })
        XCTAssertEqual(restored.pendingCount, 1)
        await restored.flush(configuration: config)
        XCTAssertEqual(restored.pendingCount, 0)
        XCTAssertEqual(InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("test-token", to: config.endpoint) }).pendingCount, 0)
    }

    func testWrongEventAndChangedCredentialDoNotDiscardOrResend() async throws {
        let dir = try directory()
        let config = try InputBackupConfiguration(endpoint: "https://backup.example.test", targetID: "archive")
        let queue = InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("first-token", to: config.endpoint) }, send: { _ in
            (Data(#"{"eventId":"wrong","status":"pending"}"#.utf8), 202)
        })
        try queue.enqueue(eventID: "event-1", text: "hello", configuration: config)
        await queue.flush(configuration: config)
        XCTAssertEqual(queue.pendingCount, 1)
        let changed = InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("different-token", to: config.endpoint) }, send: { _ in
            XCTFail("A new account must not receive a previous account's queue")
            return (Data(), 500)
        })
        await changed.flush(configuration: config)
        XCTAssertEqual(changed.pendingCount, 1)
    }

    func testRejectsRemotePlaintextAndURLCredentials() {
        XCTAssertThrowsError(try InputBackupConfiguration(endpoint: "http://remote.test", targetID: "archive"))
        XCTAssertThrowsError(try InputBackupConfiguration(endpoint: "https://user:secret@example.test", targetID: "archive"))
        XCTAssertThrowsError(try InputBackupConfiguration(endpoint: "https://example.test?token=secret", targetID: "archive"))
        XCTAssertNoThrow(try InputBackupConfiguration(endpoint: "http://127.0.0.1:8766", targetID: "archive"))
    }

    func testCorruptQueueIsNotOverwritten() throws {
        let dir = try directory()
        let file = dir.appendingPathComponent("pending.json")
        let corrupt = Data("broken".utf8)
        try corrupt.write(to: file)
        let config = try InputBackupConfiguration(endpoint: "https://example.test", targetID: "archive")
        let queue = InputBackupClient(directory: dir, credential: { try! InputBackupClient.bindCredential("unused", to: config.endpoint) })
        XCTAssertThrowsError(try queue.enqueue(eventID: "event-1", text: "hello", configuration: config))
        XCTAssertEqual(try Data(contentsOf: file), corrupt)
    }
}
