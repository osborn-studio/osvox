import Foundation

/// Connects to the Python Vox Agents Engine via WebSocket.
/// Receives real-time task execution events and dispatches them to the UI.
///
/// Event flow:
/// ```
/// Python Engine → WebSocket → EngineWebSocket → EngineEventHandler → SwiftUI
/// ```
@Observable
final class EngineWebSocket {

    // MARK: - State

    enum ConnectionState: String {
        case disconnected
        case connecting
        case connected
        case error
    }

    private(set) var state: ConnectionState = .disconnected
    private(set) var lastError: String?

    /// Callback for incoming engine events.
    var onEvent: ((EngineEvent) -> Void)?

    // MARK: - Private

    private var task: URLSessionWebSocketTask?
    private var session: URLSession?
    private var baseURL: String = "ws://127.0.0.1"
    private var port: Int = 0
    private var reconnectAttempts = 0
    private let maxReconnectAttempts = 10
    private var isIntentionalDisconnect = false

    // MARK: - Connect / Disconnect

    func connect(port: Int) {
        self.port = port
        self.isIntentionalDisconnect = false
        self.reconnectAttempts = 0
        _connect()
    }

    func disconnect() {
        isIntentionalDisconnect = true
        task?.cancel(with: .goingAway, reason: nil)
        task = nil
        state = .disconnected
    }

    // MARK: - Send (Swift → Python)

    /// Send a task creation request to the engine.
    func sendTaskRequest(_ request: TaskRequest) {
        guard let task = task else { return }
        do {
            let data = try JSONEncoder().encode(request)
            task.send(.data(data)) { [weak self] error in
                if let error = error {
                    self?.lastError = error.localizedDescription
                }
            }
        } catch {
            lastError = "encode error: \(error.localizedDescription)"
        }
    }

    /// Send a permission approval response.
    func sendApproval(approvalId: String, approved: Bool) {
        guard let task = task else { return }
        let payload: [String: Any] = [
            "type": "permission:response",
            "payload": ["approval_id": approvalId, "approved": approved]
        ]
        if let data = try? JSONSerialization.data(withJSONObject: payload) {
            task.send(.data(data)) { _ in }
        }
    }

    // MARK: - Internal

    private func _connect() {
        guard let url = URL(string: "\(baseURL):\(port)/ws") else {
            state = .error
            lastError = "invalid URL"
            return
        }

        state = .connecting
        let config = URLSessionConfiguration.default
        config.waitsForConnectivity = true
        session = URLSession(configuration: config)
        task = session?.webSocketTask(with: url)
        task?.resume()

        state = .connected
        reconnectAttempts = 0
        _receiveLoop()
    }

    private func _receiveLoop() {
        task?.receive { [weak self] result in
            guard let self = self else { return }

            switch result {
            case .success(let message):
                switch message {
                case .data(let data):
                    self._handleMessage(data)
                case .string(let text):
                    if let data = text.data(using: .utf8) {
                        self._handleMessage(data)
                    }
                @unknown default:
                    break
                }
                // continue receiving
                self._receiveLoop()

            case .failure(let error):
                self.lastError = error.localizedDescription
                self.state = .error
                if !self.isIntentionalDisconnect {
                    self._scheduleReconnect()
                }
            }
        }
    }

    private func _handleMessage(_ data: Data) {
        guard let event = try? JSONDecoder().decode(EngineEvent.self, from: data) else {
            return
        }
        DispatchQueue.main.async { [weak self] in
            self?.onEvent?(event)
        }
    }

    private func _scheduleReconnect() {
        guard reconnectAttempts < maxReconnectAttempts else {
            state = .disconnected
            lastError = "max reconnect attempts reached"
            return
        }
        reconnectAttempts += 1
        let delay = min(Double(reconnectAttempts) * 2.0, 30.0)  // exponential, cap 30s
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
            self?._connect()
        }
    }
}

// MARK: - Event Models

/// Incoming event from the Python engine.
struct EngineEvent: Codable {
    let type: String     // "task:message", "task:progress", "task:completed", etc.
    let payload: EngineEventPayload
}

/// Flexible payload that handles multiple event types.
struct EngineEventPayload: Codable {
    // Task events
    var taskId: String?
    var status: String?
    var seq: Int?

    // Message events
    var authorType: String?
    var authorId: String?
    var messageType: String?   // "text", "tool_use", "tool_result", "error"
    var content: String?
    var tool: String?
    var output: String?

    // Progress
    var step: Int?
    var total: Int?
    var summary: String?

    // Error
    var error: String?

    // Result
    var result: [String: String]?

    enum CodingKeys: String, CodingKey {
        case taskId = "task_id"
        case status, seq
        case authorType = "author_type"
        case authorId = "author_id"
        case messageType = "message_type"
        case content, tool, output
        case step, total, summary, error, result
    }
}

/// Outgoing task request to the Python engine.
struct TaskRequest: Codable {
    let agentId: String
    let title: String
    let prompt: String
    var description: String = ""
    var priority: Int = 1
    var triggerMessageId: String?
    var sourceAgent: String?
    var provider: String = "claude"

    enum CodingKeys: String, CodingKey {
        case agentId = "agent_id"
        case title, prompt, description, priority
        case triggerMessageId = "trigger_message_id"
        case sourceAgent = "source_agent"
        case provider
    }
}
