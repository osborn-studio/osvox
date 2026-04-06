import Foundation

/// Bridges engine WebSocket events to SwiftUI state updates.
///
/// Converts raw EngineEvent payloads into:
/// - Chat messages (added to ChatArea)
/// - Task status updates (reflected in TaskBar)
/// - Permission approval requests (presented as dialogs)
///
/// Data flow:
/// ```
/// EngineWebSocket.onEvent → EngineEventHandler.handle()
///   ├── task:message   → chatMessages.append(AgentMessage)
///   ├── task:progress  → taskProgress[taskId] = (step, total)
///   ├── task:completed → taskStore.updateStatus(.completed)
///   ├── task:failed    → taskStore.updateStatus(.failed) + error bubble
///   └── task:cancelled → taskStore.updateStatus(.cancelled)
/// ```
@Observable
final class EngineEventHandler {

    // MARK: - Observable State

    /// New agent messages to display as chat bubbles.
    private(set) var pendingMessages: [AgentChatMessage] = []

    /// Active task progress: taskId → (current step, total steps, summary)
    private(set) var taskProgress: [String: TaskProgressInfo] = [:]

    /// Pending permission approval requests.
    private(set) var pendingApprovals: [PermissionApproval] = []

    /// Latest notification (for toast display). Settable so UI can dismiss.
    var latestNotification: AgentNotification?

    // MARK: - Dependencies

    var taskStore: TaskStore?
    var websocket: EngineWebSocket?

    // MARK: - Handle Events

    func handle(_ event: EngineEvent) {
        switch event.type {
        case "task:message":
            handleTaskMessage(event.payload)

        case "task:progress":
            handleTaskProgress(event.payload)

        case "task:completed":
            handleTaskCompleted(event.payload)

        case "task:failed":
            handleTaskFailed(event.payload)

        case "task:cancelled":
            handleTaskCancelled(event.payload)

        case "task:dispatched":
            handleTaskDispatched(event.payload)

        case "task:created":
            // task already created locally, no-op
            break

        case "permission:request":
            handlePermissionRequest(event.payload)

        case "notification":
            handleNotification(event.payload)

        default:
            break
        }
    }

    // MARK: - Consume Messages

    /// Pop all pending messages (called by ChatArea to render bubbles).
    func consumeMessages() -> [AgentChatMessage] {
        let msgs = pendingMessages
        pendingMessages.removeAll()
        return msgs
    }

    /// Resolve a permission approval.
    func resolveApproval(id: String, approved: Bool) {
        pendingApprovals.removeAll { $0.id == id }
        websocket?.sendApproval(approvalId: id, approved: approved)
    }

    // MARK: - Internal Handlers

    private func handleTaskMessage(_ p: EngineEventPayload) {
        let msg = AgentChatMessage(
            taskId: p.taskId ?? "",
            agentId: p.authorId ?? "agent",
            type: MessageBubbleType(rawValue: p.messageType ?? "text") ?? .text,
            content: p.content ?? "",
            tool: p.tool,
            toolOutput: p.output,
            seq: p.seq ?? 0,
            timestamp: Date()
        )
        pendingMessages.append(msg)
    }

    private func handleTaskProgress(_ p: EngineEventPayload) {
        guard let taskId = p.taskId else { return }
        taskProgress[taskId] = TaskProgressInfo(
            step: p.step ?? 0,
            total: p.total ?? 0,
            summary: p.summary ?? p.status ?? "running"
        )
    }

    private func handleTaskCompleted(_ p: EngineEventPayload) {
        guard let taskId = p.taskId else { return }
        taskProgress.removeValue(forKey: taskId)
        Task { await taskStore?.updateStatus(taskId: taskId, status: .completed) }

        // add a completion message bubble
        pendingMessages.append(AgentChatMessage(
            taskId: taskId,
            agentId: "system",
            type: .status,
            content: "Task completed",
            seq: 0,
            timestamp: Date()
        ))
    }

    private func handleTaskFailed(_ p: EngineEventPayload) {
        guard let taskId = p.taskId else { return }
        taskProgress.removeValue(forKey: taskId)
        Task { await taskStore?.updateStatus(taskId: taskId, status: .failed) }

        pendingMessages.append(AgentChatMessage(
            taskId: taskId,
            agentId: "system",
            type: .error,
            content: p.error ?? "Task failed",
            seq: 0,
            timestamp: Date()
        ))
    }

    private func handleTaskCancelled(_ p: EngineEventPayload) {
        guard let taskId = p.taskId else { return }
        taskProgress.removeValue(forKey: taskId)
        Task { await taskStore?.updateStatus(taskId: taskId, status: .cancelled) }
    }

    private func handleTaskDispatched(_ p: EngineEventPayload) {
        guard let taskId = p.taskId else { return }
        Task { await taskStore?.updateStatus(taskId: taskId, status: .assigned) }
    }

    private func handleNotification(_ p: EngineEventPayload) {
        latestNotification = AgentNotification(
            title: p.content ?? "Notification",
            message: p.summary ?? "",
            level: p.status ?? "info",
            taskId: p.taskId,
            agentId: p.authorId,
            timestamp: Date()
        )

        // Auto-dismiss after 5 seconds
        Task { @MainActor in
            try? await Task.sleep(for: .seconds(5))
            if latestNotification?.timestamp == latestNotification?.timestamp {
                latestNotification = nil
            }
        }
    }

    private func handlePermissionRequest(_ p: EngineEventPayload) {
        pendingApprovals.append(PermissionApproval(
            id: p.taskId ?? UUID().uuidString,
            tool: p.tool ?? "unknown",
            description: p.content ?? "Agent wants to use \(p.tool ?? "a tool")",
            timestamp: Date()
        ))
    }
}

// MARK: - Supporting Types

struct AgentChatMessage: Identifiable, Hashable {
    let id = UUID()
    let taskId: String
    let agentId: String
    let type: MessageBubbleType
    let content: String
    var tool: String?
    var toolOutput: String?
    let seq: Int
    let timestamp: Date
}

enum MessageBubbleType: String, Codable {
    case text           // regular text bubble (left-aligned, agent color)
    case toolUse = "tool_use"    // "Running: Edit auth.swift..." gray status
    case toolResult = "tool_result"  // collapsible tool output panel
    case status         // system status message (centered, gray)
    case error          // red error bubble
}

struct TaskProgressInfo {
    let step: Int
    let total: Int
    let summary: String

    var fraction: Double {
        guard total > 0 else { return 0 }
        return Double(step) / Double(total)
    }

    var label: String {
        total > 0 ? "\(step)/\(total) \(summary)" : summary
    }
}

struct PermissionApproval: Identifiable {
    let id: String
    let tool: String
    let description: String
    let timestamp: Date
}

struct AgentNotification: Identifiable {
    let id = UUID()
    let title: String
    let message: String
    let level: String  // "info" | "success" | "warning" | "error"
    let taskId: String?
    let agentId: String?
    let timestamp: Date

    var color: Color {
        switch level {
        case "success": return .green
        case "warning": return .orange
        case "error": return .red
        default: return .blue
        }
    }

    var icon: String {
        switch level {
        case "success": return "checkmark.circle.fill"
        case "warning": return "exclamationmark.triangle.fill"
        case "error": return "xmark.circle.fill"
        default: return "info.circle.fill"
        }
    }
}

import SwiftUI
