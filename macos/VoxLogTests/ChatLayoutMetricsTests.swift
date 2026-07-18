import XCTest
@testable import VoxLog

final class ChatLayoutMetricsTests: XCTestCase {

    func testInputAllowsAtLeastEightVisibleLines() {
        XCTAssertGreaterThanOrEqual(ChatLayoutMetrics.inputMaxVisibleLines, 8)
    }

    func testChatWindowDoesNotShrinkBelowStableComposerWidth() {
        XCTAssertEqual(ChatLayoutMetrics.windowStableMinWidth, 520)
        XCTAssertEqual(ChatLayoutMetrics.inputHorizontalInset, 12)
        XCTAssertEqual(
            ChatLayoutMetrics.windowMinWidth(leftSidebarVisible: false, inspectorVisible: false),
            ChatLayoutMetrics.windowStableMinWidth
        )
    }

    func testExpandedSidebarsContributeToWindowMinimumWidth() {
        XCTAssertEqual(
            ChatLayoutMetrics.windowMinWidth(leftSidebarVisible: true, inspectorVisible: true),
            max(
                ChatLayoutMetrics.windowStableMinWidth,
                ChatLayoutMetrics.leftSidebarMinWidth
                + ChatLayoutMetrics.conversationMinWidth
                + ChatLayoutMetrics.inspectorMinWidth
            )
        )
        XCTAssertEqual(
            ChatLayoutMetrics.windowMinWidth(leftSidebarVisible: false, inspectorVisible: false),
            ChatLayoutMetrics.windowStableMinWidth
        )
    }

    func testScrollbarInsetStaysTight() {
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.scrollContentTrailingInset, 2)
    }

    func testCodexInspiredChatMetricsStayCompact() {
        XCTAssertEqual(ChatLayoutMetrics.conversationToolbarHeight, 46)
        XCTAssertEqual(ChatLayoutMetrics.statusStripHeight, 30)
        XCTAssertEqual(ChatLayoutMetrics.conversationContentMaxWidth, 500)
        XCTAssertEqual(ChatLayoutMetrics.conversationContentHorizontalInset, 5)
        XCTAssertLessThanOrEqual(ChatLayoutMetrics.messageOppositeSideMinGap, 18)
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
