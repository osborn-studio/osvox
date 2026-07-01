import SwiftUI
import AppKit

struct ChatInputBar: View {

    @Environment(AppState.self) private var appState
    @Binding var textInput: String
    let selectedAgent: String
    var onSend: (String) -> Void

    @State private var isRecording = false
    @State private var periodicTask: Task<Void, Never>?
    @State private var lastTranscript = ""       // Previous ASR result (for diff)
    @State private var consecutiveSame = 0       // How many times ASR returned same text
    @State private var hasPolished = false        // Already polished during this pause
    @State private var inputRenderID = UUID()
    @State private var inputGeneration = UUID()

    var body: some View {
        GeometryReader { geometry in
            composerBody(width: max(0, geometry.size.width - ChatLayoutMetrics.inputHorizontalInset * 2))
                .frame(maxWidth: .infinity, alignment: .center)
                .padding(.vertical, 10)
        }
        .frame(height: ChatLayoutMetrics.inputMaxHeight + 20)
        .frame(minWidth: 0, maxWidth: .infinity)
    }

    private func composerBody(width: CGFloat) -> some View {
        ZStack(alignment: .bottomTrailing) {
            ZStack(alignment: .topLeading) {
                ChatInputTextView(
                    text: $textInput,
                    fontSize: ChatLayoutMetrics.inputFontSize,
                    onSubmit: handleSend
                )
                .id(inputRenderID)
                .frame(minHeight: ChatLayoutMetrics.inputMinHeight, maxHeight: ChatLayoutMetrics.inputMaxHeight)
                .padding(.trailing, ChatLayoutMetrics.inputButtonReserveWidth)

                if textInput.isEmpty {
                    Text(L("输入文字...", "Type a message..."))
                        .font(.system(size: ChatLayoutMetrics.inputFontSize))
                        .foregroundStyle(Color.secondary)
                        .padding(.horizontal, 16)
                        .padding(.vertical, 12)
                        .padding(.trailing, ChatLayoutMetrics.inputButtonReserveWidth)
                        .allowsHitTesting(false)
                }

                if isRecording {
                    HStack(spacing: 4) {
                        Circle().fill(.red).frame(width: 6, height: 6)
                        Text("REC")
                            .font(.system(size: 10, weight: .bold, design: .monospaced))
                            .foregroundStyle(.red)
                    }
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(Capsule().fill(Color.red.opacity(0.12)))
                    .padding(.leading, 10)
                    .padding(.top, 7)
                }
            }
            .frame(minHeight: ChatLayoutMetrics.inputMinHeight, maxHeight: ChatLayoutMetrics.inputMaxHeight)
            .frame(minWidth: 0, maxWidth: .infinity)
            .background(
                RoundedRectangle(cornerRadius: 18)
                    .fill(Color(nsColor: .controlBackgroundColor))
            )
            .overlay(
                RoundedRectangle(cornerRadius: 18)
                    .stroke(Color.primary.opacity(0.08), lineWidth: 1)
            )

            HStack(spacing: 6) {
                composerIconButton(
                    systemImage: isRecording ? "stop.fill" : "mic.fill",
                    fill: isRecording ? Color.red : Color.accentColor,
                    foreground: .black,
                    help: isRecording ? L("停止录音", "Stop recording") : L("开始录音", "Start recording"),
                    action: micTapped
                )

                composerIconButton(
                    systemImage: "arrow.up",
                    fill: hasText || isRecording ? Color.accentColor : Color.secondary.opacity(0.2),
                    foreground: hasText || isRecording ? .black : .secondary,
                    help: L("发送", "Send"),
                    action: handleSend
                )
            }
            .fixedSize()
            .layoutPriority(10)
            .padding(.trailing, 10)
            .padding(.bottom, 10)
        }
        .frame(width: width)
    }

    private func composerIconButton(
        systemImage: String,
        fill: Color,
        foreground: Color,
        help: String,
        action: @escaping () -> Void
    ) -> some View {
        Button(action: action) {
            Image(systemName: systemImage)
                .font(.system(size: 13, weight: .bold))
                .foregroundStyle(foreground)
                .frame(width: 30, height: 30)
                .background(Circle().fill(fill))
        }
        .buttonStyle(.plain)
        .help(help)
    }

    private var hasText: Bool {
        !textInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    private func micTapped() {
        if isRecording { stopRecording() } else { startRecording() }
    }

    // MARK: - Start

    private func startRecording() {
        guard let delegate = AppDelegate.shared else { return }
        isRecording = true
        lastTranscript = ""
        consecutiveSame = 0
        hasPolished = false
        inputGeneration = UUID()

        appState.startRecording()
        Task {
            await delegate.session.setAgent(selectedAgent)
            await delegate.session.startRecording(mode: .direct)
        }

        let isLocal = SenseVoiceServerManager.currentQwen3Port != nil
        let interval: UInt64 = isLocal ? 300 : 500

        periodicTask = Task {
            try? await Task.sleep(for: .milliseconds(800))

            while !Task.isCancelled && isRecording {
                await doPeriodicASR()
                try? await Task.sleep(for: .milliseconds(interval))
            }
        }
    }

    // MARK: - Periodic ASR (incremental, no flicker)

    private func doPeriodicASR() async {
        guard let delegate = AppDelegate.shared else { return }
        guard let pcm = await delegate.session.getRecordedAudioData(), pcm.count > 3200 else { return }
        guard let config = resolveASRConfig() else { return }
        let generation = await MainActor.run { inputGeneration }

        let wav = buildWAV(pcm)

        do {
            // Get full transcription of all audio so far
            let newFullText = try await QwenFlashStreamASR.shared.transcribeStreaming(
                audioData: wav, config: config,
                onChunk: { _ in }
            )

            guard !newFullText.isEmpty else { return }

            await MainActor.run {
                guard inputGeneration == generation else { return }

                if lastTranscript.isEmpty {
                    // First result — just set it (typewriter not needed for first batch)
                    textInput = newFullText
                } else if newFullText == lastTranscript {
                    // User paused — same text as before
                    consecutiveSame += 1

                    // After 2 consecutive same results (~1.2s local / ~2s cloud), trigger LLM
                    if consecutiveSame >= 2 && !hasPolished && !textInput.isEmpty {
                        hasPolished = true
                        Task { await polishInPlace() }
                    }
                } else if newFullText.hasPrefix(lastTranscript) {
                    // New text is extension of old — append only the new part
                    let newPart = String(newFullText.dropFirst(lastTranscript.count))
                    textInput += newPart
                    consecutiveSame = 0
                    hasPolished = false
                } else {
                    // ASR corrected itself — replace but smoothly
                    textInput = newFullText
                    consecutiveSame = 0
                    hasPolished = false
                }

                lastTranscript = newFullText
            }
        } catch {
            NSLog("[VoxLog] Periodic ASR error: %@", error.localizedDescription)
        }
    }

    // MARK: - Stop

    private func stopRecording() {
        guard let delegate = AppDelegate.shared else { return }
        isRecording = false
        periodicTask?.cancel()
        periodicTask = nil

        Task {
            // One final ASR with complete audio
            await doPeriodicASR()

            appState.stopRecording()
            await delegate.session.forceReset()

            // Dictionary correction
            await MainActor.run {
                let corrected = SnippetStorage.applyEffective(to: textInput)
                if corrected != textInput { textInput = corrected }
            }

            // LLM polish (if not already done during pause)
            if !hasPolished {
                await polishInPlace()
            }
        }
    }

    // MARK: - Send

    private func handleSend() {
        guard hasText || isRecording else { return }

        if isRecording {
            isRecording = false
            periodicTask?.cancel()
            periodicTask = nil
            Task {
                if let delegate = AppDelegate.shared {
                    // Final ASR
                    await doPeriodicASR()
                    appState.stopRecording()
                    await delegate.session.forceReset()
                }
                // Dictionary + LLM on send
                await MainActor.run {
                    let corrected = SnippetStorage.applyEffective(to: textInput)
                    if corrected != textInput { textInput = corrected }
                }
                await polishInPlace()
                await MainActor.run {
                    let text = textInput.trimmingCharacters(in: .whitespacesAndNewlines)
                    guard !text.isEmpty else { return }
                    onSend(text)
                    resetInputAfterSend()
                }
            }
        } else {
            // Not recording, just send what's in the box
            Task {
                // Final dictionary + LLM
                await MainActor.run {
                    let corrected = SnippetStorage.applyEffective(to: textInput)
                    if corrected != textInput { textInput = corrected }
                }
                if !hasPolished { await polishInPlace() }
                await MainActor.run {
                    let text = textInput.trimmingCharacters(in: .whitespacesAndNewlines)
                    guard !text.isEmpty else { return }
                    onSend(text)
                    resetInputAfterSend()
                }
            }
        }
    }

    private func resetInputAfterSend() {
        textInput = ""
        lastTranscript = ""
        consecutiveSame = 0
        hasPolished = false
        inputRenderID = UUID()
        inputGeneration = UUID()
    }

    // MARK: - LLM Polish

    private func polishInPlace() async {
        let text = await MainActor.run { textInput }
        let generation = await MainActor.run { inputGeneration }
        guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        guard let cfg = KeychainService.loadSelectedLLMConfig() else { return }

        let llmCfg = cfg.toLLMConfig()
        let client = DoubaoChatClient(provider: KeychainService.selectedLLMProvider)
        let prompt: String
        if let m = await MainActor.run(body: { appState.availableModes.first(where: { !$0.prompt.isEmpty }) }) {
            prompt = m.prompt.replacingOccurrences(of: "{text}", with: text)
        } else {
            prompt = L(
                "去掉口头禅，修正标点，保持原意，直接返回：\n\(text)",
                "Remove filler words, fix punctuation, preserve meaning, and return only the result:\n\(text)"
            )
        }

        do {
            let result = try await client.process(text: text, prompt: prompt, config: llmCfg)
            let cleaned = result.trimmingCharacters(in: .whitespacesAndNewlines)
            if !cleaned.isEmpty && cleaned != text {
                await MainActor.run {
                    guard inputGeneration == generation, textInput == text else { return }
                    textInput = cleaned
                }
            }
        } catch { }
    }

    // MARK: - Config

    private func resolveASRConfig() -> QwenFlashStreamASR.Config? {
        if let port = SenseVoiceServerManager.currentQwen3Port {
            return .local(port: port)
        }
        let all = KeychainService.loadAll_voxlog()
        if let f = all["vl_qwen_flash"] as? [String: String] {
            if let k = f["apiKey_us"], !k.isEmpty {
                return .init(apiKey: k, model: f["model_us"] ?? "qwen3-asr-flash-us",
                             baseURL: "https://dashscope-us.aliyuncs.com/compatible-mode/v1")
            }
            if let k = f["apiKey_cn"], !k.isEmpty {
                return .init(apiKey: k, model: f["model_cn"] ?? "qwen3-asr-flash",
                             baseURL: "https://dashscope.aliyuncs.com/compatible-mode/v1")
            }
        }
        if let c = KeychainService.loadASRCredentials(for: .bailianUS), let k = c["apiKey"], !k.isEmpty {
            return .init(apiKey: k, model: c["model"] ?? "qwen3-asr-flash-us",
                         baseURL: c["baseURL"] ?? "https://dashscope-us.aliyuncs.com/compatible-mode/v1")
        }
        if let c = KeychainService.loadASRCredentials(for: .bailian), let k = c["apiKey"], !k.isEmpty {
            return .init(apiKey: k, model: c["model"] ?? "qwen3-asr-flash",
                         baseURL: "https://dashscope.aliyuncs.com/compatible-mode/v1")
        }
        return nil
    }

    private func buildWAV(_ pcm: Data) -> Data {
        let sr: UInt32 = 16000; let ch: UInt16 = 1; let bps: UInt16 = 16; let ds = UInt32(pcm.count)
        var w = Data(capacity: 44 + pcm.count)
        w.append(contentsOf: "RIFF".utf8)
        w.append(withUnsafeBytes(of: (36+ds).littleEndian){Data($0)})
        w.append(contentsOf: "WAVE".utf8); w.append(contentsOf: "fmt ".utf8)
        w.append(withUnsafeBytes(of: UInt32(16).littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: UInt16(1).littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: ch.littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: sr.littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: (sr*UInt32(ch)*UInt32(bps)/8).littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: (ch*bps/8).littleEndian){Data($0)})
        w.append(withUnsafeBytes(of: bps.littleEndian){Data($0)})
        w.append(contentsOf: "data".utf8)
        w.append(withUnsafeBytes(of: ds.littleEndian){Data($0)})
        w.append(pcm); return w
    }
}

private struct ChatInputTextView: NSViewRepresentable {
    @Binding var text: String
    let fontSize: CGFloat
    let onSubmit: () -> Void

    func makeNSView(context: Context) -> NSScrollView {
        let scrollView = CompressibleTextScrollView()
        scrollView.drawsBackground = false
        scrollView.hasVerticalScroller = false
        scrollView.hasHorizontalScroller = false
        scrollView.autohidesScrollers = true
        scrollView.setContentHuggingPriority(.defaultLow, for: .horizontal)
        scrollView.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)

        let textView = SubmitAwareTextView()
        textView.delegate = context.coordinator
        textView.onSubmit = onSubmit
        textView.isRichText = false
        textView.isEditable = true
        textView.isSelectable = true
        textView.allowsUndo = true
        textView.importsGraphics = false
        textView.drawsBackground = false
        textView.backgroundColor = .clear
        textView.font = .systemFont(ofSize: fontSize)
        textView.textColor = .labelColor
        textView.insertionPointColor = .controlAccentColor
        textView.textContainerInset = NSSize(width: 10, height: 8)
        textView.textContainer?.lineFragmentPadding = 0
        textView.textContainer?.widthTracksTextView = true
        textView.isHorizontallyResizable = false
        textView.isVerticallyResizable = true
        textView.minSize = NSSize(width: 0, height: 0)
        textView.maxSize = NSSize(width: CGFloat.greatestFiniteMagnitude, height: CGFloat.greatestFiniteMagnitude)
        textView.autoresizingMask = [.width]
        textView.setContentHuggingPriority(.defaultLow, for: .horizontal)
        textView.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        textView.string = text

        scrollView.documentView = textView
        return scrollView
    }

    func updateNSView(_ scrollView: NSScrollView, context: Context) {
        guard let textView = scrollView.documentView as? SubmitAwareTextView else { return }
        textView.onSubmit = onSubmit
        textView.font = .systemFont(ofSize: fontSize)
        if textView.string != text {
            textView.string = text
        }
    }

    func makeCoordinator() -> Coordinator {
        Coordinator(text: $text)
    }

    final class Coordinator: NSObject, NSTextViewDelegate {
        @Binding var text: String

        init(text: Binding<String>) {
            _text = text
        }

        func textDidChange(_ notification: Notification) {
            guard let textView = notification.object as? NSTextView else { return }
            text = textView.string
        }
    }
}

private final class CompressibleTextScrollView: NSScrollView {
    override var intrinsicContentSize: NSSize {
        NSSize(width: NSView.noIntrinsicMetric, height: NSView.noIntrinsicMetric)
    }
}

private final class SubmitAwareTextView: NSTextView {
    var onSubmit: (() -> Void)?

    override func keyDown(with event: NSEvent) {
        let isReturn = event.keyCode == 36 || event.keyCode == 76
        if isReturn && !event.modifierFlags.contains(.shift) {
            onSubmit?()
            return
        }
        super.keyDown(with: event)
    }
}
