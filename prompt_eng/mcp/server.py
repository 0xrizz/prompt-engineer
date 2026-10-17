"""Stdio runner for prompt-engineer FastMCP server."""

from __future__ import annotations

from pathlib import Path

from .tools import create_mcp_server


def run_mcp_server(repos_root: Path | str = "repos") -> None:
    server = create_mcp_server(repos_root=repos_root)
    server.run(transport="stdio")
