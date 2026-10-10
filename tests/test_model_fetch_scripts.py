"""T31: the operator scripts only install verified, pinned model manifests.

No test touches the network: archives are built in memory and the fetcher is
injected.
"""

from __future__ import annotations

import hashlib
import io
import tarfile
from pathlib import Path

from engine.model_cache import ModelManifest, active_revision
from scripts import fetch_sherpa_model, pin_model_manifest

PREFIX = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
MEMBERS = {"model.int8.onnx": b"weights" * 50, "tokens.txt": b"a\nb\n"}


def build_archive(path: Path, members=MEMBERS, extra=None) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:bz2") as tar:
        dir_info = tarfile.TarInfo(PREFIX)
        dir_info.type = tarfile.DIRTYPE
        tar.addfile(dir_info)
        for name, data in {**members, **(extra or {})}.items():
            info = tarfile.TarInfo(f"{PREFIX}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    path.write_bytes(buffer.getvalue())
    return buffer.getvalue()


def pin(tmp_path: Path, archive: Path, url: str) -> Path:
    out = tmp_path / "manifests" / "sensevoice-int8.json"
    out.parent.mkdir(exist_ok=True)
    code = pin_model_manifest.main([
        "--archive", str(archive), "--url", url, "--id", "sensevoice-int8",
        "--provider", "sherpa-sensevoice", "--revision", "2024-07-17", "--license", "Apache-2.0",
        "--strip-prefix", PREFIX, "--out", str(out),
    ])
    assert code == 0
    return out


URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{PREFIX}.tar.bz2"


def test_pinning_writes_a_valid_manifest_from_a_local_archive(tmp_path):
    archive = tmp_path / "bundle.tar.bz2"
    data = build_archive(archive, extra={"README.md": b"docs"})
    manifest = ModelManifest.parse(pin(tmp_path, archive, URL).read_text())
    # Every regular member is pinned: the cache refuses unlisted members.
    assert [f.path for f in manifest.files] == ["README.md", "model.int8.onnx", "tokens.txt"]
    assert manifest.source == {
        "kind": "archive", "url": URL, "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(), "stripPrefix": PREFIX + "/",
    }


def test_pinning_refuses_links_and_members_outside_the_prefix(tmp_path):
    for name, kind in ((f"{PREFIX}/link", tarfile.SYMTYPE), ("elsewhere/file.bin", tarfile.REGTYPE)):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:bz2") as tar:
            info = tarfile.TarInfo(name)
            info.type = kind
            if kind == tarfile.SYMTYPE:
                info.linkname = "/etc/passwd"
            tar.addfile(info, io.BytesIO(b""))
        archive = tmp_path / "bad.tar.bz2"
        archive.write_bytes(buffer.getvalue())
        out = tmp_path / "out.json"
        code = pin_model_manifest.main([
            "--archive", str(archive), "--url", URL, "--id", "sensevoice-int8", "--provider", "p",
            "--revision", "r", "--license", "l", "--strip-prefix", PREFIX, "--out", str(out),
        ])
        assert code != 0 and not out.exists()


def test_fetch_refuses_when_no_manifest_is_pinned(tmp_path, capsys):
    calls = []
    code = fetch_sherpa_model.main(
        ["--dest", str(tmp_path / "models")], manifests_dir=tmp_path / "none", fetch=lambda *a: calls.append(a)
    )
    assert code != 0 and calls == []
    assert "no pinned manifest" in capsys.readouterr().err


def test_fetch_installs_the_pinned_manifest_and_verifies_it(tmp_path):
    archive = tmp_path / "bundle.tar.bz2"
    data = build_archive(archive)
    manifests = pin(tmp_path, archive, URL).parent

    def fetch(url, dest, max_bytes):
        assert url == URL
        Path(dest).write_bytes(data[: max_bytes + 1])

    models = tmp_path / "models"
    assert fetch_sherpa_model.main(["--dest", str(models)], manifests_dir=manifests, fetch=fetch) == 0
    assert active_revision(models, "sensevoice-int8") == "2024-07-17"
    assert (models / "sensevoice-int8" / "2024-07-17" / "tokens.txt").read_bytes() == MEMBERS["tokens.txt"]


def test_fetch_rejects_a_tampered_download(tmp_path):
    archive = tmp_path / "bundle.tar.bz2"
    build_archive(archive)
    manifests = pin(tmp_path, archive, URL).parent
    tampered = tmp_path / "tampered.tar.bz2"
    bad = build_archive(tampered, members={**MEMBERS, "tokens.txt": b"x\ny\n"})

    def fetch(url, dest, max_bytes):
        Path(dest).write_bytes(bad[: max_bytes + 1])

    models = tmp_path / "models"
    assert fetch_sherpa_model.main(["--dest", str(models)], manifests_dir=manifests, fetch=fetch) != 0
    assert active_revision(models, "sensevoice-int8") is None


def test_the_fetch_script_no_longer_downloads_unverified():
    source = Path(fetch_sherpa_model.__file__).read_text(encoding="utf-8")
    assert "urlretrieve" not in source and "extractall" not in source


def test_pinning_checks_limits_before_reading(tmp_path, monkeypatch):
    archive = tmp_path / "bundle.tar.bz2"
    build_archive(archive, extra={f"f{i}.bin": b"x" for i in range(5)})
    monkeypatch.setattr(pin_model_manifest, "MAX_FILES", 3)
    out = tmp_path / "out.json"
    code = pin_model_manifest.main([
        "--archive", str(archive), "--url", URL, "--id", "sensevoice-int8", "--provider", "p",
        "--revision", "r", "--license", "l", "--strip-prefix", PREFIX, "--out", str(out),
    ])
    assert code != 0 and not out.exists()
