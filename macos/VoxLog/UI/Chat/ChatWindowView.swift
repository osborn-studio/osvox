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
    @State private var isLeftSidebarCollapsed = false
    @State private var isInspectorCollapsed = false

    @Environment(EngineCoordinator.self) private var engine: EngineCoordinator?
    @Environment(\.openWindow) private var openWindow

    private let agentStore = AgentStore()
    private let historyStore = HistoryStore()
    private let taskStore = TaskStore()

    var body: some View {
        VStack(spacing: 0) {
            workspaceHeader

            Divider()

            HSplitView {
                leftColumn
                conversationPane
                rightColumn
            }
        }
        .frame(minWidth: 720, minHeight: 620)
        .background(TF.appBackground)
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

    // MARK: - Layout

    private var currentAgent: Agent? {
        agents.first(where: { $0.id == selectedAgent })
    }

    private var workspaceHeader: some View {
        HStack(spacing: 12) {
            sidebarToggleButton(
                systemImage: "sidebar.left",
                isActive: !isLeftSidebarCollapsed,
                help: isLeftSidebarCollapsed ? L("展开左侧栏", "Expand left sidebar") : L("收起左侧栏", "Collapse left sidebar")
            ) {
                withAnimation(.easeInOut(duration: 0.16)) {
                    isLeftSidebarCollapsed.toggle()
                }
            }

            VStack(alignment: .leading, spacing: 2) {
                Text("Vox Agent")
                    .font(.system(size: 18, weight: .bold))
                Text("\(LoginSession.load().activeOrgName) · \(L("单团队工作区", "Single-team workspace"))")
                    .font(.system(size: 11))
                    .foregroundStyle(.secondary)
            }

            Spacer()

            statusPill(
                title: engine?.state == .running ? L("引擎在线", "Engine online") : L("引擎准备中", "Engine pending"),
                systemImage: engine?.state == .running ? "bolt.fill" : "bolt.slash",
                color: engine?.state == .running ? TF.success : TF.amber
            )
            statusPill(title: L("历史已保留", "History kept"), systemImage: "archivebox.fill", color: TF.accent)
            LanguageSwitcher(compact: true)

            sidebarToggleButton(
                systemImage: "sidebar.right",
                isActive: !isInspectorCollapsed,
                help: isInspectorCollapsed ? L("展开右侧栏", "Expand right sidebar") : L("收起右侧栏", "Collapse right sidebar")
            ) {
                withAnimation(.easeInOut(duration: 0.16)) {
                    isInspectorCollapsed.toggle()
                }
            }
        }
        .padding(.horizontal, 18)
        .padding(.vertical, 12)
        .background(TF.surface)
    }

    private func sidebarToggleButton(systemImage: String, isActive: Bool, help: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: systemImage)
                .font(.system(size: 15, weight: .semibold))
                .foregroundStyle(isActive ? TF.accent : TF.settingsTextSecondary)
                .frame(
                    width: ChatLayoutMetrics.sidebarToggleButtonSize,
                    height: ChatLayoutMetrics.sidebarToggleButtonSize
                )
                .background(
                    RoundedRectangle(cornerRadius: 8)
                        .fill(isActive ? TF.accent.opacity(0.12) : TF.settingsCardAlt)
                )
        }
        .buttonStyle(.plain)
        .help(help)
    }

    private var leftColumn: some View {
        Group {
            if isLeftSidebarCollapsed {
                collapsedLeftSidebar
            } else {
                ChatSidebar(
                    selectedAgent: $selectedAgent,
                    agents: agents,
                    messageCounts: messageCounts,
                    onCollapse: { withAnimation(.easeInOut(duration: 0.16)) { isLeftSidebarCollapsed = true } },
                    onAddAgent: { showAddAgent = true },
                    onDeleteAgent: { id in
                        Task {
                            await agentStore.deleteAgent(id: id)
                            await loadAgents()
                        }
                    }
                )
            }
        }
        .frame(
            minWidth: isLeftSidebarCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : 196,
            idealWidth: isLeftSidebarCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : ChatLayoutMetrics.leftSidebarExpandedWidth,
            maxWidth: isLeftSidebarCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : 360
        )
    }

    private var rightColumn: some View {
        Group {
            if isInspectorCollapsed {
                collapsedInspector
            } else {
                inspectorPane
            }
        }
        .frame(
            minWidth: isInspectorCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : 220,
            idealWidth: isInspectorCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : ChatLayoutMetrics.inspectorExpandedWidth,
            maxWidth: isInspectorCollapsed ? ChatLayoutMetrics.collapsedSidebarWidth : 420
        )
    }

    private var collapsedLeftSidebar: some View {
        VStack(spacing: 12) {
            Button {
                withAnimation(.easeInOut(duration: 0.16)) { isLeftSidebarCollapsed = false }
            } label: {
                Image(systemName: "sidebar.left")
                    .font(.system(size: 17, weight: .medium))
            }
            .buttonStyle(.plain)
            .help(L("展开侧边栏", "Expand sidebar"))

            Divider()

            ScrollView {
                VStack(spacing: 8) {
                    ForEach(agents.filter { $0.parentId == nil && !$0.isArchived }, id: \.id) { agent in
                        Button {
                            selectedAgent = agent.id
                        } label: {
                            Text(agent.emoji)
                                .font(.system(size: 18))
                                .frame(width: 32, height: 32)
                                .background(
                                    RoundedRectangle(cornerRadius: 8)
                                        .fill(selectedAgent == agent.id ? Color.accentColor.opacity(0.22) : .clear)
                                )
                        }
                        .buttonStyle(.plain)
                        .help(agent.name)
                    }
                }
                .padding(.vertical, 8)
            }

            Spacer()

            Button {
                openWindow(id: "settings")
                NSApp.activate(ignoringOtherApps: true)
            } label: {
                Image(systemName: "gearshape")
                    .font(.system(size: 16))
            }
            .buttonStyle(.plain)
            .help(L("设置", "Settings"))
        }
        .padding(.vertical, 12)
        .frame(maxHeight: .infinity)
        .background(TF.surface)
    }

    private var collapsedInspector: some View {
        VStack(spacing: 12) {
            Button {
                withAnimation(.easeInOut(duration: 0.16)) { isInspectorCollapsed = false }
            } label: {
                Image(systemName: "sidebar.right")
                    .font(.system(size: 17, weight: .medium))
            }
            .buttonStyle(.plain)
            .help(L("展开检查器", "Expand inspector"))

            Divider()

            Image(systemName: engine?.state == .running ? "bolt.fill" : "bolt.slash")
                .font(.system(size: 16))
                .foregroundStyle(engine?.state == .running ? TF.success : TF.amber)
                .help(engine?.state.rawValue ?? "offline")

            Text("\(activeTasks.count)")
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(.secondary)
                .help(L("活跃任务", "Active tasks"))

            Spacer()
        }
        .padding(.vertical, 12)
        .frame(maxHeight: .infinity)
        .background(TF.surface)
    }

    private var conversationPane: some View {
        VStack(spacing: 0) {
            if let notification = engine?.eventHandler.latestNotification {
                NotificationToast(notification: notification) {
                    engine?.eventHandler.latestNotification = nil
                }
                .padding(.top, 4)
            }

            HStack(spacing: 8) {
                Text(currentAgent?.emoji ?? "🤖")
                    .font(.system(size: 19))
                VStack(alignment: .leading, spacing: 1) {
                    Text(currentAgent?.name ?? selectedAgent)
                        .font(.system(size: 16, weight: .semibold))
                    Text(L("\(messages.count) 条上下文消息", "\(messages.count) context messages"))
                        .font(.system(size: 12))
                        .foregroundStyle(.secondary)
                }
                Spacer()
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .background(TF.surface)

            Divider()

            if !activeTasks.isEmpty {
                taskBar
            }

            ScrollView {
                LazyVStack(spacing: 4) {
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

                    ForEach(agentMessages) { msg in
                        let agentInfo = agents.first(where: { $0.id == msg.agentId })
                        AgentMessageBubble(
                            message: msg,
                            agentEmoji: agentInfo?.emoji ?? "🤖",
                            agentName: agentInfo?.name ?? msg.agentId
                        )
                    }

                    if let engine = engine {
                        ForEach(Array(engine.eventHandler.taskProgress), id: \.key) { _, progress in
                            TaskProgressBar(progress: progress)
                                .padding(.horizontal, 12)
                        }
                    }
                }
                .padding(.vertical, 8)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)

            Divider()

            ChatInputBar(
                textInput: $textInput,
                selectedAgent: selectedAgent,
                onSend: { text in
                    saveTextMessage(text)
                }
            )
            .background(TF.surface)
        }
        .frame(minWidth: ChatLayoutMetrics.conversationMinWidth, maxWidth: .infinity)
    }

    private var inspectorPane: some View {
        VStack(alignment: .leading, spacing: 16) {
            inspectorSection(title: L("当前状态", "Current status")) {
                metricRow(L("Agent", "Agent"), currentAgent?.name ?? selectedAgent)
                metricRow(L("消息", "Messages"), "\(messages.count)")
                metricRow(L("活跃任务", "Active tasks"), "\(activeTasks.count)")
                metricRow(L("引擎", "Engine"), engine?.state.rawValue ?? "offline")
            }

            inspectorSection(title: L("协作视图", "Collaboration")) {
                Label(L("团队可见的工作上下文会保留来源", "Team-visible work context keeps citations"), systemImage: "person.2.fill")
                Label(L("私密内容和密钥不进入共享摘要", "Private content and secrets stay out of shared summaries"), systemImage: "lock.fill")
                Label(L("本地历史数据库路径不变", "Local history database path is unchanged"), systemImage: "externaldrive.fill")
            }

            inspectorSection(title: L("今日任务", "Today")) {
                if activeTasks.isEmpty {
                    Text(L("当前 Agent 没有活跃任务", "No active tasks for this agent"))
                        .font(.system(size: 12))
                        .foregroundStyle(.secondary)
                } else {
                    ForEach(activeTasks.prefix(5)) { task in
                        HStack(spacing: 6) {
                            Text(task.statusEmoji)
                            Text(task.title)
                                .lineLimit(2)
                            Spacer()
                        }
                        .font(.system(size: 12))
                    }
                }
            }

            Spacer()
        }
        .padding(16)
        .frame(minWidth: 220, idealWidth: ChatLayoutMetrics.inspectorExpandedWidth, maxWidth: 420)
        .background(TF.surface)
    }

    private func statusPill(title: String, systemImage: String, color: Color) -> some View {
        Label(title, systemImage: systemImage)
            .font(.system(size: 11, weight: .medium))
            .foregroundStyle(color)
            .padding(.horizontal, 9)
            .padding(.vertical, 5)
            .background(Capsule().fill(color.opacity(0.12)))
    }

    private func inspectorSection<Content: View>(title: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(title)
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(.secondary)
            content()
                .font(.system(size: 13))
        }
    }

    private func metricRow(_ label: String, _ value: String) -> some View {
        HStack {
            Text(label)
                .foregroundStyle(.secondary)
            Spacer()
            Text(value)
                .fontWeight(.medium)
        }
        .font(.system(size: 13))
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
                    .font(.system(size: 12))
                    .foregroundStyle(.secondary)

                ForEach(activeTasks) { task in
                    HStack(spacing: 4) {
                        Text(task.statusEmoji)
                            .font(.system(size: 12))
                        Text(task.title)
                            .font(.system(size: 12))
                            .lineLimit(1)
                    }
                    .padding(.horizontal, 8)
                    .padding(.vertical, 3)
                    .background(
                        RoundedRectangle(cornerRadius: 4)
                            .fill(Color(nsColor: .controlBackgroundColor))
                    )
                    .contextMenu {
                        Button(L("标记完成", "Mark done")) {
                            Task { await taskStore.updateStatus(id: task.id, to: .completed); await loadTasks() }
                        }
                        Button(L("取消", "Cancel"), role: .destructive) {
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
