import Foundation

/// Recognition completion and successful LLM processing are separate facts.
enum PolishOutcome: Equatable, Sendable {
    case notRequested
    case succeeded
    case failed

    init(required: Bool, processedText: String?) {
        if !required {
            self = .notRequested
        } else if let processedText,
                  !processedText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            self = .succeeded
        } else {
            self = .failed
        }
    }
}

struct ComposerPolishState: Equatable {
    enum SendAction: Equatable {
        case send
        case polish
        case wait
    }

    private var previewText: String?
    private(set) var isProcessing = false
    private(set) var needsRetry = false

    static func processingMode(for selected: ProcessingMode) -> ProcessingMode {
        selected.prompt.isEmpty ? .formalWriting : selected
    }

    mutating func beginProcessing() {
        previewText = nil
        isProcessing = true
        needsRetry = false
    }

    mutating func recordCompletion(text: String, outcome: PolishOutcome) {
        isProcessing = false
        needsRetry = outcome == .failed
        previewText = outcome == .succeeded && !text.isEmpty ? text : nil
    }

    func sendAction(for text: String) -> SendAction {
        if isProcessing { return .wait }
        return previewText == text ? .send : .polish
    }
}
