#if COMPOSER_POLISH_HARNESS
import Foundation

private actor Gate {
    var continuation: CheckedContinuation<String, Never>?
    var started: CheckedContinuation<Void, Never>?
    func process() async -> String {
        await withCheckedContinuation {
            continuation = $0
            started?.resume()
            started = nil
        }
    }
    func waitForStart() async {
        if continuation != nil { return }
        await withCheckedContinuation { started = $0 }
    }
    func finish() { continuation?.resume(returning: "stale result"); continuation = nil }
}

@main private struct ComposerPolishHarness {
    @MainActor static func main() async {
        func check(_ condition: Bool, _ message: String) {
            guard condition else { print("FAIL: " + message); exit(1) }
        }
        let coordinator = ComposerPolishCoordinator()
        let completeText = ComposerPolishCoordinator.text(prefix: "earlier draft", transcript: "new voice")
        var draft = completeText
        var completions = 0
        // No Send action is involved: finishing transcription starts the operation.
        coordinator.start(text: completeText, process: { text in
            guard text == "earlier draft new voice" else { throw ComposerPolishCoordinator.Failure.emptyResponse }
            return "  Complete polished draft  "
        }, completion: { result in
            if case .success(let text) = result { draft = text; completions += 1 }
        })
        check(coordinator.isProcessing, "processing starts immediately")
        await coordinator.task?.value
        check(draft == "Complete polished draft" && completions == 1, "whole draft is polished without Send")
        check(!coordinator.isProcessing, "processing finishes")

        for failWithEmpty in [true, false] {
            var failed = false
            coordinator.start(text: draft, process: { _ in
                if failWithEmpty { return " \n " }
                throw URLError(.timedOut)
            }, completion: { result in
                switch result {
                case .success(let text): draft = text
                case .failure: failed = true
                }
            })
            await coordinator.task?.value
            check(failed && draft == "Complete polished draft", "failure retains the draft")
        }

        let gate = Gate()
        coordinator.start(text: "old draft", process: { _ in await gate.process() }, completion: { _ in
            draft = "WRONG: cancelled completion"
        })
        let oldTask = coordinator.task
        await gate.waitForStart()
        coordinator.cancel()
        coordinator.start(text: "new draft", process: { _ in "new result" }, completion: { result in
            if case .success(let text) = result { draft = text }
        })
        await coordinator.task?.value
        await gate.finish()
        await oldTask?.value
        check(draft == "new result", "cancelled late completion cannot overwrite a new draft")
        check(!coordinator.isProcessing, "cancellation leaves no pending processing")
        print("PASS: automatic whole-draft processing, empty/error retention, cancellation and stale completion")
    }
}
#endif
