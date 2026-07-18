import SwiftUI

struct AgentStatusStrip: View {
    let snapshot: AgentStatusSnapshot

    var body: some View {
        HStack(spacing: TF.spacingSM) {
            StatusCountLabel(
                status: .running,
                count: snapshot.runningCount,
                label: L("运行中", "running")
            )
            StatusCountLabel(
                status: .idle,
                count: snapshot.queuedCount,
                label: L("队列中", "queued")
            )
            StatusCountLabel(
                status: .awaitingApproval,
                count: snapshot.awaitingApprovalCount,
                label: L("待批准", "awaiting")
            )
            StatusCountLabel(
                status: .failed,
                count: snapshot.failedCount,
                label: L("失败", "failed")
            )

            Spacer(minLength: TF.spacingXS)

            Label(engineLabel, systemImage: snapshot.engineStatus.symbolName)
                .font(.system(size: 11, design: .monospaced))
                .foregroundStyle(.secondary)
                .labelStyle(.titleAndIcon)
                .accessibilityLabel(engineAccessibilityLabel)
        }
        .frame(height: ChatLayoutMetrics.statusStripHeight)
        .padding(.horizontal, TF.spacingMD)
        .background(TF.surface)
    }

    private var engineLabel: String {
        switch snapshot.engineStatus {
        case .running: return L("引擎已连接", "engine connected")
        case .failed: return L("引擎错误", "engine error")
        case .idle: return L("引擎未连接", "engine offline")
        case .awaitingApproval, .completed: return snapshot.engineStatus.label
        }
    }

    private var engineAccessibilityLabel: String {
        L("Agent 引擎状态：\(engineLabel)", "Agent engine status: \(engineLabel)")
    }
}

struct StatusCountLabel: View {
    let status: TF.Status
    let count: Int
    let label: String

    var body: some View {
        HStack(spacing: TF.spacingXS) {
            Circle()
                .fill(status.color)
                .frame(width: 6, height: 6)
                .accessibilityHidden(true)
            Text("\(count) \(label)")
                .font(.system(size: 11, design: .monospaced))
                .monospacedDigit()
                .foregroundStyle(.secondary)
                .lineLimit(1)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(count) \(label)")
    }
}
