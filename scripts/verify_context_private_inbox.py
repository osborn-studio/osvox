#!/usr/bin/env python3
"""Exercise real private inbox/client using isolated synthetic responses; no tenant/Keychain."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from verify_input_backup_client import STUB

HARNESS = r'''
import Foundation
@main struct Check {
 @MainActor static func main() async throws {
  let root = URL(fileURLWithPath: CommandLine.arguments[1])
  let fixture = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))) as! [String: Any]
  var source = fixture["source"] as! [String: Any]
  let stamp = ISO8601DateFormatter().string(from: Date())
  source["createdAt"] = stamp; source["revisionChangedAt"] = stamp
  func bytes(_ value: Any) throws -> Data { try JSONSerialization.data(withJSONObject: value) }
  func page(_ items: [[String: Any]], more: Bool = false, cursor: String? = nil) throws -> Data {
   try bytes(["version": 1, "scope": "own-private-context", "items": items, "hasMore": more,
              "nextCursor": cursor as Any? ?? NSNull(), "omittedRecords": false, "evidenceKind": "user-statement"])
  }
  var gate = fixture["references"] as! [String: Any]; gate["valid"] = true
  let validGate = try bytes(gate)
  let inbox = ContextPrivateInbox()
  var identity = "actor-a", calls = 0
  let read: ContextPrivateInbox.Request = { path, method, body in
   calls += 1; precondition(path == "v1/context-private-search" && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   precondition(request["q"] as? String == "parser" && request["tag"] as? String == "question")
   return try page([source])
  }
  inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  precondition(!inbox.failed && inbox.sources.count == 1 && calls == 1)
  await inbox.reviewDraft(create: true, request: { path, method, body in
   precondition(path == "v1/context-private-reference-check" && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   let refs = request["sources"] as! [[String: Any]]
   precondition(refs.count == 1 && refs[0]["revision"] as? Int == 1)
   return validGate
  }, scope: { identity })
  precondition(inbox.hasDraft && inbox.draftValid && inbox.draft.contains("不证明工作完成"))
  inbox.input = "未提交私人输入"
  inbox.draft = "本人编辑"
  await inbox.reviewDraft(create: false, request: { _, _, _ in validGate }, scope: { identity })
  precondition(inbox.draft == "本人编辑")
  await inbox.reviewDraft(create: false, request: { _, _, _ in try bytes(fixture["references"]!) }, scope: { identity })
  precondition(inbox.failed && !inbox.hasDraft && inbox.draft.isEmpty && inbox.sources.isEmpty && !inbox.hasMore && inbox.pages == 0)
  precondition(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty)
  identity = "other-recovery-actor"
  await inbox.recoverUnsubmitted(request: { _, _, _ in preconditionFailure("cross-actor recovery transport") }, scope: { identity })
  precondition(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty)
  identity = "actor-a"
  await inbox.recoverUnsubmitted(request: { _, _, _ in try page([source]) }, scope: { identity })
  precondition(inbox.input == "未提交私人输入" && !inbox.hasUnsubmittedRecovery)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "revised"
  await inbox.mutate(request: { path, method, body in
   precondition(path.hasSuffix(source["id"] as! String) && method == "PUT")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   precondition(request["expectedRevision"] as? Int == 1 && request["text"] as? String == "revised")
   precondition(!inbox.hasDraft)
   var result = source; result["revision"] = 2; result["text"] = "revised"
   return try bytes(result)
  }, scope: { identity })
  precondition(!inbox.writeUncertain && inbox.input.isEmpty && inbox.sources.isEmpty)
  inbox.newInput(); inbox.input = "private original"; calls = 0
  var uncertainBody: Data?
  await inbox.mutate(request: { path, method, body in
   calls += 1; uncertainBody = body; precondition(path == "v1/context-private" && method == "POST")
   let payload = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   precondition(payload["visibility"] as? String == "private" && payload["projectId"] == nil)
   throw ContextPrivateInbox.Failure.invalid
  }, scope: { identity })
  precondition(calls == 1 && inbox.writeUncertain && inbox.input == "private original")
  await inbox.mutate(request: { _, _, _ in preconditionFailure("ambiguous write retried") }, scope: { identity })
  precondition(calls == 1)
  identity = "different-actor"
  await inbox.retryUncertain(request: { _, _, _ in preconditionFailure("cross-actor retry sent") }, scope: { identity })
  precondition(inbox.writeUncertain)
  identity = "actor-a"
  await inbox.load(request: { _, _, _ in try page([]) }, scope: { identity })
  precondition(inbox.writeUncertain) // Filtered/empty reload does not resolve write ambiguity.
  await inbox.retryUncertain(request: { path, method, body in
   precondition(body == uncertainBody && path == "v1/context-private" && method == "POST")
   let payload = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   var result = source; result["eventId"] = payload["eventId"]; result["text"] = payload["text"]; result["tags"] = payload["tags"]
   return try bytes(result)
  }, scope: { identity })
  precondition(!inbox.writeUncertain && inbox.input.isEmpty)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "" // Withdrawal works without usable text/capacity.
  await inbox.mutate(withdraw: true, request: { path, method, body in
   precondition(path.hasSuffix("/withdraw") && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   precondition(Set(request.keys) == ["expectedRevision"])
   var terminal = fixture["withdrawn"] as! [String: Any]
   terminal["createdAt"] = stamp; terminal["revisionChangedAt"] = stamp
   return try bytes(terminal)
  }, scope: { identity })
  precondition(!inbox.writeUncertain && inbox.sources.isEmpty)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0])
  await inbox.load(request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  precondition(inbox.editing == nil && inbox.input.isEmpty && inbox.withdrawalReference != nil)
  await inbox.mutate(withdraw: true, request: { path, _, _ in
   precondition(path.hasSuffix("/withdraw")); var terminal = fixture["withdrawn"] as! [String: Any]
   terminal["createdAt"] = stamp; terminal["revisionChangedAt"] = stamp; return try bytes(terminal)
  }, scope: { identity })
  precondition(!inbox.writeUncertain && inbox.withdrawalReference == nil)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { identity })
  await inbox.reviewDraft(create: true, request: { _, _, _ in inbox.invalidateDraft(); return validGate }, scope: { identity })
  precondition(!inbox.hasDraft && !inbox.draftValid && inbox.draft.isEmpty)
  await inbox.reviewDraft(create: true, request: { _, _, _ in inbox.suspend(); return validGate }, scope: { identity })
  precondition(!inbox.hasDraft && inbox.sources.isEmpty && inbox.input.isEmpty)
  inbox.query = "private search"; inbox.filterTag = "question"; inbox.suspend()
  precondition(inbox.query.isEmpty && inbox.filterTag.isEmpty)
  inbox.reset(); inbox.input = "valid"; inbox.inputTag = "invalid-tag"
  await inbox.mutate(request: { _, _, _ in preconditionFailure("invalid local body sent") }, scope: { identity })
  precondition(inbox.failed && !inbox.writeUncertain)
  let editorBefore = inbox.inputEditorEpoch
  inbox.suspend(); precondition(inbox.inputEditorEpoch > editorBefore)
  inbox.setQuery("previous query"); inbox.setQuery(String(repeating: "q", count: 129))
  precondition(inbox.query == "previous query" && inbox.queryLimit)
  inbox.setInput("previous"); inbox.setInput(String(repeating: "😀", count: 8193))
  precondition(inbox.input == "previous" && inbox.inputLimit)
  inbox.setDraft("previous draft"); inbox.setDraft(String(repeating: "x", count: 300001))
  precondition(inbox.draft == "previous draft" && inbox.draftLimit)
  inbox.discardUncertain(); precondition(inbox.input.isEmpty && inbox.draft.isEmpty && !inbox.writeUncertain)
  inbox.reset()
  await inbox.load(request: { _, _, _ in inbox.reset(); return try page([source]) }, scope: { identity })
  precondition(inbox.sources.isEmpty && !inbox.failed)
  inbox.reset()
  await inbox.load(request: { _, _, _ in identity = "actor-b"; return try page([source]) }, scope: { identity })
  precondition(inbox.failed && inbox.sources.isEmpty)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source], more: true, cursor: "next") }, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "unsaved revision"
  await inbox.mutate(request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  precondition(inbox.sources.isEmpty && inbox.pages == 0 && !inbox.hasMore && inbox.writeUncertain)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "unsaved old-revision edit"
  await inbox.reviewDraft(create: true, request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  precondition(inbox.hasUnsubmittedRecovery && inbox.editing == nil && inbox.input.isEmpty)
  await inbox.mutate(request: { _, _, _ in preconditionFailure("unvalidated recovery saved") }, scope: { identity })
  await inbox.recoverUnsubmitted(request: { _, _, _ in var changed = source; changed["revision"] = 2; return try bytes(changed) }, scope: { identity })
  precondition(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty)
  await inbox.recoverUnsubmitted(request: { path, method, _ in precondition(method == "GET" && path.hasSuffix(source["id"] as! String)); return try bytes(source) }, scope: { identity })
  precondition(!inbox.hasUnsubmittedRecovery && inbox.input == "unsaved old-revision edit" && inbox.editing?.revision == 1)
  inbox.reset()
  var bad = source; bad["evidenceKind"] = "verified-code"
  await inbox.load(request: { _, _, _ in try page([bad]) }, scope: { identity })
  precondition(inbox.failed)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  precondition(inbox.hasMore && inbox.sources.isEmpty)
  await inbox.load(more: true, request: { _, _, _ in try page([source]) }, scope: { identity })
  precondition(inbox.sources.count == 1 && inbox.pages == 2)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  await inbox.load(more: true, request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  precondition(inbox.failed && inbox.sources.isEmpty)
  for badKey in ["actorId", "textIsVerified"] {
   var bad = source; bad[badKey] = "injected"
   precondition((try? ContextPrivateSource.decode(bytes(bad))) == nil)
  }
  var terminal = fixture["withdrawn"] as! [String: Any]; terminal["text"] = "leaked"
  precondition((try? ContextPrivateSource.decode(bytes(terminal))) == nil)
  precondition(ContextPrivateSource.validText(String(repeating: "😀", count: 8192)))
  precondition(!ContextPrivateSource.validText("bad\0text"))
  inbox.reset()
  func largePage(_ start: Int, more: Bool) throws -> Data {
   let rows = (start..<(start+20)).map { number -> [String: Any] in
    var row = source; row["id"] = "source-\(number)"; row["eventId"] = "event-\(number)"; row["text"] = String(repeating: "x", count: 8192); return row
   }
   return try page(rows, more: more, cursor: more ? "large-next" : nil)
  }
  await inbox.load(request: { _, _, _ in try largePage(0, more: true) }, scope: { identity })
  await inbox.load(more: true, request: { _, _, _ in try largePage(20, more: false) }, scope: { identity })
  await inbox.reviewDraft(create: true, request: { _, _, _ in preconditionFailure("oversize draft called gate") }, scope: { identity })
  precondition(inbox.draftTooLarge && inbox.sources.count == 40 && !inbox.failed)
  inbox.reset(); inbox.input = "in-flight original"
  var releaseWrite: CheckedContinuation<Data, Never>?
  var pinned: [String: Any]?
  let inFlight = Task { @MainActor in
   await inbox.mutate(request: { _, _, body in
    pinned = try JSONSerialization.jsonObject(with: body!) as? [String: Any]
    return await withCheckedContinuation { releaseWrite = $0 }
   }, scope: { identity })
  }
  while releaseWrite == nil { await Task.yield() }
  precondition(inbox.writeInFlight)
  inbox.suspend()
  await inbox.retryUncertain(request: { _, _, _ in preconditionFailure("original raced retry") }, scope: { identity })
  var ack = source; ack["eventId"] = pinned!["eventId"]; ack["text"] = pinned!["text"]; ack["tags"] = pinned!["tags"]
  releaseWrite!.resume(returning: try bytes(ack)); await inFlight.value
  precondition(!inbox.writeInFlight && inbox.writeUncertain)
  await inbox.retryUncertain(request: { _, _, _ in try bytes(ack) }, scope: { identity })
  precondition(!inbox.writeUncertain)
  let config = try InputBackupConfiguration(endpoint: "https://private.example.test", targetID: "archive")
  var credential = try InputBackupClient.bindCredential("actor-a", to: config.endpoint)
  var switchActor = false, transportCalls = 0
  let client = InputBackupClient(directory: root, credential: { credential }, send: { req in
   transportCalls += 1
   precondition(req.url!.host == "private.example.test" && req.url!.query == nil)
   precondition(req.value(forHTTPHeaderField: "Authorization") == "Bearer actor-a")
   if switchActor { credential = try InputBackupClient.bindCredential("actor-b", to: config.endpoint) }
   return (try page([source]), 200)
  })
  try client.configure(config)
  _ = try await client.privateContextRequest(path: "v1/context-private-search", method: "POST", body: bytes(["q":"private words"]))
  precondition(client.pendingCount == 0)
  for path in ["v1/input-backups", "v1/context-private/../../auth", "https://evil.test", "v1/context-private-search?q=leak"] {
   do { _ = try await client.privateContextRequest(path: path, method: "POST", body: nil); preconditionFailure("invalid private path") } catch {}
  }
  precondition(transportCalls == 1)
  switchActor = true
  do { _ = try await client.privateContextRequest(path: "v1/context-private-search", method: "POST", body: nil); preconditionFailure("actor changed during I/O") } catch {}
  precondition(transportCalls == 2 && client.pendingCount == 0)
  print("private production consumer/client scenarios passed; no network, Keychain, history or backup writes")
 }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='vox-private-inbox-') as temporary:
        work = Path(temporary)
        (work / 'Dependencies.swift').write_text(STUB)
        (work / 'Check.swift').write_text(HARNESS)
        binary = work / 'check'
        subprocess.run(['swiftc', '-sdk', args.sdk, '-swift-version', '5', '-parse-as-library',
                        str(repo / 'macos/VoxLog/Services/InputBackupClient.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextWeeklySources.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextPrivateInbox.swift'),
                        str(work / 'Dependencies.swift'), str(work / 'Check.swift'), '-o', str(binary)], check=True)
        subprocess.run([str(binary), str(work / 'queue'), str(repo / 'tests/fixtures/context-private-v1.json')], check=True)


if __name__ == '__main__':
    main()
