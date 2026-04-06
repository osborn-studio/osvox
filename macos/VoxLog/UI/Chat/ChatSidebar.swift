import SwiftUI

struct ChatSidebar: View {

    @Environment(\.openWindow) private var openWindow
    @Binding var selectedAgent: String
    let agents: [Agent]
    let messageCounts: [String: Int]
    var onAddAgent: () -> Void = {}
    var onDeleteAgent: (String) -> Void = { _ in }

    var body: some View {
        VStack(spacing: 0) {
            // Gilbert identity
            HStack(spacing: 8) {
                Text("👤")
                    .font(.system(size: 18))
                Text(OwnerIdentity.displayName)
                    .font(.system(size: 13, weight: .semibold))
                Spacer()

                Button {
                    // Refresh agents from workspace
                    Task {
                        let scanned = await WorkspaceScanner.shared.scanAgents()
                        NSLog("[VoxLog] Refreshed: %d agents from workspace", scanned.count)
                    }
                } label: {
                    Image(systemName: "arrow.clockwise")
                        .font(.system(size: 10, weight: .medium))
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .help("从 ~/.osborn/ 刷新 Agent")
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
            .background(Color(nsColor: .controlBackgroundColor).opacity(0.5))

            Divider()

            // Agent list
            ScrollView {
                VStack(spacing: 1) {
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

            // Footer — mirrors old VoxLog sidebar footer
            HStack(spacing: 12) {
                Button {
                    openWindow(id: "settings")
                    NSApp.activate(ignoringOtherApps: true)
                } label: {
                    Text("⚙️").font(.system(size: 13))
                }
                .buttonStyle(.plain)
                .help("设置")

                Button {
                    // Open settings window on Vocabulary tab
                    openWindow(id: "settings")
                    NSApp.activate(ignoringOtherApps: true)
                    // Navigate to vocabulary tab
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
                        NotificationCenter.default.post(name: .navigateToVocabulary, object: nil)
                    }
                } label: {
                    Text("📖").font(.system(size: 13))
                }
                .buttonStyle(.plain)
                .help("词典管理")

                Button {
                    Task {
                        let count = await ObsidianSync.shared.syncRecent(days: 7)
                        await ObsidianSync.shared.syncSharedData()
                        NSLog("[VoxLog] Obsidian sync: %d files + cross-machine data", count)
                    }
                } label: {
                    Text("🔄").font(.system(size: 13))
                }
                .buttonStyle(.plain)
                .help("同步到 Obsidian + 跨机器数据同步")

                Spacer()
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 8)
        }
        .frame(width: 200)
        .background(Color(nsColor: .windowBackgroundColor))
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
                    .font(.system(size: 12, weight: isSelected ? .semibold : .regular))
                    .foregroundStyle(isSelected ? .white : .primary)

                if count > 0 {
                    Text("\(count) msgs")
                        .font(.system(size: 9))
                        .foregroundStyle(isSelected ? .white.opacity(0.7) : .secondary)
                }
            }

            Spacer()

            if agent.bindingStatus == .bound {
                Text("🔗")
                    .font(.system(size: 10))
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
                Button("删除 \(agent.name)", role: .destructive) {
                    onDeleteAgent(agent.id)
                }
            }
        }
    }
}
