"""Exercise the built CLI's failure exits on synthetic data; no real models/network."""

import fcntl
from pathlib import Path
import subprocess
import tempfile


def main():
    root = Path(__file__).resolve().parents[1]
    binary = root / "build/model-import/model-import"
    with tempfile.TemporaryDirectory(prefix="vox-cli-smoke-") as temporary:
        base = Path(temporary).resolve()
        store = base / "store"
        source = base / "source"
        store.mkdir(mode=0o700)
        source.mkdir(mode=0o700)
        for arguments, expected in [
            ([], 2),
            (["verify", str(store)], 1),
            (["verify", str(base / "absent")], 1),
            (["import", str(store)], 2),
            (["import", str(store), str(source)], 1),
        ]:
            result = subprocess.run(
                [str(binary), *arguments], capture_output=True, text=True, timeout=15
            )
            assert result.returncode == expected, result.stderr
            assert not result.stdout, "Failure must not emit a verified model receipt"
            if expected == 1:
                assert "Model operation failed: [" in result.stderr
                assert str(base) not in result.stderr, "Failure diagnostics must not leak source paths"
        with (store / ".writer.lock").open("rb+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = subprocess.run([str(binary), "import", str(store), str(source)],
                                    capture_output=True, text=True, timeout=15)
            assert result.returncode == 1 and "[busy]" in result.stderr
            assert not result.stdout and str(base) not in result.stderr
            assert (store / ".writer.lock").exists()
        assert list((store / "staging").iterdir()) == []
        assert list(source.iterdir()) == []
        assert not (base / "absent").exists()
        assert list((store / "models/qwen3-asr-0.6b").iterdir()) == []
    print("Model import CLI: 6 exit cases (including lock contention) and 4 preservation checks passed")


if __name__ == "__main__":
    main()
