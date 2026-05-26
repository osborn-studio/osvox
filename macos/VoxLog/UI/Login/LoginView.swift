import SwiftUI

struct LoginView: View {

    @Environment(AppState.self) private var appState
    @Environment(\.openWindow) private var openWindow
    @Environment(\.dismissWindow) private var dismissWindow
    @AppStorage("tf_language") private var language = AppLanguage.systemDefault

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text("Vox Agent")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(.secondary)
                Spacer()
                LanguageSwitcher()
            }
            .padding(.horizontal, 28)
            .padding(.top, 22)

            Spacer(minLength: 24)

            VStack(spacing: 18) {
                ZStack {
                    RoundedRectangle(cornerRadius: 18)
                        .fill(TF.surfaceRaised)
                        .frame(width: 82, height: 82)
                    Image(systemName: "person.2.wave.2.fill")
                        .font(.system(size: 34, weight: .semibold))
                        .foregroundStyle(TF.accent)
                }

                VStack(spacing: 8) {
                    Text(L("进入你的团队工作空间", "Enter your team workspace"))
                        .font(.system(size: 25, weight: .bold))
                    Text(L(
                        "继续使用本地单团队模式。聊天记录、API 凭据、Agent 和所有配置都会保留在原位置。",
                        "Continue with local single-team mode. Chat history, API credentials, agents, and settings stay exactly where they are."
                    ))
                    .font(.system(size: 13))
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .lineSpacing(3)
                    .frame(maxWidth: 430)
                }

                VStack(spacing: 10) {
                    Button {
                        continueLocalTeam()
                    } label: {
                        HStack(spacing: 8) {
                            Image(systemName: "building.2.crop.circle")
                            Text(L("继续到 Vox Agent", "Continue to Vox Agent"))
                        }
                        .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(TF.accent)
                    .controlSize(.large)

                    Button {
                        openWindow(id: "setup")
                        NSApp.activate(ignoringOtherApps: true)
                    } label: {
                        Text(L("打开设置向导", "Open setup wizard"))
                    }
                    .buttonStyle(.plain)
                    .foregroundStyle(.secondary)
                }
                .frame(width: 300)
            }

            Spacer(minLength: 24)

            HStack(spacing: 10) {
                Label(L("本地优先", "Local first"), systemImage: "internaldrive")
                Label(L("保留历史", "History kept"), systemImage: "clock.arrow.circlepath")
                Label(L("密钥不迁移", "Keys stay put"), systemImage: "key.fill")
            }
            .font(.system(size: 11))
            .foregroundStyle(.secondary)
            .padding(.bottom, 24)
        }
        .frame(width: 620, height: 440)
        .background(TF.appBackground)
        .id(language)
    }

    private func continueLocalTeam() {
        LoginSession.completeLocalTeamLogin()
        if appState.hasCompletedSetup {
            openWindow(id: "chat")
        } else {
            openWindow(id: "setup")
        }
        dismissWindow(id: "login")
        NSApp.activate(ignoringOtherApps: true)
    }
}
