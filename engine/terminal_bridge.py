"""Terminal Bridge — launch Claude Code CLI interactive session in Terminal.app.

Flow:
1. User sends message to Claude Code CLI agent in Vox Agents
2. Terminal.app opens → cd to project dir → run cc (interactive mode)
3. Claude Code interface appears (the full TUI with input box)
4. User's prompt is typed into the cc interface automatically
5. User can continue interacting in the terminal

cc = claude --dangerously-skip-permissions (alias from .zshrc)
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class TerminalBridge:
    """Launch Claude Code CLI interactive sessions in Terminal.app."""

    def __init__(self, default_dir: str | None = None) -> None:
        self.default_dir = default_dir or str(Path.home())
        self._window_id: str | None = None

    async def launch_and_send(self, prompt: str, working_dir: str | None = None) -> dict:
        """Launch cc in interactive mode and type the prompt into it.

        Steps:
        1. Open new Terminal window
        2. cd to working directory
        3. Run cc (interactive Claude Code interface appears)
        4. Wait for cc to load (~5 seconds)
        5. Type the user's prompt into the cc input
        """
        cwd = working_dir or self.default_dir
        escaped_prompt = prompt.replace("\\", "\\\\").replace('"', '\\"')

        # Step 1-3: Open Terminal, cd, run cc
        launch_script = f'''
        tell application "Terminal"
            activate
            set newTab to do script "source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && cc"
            set theWindow to window 1
        end tell
        '''

        try:
            proc = await asyncio.create_subprocess_exec(
                "osascript", "-e", launch_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()

            # Step 4: Wait for cc to load (Claude Code needs ~5 seconds to start)
            await asyncio.sleep(6)

            # Step 5: Type the prompt into the cc interface
            type_script = f'''
            tell application "Terminal"
                activate
            end tell
            tell application "System Events"
                tell process "Terminal"
                    keystroke "{escaped_prompt}"
                    delay 0.3
                    keystroke return
                end tell
            end tell
            '''

            proc2 = await asyncio.create_subprocess_exec(
                "osascript", "-e", type_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc2.communicate()

            logger.info("cc launched and prompt typed: %s", prompt[:50])
            return {
                "status": "launched_and_sent",
                "working_dir": cwd,
                "prompt": prompt[:100],
                "note": "Claude Code CLI interactive session opened. Prompt typed into cc interface.",
            }

        except Exception as e:
            logger.exception("Terminal bridge failed")
            return {"status": "error", "error": str(e)}

    async def launch_interactive(self, working_dir: str | None = None) -> dict:
        """Open Terminal with cc in interactive mode (no prompt, just start cc)."""
        cwd = working_dir or self.default_dir

        apple_script = f'''
        tell application "Terminal"
            activate
            do script "source ~/.zshrc 2>/dev/null; cd \\"{cwd}\\" && cc"
        end tell
        '''

        try:
            proc = await asyncio.create_subprocess_exec(
                "osascript", "-e", apple_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            logger.info("cc interactive session started in %s", cwd)
            return {"status": "started", "working_dir": cwd}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    # Aliases for orchestrator
    async def launch_cc(self, prompt: str, working_dir: str | None = None,
                        new_window: bool = True) -> dict:
        return await self.launch_and_send(prompt, working_dir)

    async def send_to_session(self, prompt: str, working_dir: str | None = None) -> dict:
        return await self.launch_and_send(prompt, working_dir)
