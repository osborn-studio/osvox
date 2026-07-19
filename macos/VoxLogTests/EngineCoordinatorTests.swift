import XCTest
@testable import VoxLog

final class EngineCoordinatorTests: XCTestCase {
    func testEngineDirectoryResolverFindsCurrentRepositoryCandidate() throws {
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let engine = root.appendingPathComponent("engine", isDirectory: true)
        try FileManager.default.createDirectory(at: engine, withIntermediateDirectories: true)
        try Data().write(to: engine.appendingPathComponent("__init__.py"))
        defer { try? FileManager.default.removeItem(at: root) }

        XCTAssertEqual(
            EngineCoordinator.resolveEngineWorkingDirectory(candidates: [root]),
            root
        )
    }

    func testBundledEngineResolverRequiresExecutableBinary() throws {
        let resources = FileManager.default.temporaryDirectory
            .appendingPathComponent(UUID().uuidString, isDirectory: true)
        let binary = resources.appendingPathComponent("bin/voxagent-engine")
        try FileManager.default.createDirectory(
            at: binary.deletingLastPathComponent(),
            withIntermediateDirectories: true
        )
        try Data("engine".utf8).write(to: binary)
        defer { try? FileManager.default.removeItem(at: resources) }

        XCTAssertNil(EngineCoordinator.resolveBundledEngineExecutable(resourceURL: resources))
        try FileManager.default.setAttributes(
            [.posixPermissions: 0o755],
            ofItemAtPath: binary.path
        )
        XCTAssertEqual(
            EngineCoordinator.resolveBundledEngineExecutable(resourceURL: resources),
            binary
        )
    }
}
