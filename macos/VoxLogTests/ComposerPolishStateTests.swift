import Testing
@testable import VoxLog

struct ComposerPolishStateTests {
    @Test func testRetryAndTypedPolishReturnToProcessing() {
        var voice = VoiceInputStateMachine()
        voice.beginProcessing()
        #expect(voice.stage == .processing)
        voice.finalize()
        voice.beginProcessing()
        #expect(voice.stage == .processing)
    }

    @Test func testFailedPauseCannotSendRawTextAndCanRetry() {
        let draft = "嗯，发布那个版本"
        var state = ComposerPolishState.processing(original: draft)
        state.finish(currentText: draft, result: nil)
        #expect(state == .failed)
        #expect(state.sendAction(for: draft) == .polish)

        state = .processing(original: draft)
        #expect(state.sendAction(for: draft) == .wait)
        state.finish(currentText: draft, result: " 发布那个版本。\n")
        #expect(state.sendAction(for: "发布那个版本。") == .send)
        #expect(state.sendAction(for: draft) == .polish)
    }

    @Test func testEmptyModelResponseIsRetryable() {
        var state = ComposerPolishState.processing(original: "draft")
        state.finish(currentText: "draft", result: "  \n")
        #expect(state == .failed)
        #expect(state.sendAction(for: "draft") == .polish)
    }

    @Test func testCompletedRecognitionWithoutPolishIsNotReadyToSend() {
        var voice = VoiceInputStateMachine()
        voice.finalize()
        #expect(voice.stage == .finalized)
        #expect(ComposerPolishState.draft.sendAction(for: "raw transcript") == .polish)
    }

    @Test func testSendUsesExactlyTheSuccessfulPreviewAndEditsRequireANewPreview() {
        var state = ComposerPolishState.processing(original: "draft")
        state.finish(currentText: "draft", result: "Reviewed preview")
        #expect(state.sendAction(for: "Reviewed preview") == .send)
        #expect(state.sendAction(for: "Edited draft") == .polish)
    }

    @Test func testUnchangedSuccessfulResultStillCountsAsPolished() {
        var state = ComposerPolishState.processing(original: "Already correct.")
        state.finish(currentText: "Already correct.", result: "Already correct.")
        #expect(state.sendAction(for: "Already correct.") == .send)
    }

    @Test func testStaleCompletionCannotApproveOrFailANewDraft() {
        for result in ["old preview", nil] {
            var state = ComposerPolishState.processing(original: "old draft")
            state.finish(currentText: "new draft", result: result)
            #expect(state == .draft)
            #expect(state.sendAction(for: "new draft") == .polish)
        }
    }

    @Test func testCancelledPreviewIgnoresLateCompletion() {
        var state = ComposerPolishState.draft
        state.finish(currentText: "draft", result: "preview")
        #expect(state == .draft)
    }

    @Test func testQuickAndTranslationModesCannotDisableOrRedirectPolish() {
        let mode = ComposerPolishState.processingMode(in: [.direct, .translate])
        #expect(mode == ProcessingMode.formalWriting)
        #expect(!mode.prompt.isEmpty)
    }

    @Test func testConfiguredVoicePolishPromptIsRespected() {
        var custom = ProcessingMode.formalWriting
        custom.prompt = "Polish this: {text}"
        #expect(ComposerPolishState.processingMode(in: [.translate, custom]) == custom)
    }
}
