"""Vox Agent owns its runtime data paths; VoxLog is read-only migration input."""

from pathlib import Path

from runtime.models.config import resolve_vox_agent_data_dir, resolve_vox_agent_env


def test_runtime_data_dir_prefers_vox_agent_override_and_never_defaults_to_voxlog(tmp_path):
    override = tmp_path / "portable-data"

    assert resolve_vox_agent_data_dir(
        {"VOXAGENT_DATA_DIR": str(override)}, home=tmp_path
    ) == override
    assert resolve_vox_agent_data_dir({}, home=tmp_path) == tmp_path / ".voxagent"
    assert ".voxlog" not in str(resolve_vox_agent_data_dir({}, home=tmp_path))


def test_runtime_env_prefers_canonical_file_and_uses_legacy_only_as_fallback(tmp_path):
    canonical = tmp_path / ".voxagent" / ".env"
    legacy = tmp_path / ".voxlog2" / ".env"
    legacy.parent.mkdir(parents=True)
    legacy.write_text("VOXLOG_ENV=office\n", encoding="utf-8")

    assert resolve_vox_agent_env(canonical, legacy) == legacy

    canonical.parent.mkdir(parents=True)
    canonical.write_text("VOXAGENT_PROFILE=home\n", encoding="utf-8")
    assert resolve_vox_agent_env(canonical, legacy) == canonical


def test_config_defaults_use_vox_agent_paths(monkeypatch, tmp_path):
    monkeypatch.setenv("VOXAGENT_DATA_DIR", str(tmp_path / "Vox Agent"))
    monkeypatch.delenv("VOXAGENT_DB_PATH", raising=False)
    monkeypatch.delenv("VOXLOG_DB_PATH", raising=False)

    from runtime.models.config import VoxAgentConfig

    config = VoxAgentConfig()

    assert config.data_dir == Path(tmp_path / "Vox Agent")
    assert config.db_path == config.data_dir / "history.db"
    assert config.log_dir == config.data_dir / "logs"
