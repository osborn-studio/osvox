#!/usr/bin/env python3
"""Exercise real private inbox/client using isolated synthetic responses; no tenant/Keychain."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from verify_input_backup_client import STUB

HARNESS = r'''
import Foundation
import CryptoKit
import Darwin
@main struct Check {
 @MainActor static func main() async throws {
  func expect(_ value: Bool, line: Int = #line) { if !value { preconditionFailure("synthetic assertion at line \(line)") } }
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
   calls += 1; expect(path == "v1/context-private-search" && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   expect(request["q"] as? String == "parser" && request["tag"] as? String == "question")
   return try page([source])
  }
  inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  expect(!inbox.failed && inbox.sources.count == 1 && calls == 1)
  await inbox.reviewDraft(create: true, request: { path, method, body in
   expect(path == "v1/context-private-reference-check" && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   let refs = request["sources"] as! [[String: Any]]
   expect(refs.count == 1 && refs[0]["revision"] as? Int == 1)
   return validGate
  }, scope: { identity })
  expect(inbox.hasDraft && inbox.draftValid && inbox.draft.contains("不证明工作完成"))
  inbox.input = "未提交私人输入"
  inbox.draft = "本人编辑"
  await inbox.reviewDraft(create: false, request: { _, _, _ in validGate }, scope: { identity })
  expect(inbox.draft == "本人编辑")
  await inbox.reviewDraft(create: false, request: { _, _, _ in try bytes(fixture["references"]!) }, scope: { identity })
  expect(inbox.failed && !inbox.hasDraft && inbox.draft.isEmpty && inbox.sources.isEmpty && !inbox.hasMore && inbox.pages == 0)
  expect(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty && !inbox.canStageSavedRequest)
  identity = "other-recovery-actor"
  await inbox.recoverUnsubmitted(request: { _, _, _ in preconditionFailure("cross-actor recovery transport") }, scope: { identity })
  expect(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty)
  identity = "actor-a"
  await inbox.recoverUnsubmitted(request: { _, _, _ in try page([source]) }, scope: { identity })
  expect(inbox.input == "未提交私人输入" && !inbox.hasUnsubmittedRecovery)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "revised"
  await inbox.mutate(request: { path, method, body in
   expect(path.hasSuffix(source["id"] as! String) && method == "PUT")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   expect(request["expectedRevision"] as? Int == 1 && request["text"] as? String == "revised")
   expect(!inbox.hasDraft)
   var result = source; result["revision"] = 2; result["text"] = "revised"
   return try bytes(result)
  }, scope: { identity })
  expect(!inbox.writeUncertain && inbox.input.isEmpty && inbox.sources.isEmpty)
  inbox.newInput(); inbox.input = "private original"; calls = 0
  var uncertainBody: Data?
  await inbox.mutate(request: { path, method, body in
   calls += 1; uncertainBody = body; expect(path == "v1/context-private" && method == "POST")
   let payload = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   expect(payload["visibility"] as? String == "private" && payload["projectId"] == nil)
   throw ContextPrivateInbox.Failure.invalid
  }, scope: { identity })
  expect(calls == 1 && inbox.writeUncertain && inbox.input == "private original")
  await inbox.mutate(request: { _, _, _ in preconditionFailure("ambiguous write retried") }, scope: { identity })
  expect(calls == 1)
  identity = "different-actor"
  await inbox.retryUncertain(request: { _, _, _ in preconditionFailure("cross-actor retry sent") }, scope: { identity })
  expect(inbox.writeUncertain)
  identity = "actor-a"
  await inbox.load(request: { _, _, _ in try page([]) }, scope: { identity })
  expect(inbox.writeUncertain) // Filtered/empty reload does not resolve write ambiguity.
  await inbox.retryUncertain(request: { path, method, body in
   expect(body == uncertainBody && path == "v1/context-private" && method == "POST")
   let payload = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   var result = source; result["eventId"] = payload["eventId"]; result["text"] = payload["text"]; result["tags"] = payload["tags"]
   return try bytes(result)
  }, scope: { identity })
  expect(!inbox.writeUncertain && inbox.input.isEmpty)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "" // Withdrawal works without usable text/capacity.
  await inbox.mutate(withdraw: true, request: { path, method, body in
   expect(path.hasSuffix("/withdraw") && method == "POST")
   let request = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
   expect(Set(request.keys) == ["expectedRevision", "requestId"])
   expect(ContextWeeklySource.identifier(request["requestId"] as! String, maximum: 128))
   var terminal = fixture["withdrawn"] as! [String: Any]
   terminal["createdAt"] = stamp; terminal["revisionChangedAt"] = stamp
   return try bytes(terminal)
  }, scope: { identity })
  expect(!inbox.writeUncertain && inbox.sources.isEmpty)
  inbox.reset(); inbox.query = "parser"; inbox.filterTag = "question"
  await inbox.load(request: read, scope: { identity })
  inbox.select(inbox.sources[0])
  await inbox.load(request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  expect(inbox.editing == nil && inbox.input.isEmpty && inbox.withdrawalReference != nil)
  await inbox.mutate(withdraw: true, request: { path, _, _ in
   expect(path.hasSuffix("/withdraw")); var terminal = fixture["withdrawn"] as! [String: Any]
   terminal["createdAt"] = stamp; terminal["revisionChangedAt"] = stamp; return try bytes(terminal)
  }, scope: { identity })
  expect(!inbox.writeUncertain && inbox.withdrawalReference == nil)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { identity })
  await inbox.reviewDraft(create: true, request: { _, _, _ in inbox.invalidateDraft(); return validGate }, scope: { identity })
  expect(!inbox.hasDraft && !inbox.draftValid && inbox.draft.isEmpty)
  await inbox.reviewDraft(create: true, request: { _, _, _ in inbox.suspend(); return validGate }, scope: { identity })
  expect(!inbox.hasDraft && inbox.sources.isEmpty && inbox.input.isEmpty)
  inbox.query = "private search"; inbox.filterTag = "question"; inbox.suspend()
  expect(inbox.query.isEmpty && inbox.filterTag.isEmpty)
  inbox.reset(); inbox.input = "valid"; inbox.inputTag = "invalid-tag"
  await inbox.mutate(request: { _, _, _ in preconditionFailure("invalid local body sent") }, scope: { identity })
  expect(inbox.failed && !inbox.writeUncertain)
  let editorBefore = inbox.inputEditorEpoch
  inbox.suspend(); expect(inbox.inputEditorEpoch > editorBefore)
  inbox.setQuery("previous query"); inbox.setQuery(String(repeating: "q", count: 129))
  expect(inbox.query == "previous query" && inbox.queryLimit)
  inbox.setInput("previous"); inbox.setInput(String(repeating: "😀", count: 8193))
  expect(inbox.input == "previous" && inbox.inputLimit)
  inbox.setDraft("previous draft"); inbox.setDraft(String(repeating: "x", count: 300001))
  expect(inbox.draft == "previous draft" && inbox.draftLimit)
  inbox.discardUncertain(); expect(inbox.input.isEmpty && inbox.draft.isEmpty && !inbox.writeUncertain)
  inbox.reset()
  await inbox.load(request: { _, _, _ in inbox.reset(); return try page([source]) }, scope: { identity })
  expect(inbox.sources.isEmpty && !inbox.failed)
  inbox.reset()
  await inbox.load(request: { _, _, _ in identity = "actor-b"; return try page([source]) }, scope: { identity })
  expect(inbox.failed && inbox.sources.isEmpty)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source], more: true, cursor: "next") }, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "unsaved revision"
  await inbox.mutate(request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  expect(inbox.sources.isEmpty && inbox.pages == 0 && !inbox.hasMore && inbox.writeUncertain)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { identity })
  inbox.select(inbox.sources[0]); inbox.input = "unsaved old-revision edit"
  await inbox.reviewDraft(create: true, request: { _, _, _ in throw ContextPrivateInbox.Failure.invalid }, scope: { identity })
  expect(inbox.hasUnsubmittedRecovery && inbox.editing == nil && inbox.input.isEmpty)
  await inbox.mutate(request: { _, _, _ in preconditionFailure("unvalidated recovery saved") }, scope: { identity })
  await inbox.recoverUnsubmitted(request: { _, _, _ in var changed = source; changed["revision"] = 2; return try bytes(changed) }, scope: { identity })
  expect(inbox.hasUnsubmittedRecovery && inbox.input.isEmpty)
  await inbox.recoverUnsubmitted(request: { path, method, _ in expect(method == "GET" && path.hasSuffix(source["id"] as! String)); return try bytes(source) }, scope: { identity })
  expect(!inbox.hasUnsubmittedRecovery && inbox.input == "unsaved old-revision edit" && inbox.editing?.revision == 1)
  inbox.reset()
  var bad = source; bad["evidenceKind"] = "verified-code"
  await inbox.load(request: { _, _, _ in try page([bad]) }, scope: { identity })
  expect(inbox.failed)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  expect(inbox.hasMore && inbox.sources.isEmpty)
  await inbox.load(more: true, request: { _, _, _ in try page([source]) }, scope: { identity })
  expect(inbox.sources.count == 1 && inbox.pages == 2)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  await inbox.load(more: true, request: { _, _, _ in try page([], more: true, cursor: "next") }, scope: { identity })
  expect(inbox.failed && inbox.sources.isEmpty)
  for badKey in ["actorId", "textIsVerified"] {
   var bad = source; bad[badKey] = "injected"
   expect((try? ContextPrivateSource.decode(bytes(bad))) == nil)
  }
  var terminal = fixture["withdrawn"] as! [String: Any]; terminal["text"] = "leaked"
  expect((try? ContextPrivateSource.decode(bytes(terminal))) == nil)
  expect(ContextPrivateSource.validText(String(repeating: "😀", count: 8192)))
  expect(!ContextPrivateSource.validText("bad\0text"))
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
  expect(inbox.draftTooLarge && inbox.sources.count == 40 && !inbox.failed)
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
  expect(inbox.writeInFlight)
  inbox.suspend()
  await inbox.retryUncertain(request: { _, _, _ in preconditionFailure("original raced retry") }, scope: { identity })
  var ack = source; ack["eventId"] = pinned!["eventId"]; ack["text"] = pinned!["text"]; ack["tags"] = pinned!["tags"]
  releaseWrite!.resume(returning: try bytes(ack)); await inFlight.value
  expect(!inbox.writeInFlight && inbox.writeUncertain)
  await inbox.retryUncertain(request: { _, _, _ in try bytes(ack) }, scope: { identity })
  expect(!inbox.writeUncertain)
  let config = try InputBackupConfiguration(endpoint: "https://private.example.test", targetID: "archive")
  var credential = try InputBackupClient.bindCredential("actor-a", to: config.endpoint)
  var switchActor = false, transportCalls = 0
  let client = InputBackupClient(directory: root, credential: { credential }, send: { req in
   transportCalls += 1
   expect(req.url!.host == "private.example.test" && req.url!.query == nil)
   expect(req.value(forHTTPHeaderField: "Authorization") == "Bearer actor-a")
   if switchActor { credential = try InputBackupClient.bindCredential("actor-b", to: config.endpoint) }
   return (try page([source]), 200)
  })
  try client.configure(config)
  _ = try await client.privateContextRequest(path: "v1/context-private-search", method: "POST", body: bytes(["q":"private words"]))
  expect(client.pendingCount == 0)
  for path in ["v1/input-backups", "v1/context-private/../../auth", "https://evil.test", "v1/context-private-search?q=leak"] {
   do { _ = try await client.privateContextRequest(path: path, method: "POST", body: nil); preconditionFailure("invalid private path") } catch {}
  }
  expect(transportCalls == 1)
  switchActor = true
  do { _ = try await client.privateContextRequest(path: "v1/context-private-search", method: "POST", body: nil); preconditionFailure("actor changed during I/O") } catch {}
  expect(transportCalls == 2 && client.pendingCount == 0)

  let vaultRoot = root.appendingPathComponent("encrypted-vault")
  var key: String?, keyReads = 0, keyWrites = 0
  let vault = ContextPrivateDraftStore(directory: vaultRoot, readKey: { keyReads += 1; return key }, saveKey: { keyWrites += 1; key = $0 })
  expect(keyReads == 0 && keyWrites == 0 && !FileManager.default.fileExists(atPath: vaultRoot.path))
  let owner = String(repeating: "a", count: 64), otherOwner = String(repeating: "b", count: 64)
  let saved = ContextPrivateSavedDraft(version: 1, scope: owner, text: "private durable text", references: [.init(id: source["id"] as! String, revision: 1)], savedAt: stamp)
  try vault.save(saved)
  let file = vaultRoot.appendingPathComponent(owner + ".v1.aes")
  let originalCipher = try Data(contentsOf: file)
  expect(keyWrites == 1 && !(String(data: originalCipher, encoding: .utf8)?.contains(saved.text) ?? false))
  expect((try FileManager.default.attributesOfItem(atPath: file.path)[.posixPermissions] as! NSNumber).intValue == 0o600)
  expect((try FileManager.default.attributesOfItem(atPath: vaultRoot.path)[.posixPermissions] as! NSNumber).intValue == 0o700)
  expect(try vault.load(scope: owner).text == saved.text)
  try vault.save(saved); expect(try Data(contentsOf: file) != originalCipher) // Random nonce.
  let preserved = try Data(contentsOf: file)
  let failedVault = ContextPrivateDraftStore(directory: vaultRoot, readKey: { key }, saveKey: { _ in preconditionFailure("replaced key") }, replace: { _, _ in false })
  do { try failedVault.save(saved); preconditionFailure("replace failure ignored") } catch {}
  expect(try Data(contentsOf: file) == preserved)
  expect(!(try FileManager.default.contentsOfDirectory(atPath: vaultRoot.path)).contains(where: { $0.hasPrefix(".draft-") }))
  let oldKey = key; key = nil
  do { _ = try vault.load(scope: owner); preconditionFailure("missing key restore") } catch {}
  do { try vault.save(saved); preconditionFailure("missing key replaced ciphertext") } catch {}
  expect((try Data(contentsOf: file)) == preserved && keyWrites == 1)
  key = SymmetricKey(size: .bits256).withUnsafeBytes { Data($0).base64EncodedString() }
  do { _ = try vault.load(scope: owner); preconditionFailure("wrong key decrypted") } catch {}
  do { try vault.save(saved); preconditionFailure("wrong key overwrote older cipher") } catch {}
  expect(try Data(contentsOf: file) == preserved)
  key = oldKey
  // A held OS-level lease blocks another store before key/file mutation.
  let lease = open(vaultRoot.appendingPathComponent(".vault.lock").path, O_RDWR)
  expect(lease >= 0 && flock(lease, LOCK_EX | LOCK_NB) == 0)
  do { try vault.save(saved); preconditionFailure("concurrent process lease ignored") } catch {}
  expect(try Data(contentsOf: file) == preserved)
  close(lease)
  var malformed = try JSONSerialization.jsonObject(with: JSONEncoder().encode(saved)) as! [String: Any]
  for change in ["version", "extra"] {
   if change == "version" { malformed["version"] = 2 } else { malformed["version"] = 1; malformed["extra"] = "unexpected" }
   let encrypted = try AES.GCM.seal(bytes(malformed), using: SymmetricKey(data: Data(base64Encoded: key!)!), authenticating: Data(("vox-private-draft/v1|" + owner).utf8)).combined!
   try encrypted.write(to: file)
   do { _ = try vault.load(scope: owner); preconditionFailure("invalid encrypted schema accepted") } catch {}
  }
  try preserved.write(to: file)
  var unexpectedWrites = 0
  let lockedRoot = root.appendingPathComponent("locked-key")
  let lockedVault = ContextPrivateDraftStore(directory: lockedRoot, readKey: { throw ContextPrivateDraftStore.Failure.unavailable }, saveKey: { _ in unexpectedWrites += 1 })
  do { try lockedVault.save(saved); preconditionFailure("locked read created key") } catch {}
  expect(unexpectedWrites == 0)
  let deniedRoot = root.appendingPathComponent("denied-key")
  let deniedVault = ContextPrivateDraftStore(directory: deniedRoot, readKey: { nil }, saveKey: { _ in throw ContextPrivateDraftStore.Failure.unavailable })
  do { try deniedVault.save(saved); preconditionFailure("denied key persisted text") } catch {}
  expect(!(try FileManager.default.contentsOfDirectory(atPath: deniedRoot.path)).contains(where: { $0.hasSuffix(".aes") || $0.hasPrefix(".draft-") }))
  let copied = vaultRoot.appendingPathComponent(otherOwner + ".v1.aes")
  try preserved.write(to: copied); try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: copied.path)
  do { _ = try vault.load(scope: otherOwner); preconditionFailure("scope substitution decrypted") } catch {}
  var tampered = preserved; tampered[tampered.count-1] ^= 1; try tampered.write(to: file)
  do { _ = try vault.load(scope: owner); preconditionFailure("tampered cipher decrypted") } catch {}
  try preserved.write(to: file)
  let invalid = ContextPrivateSavedDraft(version: 2, scope: owner, text: "invalid version", references: saved.references, savedAt: stamp)
  do { try vault.save(invalid); preconditionFailure("unknown schema saved") } catch {}
  expect(try Data(contentsOf: file) == preserved)
  try FileManager.default.setAttributes([.posixPermissions: 0o644], ofItemAtPath: file.path)
  do { _ = try vault.load(scope: owner); preconditionFailure("public-readable cipher accepted") } catch {}
  do { try vault.save(saved); preconditionFailure("unsafe destination overwritten") } catch {}
  try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: file.path)
  let symlinkRoot = root.appendingPathComponent("symlink-vault")
  try FileManager.default.createSymbolicLink(atPath: symlinkRoot.path, withDestinationPath: vaultRoot.path)
  let linked = ContextPrivateDraftStore(directory: symlinkRoot, readKey: { key }, saveKey: { _ in preconditionFailure("symlink generated key") })
  do { _ = try linked.load(scope: owner); preconditionFailure("symlink directory read") } catch {}
  let alias = vaultRoot.appendingPathComponent("alias")
  expect(link(file.path, alias.path) == 0)
  do { _ = try vault.load(scope: owner); preconditionFailure("hard link accepted") } catch {}
  unlink(alias.path)
  inbox.reset()
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { owner })
  await inbox.reviewDraft(create: true, request: { _, _, _ in validGate }, scope: { owner })
  inbox.draft = "edited saved draft"
  await inbox.saveDraft(store: vault, request: { _, _, _ in validGate }, scope: { owner })
  expect(try vault.load(scope: owner).text == "edited saved draft")
  let savedSnapshot = try Data(contentsOf: file)
  await inbox.saveDraft(store: vault, request: { _, _, _ in inbox.draft = "changed during verification"; return validGate }, scope: { owner })
  expect(try Data(contentsOf: file) == savedSnapshot)

  await inbox.saveDraft(store: vault, request: { _, _, _ in inbox.suspend(); return validGate }, scope: { owner })
  expect(try Data(contentsOf: file) == savedSnapshot)
  inbox.reset(); inbox.stageSavedDraft(store: vault, scope: { owner })
  inbox.suspend(); expect(!inbox.hasStagedDraft && inbox.draft.isEmpty)
  inbox.stageSavedDraft(store: vault, scope: { owner })
  expect(inbox.hasStagedDraft && !inbox.hasDraft && inbox.draft.isEmpty) // Offline stage shows no text.
  await inbox.revealSavedDraft(request: { _, _, _ in try bytes(fixture["references"]!) }, scope: { owner })
  expect(!inbox.hasDraft && inbox.draft.isEmpty && inbox.hasStagedDraft)
  await inbox.revealSavedDraft(request: { _, _, _ in validGate }, scope: { otherOwner })
  expect(!inbox.hasDraft && inbox.draft.isEmpty)
  await inbox.revealSavedDraft(request: { _, _, _ in validGate }, scope: { owner })
  expect(inbox.draft == "edited saved draft" && inbox.draftValid)
  inbox.reset(); inbox.stageSavedDraft(store: vault, scope: { owner })
  await inbox.revealSavedDraft(request: { _, _, _ in inbox.invalidateDraft(); return validGate }, scope: { owner })
  expect(!inbox.hasDraft && inbox.draft.isEmpty)
  inbox.reset(); inbox.stageSavedDraft(store: vault, scope: { owner })
  await inbox.load(request: { _, _, _ in try page([source]) }, scope: { owner })
  await inbox.reviewDraft(create: true, request: { _, _, _ in validGate }, scope: { owner })
  inbox.draft = "new live draft"
  inbox.stageSavedDraft(store: vault, scope: { owner })
  expect(inbox.draft == "new live draft")
  await inbox.revealSavedDraft(request: { _, _, _ in preconditionFailure("overwriting existing live draft") }, scope: { owner })
  expect(inbox.draft == "new live draft")

  do {
  // Injected request vault only: no actual Keychain, user directories or tenant calls.
  let durableScope = String(repeating: "a", count: 64)
  var requestKey: String?; var requestReads = 0
  let requestRoot = root.appendingPathComponent("request-vault")
  let requestVault = ContextPrivateRequestStore(directory: requestRoot,
    readKey: { requestReads += 1; return requestKey }, saveKey: { requestKey = $0 })
  let beforeInit = requestReads
  let durable = ContextPrivateInbox(requestStore: requestVault)
  expect(requestReads == beforeInit)
  durable.setInput("durable original")
  var writes = 0; var pinned: Data?
  await durable.mutate(request: { path, method, body in
    expect(path == "v1/context-private" && method == "POST")
    let onDisk = try requestVault.load(scope: durableScope)
    expect(!onDisk.confirmed && onDisk.pending.data == body && onDisk.scope == durableScope)
    pinned = body; writes += 1
    throw ContextPrivateInbox.Failure.invalid
  }, scope: { durableScope })
  expect(writes == 1 && durable.writeUncertain && pinned != nil)
  let original = try requestVault.load(scope: durableScope)
  let cipherPath = requestRoot.appendingPathComponent(durableScope + ".v1.aes")
  let originalCipher = try Data(contentsOf: cipherPath)
  expect(!String(decoding: originalCipher, as: UTF8.self).contains("durable original"))
  let coldReads = requestReads
  let restarted = ContextPrivateInbox(requestStore: requestVault)
  expect(requestReads == coldReads && restarted.input.isEmpty && !restarted.writeUncertain)
  restarted.stageSavedRequest(scope: { String(repeating: "b", count: 64) })
  expect(!restarted.hasStagedRequest && restarted.input.isEmpty)
  restarted.stageSavedRequest(scope: { durableScope })
  expect(restarted.hasStagedRequest && restarted.input.isEmpty)
  let notObserved = try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "not-observed", "source": NSNull(), "mutationId": NSNull()])
  var reads = 0
  await restarted.restoreSavedRequest(request: { path, method, body in
    reads += 1; expect(method == "GET" && body == nil && path == "v1/context-private-events/" + original.pending.eventId)
    return notObserved
  }, scope: { durableScope })
  expect(reads == 1 && writes == 1 && restarted.writeUncertain && restarted.input.isEmpty)
  await restarted.retryUncertain(request: { path, method, body in
    if method == "GET" { reads += 1; return notObserved }
    writes += 1; expect(body == pinned && path == original.pending.path && method == original.pending.method)
    var ack = source; ack["eventId"] = original.pending.eventId; ack["text"] = "durable original"; ack["tags"] = []
    ack["revision"] = 1; ack["projectId"] = NSNull(); ack["repositoryId"] = NSNull()
    return try bytes(ack)
  }, scope: { durableScope })
  expect(try reads == 2 && writes == 2 && !restarted.writeUncertain && requestVault.load(scope: durableScope).confirmed)
  let deniedRequestVault = ContextPrivateRequestStore(directory: root.appendingPathComponent("request-denied"),
    readKey: { nil }, saveKey: { _ in throw ContextPrivateRequestStore.Failure.unavailable })
  let deniedRequest = ContextPrivateInbox(requestStore: deniedRequestVault); deniedRequest.setInput("must stay unsent")
  await deniedRequest.mutate(request: { _, _, _ in writes += 1; return Data() }, scope: { durableScope })
  expect(writes == 2 && deniedRequest.input == "must stay unsent" && deniedRequest.failed && !deniedRequest.writeUncertain)
  var finalizeKey: String?; var allowReplace = true
  let finalizeRoot = root.appendingPathComponent("request-finalize")
  let finalizeVault = ContextPrivateRequestStore(directory: finalizeRoot,
    readKey: { finalizeKey }, saveKey: { finalizeKey = $0 }, replace: { from, to in allowReplace && rename(from, to) == 0 })
  let finalize = ContextPrivateInbox(requestStore: finalizeVault); finalize.setInput("ack survived")
  var savedAck: Data?
  await finalize.mutate(request: { _, _, body in
    writes += 1; let payload = try JSONSerialization.jsonObject(with: body!) as! [String: Any]
    var ack = source; ack["eventId"] = payload["eventId"]; ack["text"] = "ack survived"; ack["tags"] = []
    ack["revision"] = 1; ack["projectId"] = NSNull(); ack["repositoryId"] = NSNull()
    savedAck = try bytes(ack); allowReplace = false; return savedAck!
  }, scope: { durableScope })
  expect(try writes == 3 && finalize.writeUncertain && !finalizeVault.load(scope: durableScope).confirmed)
  await finalize.retryUncertain(request: { _, method, _ in
    expect(method == "GET")
    let ack = try JSONSerialization.jsonObject(with: savedAck!)
    return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": ack, "mutationId": NSNull()])
  }, scope: { durableScope })
  expect(writes == 3 && finalize.writeUncertain) // Known ack but durable finalize failed: zero additional POST.
  allowReplace = true
  await finalize.reconcileUncertain(request: { _, method, _ in
    expect(method == "GET")
    return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": try JSONSerialization.jsonObject(with: savedAck!), "mutationId": NSNull()])
  }, scope: { durableScope })
  expect(try writes == 3 && !finalize.writeUncertain && finalizeVault.load(scope: durableScope).confirmed)
  let previousKey = requestKey
  requestKey = Data(repeating: 9, count: 32).base64EncodedString()
  expect((try? requestVault.load(scope: durableScope)) == nil)
  expect(try Data(contentsOf: cipherPath) != originalCipher) // Finalized ciphertext differs; wrong key did not mutate it.
  let unchangedCipher = try Data(contentsOf: cipherPath)
  do { try requestVault.save(original); preconditionFailure("wrong key overwritten cipher") } catch {}
  expect(try Data(contentsOf: cipherPath) == unchangedCipher)
  requestKey = previousKey

  let originalRef = ContextPrivateInbox.WithdrawalReference(id: source["id"] as! String,
    eventId: source["eventId"] as! String, revision: 1, createdAt: stamp, changedAt: stamp)
  let editBody = try bytes(["expectedRevision": 1, "text": "durable edit", "tags": [], "requestId": "mutation-edit-1"])
  let editPending = ContextPrivateInbox.PendingWrite(path: "v1/context-private/" + originalRef.id, method: "PUT", data: editBody, mutationId: "mutation-edit-1",
    selected: originalRef, withdrawn: false, eventId: originalRef.eventId, text: "durable edit", tags: [], projectId: nil, repositoryId: nil)
  let editRecord = ContextPrivateSavedRequest(version: 1, scope: durableScope, pending: editPending, confirmed: false)
  try requestVault.save(editRecord)
  let editCipher = try Data(contentsOf: cipherPath)
  do { try requestVault.save(original); preconditionFailure("overwritten immutable unknown request") } catch {}
  expect(try Data(contentsOf: cipherPath) == editCipher)
  let editRestored = ContextPrivateInbox(requestStore: requestVault)
  editRestored.stageSavedRequest(scope: { durableScope })
  var currentScope = durableScope
  var newRevision = source; newRevision["revision"] = 3; newRevision["eventId"] = originalRef.eventId
  await editRestored.restoreSavedRequest(request: { _, method, _ in
    expect(method == "GET"); return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": newRevision, "mutationId": "mutation-edit-1"])
  }, scope: { currentScope })
  expect(editRestored.writeUncertain && editRestored.failed && editRestored.input.isEmpty)
  await editRestored.retryUncertain(request: { _, method, _ in
    expect(method == "GET"); return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": newRevision, "mutationId": "mutation-edit-1"])
  }, scope: { currentScope })
  expect(writes == 3 && editRestored.writeUncertain) // Later revision is not the original ack and cannot be replayed.
  await editRestored.retryUncertain(request: { _, method, _ in
    expect(method == "GET"); currentScope = String(repeating: "b", count: 64); return notObserved
  }, scope: { currentScope })
  expect(writes == 3 && editRestored.writeUncertain && editRestored.input.isEmpty)
  currentScope = durableScope
  editRestored.suspend()
  expect(editRestored.input.isEmpty && editRestored.writeUncertain && editRestored.canStageSavedRequest)
  editRestored.stageSavedRequest(scope: { durableScope })
  await editRestored.restoreSavedRequest(request: { _, _, _ in return notObserved }, scope: { durableScope })
  var oldRevision = source; oldRevision["revision"] = 1; oldRevision["eventId"] = originalRef.eventId
  oldRevision["projectId"] = NSNull(); oldRevision["repositoryId"] = NSNull()
  await editRestored.retryUncertain(request: { path, method, body in
    if method == "GET" {
      return path.contains("/requests/") ? notObserved : try bytes(oldRevision)
    }
    expect(method == "PUT" && body == editBody); writes += 1
    var ack = oldRevision; ack["revision"] = 2; ack["text"] = "durable edit"; ack["tags"] = []
    return try bytes(ack)
  }, scope: { currentScope })
  expect(writes == 4 && !editRestored.writeUncertain)

  // A historical exact nonce proof resolves this edit even if today's source has advanced.
  try requestVault.save(editRecord)
  let proofRestored = ContextPrivateInbox(requestStore: requestVault)
  proofRestored.stageSavedRequest(scope: { durableScope })
  var proof = oldRevision; proof["revision"] = 2; proof["text"] = "durable edit"; proof["tags"] = []
  await proofRestored.restoreSavedRequest(request: { path, method, _ in
    expect(method == "GET" && path.hasSuffix("/requests/mutation-edit-1"))
    return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": proof, "mutationId": "mutation-edit-1"])
  }, scope: { durableScope })
  expect(!proofRestored.writeUncertain && proofRestored.requestRecoveryStatus == "confirmed" && writes == 4)
  try requestVault.save(editRecord)
  let mismatchProof = ContextPrivateInbox(requestStore: requestVault)
  mismatchProof.stageSavedRequest(scope: { durableScope })
  await mismatchProof.restoreSavedRequest(request: { _, _, _ in
    return try bytes(["version": 1, "meaning": "point-in-time-only-not-absence-proof", "status": "observed", "source": proof, "mutationId": "someone-else"])
  }, scope: { durableScope })
  expect(mismatchProof.writeUncertain && mismatchProof.failed && writes == 4)
  let goodCipher = try Data(contentsOf: cipherPath)
  var corruptCipher = goodCipher; corruptCipher[corruptCipher.count-1] ^= 1
  try corruptCipher.write(to: cipherPath)
  expect((try? requestVault.load(scope: durableScope)) == nil)
  do { try requestVault.save(editRecord); preconditionFailure("corrupt cipher overwritten") } catch {}
  expect(try Data(contentsOf: cipherPath) == corruptCipher)
  try goodCipher.write(to: cipherPath) // Restore only this test's own temporary ciphertext.

  var postRenameKey: String?
  let postRenameVault = ContextPrivateRequestStore(directory: root.appendingPathComponent("request-postrename"),
    readKey: { postRenameKey }, saveKey: { postRenameKey = $0 }, syncParent: { _ in false })
  let postRename = ContextPrivateInbox(requestStore: postRenameVault); postRename.setInput("installed but unsent")
  await postRename.mutate(request: { _, _, _ in writes += 1; return Data() }, scope: { durableScope })
  expect(writes == 4 && postRename.writeUncertain && postRename.input == "installed but unsent" && postRename.requestRecoveryStatus == "durability")
  expect(!(try postRenameVault.load(scope: durableScope)).confirmed)
  print("durable request write-before-HTTP/restart/same-event/finalize-failure/key isolation scenarios passed")
  }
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
        (work / 'Dependencies.swift').write_text(STUB.replace("static func load(key:", "static func addSecureScalarIfAbsent(key: String, value: String) throws {}\n static func loadSecureScalarStrict(key: String) throws -> String? { nil }\n static func load(key:"))
        (work / 'Check.swift').write_text(HARNESS)
        binary = work / 'check'
        subprocess.run(['swiftc', '-sdk', args.sdk, '-swift-version', '5', '-parse-as-library',
                        str(repo / 'macos/VoxLog/Services/InputBackupClient.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextWeeklySources.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextPrivateInbox.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextPrivateDraftStore.swift'),
                        str(repo / 'macos/VoxLog/Services/ContextPrivateRequestStore.swift'),
                        str(work / 'Dependencies.swift'), str(work / 'Check.swift'), '-o', str(binary)], check=True)
        subprocess.run([str(binary), str(work / 'queue'), str(repo / 'tests/fixtures/context-private-v1.json')], check=True)


if __name__ == '__main__':
    main()
