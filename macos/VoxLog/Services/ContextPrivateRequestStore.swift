import Foundation
import CryptoKit
import Darwin

struct ContextPrivateSavedRequest: Codable {
    let version: Int
    let scope: String
    let pending: ContextPrivateInbox.PendingWrite
    let confirmed: Bool
    var valid: Bool {
        guard version == 1, scope.utf8.count == 64,
              scope.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              pending.data.count <= 128_000,
              ContextWeeklySource.identifier(pending.eventId, maximum: 128),
              let body = try? JSONSerialization.jsonObject(with: pending.data) as? [String: Any] else { return false }
        guard (pending.projectId == nil) == (pending.repositoryId == nil) else { return false }
        if let project = pending.projectId, let repository = pending.repositoryId {
            guard ContextWeeklySource.identifier(project, maximum: 80), repository.utf8.count <= 200,
                  repository.range(of: #"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$"#, options: .regularExpression) != nil,
                  !repository.contains(where: { $0.isWhitespace }),
                  !repository.components(separatedBy: "/").contains(where: { $0 == "." || $0 == ".." }) else { return false }
        }
        var expected: [String: Any] = [:]
        if let selected = pending.selected {
            guard ContextWeeklySource.identifier(selected.id, maximum: 128), selected.eventId == pending.eventId,
                  (1...999_999).contains(selected.revision), selected.createdAt.count <= 80, selected.changedAt.count <= 80,
                  let created = ContextWeeklySource.timestamp(selected.createdAt),
                  let changed = ContextWeeklySource.timestamp(selected.changedAt), changed >= created,
                  pending.path == "v1/context-private/" + selected.id + (pending.withdrawn ? "/withdraw" : ""),
                  pending.method == (pending.withdrawn ? "POST" : "PUT") else { return false }
            guard let nonce = pending.mutationId, ContextWeeklySource.identifier(nonce, maximum: 128) else { return false }
            expected["requestId"] = nonce; expected["expectedRevision"] = selected.revision
        } else {
            guard !pending.withdrawn, pending.mutationId == nil, pending.path == "v1/context-private", pending.method == "POST",
                  pending.projectId == nil, pending.repositoryId == nil else { return false }
            expected["eventId"] = pending.eventId; expected["visibility"] = "private"
        }
        if pending.withdrawn {
            guard pending.text == nil, pending.tags == nil else { return false }
        } else {
            guard let text = pending.text, ContextPrivateSource.validText(text), let tags = pending.tags,
                  tags.count <= 5, Set(tags).count == tags.count, tags.allSatisfy(ContextPrivateSource.allowedTags.contains) else { return false }
            expected["text"] = text; expected["tags"] = tags
        }
        return (try? JSONSerialization.data(withJSONObject: body, options: .sortedKeys))
            == (try? JSONSerialization.data(withJSONObject: expected, options: .sortedKeys))
    }
}

/// One encrypted immutable unresolved request per opaque identity/origin scope, outside exported chat directories.
/// Explicit operations only; no initialization I/O or automatic upload.
final class ContextPrivateRequestStore {
    enum Failure: Error { case unavailable, invalid, installed }
    private let directory: URL
    private let readKey: () throws -> String?
    private let saveKey: (String) throws -> Void
    private let syncParent: (Int32) -> Bool
    private let replace: (String, String) -> Bool
    private let lock = NSLock()
    static let keyName = "vox_private_context_requests_aes_v1"
    init(directory: URL? = nil,
         readKey: @escaping () throws -> String? = { try KeychainService.loadSecureScalarStrict(key: keyName) },
         saveKey: @escaping (String) throws -> Void = { try KeychainService.addSecureScalarIfAbsent(key: keyName, value: $0) },
         replace: @escaping (String, String) -> Bool = { rename($0, $1) == 0 },
         syncParent: @escaping (Int32) -> Bool = { fsync($0) == 0 && fcntl($0, F_FULLFSYNC) == 0 }) {
        self.directory = directory ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("VoxAgentPrivateContext/Requests", isDirectory: true)
        self.readKey = readKey; self.saveKey = saveKey; self.replace = replace; self.syncParent = syncParent
    }
    private func checkDirectory(create: Bool) throws {
        if !FileManager.default.fileExists(atPath: directory.path) {
            guard create else { throw Failure.unavailable }
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        }
        var info = stat()
        guard lstat(directory.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR,
              info.st_uid == geteuid(), info.st_mode & 0o077 == 0 else { throw Failure.unavailable }
    }
    private func processLock() throws -> Int32 {
        let descriptor = open(directory.appendingPathComponent(".vault.lock").path, O_RDWR | O_CREAT | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC, 0o600)
        guard descriptor >= 0 else { throw Failure.unavailable }
        var info = stat()
        guard fstat(descriptor, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG,
              info.st_uid == geteuid(), info.st_nlink == 1, info.st_mode & 0o077 == 0,
              flock(descriptor, LOCK_EX | LOCK_NB) == 0 else { close(descriptor); throw Failure.unavailable }
        return descriptor
    }
    private func key(create: Bool) throws -> SymmetricKey {
        if let encoded = try readKey() {
            guard let bytes = Data(base64Encoded: encoded), bytes.count == 32 else { throw Failure.unavailable }
            return SymmetricKey(data: bytes)
        }
        // Never replace a missing key while any encrypted request may depend on it.
        guard create, try FileManager.default.contentsOfDirectory(atPath: directory.path).filter({ $0 != ".vault.lock" }).isEmpty else { throw Failure.unavailable }
        let key = SymmetricKey(size: .bits256)
        let bytes = key.withUnsafeBytes { Data($0) }
        try saveKey(bytes.base64EncodedString())
        guard try readKey() == bytes.base64EncodedString() else { throw Failure.unavailable }
        return key
    }
    private func file(_ scope: String) throws -> URL {
        guard scope.utf8.count == 64, scope.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else { throw Failure.invalid }
        return directory.appendingPathComponent(scope + ".v1.aes")
    }
    private func aad(_ scope: String) -> Data { Data(("vox-private-request/v1|" + scope).utf8) }
    func save(_ draft: ContextPrivateSavedRequest) throws {
        lock.lock(); defer { lock.unlock() }
        guard draft.valid else { throw Failure.invalid }
        let target = try file(draft.scope)
        try checkDirectory(create: true)
        let lease = try processLock(); defer { close(lease) }
        var prior = stat()
        if lstat(target.path, &prior) == 0 {
            guard (prior.st_mode & S_IFMT) == S_IFREG, prior.st_uid == geteuid(), prior.st_nlink == 1,
                  prior.st_mode & 0o077 == 0 else { throw Failure.unavailable }
            // A restored or replaced Keychain key must not destroy the only older ciphertext.
            let prior = try read(scope: draft.scope)
            guard prior.confirmed || prior.pending == draft.pending else { throw Failure.unavailable }
        } else if errno != ENOENT { throw Failure.unavailable }
        let bytes = try AES.GCM.seal(JSONEncoder().encode(draft), using: key(create: true), authenticating: aad(draft.scope)).combined!
        guard bytes.count <= 2_000_000 else { throw Failure.invalid }
        var template = Array(directory.appendingPathComponent(".request-XXXXXX").path.utf8CString)
        let descriptor = mkstemp(&template)
        guard descriptor >= 0 else { throw Failure.unavailable }
        let temporary = String(cString: template)
        defer { close(descriptor); unlink(temporary) }
        guard fchmod(descriptor, 0o600) == 0, fcntl(descriptor, F_SETFD, FD_CLOEXEC) == 0 else { throw Failure.unavailable }
        try bytes.withUnsafeBytes { pointer in
            var position = 0
            while position < bytes.count {
                let count = Darwin.write(descriptor, pointer.baseAddress!.advanced(by: position), bytes.count - position)
                if count < 0 && errno == EINTR { continue }
                guard count > 0 else { throw Failure.unavailable }
                position += count
            }
        }
        guard fsync(descriptor) == 0, fcntl(descriptor, F_FULLFSYNC) == 0, replace(temporary, target.path) else { throw Failure.unavailable }
        let parent = open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard parent >= 0 else { throw Failure.installed }
        defer { close(parent) }
        guard syncParent(parent) else { throw Failure.installed }
    }
    func load(scope: String) throws -> ContextPrivateSavedRequest {
        lock.lock(); defer { lock.unlock() }
        _ = try file(scope)
        try checkDirectory(create: false)
        let lease = try processLock(); defer { close(lease) }
        return try read(scope: scope)
    }
    private func read(scope: String) throws -> ContextPrivateSavedRequest {
        let path = try file(scope)
        let descriptor = open(path.path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        guard descriptor >= 0 else { throw Failure.unavailable }
        defer { close(descriptor) }
        var info = stat()
        guard fstat(descriptor, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG,
              info.st_uid == geteuid(), info.st_nlink == 1, info.st_mode & 0o077 == 0,
              info.st_size > 0, info.st_size <= 2_000_000 else { throw Failure.unavailable }
        var data = Data(count: Int(info.st_size))
        let dataSize = data.count
        try data.withUnsafeMutableBytes { pointer in
            var position = 0
            while position < dataSize {
                let count = Darwin.read(descriptor, pointer.baseAddress!.advanced(by: position), dataSize - position)
                if count < 0 && errno == EINTR { continue }
                guard count > 0 else { throw Failure.unavailable }
                position += count
            }
        }
        let plain = try AES.GCM.open(AES.GCM.SealedBox(combined: data), using: key(create: false), authenticating: aad(scope))
        guard plain.count <= 2_000_000,
              let object = try JSONSerialization.jsonObject(with: plain) as? [String: Any],
              Set(object.keys) == Set(["version", "scope", "pending", "confirmed"]),
              let pending = object["pending"] as? [String: Any],
              Set(pending.keys).isSubset(of: Set(["path", "method", "data", "mutationId", "selected", "withdrawn", "eventId", "text", "tags", "projectId", "repositoryId"])),
              pending["selected"].map({ ($0 as? [String: Any]).map { Set($0.keys) == Set(["id", "eventId", "revision", "createdAt", "changedAt"]) } ?? false }) ?? true else { throw Failure.invalid }
        let draft = try JSONDecoder().decode(ContextPrivateSavedRequest.self, from: plain)
        guard draft.valid, draft.scope == scope else { throw Failure.invalid }
        return draft
    }
}
