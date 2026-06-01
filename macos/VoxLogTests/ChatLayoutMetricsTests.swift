import XCTest
@testable import VoxLog

final class ChatLayoutMetricsTests: XCTestCase {

    func testInputAllowsAtLeastEightVisibleLines() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.inputMaxVisibleLines, 8)
    }

    func testConversationCanShrinkForResizableThreeColumnLayout() {
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.conversationMinWidth, 360)
    }

    func testChatTextUsesReadableCodexScale() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.messageFontSize, 15)
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.inputFontSize, 15)
    }

    func testSidebarToggleButtonsHaveVisibleHitTargets() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.sidebarToggleButtonSize, 32)
    }
}
