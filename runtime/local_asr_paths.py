"""Canonical Vox Agent local-ASR paths with recoverable VoxLog migration fallback."""

from __future__ import annotations

import os
from pathlib import Path

from runtime.data_paths import legacy_voxlog_data_dirs, resolve_vox_agent_data_dir

SHERPA_BUNDLE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
VAD_FILE = "silero_vad.onnx"


def vox_agent_models_root() -> Path:
    return resolve_vox_agent_data_dir() / "models"


def legacy_voxlog_models_root() -> Path:
    return legacy_voxlog_data_dirs()[1] / "models"


def _has_sherpa_assets(model_dir: Path) -> bool:
    return (model_dir / "model.int8.onnx").is_file() and (model_dir / "tokens.txt").is_file()


def resolve_sherpa_model_dir() -> Path:
    override = os.environ.get("VOXAGENT_SHERPA_MODEL_DIR")
    if override:
        return Path(override).expanduser()
    primary = vox_agent_models_root() / SHERPA_BUNDLE
    legacy = legacy_voxlog_models_root() / SHERPA_BUNDLE
    if not _has_sherpa_assets(primary) and _has_sherpa_assets(legacy):
        return legacy
    return primary


def resolve_sherpa_vad_model() -> Path:
    override = os.environ.get("VOXAGENT_SHERPA_VAD_MODEL")
    if override:
        return Path(override).expanduser()
    primary = vox_agent_models_root() / VAD_FILE
    legacy = legacy_voxlog_models_root() / VAD_FILE
    if not primary.is_file() and legacy.is_file():
        return legacy
    return primary


def sherpa_assets_available() -> bool:
    return _has_sherpa_assets(resolve_sherpa_model_dir()) and resolve_sherpa_vad_model().is_file()
