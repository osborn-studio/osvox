"""Download the SenseVoice model bundle for the sherpa ASR adapter.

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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", default=str(Path.home() / ".voxlog" / "models"))
    args = parser.parse_args()

    dest = Path(args.dest).expanduser()
    model_dir = dest / BUNDLE
    if (model_dir / "model.int8.onnx").exists() and (model_dir / "tokens.txt").exists():
        print(f"model already present: {model_dir}")
        return 0

    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"{BUNDLE}.tar.bz2"
    print(f"downloading {URL} ...")
    urllib.request.urlretrieve(URL, archive)
    print("extracting ...")
    with tarfile.open(archive, "r:bz2") as tar:
        tar.extractall(dest, filter="data")
    archive.unlink()
    if not (model_dir / "model.int8.onnx").exists():
        print(f"extraction did not produce {model_dir}/model.int8.onnx", file=sys.stderr)
        return 1
    print(f"model ready: {model_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
