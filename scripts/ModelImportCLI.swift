#if MODEL_IMPORT_CLI
import Foundation
import Darwin

@main enum ModelImportCLI {
    static func main() {
        do {
            let args = Array(CommandLine.arguments.dropFirst())
            guard (args.count == 3 && args[0] == "import") || (args.count == 2 && args[0] == "verify") else {
                fputs("Usage: model-import import EXISTING_STORE SOURCE | verify EXISTING_STORE\n", stderr)
                exit(2)
            }
            let store = URL(fileURLWithPath: args[1], isDirectory: true)
            let result: URL
            if args[0] == "import" {
                result = try ModelStore(root: store).importModel(source: URL(fileURLWithPath: args[2], isDirectory: true),
                    modelID: QwenModelCatalog.modelID, manifest: QwenModelCatalog.manifest())
            } else {
                result = try ASRComponentResolver.qwenModel(in: store)
            }
            let report = ["model_id": QwenModelCatalog.modelID, "revision": QwenModelCatalog.revision,
                          "digest": QwenModelCatalog.digest, "verified_path": result.path]
            let json = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
            print(String(decoding: json, as: UTF8.self))
        } catch {
            fputs("Model operation failed: \(error)\n", stderr)
            exit(1)
        }
    }
}
#endif
