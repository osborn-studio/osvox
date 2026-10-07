# Native weekly review audit disposition

Both bounded, tools-disabled Claude CLI calls used explicit
`--model claude-sonnet-5-5`. Their JSON `modelUsage` contains only
`claude-sonnet-5-5`, canonicalModel `claude-sonnet-5-5`, firstParty provider.
Both returned substantive static verdicts; neither claims executable testing.
No model fallback or shared CLI configuration change occurred.

## First review

`native-weekly-sonnet.json` identified real draft-loss and cross-page identity
risks. Fixes: separate `hasDraft` keeps an emptied editor alive; disable date
changes during editing; same-week dates do not reset; clear-on-leave is disclosed;
explicit reload says it clears drafts. Session identity is pinned across every
page and before/after asynchronous reads; account changes clear prior pages and
editable derivatives. The regression harness exercises these paths.

Cursor `+` handling was conditional: the actual producer/strict contract uses
unpadded base64url, not general base64. Response and direct client request guards
now enforce its alphabet. Streaming response accumulation stops at 4 MB, rather
than only checking an already buffered result. UI includes page limit/progress,
server notices, target/transport status and repository attribution. Source rows
are accessible grouped elements; timestamps are explicit ISO offsets, while week
selection and bounds use Asia/Shanghai. No audible VoiceOver claim is made.

## Second review and final narrow fixes

`native-weekly-sonnet-verdict.json` reports no confirmed blockers within the
supplied scope, plus a low-risk ICU trailing-newline repository regex finding.
Rejecting all repository whitespace closes that issue, with a real production
DTO regression. Direct client cursor validation rejects noncanonical input before
HTTP; a regression confirms zero calls. `onAppear` initializes only an empty
week, avoiding redundant appearance reset. The reviewer saw the pre-compilation
snapshot of `monday`; its isolation question was resolved by making this pure
function `nonisolated`. Both real Swift harnesses and the full native package
build verify the resulting source. No claim that Claude ran these checks.

## Still open

A volatile editor has no immediate push revocation and native OS copy remains
possible. Future publication/save must revalidate current source revision,
withdrawal and permission for every cited source. Salt and redirect safety remain
covered by the existing production client harness; the reviewer did not see all
of those implementations. SwiftUI layout, actual VoiceOver speech and human
multi-device acceptance remain outstanding. Per-byte network performance and
duplicate JSON-key parser behavior were noted as limitations, not confirmed
security blockers. This slice is not a complete P01/P02 product delivery.
