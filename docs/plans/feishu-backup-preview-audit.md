# macOS preview audit

Model verified: claude-opus-5-5; safe-mode, supplied patch only, no tool execution.

# Review: macOS GUI PATH fix and packaging patch

## Findings

**1. `engine/cli_environment.py` and its test are untracked, so the commit can crash the engine on startup (high).**
Git status shows `?? engine/cli_environment.py` and `?? tests/test_cli_environment.py`. `engine.py` now imports this module at the top of the file. If the commit includes `engine.py` without the new module, every non-worktree build fails with an `ImportError` when the engine starts. The preview only worked because the worktree's filesystem had the untracked file. Add both files to the commit, and rebuild from a clean checkout of the commit to confirm.

**2. `CFBundleVersion` is now overwritten with the marketing version (medium, depends on the source plist).**
If `VoxLog/Resources/Info.plist` holds a build number in `CFBundleVersion`, that number is replaced by `$VERSION`. This can cause three problems:
- The build number can go backwards (e.g. `57` becomes `0.4.1`), which breaks LaunchServices and updater version ordering.
- Rebuilding the same version cannot produce a strictly increasing build number. TestFlight requires one, and the recent commits mention a TestFlight handoff.
- If `$VERSION` can contain anything other than dot-separated integers (`v0.4.1`, `0.4.1-preview`, `git describe` output), it produces an invalid version string.

Either keep `CFBundleVersion` from the source plist or feed it a separate `BUILD_NUMBER`, and validate `$VERSION` before writing it. Also, if `VERSION` can be empty or unset here, `Set` will write an empty string or abort under `set -u`. Guard it.

**3. Appending the new directories after the existing PATH lets `/usr/bin` stubs win (low).**
With the Finder PATH `/usr/bin:/bin`, `/usr/bin/python3` and `/usr/bin/git` still take precedence over the Homebrew versions for anything the CLI agent runs. On a machine without the Command Line Tools, `/usr/bin/python3` and `/usr/bin/git` are xcode-select shims that pop an install dialog from a background GUI app. The fix does not regress the `claude` case, since `claude` is not in `/usr/bin`. However, child tool behavior still differs from Terminal. Consider prepending the added directories when the inherited PATH is exactly the launchd default (`/usr/bin:/bin:/usr/sbin:/sbin`), and appending them otherwise.

## Limitations

- **Other spawn sites:** I only saw the one `create_subprocess_exec` call. Any other place that launches or checks the CLI still uses the Finder PATH and will still fail. This includes `shutil.which("claude")` availability checks, `--version` probes, other adapters such as codex or gemini, and `subprocess.run` calls elsewhere.
- **PATH lookup:** `create_subprocess_exec` resolves a bare command name through the `env` PATH (CPython uses `os.get_exec_path(env)`), so the patched call is correct. This only holds if `cmd[0]` is a bare name or an absolute path. It does not help if the name was resolved earlier against `os.environ`.
- **Install locations:** Only `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin` are covered. `claude` installed through nvm, volta, bun, `~/.npm-global` or `~/.claude/local` still won't be found. This is not a regression, but it is a coverage gap.
- **Unseen code:** I did not see the rest of `build_voxagent_dmg.sh`, including where `VERSION` is defined, `set -euo pipefail`, and codesign ordering. I also did not see the source `Info.plist`, so I couldn't confirm that `Set` targets keys that exist; PlistBuddy `Set` fails on missing keys.
- **Verification:** I ran nothing. The tests look correct as written: the env shebang chain resolves through the child PATH, `HOME` is patched before `Path.home()` is called, and the `darwin` monkeypatch lets the tests run on Linux CI.

## Resolution

- New CLI environment module and tests explicitly staged with engine import.
- Marketing version validated as x.y.z; separate numeric BUILD_NUMBER. Preview uses 4.1.1 / 4.1.1001.
- Preserve existing PATH precedence intentionally; do not silently replace user/system tool selection. Startup CLI diagnostics now use same helper. Nonstandard nvm/volta install locations remain unsupported unless present in inherited PATH.
- Simulated Finder PATH can execute actual Claude Code --version (2.1.280); this is not an AI task end-to-end test.
- Full Python regression before diagnostics addition: 1353 passed, 4 skipped. Final focused tests including diagnostics: 17 passed. macOS XCTest still unavailable in CommandLineTools-only environment.
- No second model review after these resolutions.
