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
}
