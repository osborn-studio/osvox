"""Lifecycle guards tested without registering runners or starting virtual machines."""
import importlib.util
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("fcntl", reason="macOS VM lifecycle controller requires POSIX locks")

spec = importlib.util.spec_from_file_location(
    "macos_vm_probe", Path(__file__).parents[2] / "scripts/ci/macos_vm_probe.py"
)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_personal_credentials_never_forwarded(monkeypatch):
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK", "HOME", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(key, "must-not-cross-into-vm-launch")
    env = probe.environment()
    assert not set(env).intersection({"GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK", "HOME", "AWS_SECRET_ACCESS_KEY"})
    assert env["TART_NO_AUTO_PRUNE"] == "1"


def test_cleanup_refuses_existing_non_probe_vm(monkeypatch):
    call = Mock()
    monkeypatch.setattr(probe, "call", call)
    with pytest.raises(ValueError, match="non-probe"):
        probe.stop_and_delete("personal-development", Mock())
    call.assert_not_called()


def test_hung_vm_process_is_terminated_before_deletion(monkeypatch, tmp_path):
    monkeypatch.setattr(probe, "ROOT", tmp_path)
    (tmp_path / "tart/vms/osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").mkdir(parents=True)
    call = Mock()
    def simulate(*args, **kwargs):
        if args[0] == "delete":
            (tmp_path / "tart/vms/osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").rmdir()
    call.side_effect = simulate
    kill = Mock()
    process = Mock(pid=123)
    process.wait.side_effect = [subprocess.TimeoutExpired("tart", 20), None]
    monkeypatch.setattr(probe, "call", call)
    monkeypatch.setattr(os, "killpg", kill)
    probe.stop_and_delete("osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", process)
    kill.assert_called_once_with(123, probe.signal.SIGTERM)
    assert call.call_args_list[-1].args == ("delete", "osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")


def test_guest_created_before_launch_failure_is_deleted(monkeypatch, tmp_path):
    monkeypatch.setattr(probe, "ROOT", tmp_path)
    directory = tmp_path / "tart/vms/osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    directory.mkdir(parents=True)
    def call(*args, **kwargs):
        if args[0] == "delete":
            directory.rmdir()
    monkeypatch.setattr(probe, "call", call)
    probe.stop_and_delete("osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", None)
    assert not directory.exists()


def test_vm_directory_remaining_fails_qualification(monkeypatch, tmp_path):
    monkeypatch.setattr(probe, "ROOT", tmp_path)
    monkeypatch.setattr(probe, "call", Mock())
    (tmp_path / "tart/vms/osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="remains"):
        probe.stop_and_delete("osvox-probe-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", Mock())


@pytest.mark.parametrize("owner,mode,symlink", [(501, 0o104750, False), (0, 0o100750, False),
                                              (0, 0o104772, False), (0, 0o104750, True)])
def test_untrusted_network_helper_rejected_before_vm_clone(monkeypatch, owner, mode, symlink):
    payload = b"synthetic helper"
    helper = Mock()
    helper.read_bytes.return_value = payload
    helper.stat.return_value = SimpleNamespace(st_uid=owner, st_mode=mode)
    helper.is_symlink.return_value = symlink
    monkeypatch.setattr(probe, "SOFTNET", helper)
    monkeypatch.setattr(probe, "SOFTNET_SHA256", probe.hashlib.sha256(payload).hexdigest())
    call = Mock()
    monkeypatch.setattr(probe, "call", call)
    with pytest.raises(RuntimeError, match="Network helper"):
        probe.qualify(probe.BASE_NAME, {})
    call.assert_not_called()


@pytest.mark.parametrize("name", ["osvox-probe-../personal", "osvox-probe-"+"a"*32+"/../personal", "osvox-probe-test"])
def test_cleanup_refuses_path_traversal_and_non_owned_names(monkeypatch, name):
    call = Mock()
    monkeypatch.setattr(probe, "call", call)
    with pytest.raises(ValueError):
        probe.stop_and_delete(name, None)
    call.assert_not_called()


def test_personal_base_is_not_cloned(monkeypatch):
    call = Mock()
    monkeypatch.setattr(probe, "call", call)
    with pytest.raises(ValueError, match="personal base"):
        probe.qualify("personal-development", {})
    call.assert_not_called()


def test_failed_image_verification_prevents_any_vm_boot(monkeypatch):
    payload = b'synthetic trusted helper'
    helper = Mock()
    helper.read_bytes.return_value = payload
    helper.stat.return_value = SimpleNamespace(st_uid=0, st_mode=0o104750)
    helper.is_symlink.return_value = False
    monkeypatch.setattr(probe, 'SOFTNET', helper)
    monkeypatch.setattr(probe, 'SOFTNET_SHA256', probe.hashlib.sha256(payload).hexdigest())
    verify = Mock(side_effect=subprocess.CalledProcessError(1, 'image-verifier'))
    monkeypatch.setattr(probe.subprocess, 'run', verify)
    call = Mock()
    monkeypatch.setattr(probe, 'call', call)
    with pytest.raises(subprocess.CalledProcessError):
        probe.qualify(probe.BASE_NAME, {})
    call.assert_not_called()
