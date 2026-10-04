import Foundation
import Darwin

/// Explicit revision selection. No receipt shortcuts, snapshot guessing, download or fallback.
/// Call preparation on a worker task: hashing weights must not block the UI actor.
enum ASRComponentResolver {
    enum Failure: Error { case missingModel }

    static func defaultRoot(applicationSupport: URL) -> URL {
        applicationSupport.appendingPathComponent("VoxLog/Components", isDirectory: true)
    }

    /// Missing store means legacy installation; an existing broken store must never fall back.
    static func managedModelIfPresent(in components: URL, modelID: String,
                                      manifest: ModelManifest) throws -> URL? {
        var info = stat()
        if lstat(components.path, &info) != 0 {
            if errno == ENOENT { return nil }
            throw ModelTreeVerifier.Failure.unsafeRoot
        }
        let fd = try ModelTreeVerifier.openRoot(components)
        close(fd)
        return try verifiedModel(in: components, modelID: modelID, manifest: manifest)
    }

    static func qwenModel(in components: URL) throws -> URL {
        try verifiedModel(in: components, modelID: QwenModelCatalog.modelID,
                          manifest: QwenModelCatalog.manifest())
    }

    static func verifiedModel(in components: URL, modelID: String, manifest: ModelManifest) throws -> URL {
        guard ModelStore.validModelID(modelID) else { throw ModelStore.Failure.invalidModelID }
        let path = components.appendingPathComponent("models", isDirectory: true)
            .appendingPathComponent(modelID, isDirectory: true)
            .appendingPathComponent(manifest.digest, isDirectory: true)
        guard FileManager.default.fileExists(atPath: path.path) else { throw Failure.missingModel }
        try ModelTreeVerifier.verify(root: path, manifest: manifest)
        return path
    }
}
