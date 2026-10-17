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

    @Test func testOutcomeRequiresAnActualNonemptyLLMResult() {
        #expect(PolishOutcome(required: true, processedText: nil) == .failed)
        #expect(PolishOutcome(required: true, processedText: "  \n") == .failed)
        #expect(PolishOutcome(required: true, processedText: "result") == .succeeded)
        #expect(PolishOutcome(required: false, processedText: nil) == .notRequested)
    }

    @Test func testFailedPauseCannotSendRawTextAndCanRetry() {
        var state = ComposerPolishState()
        state.recordCompletion(text: "嗯，发布那个版本", outcome: .failed)
        #expect(state.sendAction(for: "嗯，发布那个版本") == .polish)
        #expect(state.needsRetry)

        state.beginProcessing()
        #expect(state.sendAction(for: "嗯，发布那个版本") == .wait)
        state.recordCompletion(text: "发布那个版本。", outcome: .succeeded)
        #expect(state.sendAction(for: "发布那个版本。") == .send)
        #expect(!state.needsRetry)
    }

    @Test func testCompletedRecognitionWithoutPolishIsNotReadyToSend() {
        var state = ComposerPolishState()
        state.recordCompletion(text: "raw transcript", outcome: .notRequested)
        #expect(state.sendAction(for: "raw transcript") == .polish)
    }

    @Test func testSendUsesExactlyTheSuccessfulPreviewAndEditsRequireANewPreview() {
        var state = ComposerPolishState()
        state.recordCompletion(text: "Reviewed preview", outcome: .succeeded)
        #expect(state.sendAction(for: "Reviewed preview") == .send)
        #expect(state.sendAction(for: "Edited draft") == .polish)
    }

    @Test func testUnchangedSuccessfulResultStillCountsAsPolished() {
        var state = ComposerPolishState()
        state.beginProcessing()
        state.recordCompletion(text: "Already correct.", outcome: .succeeded)
        #expect(state.sendAction(for: "Already correct.") == .send)
    }

    @Test func testRepeatedFailureAndResetNeverLeaveAReadyDraft() {
        var state = ComposerPolishState()
        state.recordCompletion(text: "draft", outcome: .succeeded)
        state.beginProcessing()
        state.recordCompletion(text: "draft", outcome: .failed)
        #expect(state.sendAction(for: "draft") == .polish)
        state = ComposerPolishState()
        #expect(state.sendAction(for: "draft") == .polish)
        #expect(!state.needsRetry)
    }

    @Test func testComposerAutomaticallyPolishesQuickModeAndPreservesSelectedModes() {
        #expect(!ComposerPolishState.processingMode(for: .direct).prompt.isEmpty)
        #expect(ComposerPolishState.processingMode(for: .translate).prompt == ProcessingMode.translate.prompt)
        #expect(ComposerPolishState.processingMode(for: .formalWriting).prompt == ProcessingMode.formalWriting.prompt)
    }
}
