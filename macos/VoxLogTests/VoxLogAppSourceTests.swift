import XCTest

final class VoxLogAppSourceTests: XCTestCase {
    func testMainChatWindowUsesStableMinimumContentWidth() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/VoxLogApp.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains(".defaultSize(width: ChatLayoutMetrics.windowStableMinWidth"))
        XCTAssertTrue(source.contains(".windowResizability(.contentSize)"))
    }
}
