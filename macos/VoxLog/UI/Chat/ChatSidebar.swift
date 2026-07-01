import SwiftUI

struct ChatSidebar: View {

    @Environment(\.openWindow) private var openWindow
    @Environment(AppState.self) private var appState
    @Binding var selectedAgent: String
    let agents: [Agent]
    let messageCounts: [String: Int]
    var onCollapse: () -> Void = {}
    var onAddAgent: () -> Void = {}
    var onDeleteAgent: (String) -> Void = { _ in }

    var body: some View {
        VStack(spacing: 0) {
            // Gilbert identity
            HStack(spacing: 8) {
                Image(systemName: "person.crop.circle")
                    .font(.system(size: 17))
                    .foregroundStyle(TF.accent)
                VStack(alignment: .leading, spacing: 1) {
                    Text(OwnerIdentity.displayName)
                        .font(.system(size: 14, weight: .semibold))
                    Text(L("本地团队", "Local team"))
                        .font(.system(size: 12))
                        .foregroundStyle(.secondary)
                }
                Spacer()

                Button {
                    onCollapse()
                } label: {
                    Image(systemName: "sidebar.left")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .help(L("收起侧边栏", "Collapse sidebar"))

                Button {
                    // Refresh agents from workspace
                    Task {
                        let scanned = await WorkspaceScanner.shared.scanAgents()
                        NSLog("[VoxLog] Refreshed: %d agents from workspace", scanned.count)
                    }
                } label: {
                    Image(systemName: "arrow.clockwise")
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .help(L("从 ~/.osborn/ 刷新 Agent", "Refresh agents from ~/.osborn/"))
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
            .background(Color(nsColor: .controlBackgroundColor).opacity(0.5))

            Divider()

            // Agent list
            ScrollView {
                VStack(spacing: 1) {
                    sectionLabel(L("Agents", "Agents"))
                    ForEach(topLevel, id: \.id) { agent in
                        agentRow(agent)

                        // Sub-agents
                        ForEach(children(of: agent.id), id: \.id) { sub in
                            agentRow(sub, indent: true)
                        }
                    }
                }
                .padding(.vertical, 4)
            }

            Spacer()

            Divider()

            // Sync result toast
            if let text = appState.lastSyncSummary {
                Text(text)
                    .font(.system(size: 11))
                    .foregroundStyle(.secondary)
                    .lineLimit(1)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 3)
                    .transition(.opacity)
            }

            // Footer
            HStack(spacing: 12) {
                Button {
                    openWindow(id: "settings")
                    NSApp.activate(ignoringOtherApps: true)
                } label: {
                    Text("⚙️").font(.system(size: 13))
                }
                .buttonStyle(.plain)
                .help(L("设置", "Settings"))

                Button {
                    openWindow(id: "settings")
                    NSApp.activate(ignoringOtherApps: true)
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                        NotificationCenter.default.post(name: .navigateToVocabulary, object: nil)
                    }
                } label: {
                    Text("📖").font(.system(size: 13))
                }
                .buttonStyle(.plain)
                .help(L("词典管理", "Vocabulary"))

                Button {
                    appState.performSync()
                } label: {
                    if appState.isSyncing {
                        ProgressView().controlSize(.mini).frame(width: 13, height: 13)
                    } else {
                        Image(systemName: "arrow.triangle.2.circlepath")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                    }
                }
                .buttonStyle(.plain)
                .disabled(appState.isSyncing)
                .help(L("同步（Notion 优先，未启用时使用 Git）", "Sync (Notion first, Git when disabled)"))

                Button {
                    openWindow(id: "settings")
                    NSApp.activate(ignoringOtherApps: true)
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                        NotificationCenter.default.post(name: .navigateToAbout, object: nil)
                    }
                    Task {
                        await UpdateChecker.shared.checkNow(appState: appState)
                    }
                } label: {
                    ZStack(alignment: .topTrailing) {
                        Image(systemName: "arrow.down.circle")
                            .font(.system(size: 13, weight: .medium))
                            .foregroundStyle(appState.hasUnseenUpdate || !appState.availableUpdates.isEmpty ? Color.accentColor : .secondary)
                            .frame(width: 16, height: 16)
                        if appState.hasUnseenUpdate || !appState.availableUpdates.isEmpty {
                            Circle()
                                .fill(.red)
                                .frame(width: 6, height: 6)
                                .offset(x: 2, y: -2)
                        }
                    }
                }
                .buttonStyle(.plain)
                .help(L("在线更新", "Online update"))

                Spacer()
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 8)
        }
        .frame(
            minWidth: ChatLayoutMetrics.leftSidebarMinWidth,
            idealWidth: ChatLayoutMetrics.leftSidebarExpandedWidth,
            maxWidth: 360
        )
        .background(TF.surface)
    }

    // MARK: - Helpers

    private var topLevel: [Agent] {
        agents.filter { $0.parentId == nil && !$0.isArchived }
    }

    private func children(of parentId: String) -> [Agent] {
        agents.filter { $0.parentId == parentId }
    }

    private func agentRow(_ agent: Agent, indent: Bool = false) -> some View {
        let isSelected = selectedAgent == agent.id
        let count = messageCounts[agent.id] ?? 0

        return HStack(spacing: 8) {
            Text(agent.emoji)
                .font(.system(size: indent ? 13 : 16))

            VStack(alignment: .leading, spacing: 1) {
                Text(agent.name)
                    .font(.system(size: 14, weight: isSelected ? .semibold : .regular))
                    .foregroundStyle(isSelected ? .white : .primary)

                if count > 0 {
                    Text(L("\(count) 条消息", "\(count) msgs"))
                        .font(.system(size: 11))
                        .foregroundStyle(isSelected ? .white.opacity(0.7) : .secondary)
                }
            }

            Spacer()

            if agent.bindingStatus == .bound {
                Text("🔗")
                    .font(.system(size: 12))
            }
        }
        .padding(.horizontal, indent ? 22 : 10)
        .padding(.vertical, 5)
        .background(
            RoundedRectangle(cornerRadius: 6)
                .fill(isSelected ? Color.accentColor : .clear)
        )
        .padding(.horizontal, 4)
        .contentShape(Rectangle())
        .onTapGesture { selectedAgent = agent.id }
        .contextMenu {
            if agent.agentType == .userCreated {
                Button(L("删除 \(agent.name)", "Delete \(agent.name)"), role: .destructive) {
                    onDeleteAgent(agent.id)
                }
            }
        }
    }

    private func sectionLabel(_ text: String) -> some View {
        Text(text.uppercased())
            .font(.system(size: 11, weight: .semibold))
            .foregroundStyle(.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 14)
            .padding(.top, 8)
            .padding(.bottom, 4)
    }
}
