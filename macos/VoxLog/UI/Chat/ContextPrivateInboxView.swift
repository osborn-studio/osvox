import SwiftUI

struct ContextPrivateInboxView: View {
    let store: ContextPrivateDraftStore
    let scope: () throws -> String
    let request: ContextPrivateInbox.Request
    @Environment(\.scenePhase) private var scenePhase
    @State private var inbox = ContextPrivateInbox()
    @State private var expanded = false
    @State private var withdrawalReview = false
    @State private var discardReview = false

    var body: some View {
        DisclosureGroup(L("私人 Context 收件箱", "Private Context inbox"), isExpanded: $expanded) {
            ScrollView {
                VStack(alignment: .leading, spacing: TF.spacingSM) {
                    Text(L("仅本人可见，不投递飞书。来源核对失败会隐藏未提交编辑，可同身份复核后恢复。服务端需管理员单独启用；当前复用已配置的团队服务与登录凭据。显示最近七天的创建记录，个人陈述不证明代码成果。", "Visible only to you, never delivered to Feishu. Failed source checks hide unsaved edits; same-identity revalidation can restore them. Requires separate server activation; uses your configured team service and credential. Shows records created in the last seven days; statements do not prove code outcomes."))
                        .font(.caption).foregroundStyle(.secondary)
                    Text(L("未保存输入、未确认请求和草稿仅保留在页面内存，离开前台清空可见文字。只有显式保存的草稿加密保留；重新读取会替换当前编辑。", "Unsaved input, unconfirmed requests and drafts remain in page memory; leaving foreground clears visible text. Only explicitly saved drafts persist encrypted. Reload replaces the current editor."))
                        .font(.caption).foregroundStyle(.secondary)
                    TextField(L("正文搜索（不放入网址）", "Text search (never in URL)"), text: Binding(get: { inbox.query }, set: { inbox.setQuery($0) })).id(inbox.inputEditorEpoch).disabled(inbox.busy || inbox.hasDraft)
                    if inbox.queryLimit { Text(L("搜索超过128字元，此次修改未应用。", "Search exceeds128 scalar values; edit rejected.")) }
                    Picker(L("筛选标签", "Filter tag"), selection: $inbox.filterTag) {
                        Text(L("全部", "All")).tag("")
                        ForEach(ContextPrivateSource.allowedTags, id: \.self) { Text(verbatim: $0).tag($0) }
                    }.disabled(inbox.busy || inbox.hasDraft)
                    HStack {
                        Button(L("重新读取并清空草稿", "Reload and clear draft")) {
                            withdrawalReview = false
                            Task { await inbox.load(request: request, scope: scope) }
                        }.disabled(inbox.busy)
                        if inbox.hasMore && inbox.pages < 5 {
                            Button(L("读取下一页", "Read next page")) { Task { await inbox.load(more: true, request: request, scope: scope) } }
                                .disabled(inbox.busy || inbox.hasDraft || inbox.searchChanged)
                        }
                    }
                    if inbox.searchChanged { Text(L("搜索条件已改变，重新读取以应用。", "Search changed; reload to apply.")) }
                    if inbox.hasUnsubmittedRecovery {
                        Text(L("未提交编辑暂存在此页面内存，保存已暂停；同身份重新核对原来源后可恢复。来源改版、撤回或撤权时不能恢复到旧修订。关闭此页仍会丢失暂存。", "Unsaved edits remain hidden in this page's memory; saving is paused. Restore only after same-identity source revalidation; revised, withdrawn or revoked sources cannot restore the old revision. Closing loses this recovery."))
                        Button(L("重新核对并恢复未提交编辑", "Revalidate and restore unsaved edits")) {
                            Task { await inbox.recoverUnsubmitted(request: request, scope: scope) }
                        }.disabled(inbox.busy || inbox.writeInFlight || inbox.writeUncertain)
                    }
                    if inbox.writeInFlight { Text(L("写请求尚在处理，暂不能重试或新建。", "Write still in flight; retry and new writes are paused.")) }
                    if inbox.busy { Text(L("正在核对私人来源…", "Checking private sources…")) }
                    if inbox.failed {
                        Text(L("请求失败或服务未启用；来源核对失败会使来源与草稿失效。未提交编辑恢复及未确认写入请按页面提示处理。", "Request failed or service disabled; failed source checks invalidate sources and drafts. Follow the recovery and unconfirmed-write notices for your local edits."))
                    }
                    if inbox.writeUncertain {
                        Text(L("写入结果未确认，未自动重试。重新读取不能确认写入结果；可用原编号显式重试，修订冲突需核对；历史仍保留。", "Write outcome unconfirmed; no automatic retry. Reload cannot confirm the write. Explicit retry uses the original identifier; revision conflicts need review. History remains."))
                    }
                    if inbox.writeUncertain {
                        Button(L("用原编号和原文重试未确认请求", "Retry unconfirmed request with original ID and text")) {
                            Task { await inbox.retryUncertain(request: request, scope: scope) }
                        }.disabled(inbox.busy || inbox.writeInFlight)
                    }
                    if inbox.writeUncertain {
                        Button(L("核对丢弃未确认请求", "Review discarding unconfirmed request")) { discardReview = true }.disabled(inbox.busy)
                        if discardReview {
                            Text(L("丢弃只清除本机请求编号与原文，服务器可能已保存；再次新建可能重复。不会撤回服务器记录。", "Discard removes only this local request ID/text; it may already be saved on the server and creating it again may duplicate it. Server records are not withdrawn."))
                            Button(L("确认丢弃本机未确认请求", "Confirm discarding local unconfirmed request")) { inbox.discardUncertain(); discardReview = false }
                                .disabled(inbox.busy)
                        }
                    }
                    Text(L("已加载", "Loaded") + ": \(inbox.sources.count) · \(inbox.pages)/5")
                        .font(.caption).monospacedDigit()
                    if inbox.hasMore || inbox.omitted { Text(L("有未加载或被排除的来源，不能视为完整记录。", "Unloaded or excluded sources remain; this is not a complete record.")) }
                    ForEach(inbox.sources) { source in
                        VStack(alignment: .leading, spacing: TF.spacingXS) {
                            Text(verbatim: source.createdAt + " · revision \(source.revision)").font(.caption).monospacedDigit()
                            Text(verbatim: (source.tags ?? []).joined(separator: ", ") + " · " + (source.repositoryId ?? "unassigned")).font(.caption)
                            Text(verbatim: source.text ?? "")
                            Button(L("替换当前编辑为此来源", "Replace editor with this source")) { inbox.select(source); withdrawalReview = false }
                                .disabled(inbox.busy || inbox.writeUncertain)
                        }.accessibilityElement(children: .contain)
                        Divider()
                    }
                    HStack {
                        Text(inbox.editing == nil ? L("新增私人输入（未归属项目）", "New private input (unassigned project)") : L("编辑已选来源（保留项目）", "Edit selected source (preserve project)"))
                        Button(L("改为新输入（丢弃本机编辑与暂存）", "Start new input (discard local editor and recovery)")) { inbox.newInput(); withdrawalReview = false }
                            .disabled(inbox.busy || inbox.writeUncertain)
                    }
                    TextEditor(text: Binding(get: { inbox.input }, set: { inbox.setInput($0) })).id(inbox.inputEditorEpoch)
                        .frame(height: ChatLayoutMetrics.privateInputEditorHeight)
                        .accessibilityLabel(L("私人输入原文", "Private input text"))
                        .disabled(inbox.busy || inbox.writeUncertain)
                    if inbox.inputLimit { Text(L("输入超过8192字元，此次编辑未应用，原文字保留。", "Input exceeds8192 scalar values; edit was rejected and prior text retained.")) }
                    Picker(L("标签（其他现有标签保持不变，改选将替换）", "Tag (unchanged selection preserves existing tags; changing replaces them)"), selection: $inbox.inputTag) {
                        Text(L("无标签", "No tag")).tag("")
                        ForEach(ContextPrivateSource.allowedTags, id: \.self) { Text(verbatim: $0).tag($0) }
                    }.disabled(inbox.busy || inbox.writeUncertain)
                    Button(inbox.editing == nil ? L("保存私人输入", "Save private input") : L("保存新修订", "Save new revision")) {
                        withdrawalReview = false
                        Task { await inbox.mutate(request: request, scope: scope) }
                    }.disabled(inbox.busy || inbox.writeUncertain || inbox.hasUnsubmittedRecovery || !ContextPrivateSource.validText(inbox.input))
                    if let editing = inbox.withdrawalReference {
                        if inbox.withdrawalOutsideLoadedPage {
                            Text(L("撤回对象来自此前选择，不代表仍在当前筛选/授权列表中；仅以显示的原编号及修订提交，版本变化会拒绝。", "Withdrawal uses a previous selection, not proof of presence in current filters/permissions. Only the shown original ID/revision is submitted; version changes are rejected."))
                        }
                        Button(L("核对撤回范围", "Review withdrawal scope")) { withdrawalReview = true }.disabled(inbox.busy)
                        if withdrawalReview {
                            Text(verbatim: L("只撤回当前本人来源，不删除历史及备份：", "Withdraw only this own source; history and backups remain: ") + editing.id + " · revision \(editing.revision)")
                            Button(L("确认撤回此来源", "Confirm withdrawal of this source")) {
                                withdrawalReview = false
                                Task { await inbox.mutate(withdraw: true, request: request, scope: scope) }
                            }.disabled(inbox.busy || inbox.writeUncertain)
                        }
                    }
                    Divider()
                    Text(L("加密本机草稿：每个账号/企业/服务范围保留最近一份，仅手动保存。离线载入不显示正文、不上传；须联网核验引用后恢复。", "Encrypted local draft: latest one per account/org/service scope, explicit saves only. Offline staging hides text and never uploads; online reference validation is required to restore."))
                        .font(.caption).foregroundStyle(.secondary)
                    Button(L("离线载入已存草稿（无当前草稿时，正文隐藏）", "Stage saved draft offline (when no live draft, text hidden)")) {
                        inbox.stageSavedDraft(store: store, scope: scope)
                    }.disabled(inbox.busy || inbox.writeInFlight || inbox.hasDraft)
                    if inbox.hasStagedDraft {
                        Button(L("联网核验并恢复已存草稿", "Validate online and restore saved draft")) {
                            Task { await inbox.revealSavedDraft(request: request, scope: scope) }
                        }.disabled(inbox.busy || inbox.writeInFlight || inbox.hasDraft)
                    }
                    if !inbox.savedStatus.isEmpty { Text(verbatim: inbox.savedStatus).font(.caption) }
                    Button(L("核验来源版本并生成临时草稿", "Check source revisions and create temporary draft")) {
                        Task { await inbox.reviewDraft(create: true, request: request, scope: scope) }
                    }.disabled(inbox.busy || inbox.sources.isEmpty || inbox.hasDraft || inbox.writeUncertain)
                    if inbox.draftTooLarge { Text(L("草稿超过300000字元，请缩小筛选或减少加载页数；来源仍保留。", "Draft exceeds300000 scalar values. Narrow filters or load fewer pages; sources retained.")) }
                    if inbox.hasDraft && inbox.draftValid {
                        Text(L("私人草稿：不自动保存或发布，每30秒核对来源；变化、撤权或核对失败会清空可见正文，离开前台立即清空；已保存的加密副本保留。系统复制仍可用，已复制文字无法收回。", "Private draft: not automatically saved or published. Rechecks sources every30 seconds; changes, revocation or failed checks clear visible text. Leaving foreground clears it immediately; saved encrypted copies persist. System copy remains available; copied text cannot be revoked."))
                            .font(.caption).foregroundStyle(.secondary)
                        TextEditor(text: Binding(get: { inbox.draft }, set: { inbox.setDraft($0) })).id(inbox.draftEditorEpoch).disabled(inbox.busy).frame(height: ChatLayoutMetrics.weeklyDraftEditorHeight)
                            .accessibilityLabel(L("私人来源临时核对草稿", "Temporary private source review draft"))
                        Button(L("核验并加密保存/覆盖本机最近草稿", "Validate and save/replace latest encrypted local draft")) {
                            Task { await inbox.saveDraft(store: store, request: request, scope: scope) }
                        }.disabled(inbox.busy || inbox.writeInFlight)
                        if inbox.draftLimit { Text(L("草稿超过300000字元，此次编辑未应用。", "Draft exceeds300000 scalar values; edit rejected.")) }
                        Button(L("立即重新核对来源", "Recheck sources now")) { Task { await inbox.reviewDraft(create: false, request: request, scope: scope) } }
                            .disabled(inbox.busy)
                    }
                }.padding(TF.spacingSM)
            }.frame(maxHeight: ChatLayoutMetrics.privateInboxMaxHeight)
        }
        .padding(.horizontal, TF.spacingMD)
        .task {
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(30)) } catch { return }
                if expanded && scenePhase == .active && inbox.hasDraft { await inbox.reviewDraft(create: false, request: request, scope: scope) }
            }
        }
        .onChange(of: scenePhase) { _, phase in
            // Hide derivatives immediately on background, never show unverified text on return.
            if phase != .active { inbox.suspend(); withdrawalReview = false }
        }
        .onChange(of: expanded) { _, value in if !value { inbox.reset(); withdrawalReview = false; discardReview = false } }
        .onDisappear { inbox.reset() }
    }
}
