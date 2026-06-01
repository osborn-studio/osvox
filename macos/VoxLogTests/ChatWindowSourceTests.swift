import XCTest

final class ChatWindowSourceTests: XCTestCase {
    func testChatWindowDoesNotRenderGlobalWorkspaceHeader() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Chat/ChatWindowView.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertFalse(source.contains("workspaceHeader"))
        XCTAssertFalse(source.contains("LanguageSwitcher(compact: true)"))
        XCTAssertFalse(source.contains("statusPill("))
        XCTAssertFalse(source.contains("单团队工作区"))
        XCTAssertFalse(source.contains("collapsedLeftSidebar"))
        XCTAssertFalse(source.contains("collapsedInspector"))
        XCTAssertFalse(source.contains("collapsedSidebarWidth"))
        XCTAssertFalse(source.contains(".frame(minWidth: 720"))
        XCTAssertTrue(source.contains(".frame(minWidth: windowMinWidth"))
        XCTAssertTrue(source.contains("ChatLayoutMetrics.windowMinWidth"))
        XCTAssertTrue(source.contains("isLeftSidebarCollapsed.toggle()"))
        XCTAssertTrue(source.contains("isInspectorCollapsed.toggle()"))
        XCTAssertTrue(source.contains("leftSidebarControl"))
        XCTAssertTrue(source.contains("Spacer(minLength: 0)\n\n                rightSidebarControl"))
    }

    func testConversationUsesSingleScrollContainerWithJumpToBottomControl() throws {
        let chatWindowURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Chat/ChatWindowView.swift")
        let chatAreaURL = chatWindowURL
            .deletingLastPathComponent()
            .appendingPathComponent("ChatArea.swift")
        let chatWindowSource = try String(contentsOf: chatWindowURL, encoding: .utf8)
        let chatAreaSource = try String(contentsOf: chatAreaURL, encoding: .utf8)

        XCTAssertTrue(chatWindowSource.contains("ScrollViewReader"))
        XCTAssertTrue(chatWindowSource.contains("scrollToBottomButton"))
        XCTAssertTrue(chatWindowSource.contains("conversationContentMaxWidth"))
        XCTAssertTrue(chatWindowSource.contains("conversationContentHorizontalInset"))
        XCTAssertTrue(chatWindowSource.contains(".frame(maxWidth: .infinity, alignment: .leading)"))
        XCTAssertTrue(chatWindowSource.contains("conversation-bottom"))
        XCTAssertFalse(chatAreaSource.contains("ScrollViewReader"))
        XCTAssertFalse(chatAreaSource.contains("ScrollView {"))
    }
}
