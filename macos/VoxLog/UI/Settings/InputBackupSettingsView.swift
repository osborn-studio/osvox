import SwiftUI

struct InputBackupSettingsView: View {
    @Environment(AppState.self) private var appState
    @State private var endpoint = ""
    @State private var target = ""
    @State private var token = ""
    @State private var enabled = false
    @State private var result: String?

    var body: some View {
        GroupBox(L("飞书开发输入备份（预发布）", "Feishu input backup (preview)")) {
            VStack(alignment: .leading, spacing: TF.spacingSM) {
                Text(L("仅备份聊天窗口点击发送的最终文字。记录先保存到本机，再由企业服务投递飞书；不采集外部应用回复或语音草稿。", "Backs up final text submitted in this chat window. Saved locally, then sent through your enterprise service. Excludes external app replies and voice drafts."))
                    .font(.caption).foregroundStyle(.secondary)
                Toggle(L("启用备份", "Enable backup"), isOn: $enabled)
                TextField(L("企业备份服务 HTTPS 地址", "Enterprise backup HTTPS URL"), text: $endpoint)
                TextField(L("管理员配置的目标 ID", "Administrator configured target ID"), text: $target)
                SecureField(L("个人备份凭据（留空保留原凭据）", "Personal credential (blank keeps current)"), text: $token)
                Text(L("此处不是飞书 app secret 或扫码 token。飞书登录尚未接入，需管理员签发个人凭据；更换凭据时旧待同步项会保留，须人工核对迁移。", "Not a Feishu app secret or scan token. SSO is not connected yet; use an administrator-issued personal credential. Credential changes retain old pending items for manual reconciliation."))
                    .font(.caption).foregroundStyle(.secondary)
                HStack {
                    Button(L("保存", "Save")) { save() }
                    Button(L("立即重试", "Retry now")) {
                        Task {
                            if let configuration = appState.inputBackup.configuration {
                                await appState.inputBackup.flush(configuration: configuration)
                            }
                        }
                    }.disabled(appState.inputBackup.configuration == nil)
                }
                Text(result ?? appState.inputBackup.statusText).font(.caption)
                Text(L("本机待同步：", "Pending locally: ") + String(appState.inputBackup.pendingCount))
                    .font(.caption).monospacedDigit()
                if appState.inputBackup.pendingCount > appState.inputBackup.currentScopePendingCount {
                    Text(L("其中不匹配当前配置的记录：", "Records outside current configuration: ") + String(appState.inputBackup.pendingCount - appState.inputBackup.currentScopePendingCount))
                        .font(.caption).foregroundStyle(.secondary)
                }
                Text(L("队列满时会保留输入、暂停发送。可暂时关闭备份再发送；旧记录仍保留，管理员核对后再迁移。", "A full queue keeps the draft and stops submission. You may pause backup to send; old records remain for administrator reconciliation."))
                    .font(.caption).foregroundStyle(.secondary)
            }.padding(TF.spacingSM)
        }
        .onAppear {
            let config = appState.inputBackup.configuration
            enabled = config != nil
            endpoint = config?.endpoint.absoluteString ?? ""
            target = config?.targetID ?? ""
        }
    }

    private func save() {
        do {
            let configuration = enabled ? try InputBackupConfiguration(endpoint: endpoint, targetID: target) : nil
            if enabled {
                if !token.isEmpty {
                    try KeychainService.save(key: InputBackupClient.credentialKey, value: token)
                    token = ""
                }
                guard KeychainService.load(key: InputBackupClient.credentialKey)?.isEmpty == false else {
                    throw InputBackupError.credential
                }
            }
            try appState.inputBackup.configure(configuration)
            result = nil
        } catch { result = error.localizedDescription }
    }
}
