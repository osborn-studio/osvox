import XCTest

final class GeneralSettingsPermissionSourceTests: XCTestCase {
    func testGeneralSettingsUsesSharedPermissionManagerForAccessibility() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Settings/GeneralSettingsTab.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("PermissionManager.hasAccessibilityPermission"))
        XCTAssertTrue(source.contains("NSApplication.didBecomeActiveNotification"))
        XCTAssertFalse(source.contains("AXIsProcessTrusted()"))
        XCTAssertFalse(source.contains("AXIsProcessTrustedWithOptions"))
    }
}

