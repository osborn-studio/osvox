# Polish live translation acceptance — 2026-09-28

User authorized 30 synthetic samples using the current saved Polish configuration.
No personal chat, microphone recording, or Feishu request was used.

Provider: `bailian`; model: `qwen3.8-omni-flash`; preference domain:
`com.osborn.voxagent`. Credentials stayed in the OS keychain.

The saved model was initially rejected by the older translation capability list.
Added the exact model (excluding realtime variants), its `reasoning_effort: none`
and `modalities: [text]` request parameters, and a regression test. Existing model
configuration and defaults were preserved.

## Evidence

- Offline MessageTranslationHarness regression groups: 4 passed.
- Real requests: 30/30 returned translations, no request error.
- Source/output semantic review: all 30 retain the intended literal meaning,
  including negation, conditions, uncertainty, numeric units and thresholds.
- Code fences, inline code, URLs and template tokens retained; questions and
  prompt-injection examples translated as data, not executed.
- Existing Chinese remains unchanged. Paragraphs/list order retained.
- “coding group” is ambiguous: output “编码组” is defensible literal translation;
  without context the model cannot infer the user's intended “编程群”.
- `<think>note</think>` remains literal markup, including `note`; this avoids
  stripping or executing markup, at the cost of leaving that embedded token English.

Median latency: 2.06s; range 1.54–4.62s.

Local evidence SHA-256: `2d85e0da5c660778780fb73c8ab37c3199e150be534df8b7846a790ed8c10a7d`.
Raw synthetic results are in ignored `build/translation-live-omni/live-results.json`.
This verifies transport and sample meaning, not a guarantee for all translations.
Installed-app GUI and second-Mac acceptance remain separate release gates.
