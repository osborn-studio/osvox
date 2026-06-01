import XCTest
@testable import VoxLog

final class ChatLayoutMetricsTests: XCTestCase {

    func testInputAllowsAtLeastEightVisibleLines() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.inputMaxVisibleLines, 8)
    }

    func testConversationLocksAtCompactReadableWidth() {
        XCTAssertEqual(ChatLayoutMetrics.conversationMinWidth, 568)
    }

    func testScrollbarInsetStaysTight() {
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.scrollContentTrailingInset, 2)
    }

    func testCodexInspiredChatMetricsStayCompact() {
        XCTAssertEqual(ChatLayoutMetrics.conversationToolbarHeight, 46)
        XCTAssertEqual(ChatLayoutMetrics.conversationContentMaxWidth, 568)
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.conversationContentHorizontalInset, 8)
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.messageOppositeSideMinGap, 8)
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.messageBubbleHorizontalPadding, 8)
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.sidebarToggleButtonSize, 32)
    }

    func testChatTextUsesReadableCodexScale() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.messageFontSize, 15)
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.inputFontSize, 15)
    }

    func testSidebarToggleButtonsHaveVisibleHitTargets() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.sidebarToggleButtonSize, 32)
    }
}
