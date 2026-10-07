"""Verify archived evidence against an explicitly supplied owned Git fixture."""

import argparse
import hashlib
import json
import os
import re
import stat
import unicodedata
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
            [
                "git",
                "--no-replace-objects",
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.autocrlf=false",
                "-C",
                str(repo),
                "--work-tree=" + str(tree),
                *command,
            ],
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
    listing = git("ls-tree", "-r", "-z", "--full-tree", binding["syntheticCommit"])
    folded_paths = set()
    directory_spellings = {}
    for record in listing.rstrip("\0").split("\0"):
        metadata, name = record.split("\t", 1)
        mode, kind, oid = metadata.split()
        require(name.casefold() not in folded_paths, "case-colliding source paths")
        folded_paths.add(name.casefold())
        relative = Path(name)
        for depth in range(1, len(relative.parts) + 1):
            original = relative.parts[:depth]
            normalized = tuple(unicodedata.normalize("NFD", part).casefold() for part in original)
            require(
                normalized not in directory_spellings
                or directory_spellings[normalized] == original,
                "filesystem-colliding source prefixes",
            )
            directory_spellings[normalized] = original
        require(not relative.is_absolute() and ".." not in relative.parts, "unsafe source path")
        target = tree / relative
        for ancestor in relative.parents:
            require(not (tree / ancestor).is_symlink(), "symlink source ancestor")
        info = target.lstat()
        if mode == "120000":
            require(stat.S_ISLNK(info.st_mode), "missing source symlink")
            data = os.fsencode(os.readlink(target))
        else:
            require(
                kind == "blob" and mode in ("100644", "100755") and stat.S_ISREG(info.st_mode),
                "unexpected source mode",
            )
            require(
                bool(info.st_mode & 0o111) == (mode == "100755"), "source executable mode changed"
            )
            data = target.read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
        require(actual == oid, "raw source bytes changed: " + name)
    # Generated paths are explicitly outside source validation; do not traverse them.
    def fail_walk(error):
        raise RuntimeError("source directory could not be inspected") from error

    for directory, subdirs, files in os.walk(tree, followlinks=False, onerror=fail_walk):
        require(
            not any(
                unicodedata.normalize("NFD", name).casefold() == ".git" for name in subdirs + files
            ),
            "unexpected Git metadata in source",
        )
        relative_directory = Path(directory).relative_to(tree)
        subdirs[:] = [
            name
            for name in subdirs
            if str(relative_directory / name)
            not in ("build", "macos/.build", ".pytest_cache", ".ruff_cache")
        ]
    extras = git("ls-files", "--others", "-z").rstrip("\0").split("\0")
    for name in filter(None, extras):
        generated = name.startswith(
            ("build/", "macos/.build/", ".pytest_cache/", ".ruff_cache/")
        ) or ("__pycache__/" in name and name.endswith(".pyc"))
        require(generated, "untracked source: " + name)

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
    "PASS pinned archived evidence and tracked raw synthetic source; explicit generated build/cache paths excluded; not authenticated or release/device/remote CI acceptance"
)
