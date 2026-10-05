#if ASR_LAUNCH_POLICY_HARNESS
import Foundation

@main
struct ASRLaunchPolicyHarness {
    static func main() throws {
        let bundled = try SenseVoiceServerManager.resolveServerLaunch(
            bundledBinary: "/usr/bin/true", devDirectory: "/stale/checkout",
            pythonCandidates: ["/usr/bin/false"])
        precondition(bundled.executable == "/usr/bin/true" && bundled.script.isEmpty)
        for bundle in [nil, "/nonexistent/vox-test-helper"] as [String?] {
            #if DEBUG
            let fallback = try SenseVoiceServerManager.resolveServerLaunch(
                bundledBinary: bundle, devDirectory: "/dev/server",
                pythonCandidates: ["/nonexistent/python", "/usr/bin/true"])
            precondition(fallback.executable == "/usr/bin/true")
            precondition(fallback.script == "/dev/server/server.py")
            #else
            do {
                _ = try SenseVoiceServerManager.resolveServerLaunch(
                    bundledBinary: bundle, devDirectory: "/dev/server",
                    pythonCandidates: ["/usr/bin/true"])
                fatalError("Release must not fall back to developer Python")
            } catch SenseVoiceServerManager.ServerError.serverNotFound { }
            #endif
        }
        do {
            _ = try SenseVoiceServerManager.resolveServerLaunch(
                bundledBinary: nil, devDirectory: nil, pythonCandidates: ["/usr/bin/true"])
            fatalError("Missing helper must fail")
        } catch SenseVoiceServerManager.ServerError.serverNotFound { }
        #if DEBUG
        print("Debug launch policy: bundled priority, missing/invalid bundle fallback and missing helper passed")
        #else
        print("Release launch policy: bundled priority, missing/invalid bundle rejection and missing helper passed")
        #endif
    }
}
#endif
