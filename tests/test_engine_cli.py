"""Tests for engine.cli — command line interface."""

import pytest
from unittest.mock import patch, MagicMock
from io import StringIO

from engine.cli import main


class TestCLINoServer:
    """CLI commands that require a running server should handle connection errors."""

    def test_status_no_server(self, capsys):
        with patch("sys.argv", ["vox-engine", "status"]):
            with pytest.raises(SystemExit):
                main()
        output = capsys.readouterr().out
        assert "not running" in output.lower()

    def test_tasks_no_server(self, capsys):
        with patch("sys.argv", ["vox-engine", "tasks"]):
            with pytest.raises(SystemExit):
                main()
        output = capsys.readouterr().out
        assert "not running" in output.lower()

    def test_tools_no_server(self, capsys):
        with patch("sys.argv", ["vox-engine", "tools"]):
            with pytest.raises(SystemExit):
                main()
        output = capsys.readouterr().out
        assert "not running" in output.lower()


class TestCLIHelp:
    def test_no_args_shows_help(self, capsys):
        with patch("sys.argv", ["vox-engine"]):
            main()
        output = capsys.readouterr().out
        assert "usage" in output.lower() or "vox-engine" in output.lower()
