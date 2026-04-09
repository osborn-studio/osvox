import SwiftUI

struct SyncSettingsTab: View {

    @State private var repoURL = GitSyncEngine.repoURL
    @State private var localPath = GitSyncEngine.localPath
    @State private var isSyncing = false
    @State private var lastResult: GitSyncEngine.SyncResult?
    @State private var devices: [GitSyncEngine.DeviceInfo] = []

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            SettingsSectionHeader(
                label: "SYNC",
                title: L("跨设备同步", "Cross-Device Sync"),
                description: L(
                    "通过 GitHub 私有仓库在多台 Mac 之间增量同步聊天记录、Agent 配置和个人词典。每台设备只写入自己的目录，Git 仅传输变更文件。",
                    "Incrementally sync chat history, agents, and dictionary across Macs via a private GitHub repo. Each device writes only to its own folder. Git transports only changed files."
                )
            )

            // This device
            GroupBox {
                VStack(alignment: .leading, spacing: 6) {
                    Text(L("本机", "This Device")).font(.system(size: 12, weight: .semibold))
                    SettingsRow(label: L("设备名称", "Name"), value: DeviceIdentity.deviceName)
                    SettingsRow(label: L("目录名", "Folder"), value: DeviceIdentity.shortName)
                }
                .padding(4)
            }
            .padding(.bottom, 16)

            // Repo config
            GroupBox {
                VStack(alignment: .leading, spacing: 8) {
                    Text(L("仓库配置", "Repository")).font(.system(size: 12, weight: .semibold))
                    HStack {
                        Text("URL").font(.system(size: 11)).foregroundStyle(.secondary).frame(width: 60, alignment: .leading)
                        TextField("https://github.com/...", text: $repoURL)
                            .textFieldStyle(.roundedBorder)
                            .font(.system(size: 11, design: .monospaced))
                            .onChange(of: repoURL) { GitSyncEngine.repoURL = repoURL }
                    }
                    HStack {
                        Text(L("本地路径", "Local")).font(.system(size: 11)).foregroundStyle(.secondary).frame(width: 60, alignment: .leading)
                        Text(localPath)
                            .font(.system(size: 11, design: .monospaced))
                            .foregroundStyle(.secondary)
                            .lineLimit(1)
                    }
                }
                .padding(4)
            }
            .padding(.bottom, 16)

            // Sync scope
            GroupBox {
                VStack(alignment: .leading, spacing: 4) {
                    Text(L("同步范围", "Scope")).font(.system(size: 12, weight: .semibold))
                    scopeRow("bubble.left.and.bubble.right", L("聊天记录", "Chat History"), L("按天 JSONL 增量导出", "Daily JSONL incremental"))
                    scopeRow("person.2", L("Agent 配置", "Agents"), L("仅同步自建 Agent", "User-created only"))
                    scopeRow("textformat.abc", L("词典", "Dictionary"), L("片段替换 + 热词", "Snippets + hotwords"))
                }
                .padding(4)
            }
            .padding(.bottom, 16)

            // Connected devices
            if !devices.isEmpty {
                GroupBox {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(L("已连接设备", "Devices")).font(.system(size: 12, weight: .semibold))
                        ForEach(devices, id: \.deviceId) { d in
                            HStack {
                                Image(systemName: "desktopcomputer")
                                    .font(.system(size: 10))
                                    .foregroundStyle(d.isSelf ? .green : .secondary)
                                Text(d.name).font(.system(size: 11))
                                if d.isSelf {
                                    Text(L("(本机)", "(this)")).font(.system(size: 9)).foregroundStyle(.green)
                                }
                                Spacer()
                                Text("\(d.totalRecords) records").font(.system(size: 10, design: .monospaced)).foregroundStyle(.secondary)
                            }
                            .padding(.vertical, 1)
                        }
                    }
                    .padding(4)
                }
                .padding(.bottom, 16)
            }

            // Sync button
            HStack(spacing: 12) {
                Button {
                    guard !isSyncing else { return }
                    isSyncing = true
                    Task {
                        let result = await GitSyncEngine.shared.sync()
                        await MainActor.run {
                            lastResult = result
                            isSyncing = false
                            loadDevices()
                        }
                    }
                } label: {
                    HStack(spacing: 6) {
                        if isSyncing { ProgressView().controlSize(.mini) }
                        else { Image(systemName: "arrow.triangle.2.circlepath") }
                        Text(isSyncing ? L("同步中...", "Syncing...") : L("立即同步", "Sync Now"))
                    }
                }
                .controlSize(.large)
                .buttonStyle(.borderedProminent)
                .disabled(isSyncing)

                if let r = lastResult {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(r.summary)
                            .font(.system(size: 12))
                            .foregroundStyle(r.error == nil ? .green : .red)
                        if r.duration > 0 {
                            Text(String(format: "%.1fs", r.duration))
                                .font(.system(size: 10))
                                .foregroundStyle(.secondary)
                        }
                    }
                }
            }
        }
        .onAppear { loadDevices() }
    }

    private func scopeRow(_ icon: String, _ label: String, _ detail: String) -> some View {
        HStack(spacing: 6) {
            Image(systemName: "checkmark.circle.fill").font(.system(size: 10)).foregroundStyle(.green)
            Image(systemName: icon).font(.system(size: 10)).foregroundStyle(.secondary).frame(width: 14)
            Text(label).font(.system(size: 11))
            Spacer()
            Text(detail).font(.system(size: 10)).foregroundStyle(.secondary)
        }
        .padding(.vertical, 1)
    }

    private func loadDevices() {
        Task {
            let d = await GitSyncEngine.shared.listDevices()
            await MainActor.run { devices = d }
        }
    }
}
