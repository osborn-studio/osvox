import XCTest

final class ChatInputBarSourceTests: XCTestCase {
    func testAsyncInputWritersAreGuardedByInputGeneration() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Chat/ChatInputBar.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("@State private var inputGeneration = UUID()"))
        XCTAssertTrue(source.contains("let generation = await MainActor.run { inputGeneration }"))
        XCTAssertTrue(source.contains("guard inputGeneration == generation else { return }"))
        XCTAssertTrue(source.contains("guard inputGeneration == generation, textInput == text else { return }"))
        XCTAssertTrue(source.contains("inputGeneration = UUID()"))
        XCTAssertFalse(source.contains("var newFullText"))
    }

    func testChatInputSupportsShiftEnterNewlineAndEnterSubmit() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Chat/ChatInputBar.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("SubmitAwareTextView"))
        XCTAssertTrue(source.contains("event.keyCode == 36 || event.keyCode == 76"))
        XCTAssertTrue(source.contains("!event.modifierFlags.contains(.shift)"))
        XCTAssertTrue(source.contains("onSubmit?()"))
        XCTAssertTrue(source.contains("super.keyDown(with: event)"))
    }

    func testComposerKeepsMicAndSendButtonsInsideInputAtNarrowWidths() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Chat/ChatInputBar.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("ZStack(alignment: .bottomTrailing)"))
        XCTAssertTrue(source.contains("GeometryReader { geometry in"))
        XCTAssertTrue(source.contains("composerBody(width: max(0, geometry.size.width - ChatLayoutMetrics.inputHorizontalInset * 2))"))
        XCTAssertTrue(source.contains(".frame(width: width)"))
        XCTAssertTrue(source.contains(".frame(minHeight: ChatLayoutMetrics.inputMinHeight, maxHeight: ChatLayoutMetrics.inputMaxHeight)"))
        XCTAssertTrue(source.contains(".padding(.trailing, ChatLayoutMetrics.inputButtonReserveWidth)"))
        XCTAssertTrue(source.contains(".fixedSize()"))
        XCTAssertTrue(source.contains(".layoutPriority(10)"))
        XCTAssertTrue(source.contains(".padding(.trailing, 10)"))
        XCTAssertTrue(source.contains("composerIconButton("))
        XCTAssertTrue(source.contains("systemImage: isRecording ? \"stop.fill\" : \"mic.fill\""))
        XCTAssertTrue(source.contains("systemImage: \"arrow.up\""))
        XCTAssertTrue(source.contains("guard hasText || isRecording else { return }"))
        XCTAssertTrue(source.contains(".frame(minWidth: 0, maxWidth: .infinity)"))
        XCTAssertTrue(source.contains("CompressibleTextScrollView"))
        XCTAssertTrue(source.contains("NSView.noIntrinsicMetric"))
        XCTAssertTrue(source.contains("setContentCompressionResistancePriority(.defaultLow, for: .horizontal)"))
        XCTAssertFalse(source.contains("inputComposerHeight"))
        XCTAssertFalse(source.contains(".disabled(!hasText && !isRecording)"))
    }
}
