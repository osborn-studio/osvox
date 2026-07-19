"""Download the SenseVoice ASR bundle and Silero VAD model.

Usage: .venv/bin/python scripts/fetch_sherpa_model.py [--dest DIR]
Idempotent: skips download when the model files already exist.
"""

from __future__ import annotations

import argparse
import sys
import tarfile
import urllib.request
from pathlib import Path

BUNDLE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{BUNDLE}.tar.bz2"
VAD_FILE = "silero_vad.onnx"
VAD_URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{VAD_FILE}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", default=str(Path.home() / ".voxagent" / "models"))
    args = parser.parse_args()

    dest = Path(args.dest).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    model_dir = dest / BUNDLE
    if (model_dir / "model.int8.onnx").exists() and (model_dir / "tokens.txt").exists():
        print(f"ASR model already present: {model_dir}")
    else:
        archive = dest / f"{BUNDLE}.tar.bz2"
        print(f"downloading {URL} ...")
        urllib.request.urlretrieve(URL, archive)
        print("extracting ASR model ...")
        with tarfile.open(archive, "r:bz2") as tar:
            tar.extractall(dest, filter="data")
        archive.unlink()
    required_asr_files = (model_dir / "model.int8.onnx", model_dir / "tokens.txt")
    if not all(path.exists() for path in required_asr_files):
        print(f"extraction did not produce all required files in {model_dir}", file=sys.stderr)
        return 1

    vad_path = dest / VAD_FILE
    if vad_path.exists():
        print(f"VAD model already present: {vad_path}")
    else:
        print(f"downloading {VAD_URL} ...")
        urllib.request.urlretrieve(VAD_URL, vad_path)
    if not vad_path.exists() or vad_path.stat().st_size == 0:
        print(f"download did not produce {vad_path}", file=sys.stderr)
        return 1
    print(f"models ready: {model_dir}, {vad_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
