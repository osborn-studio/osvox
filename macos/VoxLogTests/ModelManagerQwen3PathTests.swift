import XCTest
@testable import VoxLog

final class ModelManagerQwen3PathTests: XCTestCase {
    func testQwen3ServerPathsIncludeCurrentWorkspaceLocation() {
        let paths = ModelManager.qwen3ServerScriptPaths(home: "/Users/tester")

        XCTAssertTrue(paths.contains(
            "/Users/tester/Documents/VOXLOG & VOXAGENT/macos/qwen3-asr-server/server.py"
        ))
    }

    func testQwen3ServerDirectoriesAreDerivedFromScriptPaths() {
        let dirs = ModelManager.qwen3ServerDirectories(home: "/Users/tester")

        XCTAssertTrue(dirs.contains(
            "/Users/tester/Documents/VOXLOG & VOXAGENT/macos/qwen3-asr-server"
        ))
    }

    func testQwen3PythonPathsIncludePortableVoxLogVirtualenv() {
        let paths = ModelManager.qwen3PythonPaths(home: "/Users/tester")

        XCTAssertTrue(paths.contains("/Users/tester/.voxlog-venv/bin/python"))
    }
}
