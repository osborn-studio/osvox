import Foundation
import os

/// Persists tasks to JSON file. Supports CRUD + status transitions.
actor TaskStore {

    private var tasks: [VoxTask] = []
    private let fileURL: URL
    private let logger = Logger(subsystem: "com.voxlog.tasks", category: "TaskStore")

    init() {
        let appSupport = FileManager.default.urls(
            for: .applicationSupportDirectory, in: .userDomainMask
        ).first!.appendingPathComponent("VoxLog", isDirectory: true)
        try? FileManager.default.createDirectory(at: appSupport, withIntermediateDirectories: true)
        fileURL = appSupport.appendingPathComponent("tasks.json")
        load()
    }

    // MARK: - Read

    func allTasks() -> [VoxTask] { tasks }

    func tasksForAgent(_ agentId: String) -> [VoxTask] {
        tasks.filter { $0.assignedTo == agentId }
    }

    func activeTasks() -> [VoxTask] {
        tasks.filter { $0.isActive }
    }

    func task(byId id: String) -> VoxTask? {
        tasks.first { $0.id == id }
    }

    // MARK: - Create

    func createTask(title: String, assignedTo: String, description: String = "",
                    priority: VoxTask.TaskPriority = .medium,
                    sourceMessageId: String? = nil, sourceAgent: String? = nil) -> VoxTask {
        let task = VoxTask(
            title: title,
            description: description,
            status: .assigned,
            priority: priority,
            assignedTo: assignedTo,
            sourceMessageId: sourceMessageId,
            sourceAgent: sourceAgent
        )
        tasks.append(task)
        save()
        logger.info("Task created: \(task.title) → \(task.assignedTo)")
        return task
    }

    // MARK: - Update Status

    func updateStatus(id: String, to newStatus: VoxTask.TaskStatus) {
        guard let idx = tasks.firstIndex(where: { $0.id == id }) else { return }
        tasks[idx].status = newStatus
        tasks[idx].updatedAt = Date()
        save()
        logger.info("Task \(id) → \(newStatus.rawValue)")
    }

    // MARK: - Delete

    func deleteTask(id: String) {
        tasks.removeAll { $0.id == id }
        save()
    }

    // MARK: - Persistence

    private nonisolated func load() {
        // Called from init, safe because actor not yet shared
    }

    func ensureLoaded() {
        if tasks.isEmpty {
            if let data = try? Data(contentsOf: fileURL),
               let saved = try? JSONDecoder().decode([VoxTask].self, from: data) {
                tasks = saved
            }
        }
    }

    private func save() {
        if let data = try? JSONEncoder().encode(tasks) {
            try? data.write(to: fileURL, options: .atomic)
        }
    }
}
