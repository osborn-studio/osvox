import SwiftUI

/// Renders a single agent message bubble in the chat area.
///
/// Bubble types:
/// ```
/// .text        → Agent text reply (left-aligned, agent color)
/// .toolUse     → "Running: Edit auth.swift..." (gray, compact)
/// .toolResult  → Collapsible tool output panel
/// .status      → System status (centered, gray)
/// .error       → Error message (red border)
/// ```
struct AgentMessageBubble: View {

    let message: AgentChatMessage
    var agentEmoji: String = "🤖"
    var agentName: String = "Agent"

    @State private var isToolOutputExpanded = false

    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            // Agent avatar (left side)
            if message.type != .status {
                Text(agentEmoji)
                    .font(.title2)
                    .frame(width: 32, height: 32)
            }

            VStack(alignment: .leading, spacing: 4) {
                switch message.type {
                case .text:
                    textBubble
                case .toolUse:
                    toolUseBubble
                case .toolResult:
                    toolResultBubble
                case .status:
                    statusBubble
                case .error:
                    errorBubble
                }

                // Timestamp
                if message.type != .status {
                    Text(message.timestamp, style: .time)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }

            Spacer()
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 2)
    }

    // MARK: - Bubble Types

    private var textBubble: some View {
        Text(message.content)
            .font(.system(size: ChatLayoutMetrics.messageFontSize))
            .padding(10)
            .background(Color.accentColor.opacity(0.08))
            .clipShape(RoundedRectangle(cornerRadius: 12))
            .textSelection(.enabled)
    }

    private var toolUseBubble: some View {
        HStack(spacing: 6) {
            ProgressView()
                .controlSize(.small)
            Text("Running: \(message.tool ?? "tool")")
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
            if let content = message.content.nilIfEmpty {
                Text(content)
                    .font(.system(size: 13))
                    .foregroundStyle(.tertiary)
                    .lineLimit(1)
            }
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 6)
        .background(Color(nsColor: .controlBackgroundColor))
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }

    private var toolResultBubble: some View {
        VStack(alignment: .leading, spacing: 4) {
            Button {
                withAnimation(.easeInOut(duration: 0.2)) {
                    isToolOutputExpanded.toggle()
                }
            } label: {
                HStack(spacing: 4) {
                    Image(systemName: isToolOutputExpanded ? "chevron.down" : "chevron.right")
                        .font(.caption2)
                    Text("✓ \(message.tool ?? "tool")")
                        .font(.system(size: 13))
                        .foregroundStyle(.green)
                }
            }
            .buttonStyle(.plain)

            if isToolOutputExpanded, let output = message.toolOutput?.nilIfEmpty {
                ScrollView {
                    Text(output)
                        .font(.system(size: 12, design: .monospaced))
                        .foregroundStyle(.secondary)
                        .textSelection(.enabled)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                .frame(maxHeight: 200)
                .padding(8)
                .background(Color(nsColor: .textBackgroundColor).opacity(0.5))
                .clipShape(RoundedRectangle(cornerRadius: 6))
            }
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 6)
        .background(Color(nsColor: .controlBackgroundColor))
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }

    private var statusBubble: some View {
        HStack {
            Spacer()
            Text(message.content)
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
                .padding(.horizontal, 12)
                .padding(.vertical, 4)
                .background(Color(nsColor: .separatorColor).opacity(0.3))
                .clipShape(Capsule())
            Spacer()
        }
    }

    private var errorBubble: some View {
        HStack(spacing: 6) {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundStyle(.red)
                .font(.caption)
            Text(message.content)
                .font(.system(size: ChatLayoutMetrics.messageFontSize))
                .foregroundStyle(.red)
        }
        .padding(10)
        .background(Color.red.opacity(0.08))
        .overlay(
            RoundedRectangle(cornerRadius: 12)
                .stroke(Color.red.opacity(0.3), lineWidth: 1)
        )
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}

// MARK: - Helpers

private extension String {
    var nilIfEmpty: String? {
        isEmpty ? nil : self
    }
}

// MARK: - TaskProgressBar

/// Displays active task progress in the TaskBar area.
struct TaskProgressBar: View {
    let progress: TaskProgressInfo

    var body: some View {
        HStack(spacing: 8) {
            ProgressView(value: progress.fraction)
                .frame(width: 80)
            Text(progress.label)
                .font(.system(size: 13))
                .foregroundStyle(.secondary)
                .lineLimit(1)
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 4)
        .background(Color(nsColor: .controlBackgroundColor))
        .clipShape(RoundedRectangle(cornerRadius: 6))
    }
}

// MARK: - PermissionApprovalSheet

/// Modal sheet requesting user approval for a tool execution.
struct PermissionApprovalSheet: View {
    let approval: PermissionApproval
    let onApprove: () -> Void
    let onDeny: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: "lock.shield")
                .font(.largeTitle)
                .foregroundStyle(.orange)

            Text("Agent Permission Request")
                .font(.headline)

            Text(approval.description)
                .font(.body)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)

            HStack(spacing: 12) {
                Button("Deny") { onDeny() }
                    .keyboardShortcut(.cancelAction)

                Button("Allow") { onApprove() }
                    .keyboardShortcut(.defaultAction)
                    .buttonStyle(.borderedProminent)
            }
        }
        .padding(24)
        .frame(width: 320)
    }
}
