# Private storage metadata inventory

Run `python3 scripts/inspect_context_private_storage.py` on the owning Mac, or supply an isolated `--root` and trusted ancestor `--boundary`. The default root is `~/Library/Application Support/VoxAgentPrivateContext`. No sudo is required.

The tool emits aggregate JSON only, without paths, file names, ciphertext, plaintext, Keychain access or network requests. It never creates, repairs, deletes or migrates files. Exit 0 means metadata checks did not flag a limit; exit 1 requires operator investigation; exit 2 means the boundary/ancestor check refused inspection. None proves encrypted content is authentic or recoverable.

Each store scan stops at the 257th direct entry. `countsComplete=false` means reported totals are lower bounds; false capacity flags then cannot prove unused capacity. Snapshot/byte totals include recognized names with safe metadata, not all filesystem storage. Foreign and orphan entries consume the entry limit. Decisions are recognized only in Requests. Archived copies have independent limits. Directory enumeration is intentionally unsorted and does not load full lists.

No cooperating store lock is acquired: observations can change while the app writes. Descriptor-relative file metadata and no-follow directory opens limit static link attacks; hostile same-user concurrent ancestor replacement is outside this diagnostic's guarantee. Never use this output as authorization to remove files, reset keys or replay requests.

## Operator guidance (additive JSON fields)

`operatorActions` contains only fixed store names and advice codes; `mutationAuthorization` is always `NONE`. Advice is an investigation plan, never permission to remove ciphertext, change ownership, reset a key, or replay a request.

- `CHECK_OWNER_PERMISSIONS_AND_VOLUME`: have the owning user inspect access and volume availability; do not run a blanket chmod or key reset.
- `COUNTS_INCOMPLETE_DO_NOT_ASSUME_FREE_CAPACITY`: totals are incomplete; a false capacity flag cannot prove room for new writes.
- `PRESERVE_UNSAFE_ENTRIES_FOR_OWNER_REVIEW` and `PRESERVE_UNKNOWN_AND_TEMP_ENTRIES`: retain these files for a separately reviewed recovery/export procedure. Their contents and origins remain unknown.
- `PAUSE_NEW_ALLOCATIONS_AND_PLAN_VERIFIED_EXPORT`: avoid new allocations while arranging a verified, authorized export/retention plan. This tool does not pause the App or perform an export.
- `CHECK_EXPECTED_STORE_LOCATION_NO_KEY_RESET`: the directory was not found; check the intended storage location. This does not establish key loss or an empty recoverable vault.

An empty advice list means only that this bounded metadata observation raised no listed action. It is not proof of content authentication, key availability, durability, or recoverability. Existing exit-code meanings remain unchanged.

Initial osstack task_ad05821e / loop_2f77a49a-da04-46b1-b739-e84c5b1b1233 / run_b464c83a-908c-4eea-950c-557791eb5d0c passed 18 synthetic tests, Ruff and diff verification. Subsequent classification and incomplete-count fixes passed 20 synthetic tests and Ruff locally. No live user vault was inspected. Final osstack task_private_inventory_final / loop_8f28b2be-f4c8-4751-b72c-8537fdbb9b73 / run_8dd8481e-d9b9-43dc-b797-929c7d450863 passed 20 tests, Ruff and diff verification. Actual Sonnet 5.5 static audit completed (canonicalModel claude-sonnet-5-5, firstParty, is_error=false). Following review, foreign/orphan entries require investigation and refused/incomplete scans cannot report complete counts; those changes passed 20 tests and Ruff independently. Not a recovery or installed-GUI acceptance.

## Audit disposition and limits

The nine findings do not establish recovery. Ancestor replacement races, macOS ACLs and authenticated minimum ciphertext sizes remain explicitly outside this metadata diagnostic; no claim of dynamic adversarial protection or decryptability. Foreign/orphan names now cause ACTION_REQUIRED without following them or reading bytes. Their sizes are deliberately excluded from the writer-aligned recognized-byte quota. Missing storage is explicitly NOT_FOUND rather than a healthy vault. Entry capacity at 256 includes every name; decisions share request byte limits but not the 64 active-scope snapshot count. Store limits match production writer constants; tests pin the current values. Unsafe/unavailable scans now have countsComplete=false. Generic open errors retain the conservative UNAVAILABLE status rather than distinguishing every unsafe errno. No file cleanup, key reset, tenant call or live user-vault scan was performed. Audit JSON is retained locally under build/context-projects/private-inventory-sonnet.json.
