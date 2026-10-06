import AppKit
import SwiftUI

/// Raw text review only. Copying never submits, retries, changes a project or deletes.
struct RetainedContextInputsView: View {
    let inputs: [RetainedContextInput]
    var mayCopy: (RetainedContextInput) -> Bool = { _ in false }
    @State private var expanded = false

    var body: some View {
        if !inputs.isEmpty {
            DisclosureGroup(L("待核对原文（最多20条）", "Retained input review (up to 20)"), isExpanded: $expanded) {
                ScrollView {
                    VStack(alignment: .leading, spacing: TF.spacingSM) {
                        Text(L("这是核对时的只读快照，可再次点击核对刷新。复制不会重发；结果未知或编号冲突时，先核对服务端，避免重复发送。", "Read-only review snapshot; review again to refresh. Copy never resends. Check unknown/conflicting records on the server before submitting again."))
                            .font(.caption).foregroundStyle(.secondary)
                        ForEach(inputs) { input in
                            VStack(alignment: .leading, spacing: TF.spacingXS) {
                                HStack {
                                    Text(input.state.label).font(.caption)
                                    Spacer()
                                    Button {
                                        guard mayCopy(input) else { return }
                                        NSPasteboard.general.clearContents()
                                        NSPasteboard.general.setString(input.text, forType: .string)
                                    } label: {
                                        Label(L("复制原文", "Copy original"), systemImage: "doc.on.doc")
                                    }
                                    .accessibilityLabel(L("复制保留的原文，不重新发送", "Copy retained original without resending"))
                                }
                                Text(input.project?.repositoryID ?? L("未指定项目", "Unspecified project"))
                                    .font(.caption).foregroundStyle(.secondary)
                                Text(input.text).font(.body)
                                Text(input.id).font(.caption2).foregroundStyle(.secondary)
                            }
                            .accessibilityElement(children: .contain)
                            Divider()
                        }
                    }
                }
                .frame(maxHeight: 180)
            }
            .padding(.horizontal, TF.spacingMD).padding(.vertical, TF.spacingXS)
        }
    }
}
