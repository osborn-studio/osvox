# Archived verifier isolation repair

Base: main `195c35cc6e8179bb84be05d42cc09309ab3d3c9c`.

The verifier compares raw tracked blob bytes and file modes, ignoring Git replacement references and disabling fsmonitor/autocrlf. It refuses non-generated extra source regardless of ignore rules, path normalization collisions, hidden Git metadata and unreadable directories. Evidence bytes are parsed only after their pinned digest is verified.

All audit rounds are retained; earlier blockers remain visible. Final-v4 binds the final verifier bytes and the actual Claude Sonnet 5.5 firstParty verdict. Local osstack results and synthetic negative checks are recorded in verification.json. The archived runtime commit must be available in the explicit repository argument; this is not a fresh-clone test or a new full-suite run.

Generated build/cache paths remain excluded. These checksums are unauthenticated. No device, GUI, release signing, cloud activation or production acceptance is implied.
