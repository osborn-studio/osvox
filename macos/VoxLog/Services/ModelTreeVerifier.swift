import CryptoKit
import Darwin
import Foundation

/// Read-only validation of listed file bytes (extra files are not enumerated).
/// Importers must copy only listed files into an owned staging tree. This is not a persistent trust receipt
/// Root must be canonical and symlink-free (including ancestors).
/// This verifier requires caller-owned staging files with no hard links.
/// It is not a lease: callers must own the staging tree until atomic store publication.
enum ModelTreeVerifier {
    enum Failure: Error, Equatable {
        case unsafeRoot, unsafeFile(String), sizeMismatch(String), hashMismatch(String), readFailed
    }

    static func verify(root: URL, manifest: ModelManifest) throws {
        guard root.isFileURL, root.path.hasPrefix("/"), !root.path.utf8.contains(0) else { throw Failure.unsafeRoot }
        // Walk from / using descriptors so symlink ancestors cannot redirect inspection.
        var rootFD = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC)
        guard rootFD >= 0 else { throw Failure.unsafeRoot }
        defer { close(rootFD) }
        for part in root.path.split(separator: "/") {
            guard part != ".", part != ".." else { throw Failure.unsafeRoot }
            let next = openat(rootFD, String(part), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard next >= 0 else { throw Failure.unsafeRoot }
            close(rootFD)
            rootFD = next
        }
        var rootMetadata = stat()
        guard fstat(rootFD, &rootMetadata) == 0,
              rootMetadata.st_uid == geteuid(), rootMetadata.st_mode & 0o022 == 0 else {
            throw Failure.unsafeRoot
        }
        for entry in manifest.files {
            try verify(entry: entry, rootFD: rootFD)
        }
    }

    private static func verify(entry: ModelManifest.Entry, rootFD: Int32) throws {
        var parent = dup(rootFD)
        guard parent >= 0 else { throw Failure.readFailed }
        defer { close(parent) }
        let parts = entry.path.split(separator: "/").map(String.init)
        for part in parts.dropLast() {
            let next = openat(parent, part, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard next >= 0 else { throw Failure.unsafeFile(entry.path) }
            close(parent)
            parent = next
            var directory = stat()
            guard fstat(parent, &directory) == 0,
                  directory.st_uid == geteuid(), directory.st_mode & 0o022 == 0 else {
                throw Failure.unsafeFile(entry.path)
            }
        }
        let fd = openat(parent, parts.last!, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_NOCTTY | O_CLOEXEC)
        guard fd >= 0 else { throw Failure.unsafeFile(entry.path) }
        defer { close(fd) }
        var metadata = stat()
        guard fstat(fd, &metadata) == 0, metadata.st_mode & S_IFMT == S_IFREG,
              metadata.st_nlink == 1, metadata.st_uid == geteuid(),
              metadata.st_mode & 0o022 == 0 else {
            throw Failure.unsafeFile(entry.path)
        }
        guard metadata.st_size == entry.size else { throw Failure.sizeMismatch(entry.path) }
        var hasher = SHA256()
        var bytes: Int64 = 0
        var buffer = [UInt8](repeating: 0, count: 1024 * 1024)
        while true {
            let count = buffer.withUnsafeMutableBytes { raw in
                Darwin.read(fd, raw.baseAddress, raw.count)
            }
            if count < 0 {
                if errno == EINTR { continue }
                throw Failure.readFailed
            }
            if count == 0 { break }
            bytes += Int64(count)
            guard bytes <= entry.size else { throw Failure.sizeMismatch(entry.path) }
            hasher.update(data: Data(buffer.prefix(count)))
        }
        guard bytes == entry.size else { throw Failure.sizeMismatch(entry.path) }
        let digest = hasher.finalize().map { String(format: "%02x", $0) }.joined()
        guard digest == entry.sha256 else { throw Failure.hashMismatch(entry.path) }
    }
}
