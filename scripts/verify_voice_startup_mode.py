"""Offline CLT check of production mode migration and startup selection; no audio or network."""

import argparse
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sdk", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
source = (root / "macos/VoxLog/UI/AppState.swift").read_text()
# Compile the unchanged production model without the unrelated SwiftUI app state.
model = source.split("// MARK: - Processing Mode\n", 1)[1].split(
    "// MARK: - Audio Level", 1
)[0]
with tempfile.TemporaryDirectory(prefix="vox-startup-mode-") as temp:
    directory = Path(temp)
    (directory / "Mode.swift").write_text(
        'import Foundation\nfunc L(_ zh: String, _ en: String) -> String { en }\n' + model
    )
    (directory / "main.swift").write_text(r'''
import Foundation
func check(_ condition: Bool, _ message: String) {
    guard condition else { print("FAIL: " + message); exit(1) }
}
let url = URL(fileURLWithPath: CommandLine.arguments[1]).appendingPathComponent("modes.json")
let storage = ModeStorage(fileURL: url)
var polish = ProcessingMode.formalWriting
polish.name = "Voice Polish1"
polish.prompt = "My saved polish instructions: {text}"
try storage.save([.direct, polish, .promptOptimize, .translate, .commandMode])
let before = try Data(contentsOf: url)
let legacy = storage.load()
let selected = ProcessingMode.startupMode(in: legacy)
check(selected.id == polish.id, "legacy configuration must select saved voice polish")
check(selected.prompt == polish.prompt && selected.name == polish.name, "preserve customized polish")
let after = try Data(contentsOf: url)
check(before == after, "startup must not rewrite user mode configuration")
check(ProcessingMode.startupMode(in: [.direct, polish, .smartDirect]).isSmartDirect, "keep existing smart selection")
check(ProcessingMode.startupMode(in: [.direct]).id == ProcessingMode.directId, "respect quick-only configuration")
check(ProcessingMode.startupMode(in: []).id == ProcessingMode.directId, "empty configuration fallback")
print("PASS: legacy polish, custom prompt, unchanged storage, smart selection, quick-only and empty fallback")
''')
    executable = directory / "check"
    subprocess.run([
        "swiftc", "-sdk", args.sdk, str(directory / "Mode.swift"),
        str(root / "macos/VoxLog/Services/ModeStorage.swift"),
        str(directory / "main.swift"), "-o", str(executable),
    ], check=True, timeout=90)
    subprocess.run([str(executable), str(directory)], check=True, timeout=30)
