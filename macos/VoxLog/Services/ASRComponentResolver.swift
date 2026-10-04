import Foundation

/// Explicit revision selection. No receipt shortcuts, snapshot guessing, download or fallback.
/// Call preparation on a worker task: hashing weights must not block the UI actor.
enum ASRComponentResolver {
    enum Failure: Error { case missingModel }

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
