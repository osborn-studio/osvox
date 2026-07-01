import XCTest

final class UpdateCheckerSourceTests: XCTestCase {
    func testUpdateCheckerUsesVoxAgentsGitHubReleaseManifest() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/Services/UpdateChecker.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("gilosbornhello/vox-agents/releases/latest/download/voxagent-updates.json"))
        XCTAssertTrue(source.contains("gilosbornhello/vox-agents/releases/download/v\\(version)/VoxAgent-v\\(version)-cloud.dmg"))
        XCTAssertTrue(source.contains("fetchManifestWithGitHubCLI()"))
        XCTAssertTrue(source.contains("runGitHubCLI"))
        XCTAssertFalse(source.contains("disabled-updates.json"))
        XCTAssertFalse(source.contains("gilosbornhello/voxlog/releases"))
    }

    func testAppUpdaterStoresDownloadedVoxAgentDmgName() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/Services/AppUpdater.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("VoxAgent-v\\(version)-cloud.dmg"))
        XCTAssertTrue(source.contains("startGitHubCLIDownload(release: release)"))
        XCTAssertTrue(source.contains("private func startGitHubCLIDownload(release: UpdateInfo)"))
        XCTAssertTrue(source.contains("gh is installed and authenticated"))
        XCTAssertFalse(source.contains("VoxLog-v\\(version)-cloud.dmg"))
    }

    func testAboutTabLinksToCurrentVoxAgentsRepository() throws {
        let sourceURL = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("VoxLog/UI/Settings/AboutTab.swift")
        let source = try String(contentsOf: sourceURL, encoding: .utf8)

        XCTAssertTrue(source.contains("https://github.com/gilosbornhello/vox-agents"))
        XCTAssertTrue(source.contains("https://github.com/gilosbornhello/vox-agents/issues"))
        XCTAssertTrue(source.contains("https://github.com/gilosbornhello/vox-agents/releases"))
        XCTAssertFalse(source.contains("https://github.com/gilosbornhello/voxlog"))
    }
}
