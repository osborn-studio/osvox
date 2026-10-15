import Foundation
import Observation

/// Finishing a recording starts processing independently of Send. This owner has
/// no delivery dependency, and invalidates late results when the draft changes.
@MainActor @Observable
final class ComposerPolishCoordinator {
    private(set) var isProcessing = false
    @ObservationIgnored private var generation = UUID()
    @ObservationIgnored private(set) var task: Task<Void, Never>?

    enum Failure: Error { case emptyResponse }

    static func text(prefix: String, transcript: String) -> String {
        [prefix, transcript].map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }.joined(separator: " ")
    }

    func start(
        text: String,
        process: @escaping @Sendable (String) async throws -> String,
        completion: @escaping @MainActor (Result<String, Error>) -> Void
    ) {
        cancel()
        let request = generation
        isProcessing = true
        task = Task { @MainActor in
            let result: Result<String, Error>
            do {
                let value = try await process(text).trimmingCharacters(in: .whitespacesAndNewlines)
                guard !value.isEmpty else { throw Failure.emptyResponse }
                result = .success(value)
            } catch { result = .failure(error) }
            guard !Task.isCancelled, generation == request else { return }
            isProcessing = false
            task = nil
            completion(result)
        }
    }

    func cancel() {
        generation = UUID()
        task?.cancel()
        task = nil
        isProcessing = false
    }
}
