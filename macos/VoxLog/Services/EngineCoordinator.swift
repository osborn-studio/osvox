import Foundation

/// Manages the Python Agent Engine process lifecycle.
///
/// Responsibilities:
/// - Start/stop the Python engine process
/// - Health check polling (every 5s)
/// - Auto-restart on crash (max 3 times)
/// - Coordinate WebSocket connection
///
/// Architecture:
/// ```
/// EngineCoordinator
///   ├── Process (Python engine.server)
///   ├── EngineWebSocket (ws://127.0.0.1:{port}/ws)
///   └── EngineEventHandler (event → UI state)
/// ```
@Observable
final class EngineCoordinator {

    enum EngineState: String {
        case stopped
        case starting
        case running
        case error
    }

    // MARK: - Observable State

    var state: EngineState = .stopped
    var port: Int = 0
    private(set) var lastError: String?
    private(set) var restartCount: Int = 0

    let websocket = EngineWebSocket()
    let eventHandler = EngineEventHandler()

    // MARK: - Private

    private var process: Process?
    private var healthTimer: Timer?
    private let maxRestarts = 3
    private let healthInterval: TimeInterval = 5.0

    init() {
        eventHandler.approvalSender = websocket
    }

    // MARK: - Lifecycle

    /// Start the Python engine process and connect WebSocket.
    func start() {
        guard state == .stopped || state == .error else { return }
        state = .starting

        // Find a free port
        port = findFreePort()

        // Wire up event handler
        websocket.onEvent = { [weak self] event in
            self?.eventHandler.handle(event)
        }

        // Start Python process using venv python (has FastAPI installed)
        let workDir = engineWorkingDirectory()
        // Check multiple venv locations
        let venvCandidates = [
            workDir.appendingPathComponent(".venv/bin/python3"),
            Bundle.main.bundleURL.appendingPathComponent("Contents/Resources/.venv/bin/python3"),
        ]
        let venvPython = venvCandidates.first { FileManager.default.fileExists(atPath: $0.path) }
            ?? workDir.appendingPathComponent(".venv/bin/python3")
        let systemPython = URL(fileURLWithPath: "/usr/bin/env")

        let proc = Process()
        if FileManager.default.fileExists(atPath: venvPython.path) {
            // Use venv python directly
            proc.executableURL = venvPython
            proc.arguments = [
                "-m", "uvicorn",
                "engine.server:app",
                "--host", "127.0.0.1",
                "--port", "\(port)",
                "--log-level", "info",
            ]
            NSLog("[VoxAgents] Using venv python: %@", venvPython.path)
        } else {
            // Fallback to system python
            proc.executableURL = systemPython
            proc.arguments = [
                "python3", "-m", "uvicorn",
                "engine.server:app",
                "--host", "127.0.0.1",
                "--port", "\(port)",
                "--log-level", "info",
            ]
            NSLog("[VoxAgents] Using system python (venv not found)")
        }
        proc.currentDirectoryURL = workDir
        proc.environment = ProcessInfo.processInfo.environment

        // Capture stderr for debugging
        let errPipe = Pipe()
        proc.standardError = errPipe

        proc.terminationHandler = { [weak self] p in
            DispatchQueue.main.async {
                guard let self = self, self.state == .running else { return }
                self.state = .error
                self.lastError = "engine process exited with code \(p.terminationStatus)"
                self.websocket.disconnect()
                self.scheduleRestart()
            }
        }

        do {
            try proc.run()
            process = proc
            // Wait briefly for server to start, then connect WebSocket
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { [weak self] in
                guard let self = self else { return }
                self.state = .running
                self.websocket.connect(port: self.port)
                self.startHealthCheck()
            }
        } catch {
            state = .error
            lastError = error.localizedDescription
        }
    }

    /// Stop the engine process and disconnect.
    func stop() {
        healthTimer?.invalidate()
        healthTimer = nil
        websocket.disconnect()
        process?.terminate()
        process = nil
        state = .stopped
        restartCount = 0
    }

    /// Send a task to the engine.
    func createTask(
        agentId: String,
        title: String,
        prompt: String,
        priority: Int = 1,
        provider: String = "claude"
    ) {
        let request = TaskRequest(
            agentId: agentId,
            title: title,
            prompt: prompt,
            priority: priority,
            provider: provider
        )
        websocket.sendTaskRequest(request)
    }

    // MARK: - Health Check

    private func startHealthCheck() {
        healthTimer = Timer.scheduledTimer(withTimeInterval: healthInterval, repeats: true) { [weak self] _ in
            self?.checkHealth()
        }
    }

    private func checkHealth() {
        guard state == .running else { return }
        guard let url = URL(string: "http://127.0.0.1:\(port)/health") else { return }

        var request = URLRequest(url: url)
        request.timeoutInterval = 3.0

        URLSession.shared.dataTask(with: request) { [weak self] data, response, error in
            DispatchQueue.main.async {
                if let error = error {
                    self?.lastError = "health check failed: \(error.localizedDescription)"
                    // don't change state — let terminationHandler handle crash
                }
            }
        }.resume()
    }

    // MARK: - Auto Restart

    private func scheduleRestart() {
        guard restartCount < maxRestarts else {
            lastError = "engine crashed \(maxRestarts) times, giving up"
            state = .error
            return
        }
        restartCount += 1
        let delay = Double(restartCount) * 2.0
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
            self?.start()
        }
    }

    // MARK: - Helpers

    private func findFreePort() -> Int {
        // Start from a deterministic base, try until we find one
        let base = 18900
        for offset in 0..<100 {
            let p = base + offset
            let socket = socket(AF_INET, SOCK_STREAM, 0)
            guard socket >= 0 else { continue }
            defer { close(socket) }

            var addr = sockaddr_in()
            addr.sin_family = sa_family_t(AF_INET)
            addr.sin_port = in_port_t(p).bigEndian
            addr.sin_addr.s_addr = inet_addr("127.0.0.1")

            let result = withUnsafePointer(to: &addr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    bind(socket, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
                }
            }
            if result == 0 { return p }
        }
        return 18900
    }

    private func engineWorkingDirectory() -> URL {
        // Look for engine/ module in these locations (in priority order):
        let candidates = [
            // 1. App bundle Resources (packaged .app)
            Bundle.main.bundleURL.appendingPathComponent("Contents/Resources"),
            // 2. Development directory
            URL(fileURLWithPath: NSHomeDirectory())
                .appendingPathComponent("Developer/ClaudeCode/01_active/voxAgent"),
        ]
        for candidate in candidates {
            let engineInit = candidate.appendingPathComponent("engine/__init__.py")
            if FileManager.default.fileExists(atPath: engineInit.path) {
                NSLog("[VoxAgents] Engine dir: %@", candidate.path)
                return candidate
            }
        }
        NSLog("[VoxAgents] Engine not found in any candidate path")
        return URL(fileURLWithPath: NSHomeDirectory())
    }
}
