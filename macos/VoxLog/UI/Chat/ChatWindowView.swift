import SwiftUI

struct ChatWindowView: View {

    @Environment(AppState.self) private var appState

    @State private var selectedAgent = "general"
    @State private var agents: [Agent] = Agent.defaults
    @State private var messageCounts: [String: Int] = [:]
    @State private var messages: [VoiceMessage] = []
    @State private var textInput = ""
    @State private var showAddAgent = false
    @State private var newAgentName = ""
    @State private var newAgentEmoji = "🤖"
    @State private var activeTasks: [VoxTask] = []
    @State private var agentMessages: [AgentChatMessage] = []
    @State private var engineMessageTimer: Timer?

    @Environment(EngineCoordinator.self) private var engine: EngineCoordinator?

    private let agentStore = AgentStore()
    private let historyStore = HistoryStore()
    private let taskStore = TaskStore()

    var body: some View {
        HStack(spacing: 0) {
            // Sidebar
            ChatSidebar(
                selectedAgent: $selectedAgent,
                agents: agents,
                messageCounts: messageCounts,
                onAddAgent: { showAddAgent = true },
                onDeleteAgent: { id in
                    Task {
                        await agentStore.deleteAgent(id: id)
                        await loadAgents()
                    }
                }
            )

            Divider()

            // Center: toolbar + notification + chat + input
            VStack(spacing: 0) {
                // Notification toast
                if let notification = engine?.eventHandler.latestNotification {
                    NotificationToast(notification: notification) {
                        engine?.eventHandler.latestNotification = nil
                    }
                    .padding(.top, 4)
                }
                // Toolbar
                HStack {
                    if let agent = agents.first(where: { $0.id == selectedAgent }) {
                        Text(agent.emoji)
                            .font(.system(size: 16))
                        Text(agent.name)
                            .font(.system(size: 14, weight: .semibold))
                    }
                    Spacer()
                    Text("\(messages.count) msgs")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                }
                .padding(.horizontal, 14)
                .padding(.vertical, 8)
                .background(Color(nsColor: .windowBackgroundColor))

                Divider()

                // Active tasks bar (if any for this agent)
                if !activeTasks.isEmpty {
                    taskBar
                }

                // Chat area (user messages + agent messages interleaved)
                ScrollView {
                    LazyVStack(spacing: 4) {
                        // User voice messages
                        ChatArea(
                            agent: selectedAgent,
                            messages: messages,
                            agents: agents,
                            onForward: { msg, targetAgent in
                                forwardMessage(msg, to: targetAgent)
                            },
                            onCreateTask: { msg, targetAgent in
                                createTask(from: msg, assignTo: targetAgent)
                            },
                            onRecall: { msg in
                                recallMessage(msg)
                            }
                        )

                        // Agent response messages from engine
                        ForEach(agentMessages) { msg in
                            let agentInfo = agents.first(where: { $0.id == msg.agentId })
                            AgentMessageBubble(
                                message: msg,
                                agentEmoji: agentInfo?.emoji ?? "🤖",
                                agentName: agentInfo?.name ?? msg.agentId
                            )
                        }

                        // Active task progress bars
                        if let engine = engine {
                            ForEach(Array(engine.eventHandler.taskProgress), id: \.key) { taskId, progress in
                                TaskProgressBar(progress: progress)
                                    .padding(.horizontal, 12)
                            }
                        }
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)

                Divider()

                // Input bar
                ChatInputBar(
                    textInput: $textInput,
                    selectedAgent: selectedAgent,
                    onSend: { text in
                        saveTextMessage(text)
                    }
                )
            }
            .frame(minWidth: 400)
        }
        .frame(minWidth: 600, minHeight: 400)
        .task {
            await loadData()
            startEngineMessagePolling()
        }
        .onReceive(NotificationCenter.default.publisher(for: NSWindow.willCloseNotification)) { _ in
            // Sync when chat window hides to background (red X button)
            // App stays alive in menu bar, so sync completes in background
            appState.performSync()
        }
        .onChange(of: selectedAgent) {
            Task {
                await loadMessages()
                await loadTasks()
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: .historyStoreDidChange)) { _ in
            Task {
                await loadMessages()
                await loadCounts()
            }
        }
        .sheet(isPresented: $showAddAgent) {
            addAgentSheet
        }
        .sheet(item: Binding(
            get: { engine?.eventHandler.pendingApprovals.first },
            set: { _ in }
        )) { approval in
            PermissionApprovalSheet(
                approval: approval,
                onApprove: {
                    engine?.eventHandler.resolveApproval(id: approval.id, approved: true)
                },
                onDeny: {
                    engine?.eventHandler.resolveApproval(id: approval.id, approved: false)
                }
            )
        }
    }

    // MARK: - Add Agent Sheet

    private var addAgentSheet: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("添加 Agent")
                .font(.system(size: 15, weight: .semibold))
            HStack(spacing: 8) {
                TextField("🤖", text: $newAgentEmoji)
                    .textFieldStyle(.roundedBorder)
                    .frame(width: 40)
                TextField("Agent 名称", text: $newAgentName)
                    .textFieldStyle(.roundedBorder)
                    .onSubmit { addAgent() }
            }
            HStack {
                Spacer()
                Button("取消") { showAddAgent = false }
                Button("添加") { addAgent() }
                    .buttonStyle(.borderedProminent)
                    .disabled(newAgentName.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .padding(20)
        .frame(width: 320)
    }

    private func addAgent() {
        let name = newAgentName.trimmingCharacters(in: .whitespaces)
        guard !name.isEmpty else { return }
        Task {
            let _ = await agentStore.createAgent(name: name, emoji: newAgentEmoji.isEmpty ? "🤖" : newAgentEmoji)
            await loadAgents()
            newAgentName = ""
            newAgentEmoji = "🤖"
            showAddAgent = false
        }
    }

    // MARK: - Data Loading

    private func loadData() async {
        await loadAgents()
        await loadMessages()
        await loadCounts()
        await loadTasks()
    }

    private func loadTasks() async {
        await taskStore.ensureLoaded()
        activeTasks = await taskStore.tasksForAgent(selectedAgent).filter { $0.isActive }
    }

    private func loadAgents() async {
        // Primary source: scan OSBORN workspace (~/.osborn/config/agents/)
        let scannedAgents = await WorkspaceScanner.shared.scanAgents()
        if !scannedAgents.isEmpty {
            agents = scannedAgents
            // Persist to AgentStore for offline use
            for agent in scannedAgents {
                // AgentStore will deduplicate
            }
        } else {
            // Fallback to local store
            agents = await agentStore.allAgents()
        }
    }

    private func loadCounts() async {
        messageCounts = await historyStore.agentCounts()
    }

    private func loadMessages() async {
        let records = await historyStore.fetchByAgent(selectedAgent, limit: 200).reversed()
        messages = records.map { record in
            VoiceMessage(
                id: record.id,
                text: record.finalText,
                rawText: record.rawText != record.finalText ? record.rawText : nil,
                agent: record.agent ?? selectedAgent,
                createdAt: record.createdAt,
                durationSeconds: record.durationSeconds,
                latencyMs: 0,
                asrProvider: record.asrProvider,
                isMe: true
            )
        }
    }

    // MARK: - Task Bar

    private var taskBar: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 6) {
                Image(systemName: "checklist")
                    .font(.system(size: 10))
                    .foregroundStyle(.secondary)

                ForEach(activeTasks) { task in
                    HStack(spacing: 4) {
                        Text(task.statusEmoji)
                            .font(.system(size: 10))
                        Text(task.title)
                            .font(.system(size: 10))
                            .lineLimit(1)
                    }
                    .padding(.horizontal, 8)
                    .padding(.vertical, 3)
                    .background(
                        RoundedRectangle(cornerRadius: 4)
                            .fill(Color(nsColor: .controlBackgroundColor))
                    )
                    .contextMenu {
                        Button("标记完成") {
                            Task { await taskStore.updateStatus(id: task.id, to: .completed); await loadTasks() }
                        }
                        Button("取消", role: .destructive) {
                            Task { await taskStore.updateStatus(id: task.id, to: .cancelled); await loadTasks() }
                        }
                    }
                }
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 4)
        }
        .background(Color(nsColor: .controlBackgroundColor).opacity(0.5))
    }

    // MARK: - Task Creation

    private func createTask(from msg: VoiceMessage, assignTo agentId: String) {
        Task {
            // Try intent recognition first
            if let intent = await IntentRecognizer.shared.parseIntent(
                message: msg.text, targetAgent: agentId
            ) {
                let task = await taskStore.createTask(
                    title: intent.title,
                    assignedTo: agentId,
                    description: intent.description,
                    priority: intent.priority,
                    sourceMessageId: msg.id,
                    sourceAgent: msg.agent
                )

                // Dispatch priority: Engine → OpenClaw → local only
                if let engine = engine, engine.state == .running {
                    // Try Vox Agents Engine first
                    let dispatched = await taskStore.dispatchToEngine(
                        task: task, enginePort: engine.port
                    )
                    if dispatched {
                        await taskStore.updateStatus(id: task.id, to: .running)
                    }
                } else if await OpenClawBridge.shared.isBound(agentId) {
                    // Fallback to OpenClaw
                    let dispatched = await OpenClawBridge.shared.dispatch(task: task)
                    if dispatched {
                        await taskStore.updateStatus(id: task.id, to: .running)
                    }
                }
            } else {
                // No command intent, just create a simple task
                let _ = await taskStore.createTask(
                    title: String(msg.text.prefix(50)),
                    assignedTo: agentId,
                    description: msg.text,
                    sourceMessageId: msg.id,
                    sourceAgent: msg.agent
                )
            }
            await loadTasks()
            NSLog("[VoxLog] Task created from message → %@", agentId)
        }
    }

    private func recallMessage(_ msg: VoiceMessage) {
        guard msg.canRecall else { return }
        Task {
            await historyStore.delete(id: msg.id)
            await loadMessages()
            await loadCounts()
            NSLog("[VoxLog] Message recalled: %@", msg.id)
        }
    }

    private func forwardMessage(_ msg: VoiceMessage, to targetAgent: String) {
        let record = HistoryRecord(
            id: UUID().uuidString,
            createdAt: Date(),
            durationSeconds: msg.durationSeconds,
            rawText: msg.text,
            processingMode: "forwarded",
            processedText: nil,
            finalText: msg.text,
            status: "completed",
            characterCount: msg.text.count,
            asrProvider: msg.asrProvider,
            agent: targetAgent
        )
        Task {
            await historyStore.insert(record)
            await loadCounts()
            // If we're viewing the target agent, refresh
            if selectedAgent == targetAgent {
                await loadMessages()
            }
        }
        NSLog("[VoxLog] Forwarded message to %@", targetAgent)
    }

    // MARK: - Engine Message Polling

    private func startEngineMessagePolling() {
        // Poll engine event handler for new agent messages every 200ms
        engineMessageTimer = Timer.scheduledTimer(withTimeInterval: 0.2, repeats: true) { _ in
            guard let engine = engine else { return }
            let newMessages = engine.eventHandler.consumeMessages()
            if !newMessages.isEmpty {
                // Filter to current agent
                let relevant = newMessages.filter { msg in
                    msg.agentId == selectedAgent || msg.taskId.isEmpty == false
                }
                agentMessages.append(contentsOf: relevant)

                // Also reload tasks to reflect status changes
                Task { await loadTasks() }
            }
        }
    }

    private func saveTextMessage(_ text: String) {
        let record = HistoryRecord(
            id: UUID().uuidString,
            createdAt: Date(),
            durationSeconds: 0,
            rawText: text,
            processingMode: nil,
            processedText: nil,
            finalText: text,
            status: "completed",
            characterCount: text.count,
            asrProvider: nil,
            agent: selectedAgent
        )
        Task {
            await historyStore.insert(record)
            await loadMessages()
            await loadCounts()

            // Send to engine orchestrator for intent classification + agent routing
            if let engine = engine, engine.state == .running {
                print("[VoxLog] Sending to orchestrator: agent=\(selectedAgent) port=\(engine.port) text=\(text.prefix(50))")
                await sendToOrchestrator(text: text, agentId: selectedAgent, port: engine.port)
            } else {
                print("[VoxLog] Engine not running (state=\(engine?.state.rawValue ?? "nil")), message saved locally only")
            }
        }
    }

    /// Send message to the Python engine orchestrator for intent-based routing.
    private func sendToOrchestrator(text: String, agentId: String, port: Int) async {
        guard let url = URL(string: "http://127.0.0.1:\(port)/v1/message") else { return }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 10

        let body: [String: Any] = [
            "text": text,
            "agent_id": agentId,
            "provider": "claude",
        ]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)

        do {
            let (data, _) = try await URLSession.shared.data(for: request)
            if let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let action = result["action"] as? String {
                print("[VoxLog] ✅ Orchestrator: \(text.prefix(30)) → \(action)")
                if let taskData = result["data"] as? [String: Any] {
                    print("[VoxLog]    Data: \(taskData)")
                }
                if let msg = result["message"] as? String {
                    print("[VoxLog]    Message: \(msg)")
                }
            } else {
                let responseStr = String(data: data, encoding: .utf8) ?? "nil"
                print("[VoxLog] ⚠️ Orchestrator response: \(responseStr.prefix(200))")
            }
        } catch {
            print("[VoxLog] ❌ Orchestrator request failed: \(error.localizedDescription)")
        }
    }
}
