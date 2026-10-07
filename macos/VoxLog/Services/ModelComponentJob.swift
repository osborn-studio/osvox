import Foundation
import Combine

/// Process-lifetime owner: settings recreation never loses an in-flight component job or Cancel.
@MainActor final class ModelComponentJob: ObservableObject {
    static let shared = ModelComponentJob()
    @Published private(set) var busy = false
    @Published private(set) var downloading = false
    @Published var status = ""
    @Published private(set) var cancelling = false
    @Published private(set) var completionRevision = 0
    private var worker: Task<URL, Error>?

    @discardableResult
    func start(downloading: Bool, success: String, failure: @escaping (Error) -> String,
               work: @escaping @Sendable () async throws -> URL) -> Bool {
        guard !busy else { return false }
        busy = true; self.downloading = downloading; cancelling = false; status = ""
        let worker = Task.detached(priority: .utility, operation: work)
        self.worker = worker
        Task {
            do { _ = try await worker.value; status = success }
            catch { status = failure(error) }
            self.worker = nil; busy = false; self.downloading = false
            cancelling = false; completionRevision += 1
        }
        return true
    }

    func cancel(status: String) {
        guard busy else { return }
        cancelling = true; self.status = status; worker?.cancel()
    }
}
