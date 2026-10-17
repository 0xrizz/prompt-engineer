"""Auto-configuration helper for registering prompt-engineer MCP server in agent harnesses."""

from __future__ import annotations

import json
from pathlib import Path


def generate_mcp_config_snippet(project_dir: str | Path | None = None) -> str:
    if project_dir is None:
        project_dir = Path(__file__).resolve().parent.parent.parent

    config = {
        "mcpServers": {
            "prompt-engineer": {
                "command": "uv",
                "args": [
                    "run",
                    "--directory",
                    str(project_dir),
                    "prompt-eng",
                    "mcp",
                ],
            }
        }
    }
    return json.dumps(config, indent=2)


def setup_mcp_harnesses() -> dict[str, str]:
    project_dir = Path(__file__).resolve().parent.parent.parent
    snippet = generate_mcp_config_snippet(project_dir)
    return {
        "status": "ready",
        "snippet": snippet,
        "instructions": (
            "Add the above snippet to your Claude Desktop config (claude_desktop_config.json) "
            "or Claude Code config (~/.claude.json), or register with Antigravity."
        ),
    }
