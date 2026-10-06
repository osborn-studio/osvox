# Scoped Sonnet 5.5 review disposition

Actual JSON modelUsage/canonicalModel confirms claude-sonnet-5-5, first-party provider, is_error=false for protocol re-audit and both native scoped reviews. Low effort, tool-less, slash commands disabled, bounded execution. The earlier protocol90s and whole-native150s timeouts remain NOT_PASS; no silent model substitution.

Protocol review found no shown blocker but assumed omitted membership/DTO/transaction helpers. Independent tests cover denied membership before snapshot errors, no budget reservation/insertion on mismatch, revoked replay denial and the literal legacy fingerprint golden.

Native delta findings: scope-less legacy setters remain a limited internal compatibility surface; production bindings are scoped and concrete-project writes require pinned scope. Alleged one-sided snapshot hole was rejected against existing pair guards and new partial-record tests. Preflight authorization/catalog checks were added; server remains final authority. GET-only reconciliation is now universal for unknown writes. Repeated begin/clear preserving attribution is intentional until explicit new input. Edit recovery retains exact original pair; stale catalogs clear or report stale.

Contextual follow-up reported no confirmed blocker in provided snippets. Pair-wise attribution derivation replaces per-field fallback. Catalog scope and view account-change reset were added and observed in synthetic GUI. Alleged weaker repository validator was checked against exact ASCII/canonical validators and tests. Unknown writes remain a retained unresolved state, with explicit non-destructive archive/undo; they are not silently retried or treated as missing.

These are scoped static reviews and dispositions, not full product/release audit PASS. Signed Keychain/device acceptance, operator corrupt/key-loss recovery, archive browsing/retention and explicit team publication remain pending. Final universal GET-only change has its own separately retained scoped audit result.

Final GET-only review completed with actual claude-sonnet-5-5 model proof, no visible security blockers. Nonblocking liveness debt: missing/expired request receipts remain unknown; explicit archive/undo stays reachable through retained archivablePending (covered by existing harness). Error classification still conflates network failure and invalid contradictory receipts. IDs are validated by encrypted-store record validation and decoded wire types; they are nonce identifiers, not credentials. View label now explicitly says read-only verification. Durable-finalize failure and no further writes remain harness traps. This review omitted helper implementations and is not a global approval.

## Item-by-item disposition (supersedes broad summaries)

| Review/item | Disposition | Evidence and remaining limit |
|---|---|---|
| Delta1 nil frozen account scope | OPEN compatibility debt | Production view uses scoped setters; concrete-project mutation rejects nil. Legacy unscoped setters with unassigned input can still reach mutate when identity/snapshot scope is nil. This is **not** universally fail-closed; no claim of full closure. |
| Delta2 partial saved pair | Rejected against source | Both stores already require both-or-neither; new partial request/input fixtures rejected. |
| Delta3 submit catalog preflight | Implemented | GET authorization/catalog before assigned create; server atomic expectedRepositoryId guard and race409 harness. |
| Delta4 replay context missing | Implemented beyond review | retryUncertain now always delegates to GET-only reconcile; unassigned/edit fixtures updated, mutation counts unchanged through reconciliation. |
| Delta5 freeze/reset idempotency | Intentional | ContextProjectDraft.begin idempotent; clear text does not change frozen attribution, explicit Start new input resets. Assigned/unassigned GUI observation. |
| Delta6 recovery attribution | Implemented | Snapshot derived as one pair; original-reference edits never use new-input fallback; restore compares source pair. |
| Delta7 stale status | Implemented | Epoch/frozen catalog result reports stale; clear catalogs on failure/scope change. |
| Context1 per-field metadata fallback | Implemented | Single tuple and reference branch, no picker fallback for edit/withdraw. |
| Context2 catalog scope | Implemented | catalogScope pins selection; view scope observer clears text/catalog. Synthetic switch menu only unassigned. |
| Context3 repository validator mismatch | Rejected within shown validators | Catalog isValid fullmatch ASCII owner/repo; saved validators anchored ASCII, byte200, whitespace/dot checks. Existing canonical ASCII cannot represent dot-only segments or Unicode whitespace. Partial pairs and invalid catalog tested; no claim about all unrelated parsers. |
| Context4 unknown dead-end | Retained product debt | pendingWrite/stagedRequest feeds archivablePending. Explicit archive/undo requires healthy store, no in-flight/draft/unsubmitted recovery and empty/original editor; unavailable keys/capacity/divergent editor can block archive. Not “always reachable”; originals retained. |
| Final1 permanent unknown | Accepted safety tradeoff, recovery debt OPEN | No missing receipt authorizes replay. Archive preconditions above; key-loss/capacity/operator recovery still pending. |
| Final2 observed baseline contradiction | New fix under verification | observed exact nonce without exact committed revision now throws invalid instead of returning not-observed. |
| Final3 conflated diagnostics | New fix under verification | Failure.invalid renders invalid-receipt identity/receipt diagnostic; transport failures remain unknown. Scope/invalid syntax share invalid category; not a fully granular taxonomy. |
| Final4 IDs in paths | Source-validated | Immutable stores and DTO identifier validators reject separators/control/oversize; nonce IDs are not bearer credentials. No new secrets in URLs. |
| Final5 helper/view/test scope | Independently covered, audit limitation retained | View says read-only; tests prohibit mutation in reconciliation and cover durable-finalize failure. Scoped review omitted helper implementations; not full release approval. |

## Follow-up corrections — local development after 8bcfc6b

Delta1 is now implemented for all new writes and offline input saves: mutate requires a frozen accountScope equal to currentScope even for unassigned inputs; save requires matching identity and, for new inputs, matching frozen scope. Legacy scope-less text stays visible but cannot be persisted/dispatched or auto-adopted. Tests explicitly initialize intended fixture scopes and trap nil-scope HTTP/save with unchanged encrypted bytes. A fixture initially used the wrong scope for a capacity test; it failed and was corrected to the intended deniedScope, not counted as a pass.

Final2 observed baseline now fails as contradictory proof. Final3 distinguishes invalid receipt/identity from transport unknown. Actual subsequent Sonnet diagnostic review found that local installed-finalization errors could be overwritten: the first follow-up snapshot still had acceptWrite throwing invalid. Its B1 blocker is retained in private-scope-final-sonnet.json, and the code now throws separate Failure.durability at both installed branches. Final regression includes GET-only observed receipt with installed local confirmation and checks retained unknown/durability, zero mutation. A separate correction re-audit is retained; no earlier B1 result is called PASS.

Remaining nonblocking scope-review issues: invalid-receipt covers several identity/size/validation failures; NSCocoa errors can include local file I/O. The UI mentions identity verification too, but taxonomy is not fully granular. Offline save may report unavailable after an actual encrypted save if the final scope check throws; original bytes remain. Stage permits nil before loading the record's authenticated scope, while new input saving refuses nil; this is intentional. Local Keychain/corruption recovery and permanent-unknown liveness remain product debt.

Correction re-audit: private-scope-correction-sonnet.json confirms actual claude-sonnet-5-5/provider firstParty and closes B1 in the shown path; no visible delta blockers, helper/whole-product limits remain. bindSubmission explicitly accepts identical fingerprints and rejects a different one under a process lock; existing harness covers same-request/finalize isolation. Immutable record validators pin path component identifiers. Archive never deletes the retained ciphertext; review does not establish absence or remove the original server intent. Duplicate reset calls are intentional around didSet clearing because nonempty tag can refreeze between fields; not casually removed as cosmetic.
