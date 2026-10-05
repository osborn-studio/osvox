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
        // Settings and startup resolve the same real bundle/developer fixture.
        let fm = FileManager.default
        let home = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try fm.createDirectory(at: home, withIntermediateDirectories: true)
        defer { try? fm.removeItem(at: home) }
        let script = home.appendingPathComponent("voxlog/macos/qwen3-asr-server/server.py")
        let python = home.appendingPathComponent(".voxlog-venv/bin/python")
        for file in [script, python] {
            try fm.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try Data("fixture, never executed".utf8).write(to: file)
        }
        try fm.setAttributes([.posixPermissions: 0o700], ofItemAtPath: python.path)
        #if DEBUG
        precondition(ModelManager.isQwen3ASRServerAvailable(home: home.path))
        let developer = try SenseVoiceServerManager.resolveCurrentServerLaunch(home: home.path)
        precondition(developer.executable == python.path && developer.script == script.path)
        #else
        precondition(!ModelManager.isQwen3ASRServerAvailable(home: home.path))
        #endif
        let helper = Bundle.main.executableURL!.deletingLastPathComponent()
            .appendingPathComponent("qwen3-asr-server")
        precondition(!fm.fileExists(atPath: helper.path), "Never overwrite an existing helper")
        try fm.createDirectory(at: helper, withIntermediateDirectories: false)
        do {
            _ = try SenseVoiceServerManager.resolveServerLaunch(
                bundledBinary: helper.path, devDirectory: nil, pythonCandidates: [])
            fatalError("Executable directory must not count as a helper")
        } catch SenseVoiceServerManager.ServerError.serverNotFound { }
        try fm.removeItem(at: helper)
        try Data("fixture, never executed".utf8).write(to: helper)
        defer { try? fm.removeItem(at: helper) }
        try fm.setAttributes([.posixPermissions: 0o600], ofItemAtPath: helper.path)
        #if !DEBUG
        precondition(!ModelManager.isQwen3ASRServerAvailable(home: home.path))
        #endif
        try fm.setAttributes([.posixPermissions: 0o700], ofItemAtPath: helper.path)
        precondition(ModelManager.isQwen3ASRServerAvailable(home: home.path))
        let current = try SenseVoiceServerManager.resolveCurrentServerLaunch(home: home.path)
        precondition(current.executable == helper.path && current.script.isEmpty)
        #if DEBUG
        print("Debug launch policy: bundled priority, missing/invalid bundle fallback and missing helper passed")
        #else
        print("Release launch policy: bundled priority, missing/invalid bundle rejection and missing helper passed")
        #endif
    }
}
#endif
