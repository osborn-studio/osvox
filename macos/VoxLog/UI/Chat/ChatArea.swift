import SwiftUI

// MARK: - Chat Message

struct VoiceMessage: Identifiable, Hashable {
    let id: String
    let text: String
    let rawText: String?
    let agent: String
    let createdAt: Date
    let durationSeconds: Double
    let latencyMs: Int
    let asrProvider: String?
    let isMe: Bool
    let forwardedFrom: String?

    init(id: String, text: String, rawText: String? = nil, agent: String,
         createdAt: Date, durationSeconds: Double, latencyMs: Int,
         asrProvider: String?, isMe: Bool, forwardedFrom: String? = nil) {
        self.id = id; self.text = text; self.rawText = rawText; self.agent = agent
        self.createdAt = createdAt; self.durationSeconds = durationSeconds
        self.latencyMs = latencyMs; self.asrProvider = asrProvider
        self.isMe = isMe; self.forwardedFrom = forwardedFrom
    }

    var timeString: String {
        let fmt = DateFormatter()
        fmt.dateFormat = "HH:mm"
        return fmt.string(from: createdAt)
    }

    /// Can recall within 2 minutes
    var canRecall: Bool {
        Date().timeIntervalSince(createdAt) < 120
    }
}

// MARK: - Chat Area View

struct ChatArea: View {

    let agent: String
    let messages: [VoiceMessage]
    let agents: [Agent]
    var onForward: (VoiceMessage, String) -> Void = { _, _ in }
    var onCreateTask: (VoiceMessage, String) -> Void = { _, _ in }
    var onRecall: (VoiceMessage) -> Void = { _ in }

    @State private var copiedId: String?

    var body: some View {
        if messages.isEmpty {
            emptyState
        } else {
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(spacing: 8) {
                        ForEach(messages) { msg in
                            messageBubble(msg)
                        }
                        Color.clear.frame(height: 1).id("bottom")
                    }
                    .padding()
                }
                .onChange(of: messages.count) {
                    withAnimation { proxy.scrollTo("bottom", anchor: .bottom) }
                }
                .onAppear {
                    proxy.scrollTo("bottom", anchor: .bottom)
                }
            }
        }
    }

    // MARK: - Empty State

    private var emptyState: some View {
        VStack(spacing: 12) {
            Text("🎤").font(.system(size: 48))
            Text("Your mouth has a save button")
                .font(.system(size: 17, weight: .semibold))
            Text("Click the mic or press your hotkey to start recording")
                .font(.system(size: 14))
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    // MARK: - Message Bubble

    private func messageBubble(_ msg: VoiceMessage) -> some View {
        HStack(alignment: .top, spacing: 0) {
            if msg.isMe { Spacer(minLength: 60) }

            VStack(alignment: msg.isMe ? .trailing : .leading, spacing: 4) {
                // Forwarded indicator
                if let from = msg.forwardedFrom,
                   let fromAgent = agents.first(where: { $0.id == from }) {
                    HStack(spacing: 4) {
                        Image(systemName: "arrowshape.turn.up.left.fill")
                            .font(.system(size: 8))
                        Text("转发自 \(fromAgent.emoji) \(fromAgent.name)")
                            .font(.system(size: 12))
                    }
                    .foregroundStyle(.secondary)
                }

                // Bubble with copy icon
                ZStack(alignment: .topLeading) {
                    VStack(alignment: .leading, spacing: 0) {
                        Text(msg.text)
                            .font(.system(size: ChatLayoutMetrics.messageFontSize))
                            .textSelection(.enabled)
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 8)
                    .padding(.top, 2)

                    // Copy icon — top-left corner
                    Button {
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(msg.text, forType: .string)
                        copiedId = msg.id
                        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
                            if copiedId == msg.id { copiedId = nil }
                        }
                    } label: {
                        Image(systemName: copiedId == msg.id ? "checkmark" : "doc.on.doc")
                            .font(.system(size: 11))
                            .foregroundStyle(copiedId == msg.id ? Color.green : Color.secondary.opacity(0.4))
                            .padding(4)
                    }
                    .buttonStyle(.plain)
                    .help("复制全文")
                }
                .background(
                    RoundedRectangle(cornerRadius: 12)
                        .fill(msg.forwardedFrom != nil
                              ? Color.orange.opacity(0.1)
                              : msg.isMe
                              ? Color.accentColor.opacity(0.15)
                              : Color(nsColor: .controlBackgroundColor))
                )
                .contextMenu {
                    // Copy
                    Button {
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(msg.text, forType: .string)
                    } label: {
                        Label("复制", systemImage: "doc.on.doc")
                    }

                    Divider()

                    // Forward
                    Menu {
                        ForEach(agents.filter { $0.parentId == nil && $0.id != agent }) { target in
                            Button("\(target.emoji) \(target.name)") {
                                onForward(msg, target.id)
                            }
                        }
                    } label: {
                        Label("转发给...", systemImage: "arrowshape.turn.up.right")
                    }

                    // Create task
                    Menu {
                        ForEach(agents.filter { $0.parentId == nil }) { target in
                            Button("\(target.emoji) \(target.name)") {
                                onCreateTask(msg, target.id)
                            }
                        }
                    } label: {
                        Label("创建任务...", systemImage: "checklist")
                    }

                    Divider()

                    // Recall (within 2 minutes)
                    if msg.canRecall {
                        Button(role: .destructive) {
                            onRecall(msg)
                        } label: {
                            Label("撤回", systemImage: "arrow.uturn.backward")
                        }
                    }
                }

                // Meta line
                HStack(spacing: 6) {
                    if msg.isMe { Spacer() }
                    Text(msg.timeString)
                        .font(.system(size: ChatLayoutMetrics.metadataFontSize))
                        .foregroundStyle(.secondary)

                    if msg.durationSeconds > 0 {
                        Text("\(String(format: "%.1f", msg.durationSeconds))s")
                            .font(.system(size: ChatLayoutMetrics.metadataFontSize))
                            .foregroundStyle(.secondary)
                    }

                    if let provider = msg.asrProvider {
                        Text(provider)
                            .font(.system(size: ChatLayoutMetrics.metadataFontSize))
                            .foregroundStyle(.secondary)
                    }

                    if msg.canRecall {
                        Text("可撤回")
                            .font(.system(size: 10))
                            .foregroundStyle(.orange)
                    }

                    if !msg.isMe { Spacer() }
                }
            }

            if !msg.isMe { Spacer(minLength: 60) }
        }
    }
}
