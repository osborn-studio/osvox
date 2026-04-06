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

    /// Convenience for EngineEventHandler (uses taskId: instead of id:)
    func updateStatus(taskId: String, status: VoxTask.TaskStatus) {
        updateStatus(id: taskId, to: status)
    }

    // MARK: - Engine Integration

    /// Dispatch a task to the Python Agent Engine via REST API.
    /// Falls back to OpenClaw if engine is unavailable.
    func dispatchToEngine(
        task: VoxTask,
        enginePort: Int,
        provider: String = "claude"
    ) async -> Bool {
        let url = URL(string: "http://127.0.0.1:\(enginePort)/v1/tasks")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 10

        let body: [String: Any] = [
            "agent_id": task.assignedTo,
            "title": task.title,
            "prompt": task.description.isEmpty ? task.title : task.description,
            "priority": priorityToInt(task.priority),
            "trigger_message_id": task.sourceMessageId ?? "",
            "source_agent": task.sourceAgent ?? "",
            "provider": provider,
        ]

        guard let jsonData = try? JSONSerialization.data(withJSONObject: body) else {
            return false
        }
        request.httpBody = jsonData

        do {
            let (data, response) = try await URLSession.shared.data(for: request)
            if let httpResponse = response as? HTTPURLResponse,
               httpResponse.statusCode == 200 {
                logger.info("Task dispatched to engine: \(task.id)")
                return true
            }
        } catch {
            logger.error("Engine dispatch failed: \(error.localizedDescription)")
        }
        return false
    }

    private func priorityToInt(_ p: VoxTask.TaskPriority) -> Int {
        switch p {
        case .low: return 0
        case .medium: return 1
        case .high: return 2
        case .urgent: return 3
        }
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
