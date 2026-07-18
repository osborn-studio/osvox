"""Regression tests for the idempotent sherpa model fetcher."""

from __future__ import annotations

import sys

from scripts import fetch_sherpa_model


def test_existing_asr_bundle_still_downloads_missing_vad(monkeypatch, tmp_path):
    model_dir = tmp_path / fetch_sherpa_model.BUNDLE
    model_dir.mkdir()
    (model_dir / "model.int8.onnx").touch()
    (model_dir / "tokens.txt").touch()
    downloads: list[str] = []

    def fake_retrieve(url, destination):
        downloads.append(url)
        destination.write_bytes(b"vad")

    monkeypatch.setattr(fetch_sherpa_model.urllib.request, "urlretrieve", fake_retrieve)
    monkeypatch.setattr(sys, "argv", ["fetch_sherpa_model.py", "--dest", str(tmp_path)])

    assert fetch_sherpa_model.main() == 0
    assert downloads == [fetch_sherpa_model.VAD_URL]
    assert (tmp_path / fetch_sherpa_model.VAD_FILE).read_bytes() == b"vad"
