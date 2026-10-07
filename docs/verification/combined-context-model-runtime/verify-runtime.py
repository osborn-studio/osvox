"""Verify archived evidence against an explicitly supplied owned Git fixture."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo", type=Path, required=True)
parser.add_argument("--runtime-tree", type=Path, required=True)
args = parser.parse_args()
p = Path(__file__).resolve().parent
pins = json.loads((p / "verifier-binding.json").read_text(encoding="utf-8"))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


evidence = {}
require(
    hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == pins["sha256"],
    "verifier bytes changed",
)
required = {
    "runtime-updated-binding.json",
    "full-python-runtime-corrected.log",
    "ruff-runtime.log",
    "swift-build-runtime.log",
    "runtime-stages.json",
    "revocation-audit.json",
}
require(set(pins["evidenceSHA256"]) == required, "incomplete evidence pins")
for name, digest in pins["evidenceSHA256"].items():
    data = (p / name).read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "evidence bytes changed: " + name)
    evidence[name] = data.decode("utf-8")
binding = json.loads(evidence["runtime-updated-binding.json"])
require(
    re.fullmatch(r"[0-9a-f]{40}", binding["syntheticCommit"]) is not None, "commit must be full SHA"
)
env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
env["GIT_CONFIG_NOSYSTEM"] = "1"
env["GIT_CONFIG_GLOBAL"] = os.devnull
repo, tree = args.repo.resolve(strict=True), args.runtime_tree.resolve(strict=True)
with tempfile.TemporaryDirectory(prefix="vox-evidence-index-") as temp:
    env["GIT_INDEX_FILE"] = str(Path(temp) / "index")

    def git(*command):
        return subprocess.run(
            ["git", "-C", str(repo), "--work-tree=" + str(tree), *command],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    git("read-tree", binding["syntheticCommit"])
    require(
        git("rev-parse", binding["syntheticCommit"] + "^{tree}").strip() == binding["tree"],
        "tree mismatch",
    )
    git("diff", "--exit-code", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none")
    require(
        not git("ls-files", "--others", "--exclude-standard").strip(), "untracked nonignored source"
    )
summary = evidence["full-python-runtime-corrected.log"].strip().splitlines()[-1]
require(
    re.fullmatch(r"2012 passed, 4 skipped, 1 warning in [0-9.]+s \(.*\)", summary) is not None,
    "unexpected final test summary",
)
require("All checks passed!" in evidence["ruff-runtime.log"], "ruff result missing")
require("Build complete!" in evidence["swift-build-runtime.log"], "Swift result missing")
rows = json.loads(evidence["runtime-stages.json"])
require(len(rows) == 13 and all(x["observedCommandExit"] == 0 for x in rows), "stage failure")
a = json.loads(evidence["revocation-audit.json"])
require(
    a["modelUsage"]["claude-sonnet-5-5"]["canonicalModel"] == "claude-sonnet-5-5", "wrong model"
)
require(a["modelUsage"]["claude-sonnet-5-5"]["provider"] == "firstParty", "wrong provider")
print(
    "PASS pinned archived evidence and tracked/nonignored synthetic source; ignored build outputs excluded; not authenticated or release/device/remote CI acceptance"
)
