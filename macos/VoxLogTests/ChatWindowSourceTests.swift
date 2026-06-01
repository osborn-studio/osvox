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
        XCTAssertTrue(source.contains("isLeftSidebarCollapsed.toggle()"))
        XCTAssertTrue(source.contains("isInspectorCollapsed.toggle()"))
    }
}
