import Foundation
import CryptoKit
import Darwin

struct ContextPrivateSavedDraft: Codable {
    struct Reference: Codable { let id: String; let revision: Int }
    let version: Int
    let scope: String
    let text: String
    let references: [Reference]
    let savedAt: String
    var valid: Bool {
        version == 1 && scope.utf8.count == 64 && scope.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
        && text.unicodeScalars.count <= 300000 && !text.contains("\0")
        && (1...100).contains(references.count) && Set(references.map(\.id)).count == references.count
        && references.allSatisfy { ContextWeeklySource.identifier($0.id, maximum: 128) && (1...1_000_000).contains($0.revision) }
        && savedAt.count <= 80 && ContextWeeklySource.timestamp(savedAt) != nil
    }
}

/// One encrypted latest draft per opaque identity/origin scope, outside exported chat directories.
/// Explicit operations only; no initialization I/O or automatic upload.
final class ContextPrivateDraftStore {
    enum Failure: Error { case unavailable, invalid }
    private let directory: URL
    private let readKey: () throws -> String?
    private let saveKey: (String) throws -> Void
    private let replace: (String, String) -> Bool
    private let lock = NSLock()
    static let keyName = "vox_private_context_drafts_aes_v1"
    init(directory: URL? = nil,
         readKey: @escaping () throws -> String? = { try KeychainService.loadSecureScalarStrict(key: keyName) },
         saveKey: @escaping (String) throws -> Void = { try KeychainService.addSecureScalarIfAbsent(key: keyName, value: $0) },
         replace: @escaping (String, String) -> Bool = { rename($0, $1) == 0 }) {
        self.directory = directory ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("VoxAgentPrivateContext/Drafts", isDirectory: true)
        self.readKey = readKey; self.saveKey = saveKey; self.replace = replace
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
        // Never replace a missing key while any encrypted draft may depend on it.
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
    private func aad(_ scope: String) -> Data { Data(("vox-private-draft/v1|" + scope).utf8) }
    func save(_ draft: ContextPrivateSavedDraft) throws {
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
            _ = try read(scope: draft.scope)
        } else if errno != ENOENT { throw Failure.unavailable }
        let bytes = try AES.GCM.seal(JSONEncoder().encode(draft), using: key(create: true), authenticating: aad(draft.scope)).combined!
        guard bytes.count <= 2_000_000 else { throw Failure.invalid }
        var template = Array(directory.appendingPathComponent(".draft-XXXXXX").path.utf8CString)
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
        guard parent >= 0 else { throw Failure.unavailable }
        defer { close(parent) }
        guard fsync(parent) == 0, fcntl(parent, F_FULLFSYNC) == 0 else { throw Failure.unavailable }
    }
    func load(scope: String) throws -> ContextPrivateSavedDraft {
        lock.lock(); defer { lock.unlock() }
        _ = try file(scope)
        try checkDirectory(create: false)
        let lease = try processLock(); defer { close(lease) }
        return try read(scope: scope)
    }
    private func read(scope: String) throws -> ContextPrivateSavedDraft {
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
              Set(object.keys) == Set(["version", "scope", "text", "references", "savedAt"]),
              let refs = object["references"] as? [[String: Any]], (1...100).contains(refs.count), refs.allSatisfy({ Set($0.keys) == Set(["id", "revision"]) }) else { throw Failure.invalid }
        let draft = try JSONDecoder().decode(ContextPrivateSavedDraft.self, from: plain)
        guard draft.valid, draft.scope == scope else { throw Failure.invalid }
        return draft
    }
}
