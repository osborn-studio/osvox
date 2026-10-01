#!/usr/bin/env python3
"""Exercise the real Swift queue without XCTest; no network/keychain access.

For CLT-only Macs. This supplements, never replaces, the normal Swift test suite.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

STUB = '''import Foundation
func L(_ chinese: String, _ english: String) -> String { english }
enum KeychainService { static func load(key: String) -> String? { nil } }
'''
HARNESS = r'''
import Foundation

@main struct Check {
    @MainActor static func main() async throws {
        let root = URL(fileURLWithPath: CommandLine.arguments[1])
        let team = InputBackupConfiguration.teamEndpoint
        let target = InputBackupConfiguration.teamTargetID
        precondition(team == "https://api.osbornvox.com")
        precondition(target == "oc_0c9ba5130567117bf48f995cfda00964")
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: team, availableTargets: []) == target)
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: "https://API.osbornvox.com:443/", availableTargets: ["vox", target]) == target)
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: team, availableTargets: ["vox"]) == "vox")
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: team, availableTargets: ["a", "b"]) == "")
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: "https://other.test", availableTargets: []) == "")
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: "http://127.0.0.1:8766", availableTargets: []) == "")
        precondition(InputBackupConfiguration.suggestedTarget(endpoint: "https://other.test", availableTargets: ["custom"]) == "custom")

        let config = try InputBackupConfiguration(endpoint: "https://backup.example.test", targetID: "archive")
        let equivalent = try InputBackupConfiguration(endpoint: "https://BACKUP.example.test:443/", targetID: "archive")
        precondition(equivalent == config)
        let queue = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) })
        try queue.enqueue(eventID: "event-1", text: "我想打通 Vox Agent 和飞书。", configuration: config)
        try queue.enqueue(eventID: "event-1", text: "我想打通 Vox Agent 和飞书。", configuration: config)
        precondition(queue.pendingCount == 1)
        do {
            try queue.enqueue(eventID: "event-1", text: "changed", configuration: config)
            fatalError("conflicting event accepted")
        } catch InputBackupError.conflict {}
        let bytes = try Data(contentsOf: root.appendingPathComponent("pending.json"))
        precondition(!String(decoding: bytes, as: UTF8.self).contains("original-token"))
        let permissions = try FileManager.default.attributesOfItem(atPath: root.appendingPathComponent("pending.json").path)
        precondition((permissions[.posixPermissions] as? NSNumber)?.intValue == 0o600)
        let other = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("another-account-token", to: config.endpoint) }, send: { _ in
            fatalError("sent previous account data")
        })
        await other.flush(configuration: config)
        precondition(other.pendingCount == 1)
        let wrongReply = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }, send: { _ in
            (Data(#"{"eventId":"wrong","status":"pending"}"#.utf8), 202)
        })
        await wrongReply.flush(configuration: config)
        precondition(wrongReply.pendingCount == 1)
        let offline = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }, send: { _ in
            throw URLError(.timedOut)
        })
        await offline.flush(configuration: config)
        precondition(offline.pendingCount == 1)
        let blocked = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }, send: { _ in
            (Data(#"{"eventId":"event-1","status":"blocked"}"#.utf8), 202)
        })
        await blocked.flush(configuration: config)
        precondition(blocked.pendingCount == 1 && blocked.statusText.contains("blocked"))
        let accepted = InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }, send: { request in
            precondition(request.value(forHTTPHeaderField: "Authorization") == "Bearer original-token")
            let payload = try JSONSerialization.jsonObject(with: request.httpBody!) as! [String: String]
            precondition(payload["eventId"] == "event-1")
            precondition(payload["text"] == "我想打通 Vox Agent 和飞书。")
            return (Data(#"{"eventId":"event-1","status":"pending"}"#.utf8), 202)
        })
        await accepted.flush(configuration: config)
        precondition(accepted.pendingCount == 0)
        precondition(InputBackupClient(directory: root, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }).pendingCount == 0)
        for address in ["http://remote.example.test", "https://user:password@example.test", "https://example.test?token=secret", "https://example.test/other"] {
            do { _ = try InputBackupConfiguration(endpoint: address, targetID: "archive"); fatalError("unsafe URL") }
            catch InputBackupError.configuration {}
        }
        _ = try InputBackupConfiguration(endpoint: "http://127.0.0.1:8766", targetID: "archive")
        let corrupt = root.appendingPathComponent("corrupt")
        try FileManager.default.createDirectory(at: corrupt, withIntermediateDirectories: true)
        try Data("broken".utf8).write(to: corrupt.appendingPathComponent("pending.json"))
        let damaged = InputBackupClient(directory: corrupt, credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) })
        do { try damaged.enqueue(eventID: "event-2", text: "text", configuration: config); fatalError("overwrote corruption") }
        catch InputBackupError.storage {}
        precondition(try Data(contentsOf: corrupt.appendingPathComponent("pending.json")) == Data("broken".utf8))
        var pausing: InputBackupClient!
        var calls = 0
        pausing = InputBackupClient(directory: root.appendingPathComponent("pause"), credential: { try! InputBackupClient.bindCredential("original-token", to: config.endpoint) }, send: { request in
            calls += 1
            try pausing.configure(nil)
            let data = try JSONSerialization.jsonObject(with: request.httpBody!) as! [String: String]
            return (try JSONSerialization.data(withJSONObject: ["eventId": data["eventId"]!, "status": "pending"]), 202)
        })
        try pausing.enqueue(eventID: "one", text: "first", configuration: config)
        try pausing.enqueue(eventID: "two", text: "second", configuration: config)
        await pausing.flush(configuration: config)
        precondition(calls == 1 && pausing.pendingCount == 1)
        let bound = try InputBackupClient.bindCredential("vox_sso_secret", to: config.endpoint)
        precondition(InputBackupClient.credentialToken(bound, for: config.endpoint) == "vox_sso_secret")
        precondition(InputBackupClient.credentialToken(bound, for: URL(string: "https://attacker.test")!) == nil)
        precondition(InputBackupClient.credentialToken("vox_sso_unbound", for: config.endpoint) == nil)
        let empty = InputBackupClient(directory: root.appendingPathComponent("empty"), credential: { fatalError("empty queue accessed Keychain") })
        await empty.flush(configuration: config)
        let renewRoot = root.appendingPathComponent("renewal")
        var activeRaw = try InputBackupClient.bindCredential("vox_sso_old", to: config.endpoint)
        var delivered: [String] = []
        let renewableQueue = InputBackupClient(directory: renewRoot, credential: { activeRaw }, send: { req in
            let body = try JSONSerialization.jsonObject(with: req.httpBody!) as! [String: String]
            delivered.append(body["eventId"]!)
            precondition(req.value(forHTTPHeaderField: "Authorization") == "Bearer vox_sso_new")
            return (try JSONSerialization.data(withJSONObject: ["eventId": body["eventId"]!, "status":"pending"]), 202)
        })
        try renewableQueue.configure(config)
        try renewableQueue.enqueue(eventID: "old-pending", text: "retained", configuration: config)
        activeRaw = String(decoding: try JSONEncoder().encode(["token":"vox_sso_new", "origin":config.endpoint.absoluteString,
            "scopeIdentity":"verified-alice", "legacyToken":"vox_sso_old"]), as: UTF8.self)
        try renewableQueue.enqueue(eventID: "new-pending", text: "new", configuration: config)
        // Another identity has neither the stable scope nor a verified legacy alias.
        let alice = activeRaw
        activeRaw = String(decoding: try JSONEncoder().encode(["token":"bob", "origin":config.endpoint.absoluteString,
            "scopeIdentity":"verified-bob"]), as: UTF8.self)
        await renewableQueue.flush(configuration: config)
        precondition(delivered.isEmpty && renewableQueue.pendingCount == 2)
        activeRaw = alice
        await renewableQueue.flush(configuration: config)
        precondition(Set(delivered) == Set(["old-pending", "new-pending"]) && renewableQueue.pendingCount == 0)
        precondition(renewableQueue.configuration == config)
        print("PASS: empty queue skips Keychain; durable replay, conflict, private storage, no stored credential, identity isolation, wrong receipt, timeout retention, accepted receipt, URL validation, corruption retention, pause during flush, equivalent URL, blocked retention")
    }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='vox-backup-check-') as temporary:
        work = Path(temporary)
        (work / 'Dependencies.swift').write_text(STUB)
        # Throwing calls cannot be evaluated inside precondition's nonthrowing autoclosure.
        harness = HARNESS.replace('precondition(try Data(contentsOf: corrupt.appendingPathComponent("pending.json")) == Data("broken".utf8))',
                                  'let preserved = try Data(contentsOf: corrupt.appendingPathComponent("pending.json")); precondition(preserved == Data("broken".utf8))')
        (work / 'Check.swift').write_text(harness)
        executable = work / 'check'
        subprocess.run(['swiftc', '-sdk', args.sdk, '-swift-version', '5', '-parse-as-library',
                        str(root / 'macos/VoxLog/Services/InputBackupClient.swift'),
                        str(work / 'Dependencies.swift'), str(work / 'Check.swift'),
                        '-o', str(executable)], check=True)
        subprocess.run([str(executable), str(work / 'queue')], check=True)


if __name__ == '__main__':
    main()
