"""Offline check of the production composer polish coordinator, without audio or API calls."""
import argparse
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sdk", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="vox-composer-polish-") as temp:
    executable = Path(temp) / "check"
    subprocess.run([
        "swiftc", "-sdk", args.sdk, "-swift-version", "5",
        "-D", "COMPOSER_POLISH_HARNESS", "-parse-as-library",
        str(root / "macos/VoxLog/UI/Chat/ComposerPolishCoordinator.swift"),
        str(root / "macos/VoxLogTests/ComposerPolishHarness.swift"),
        "-o", str(executable),
    ], check=True, timeout=90)
    subprocess.run([str(executable)], check=True, timeout=30)
