"""Terminal Bridge — open Terminal.app and run Claude Code CLI interactively.

When user sends a task to Claude Code CLI agent, this bridge:
1. Opens a new Terminal.app window
2. cd to the target project directory
3. Runs `cc` (claude --dangerously-skip-permissions) with the prompt
4. The terminal becomes an interactive Claude Code session

This is NOT a subprocess — it's a real Terminal window the user can see and interact with.
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class TerminalBridge:
    """Launch Claude Code CLI in Terminal.app."""

    def __init__(self, default_dir: str | None = None) -> None:
        self.default_dir = default_dir or str(Path.home())

    async def launch_cc(
        self,
        prompt: str,
        working_dir: str | None = None,
        new_window: bool = True,
    ) -> dict:
        """Open Terminal.app and run cc (Claude Code CLI) with a prompt.

        Returns info about the launched session.
        """
        cwd = working_dir or self.default_dir

        # Build the command to run in Terminal
        # Terminal.app doesn't load .zshrc, so we source it first for PATH + aliases
        escaped_prompt = prompt.replace('"', '\\"').replace("'", "'\\''")

        # Source .zshrc to get PATH (/opt/homebrew/bin) and aliases (cc)
        shell_cmd = f'source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && echo \\"[Vox Agents] Starting Claude Code CLI...\\" && cc -p \\"{escaped_prompt}\\"'

        if new_window:
            apple_script = f'''
            tell application "Terminal"
                activate
                do script "{shell_cmd}"
            end tell
            '''
        else:
            apple_script = f'''
            tell application "Terminal"
                activate
                do script "{shell_cmd}" in front window
            end tell
            '''

        try:
            proc = await asyncio.create_subprocess_exec(
                "osascript", "-e", apple_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

            if proc.returncode == 0:
                logger.info("Terminal launched: cc in %s", cwd)
                return {
                    "status": "launched",
                    "working_dir": cwd,
                    "prompt": prompt[:100],
                    "method": "terminal_new_window" if new_window else "terminal_current",
                }
            else:
                error = stderr.decode(errors="replace")
                logger.error("Terminal launch failed: %s", error)
                return {"status": "error", "error": error}

        except Exception as e:
            logger.exception("Terminal bridge failed")
            return {"status": "error", "error": str(e)}

    async def launch_interactive(self, working_dir: str | None = None) -> dict:
        """Open Terminal.app with cc in interactive mode (no prompt, just start Claude Code)."""
        cwd = working_dir or self.default_dir

        apple_script = f'''
        tell application "Terminal"
            activate
            do script "source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && echo \\"[Vox Agents] Claude Code CLI ready.\\" && cc"
        end tell
        '''

        try:
            proc = await asyncio.create_subprocess_exec(
                "osascript", "-e", apple_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            return {"status": "launched", "working_dir": cwd, "mode": "interactive"}
        except Exception as e:
            return {"status": "error", "error": str(e)}
