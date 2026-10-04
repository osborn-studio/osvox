#if ASR_EXIT_HARNESS
// Appended to an unchanged copy of the production manager by the harness builder.
// Same-file extension permits testing private actor state without shipping a test API.
extension SenseVoiceServerManager {
    func exerciseExit(_ old: Process, replacement: Process, generation: UInt64) {
        launchGeneration = generation
        qwen3Process = replacement
        qwen3Port = 12345
        Self.currentQwen3Port = 12345
        handleProcessExit(old, generation: generation)
        precondition(qwen3Process === replacement && qwen3Port == 12345)
        handleProcessExit(replacement, generation: generation &- 1)
        precondition(qwen3Process === replacement && Self.currentQwen3Port == 12345)
        handleProcessExit(replacement, generation: generation)
        precondition(qwen3Process == nil && qwen3Port == nil && Self.currentQwen3Port == nil)
        precondition(launchGeneration == generation &+ 1)
        // Duplicate callback stays harmless.
        handleProcessExit(replacement, generation: generation)
        precondition(launchGeneration == generation &+ 1)
    }
}
@main enum ASRExitHarness {
    static func main() async throws {
        func exitedChild() throws -> Process {
            let child = Process()
            child.executableURL = URL(fileURLWithPath: "/usr/bin/true")
            try child.run()
            child.waitUntilExit()
            return child
        }
        let old = try exitedChild()
        let replacement = try exitedChild()
        let manager = SenseVoiceServerManager()
        for generation in 1...1000 {
            await manager.exerciseExit(old, replacement: replacement, generation: UInt64(generation))
        }
        print("ASR exit actor: 1000 deterministic sequences / 5000 assertions passed")
    }
}
#endif
