import pathlib
import json
import subprocess
import os

p = pathlib.Path(__file__).resolve().parent
binding = json.loads((p / "runtime-updated-binding.json").read_text())
env = dict(os.environ, GIT_INDEX_FILE=str(p / "final-runtime-index"))
subprocess.run(["git", "read-tree", binding["syntheticCommit"]], env=env, check=True)
subprocess.run(
    ["git", "--work-tree=" + str(p / "runtime-tree"), "diff", "--exit-code", "--no-ext-diff"],
    env=env,
    check=True,
)
assert "2012 passed, 4 skipped" in (p / "full-python-runtime-corrected.log").read_text()
assert "All checks passed!" in (p / "ruff-runtime.log").read_text()
assert "Build complete!" in (p / "swift-build-runtime.log").read_text()
rows = json.loads((p / "runtime-stages.json").read_text())
assert len(rows) == 13 and all(x["observedCommandExit"] == 0 for x in rows)
a = json.loads((p / "revocation-audit.json").read_text())
assert (
    a["modelUsage"]["claude-sonnet-5-5"]["canonicalModel"] == "claude-sonnet-5-5"
    and a["modelUsage"]["claude-sonnet-5-5"]["provider"] == "firstParty"
)
print(
    "PASS frozen combined runtime tree, full Python/Swift/Ruff, thirteen completed commands and actual scoped model receipt; not release/device/remote CI acceptance"
)
