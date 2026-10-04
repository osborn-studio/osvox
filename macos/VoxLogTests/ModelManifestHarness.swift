#if MODEL_MANIFEST_HARNESS
import Foundation
import Darwin

@main enum ModelManifestHarness {
    static func main() throws {
        let emptyHash = ModelManifest.hash(Data())
        let vector = "f54b49734a4dbbdea26e470703f398af4f5107e68dccea510e190a3ceeaa8740"
        let empty = ModelManifest.Entry(path: "config.json", size: 0, sha256: emptyHash)
        let manifest = try ModelManifest(files: [empty], expectedDigest: vector)
        precondition(manifest.totalBytes == 0 && manifest.digest == vector)
        var checks = 1
        func rejects(_ action: () throws -> Void) {
            do { try action(); fatalError("Expected rejection") } catch { checks += 1 }
        }
        func manifestRejects(_ expected: ModelManifest.Failure, _ action: () throws -> Void) {
            do { try action(); fatalError("Expected manifest rejection") }
            catch let actual as ModelManifest.Failure { precondition(actual == expected); checks += 1 }
            catch { fatalError("Unexpected failure: \(error)") }
        }
        for path in ["../x", "/x", "a//b", "a/./b", "a.", "x y", "中文", "a\\b", ""] {
            manifestRejects(.invalidPath) { _ = try ModelManifest(files: [.init(path: path, size: 0, sha256: emptyHash)], expectedDigest: vector) }
        }
        for size: Int64 in [-1, 9 * 1024 * 1024 * 1024] {
            manifestRejects(.invalidSize) { _ = try ModelManifest(files: [.init(path: "config.json", size: size, sha256: emptyHash)], expectedDigest: vector) }
        }
        manifestRejects(.empty) { _ = try ModelManifest(files: [], expectedDigest: vector) }
        manifestRejects(.digestMismatch) { _ = try ModelManifest(files: [empty], expectedDigest: String(repeating: "0", count: 64)) }
        for paths in [["a", "A"], ["A/x", "a/y"], ["a", "a/b"]] {
            manifestRejects(.collision) { _ = try ModelManifest(files: paths.map { .init(path: $0, size: 0, sha256: emptyHash) }, expectedDigest: vector) }
        }
        manifestRejects(.invalidHash) { _ = try ModelManifest(files: [.init(path: "config.json", size: 0, sha256: emptyHash.uppercased())], expectedDigest: vector) }
        let fm = FileManager.default
        let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).resolvingSymlinksInPath().appendingPathComponent("build").appendingPathComponent("vox-manifest-\(UUID())")
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: root) }
        let config = root.appendingPathComponent("config.json")
        try Data().write(to: config)
        try ModelTreeVerifier.verify(root: root, manifest: manifest); checks += 1
        let emptyStage = try ModelTreeVerifier.stage(root: root, manifest: manifest, stagingParent: root)
        defer { try? fm.removeItem(at: emptyStage) }
        try ModelTreeVerifier.verify(root: emptyStage, manifest: manifest); checks += 1
        try Data("tamper".utf8).write(to: config)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: manifest) }
        try fm.removeItem(at: config)
        try fm.createSymbolicLink(at: config, withDestinationURL: root.appendingPathComponent("missing"))
        rejects { try ModelTreeVerifier.verify(root: root, manifest: manifest) }
        try fm.removeItem(at: config)
        precondition(mkfifo(config.path, 0o600) == 0)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: manifest) }
        try fm.removeItem(at: config)
        let alias = root.appendingPathComponent("alias")
        try fm.createSymbolicLink(at: alias, withDestinationURL: root)
        rejects { try ModelTreeVerifier.verify(root: alias, manifest: manifest) }
        // Same-size changes must fail SHA verification, not merely size checks.
        let payload = Data("A".utf8)
        let hash = ModelManifest.hash(payload)
        let canonical = "[{\"path\":\"config.json\",\"sha256\":\"\(hash)\",\"size\":1}]"
        let one = try ModelManifest(files: [.init(path: "config.json", size: 1, sha256: hash)], expectedDigest: ModelManifest.hash(Data(canonical.utf8)))
        try payload.write(to: config)
        try ModelTreeVerifier.verify(root: root, manifest: one); checks += 1
        try Data("B".utf8).write(to: config)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: one) }
        // Independent Python digest tests ordering, separators, nested paths and nonzero sizes.
        let samples = [("a/x", "123"), ("B", "xy"), ("a-b", "m")]
        let entries = samples.map { name, value in
            ModelManifest.Entry(path: name, size: Int64(value.utf8.count), sha256: ModelManifest.hash(Data(value.utf8)))
        }
        let multiple = try ModelManifest(files: entries, expectedDigest: CommandLine.arguments[1])
        precondition(multiple.files.map(\.path) == ["B", "a-b", "a/x"])
        precondition(multiple.totalBytes == 6)
        let nested = root.appendingPathComponent("a")
        try fm.createDirectory(at: nested, withIntermediateDirectories: false)
        for (name, value) in samples { try Data(value.utf8).write(to: root.appendingPathComponent(name)) }
        try ModelTreeVerifier.verify(root: root, manifest: multiple); checks += 1
        let nestedStage = try ModelTreeVerifier.stage(root: root, manifest: multiple, stagingParent: root)
        defer { try? fm.removeItem(at: nestedStage) }
        try ModelTreeVerifier.verify(root: nestedStage, manifest: multiple); checks += 1
        try Data("bad".utf8).write(to: nested.appendingPathComponent("x"))
        let stagesBefore = Set(try fm.contentsOfDirectory(atPath: root.path))
        do {
            _ = try ModelTreeVerifier.stage(root: root, manifest: multiple, stagingParent: root)
            fatalError("Expected late-entry hash failure")
        } catch ModelTreeVerifier.Failure.hashMismatch("a/x") { checks += 1 }
        let stagesAfter = Set(try fm.contentsOfDirectory(atPath: root.path))
        precondition(stagesAfter == stagesBefore); checks += 1
        try fm.removeItem(at: nested.appendingPathComponent("x"))
        try fm.removeItem(at: nested)
        try fm.createSymbolicLink(at: nested, withDestinationURL: root)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: multiple) }
        rejects { try ModelTreeVerifier.verify(root: alias.appendingPathComponent("a"), manifest: manifest) }
        try fm.removeItem(at: nested)
        try Data().write(to: nested)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: multiple) }
        try payload.write(to: config)
        let link = root.appendingPathComponent("hardlink")
        try fm.linkItem(at: config, to: link)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: one) }
        try fm.removeItem(at: link)
        precondition(chmod(config.path, 0o666) == 0)
        rejects { try ModelTreeVerifier.verify(root: root, manifest: one) }
        precondition(chmod(config.path, 0o600) == 0)
        try ModelTreeVerifier.verify(root: root, manifest: one); checks += 1
        let extra = root.appendingPathComponent("ignored-secret")
        try Data("not a model".utf8).write(to: extra)
        let staged = try ModelTreeVerifier.stage(root: root, manifest: one, stagingParent: root)
        defer { try? fm.removeItem(at: staged) }
        let copied = try Data(contentsOf: staged.appendingPathComponent("config.json"))
        precondition(copied == payload)
        precondition(!fm.fileExists(atPath: staged.appendingPathComponent("ignored-secret").path))
        checks += 2
        try Data("B".utf8).write(to: config)
        try ModelTreeVerifier.verify(root: staged, manifest: one); checks += 1
        let temporary = root
        let before = Set(try fm.contentsOfDirectory(atPath: temporary.path).filter { $0.hasPrefix("vox-model-stage-") })
        rejects { _ = try ModelTreeVerifier.stage(root: root, manifest: one, stagingParent: root) }
        let after = Set(try fm.contentsOfDirectory(atPath: temporary.path).filter { $0.hasPrefix("vox-model-stage-") })
        precondition(before == after); checks += 1
        let preserved = try Data(contentsOf: config)
        precondition(preserved == Data("B".utf8)); checks += 1
        // Exercise a complete chunk plus a partial tail, including persisted file permissions.
        let large = Data(repeating: 0x41, count: 1024 * 1024 + 1)
        let largeHash = ModelManifest.hash(large)
        let largeJSON = "[{\"path\":\"config.json\",\"sha256\":\"\(largeHash)\",\"size\":1048577}]"
        let largeManifest = try ModelManifest(files: [.init(path: "config.json", size: Int64(large.count), sha256: largeHash)], expectedDigest: ModelManifest.hash(Data(largeJSON.utf8)))
        try large.write(to: config)
        let largeStage = try ModelTreeVerifier.stage(root: root, manifest: largeManifest, stagingParent: root)
        defer { try? fm.removeItem(at: largeStage) }
        let largeCopy = try Data(contentsOf: largeStage.appendingPathComponent("config.json"))
        precondition(largeCopy == large); checks += 1
        var info = stat()
        precondition(lstat(largeStage.path, &info) == 0 && info.st_mode & 0o777 == 0o700); checks += 1
        precondition(lstat(largeStage.appendingPathComponent("config.json").path, &info) == 0 && info.st_mode & 0o777 == 0o600 && info.st_nlink == 1); checks += 1
        rejects { _ = try ModelTreeVerifier.stage(root: root, manifest: largeManifest, stagingParent: alias) }
        print("Model manifest and descriptor verification: \(checks) checks passed")
    }
}
#endif
