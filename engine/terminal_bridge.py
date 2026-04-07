"""Terminal Bridge — manage persistent Claude Code CLI sessions in Terminal.app.

Two modes:
1. Start session: Open Terminal → run cc → creates a persistent CLI session
2. Send to session: Route a command to the running cc session

The cc session stays alive for interactive use. Vox Agents sends tasks
to it, and the user can also interact directly in the terminal.
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class TerminalBridge:
    """Launch and communicate with Claude Code CLI in Terminal.app."""

    def __init__(self, default_dir: str | None = None) -> None:
        self.default_dir = default_dir or str(Path.home())
        self._session_active = False
        self._session_dir: str = ""

    async def ensure_session(self, working_dir: str | None = None) -> dict:
        """Ensure a cc session is running. Start one if not.

        This opens Terminal.app and runs cc in interactive mode.
        The session stays alive for the user to interact with.
        """
        cwd = working_dir or self.default_dir

        if self._session_active and self._session_dir == cwd:
            return {"status": "already_running", "working_dir": cwd}

        # Start cc in interactive mode (no -p, so it stays open)
        apple_script = f'''
        tell application "Terminal"
            activate
            do script "source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && echo \\"[Vox Agents] Claude Code CLI session started.\\" && echo \\"Type your commands or use Vox Agents to send tasks.\\" && cc"
        end tell
        '''

        try:
            proc = await asyncio.create_subprocess_exec(
                "osascript", "-e", apple_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            self._session_active = True
            self._session_dir = cwd
            logger.info("cc session started in %s", cwd)
            return {"status": "started", "working_dir": cwd}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def send_to_session(self, prompt: str, working_dir: str | None = None) -> dict:
        """Send a prompt to the running cc session.

        If no session exists, starts one first, then sends the prompt
        as a one-shot cc -p command in a new Terminal tab.
        """
        cwd = working_dir or self.default_dir
        escaped_prompt = prompt.replace('"', '\\"').replace("'", "'\\''")

        # Always open a new terminal with the command
        # cc -p executes and returns, showing results in the terminal
        apple_script = f'''
        tell application "Terminal"
            activate
            do script "source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && echo \\"[Vox Agents → Claude Code CLI]\\" && echo \\"Task: {escaped_prompt[:80]}\\" && echo \\"---\\" && cc -p \\"{escaped_prompt}\\""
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
                logger.info("Task sent to cc: %s", prompt[:50])
                return {
                    "status": "sent",
                    "working_dir": cwd,
                    "prompt": prompt[:100],
                }
            else:
                error = stderr.decode(errors="replace")
                return {"status": "error", "error": error}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def launch_interactive(self, working_dir: str | None = None) -> dict:
        """Open Terminal.app with cc in interactive mode."""
        return await self.ensure_session(working_dir)

    # Backward compatible alias
    async def launch_cc(self, prompt: str, working_dir: str | None = None,
                        new_window: bool = True) -> dict:
        """Send a task to Claude Code CLI via Terminal."""
        return await self.send_to_session(prompt, working_dir)
