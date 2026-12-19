import Foundation

/// Only a successful preview of the current draft authorizes Send.
enum ComposerPolishState: Equatable {
    case draft
    case processing(original: String)
    case failed
    case preview(original: String, text: String)

    enum SendAction: Equatable {
        case send
        case polish
        case wait
    }

    /// The last global hotkey may have selected Quick Mode, Translation or a
    /// command. Both typed and dictated drafts use the configured Voice Polish.
    static func processingMode(in modes: [ProcessingMode]) -> ProcessingMode {
        let fallback = ProcessingMode.formalWriting
        return modes.first {
            $0.id == fallback.id && !$0.prompt.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        } ?? fallback
    }

    func sendAction(for text: String) -> SendAction {
        switch self {
        case .processing: return .wait
        case .preview(_, let preview) where preview == text: return .send
        default: return .polish
        }
    }

    /// A late response (including a failure) must not replace a different draft.
    mutating func finish(currentText: String, result: String?) {
        guard case .processing(let original) = self else { return }
        guard currentText == original else {
            self = .draft
            return
        }
        guard let cleaned = result?.trimmingCharacters(in: .whitespacesAndNewlines),
              !cleaned.isEmpty else {
            self = .failed
            return
        }
        self = .preview(original: original, text: cleaned)
    }
}
