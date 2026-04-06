"""Tests for engine.cli — command line interface."""

import pytest
from unittest.mock import patch
from engine.cli import main


class TestCLIHelp:
    def test_no_args_shows_help(self, capsys):
        with patch("sys.argv", ["vox-engine"]):
            main()
        output = capsys.readouterr().out
        assert "vox-engine" in output.lower() or "usage" in output.lower()

    def test_start_in_args(self, capsys):
        """Verify 'start' is a valid subcommand (don't actually start)."""
        with patch("sys.argv", ["vox-engine", "--help"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0
        output = capsys.readouterr().out
        assert "start" in output
        assert "task" in output
        assert "tools" in output
