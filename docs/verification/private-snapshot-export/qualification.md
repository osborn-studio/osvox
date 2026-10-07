# Private opaque snapshot export

Synthetic-only qualification: sixteen export tests plus twenty-two inventory tests passed; Ruff passed. Actual Sonnet5.5 firstParty final2 review found no blockers under trusted same-user scope. Earlier blockers and full verdict preserved. No real user store was opened, exported or modified.

The CLI creates one new private JSON bundle, not a directory. It reads bounded Inputs or Drafts snapshots under the cooperating-writer lock, then releases that lock before destination I/O. A private staging file is fully written before create-only publication; an existing destination is refused. Cleanup warnings after publication are reported separately. Empty storage is refused. Source bytes, filenames, source SHA-256 and base64 payloads remain opaque. No Keychain access, decryption, authentication or restore occurs. Destination readback and crash durability are not established. Treat bundles as private data; hashes are not an authenticity guarantee.

Example for an administrator-selected synthetic or verified source (never inferred automatically):

```bash
python3 scripts/export_context_private_snapshots.py --root /absolute/private-vault --boundary /absolute/private-parent --store Inputs --output /absolute/private-parent/exports/new-bundle.json
```

Boundary and output parent must be owned private directories; output must be outside the vault and not already exist. CLI stdout only reports counts/status, not payloads or source paths. This is an operator tool, not a GUI recovery flow. Do not use the opaque bundle as proof that lost keys or damaged snapshots are recoverable. Failure retains originals; a private incomplete staging file may remain if filesystem cleanup itself fails. Only explicitly operator-selected exports should be attempted.
