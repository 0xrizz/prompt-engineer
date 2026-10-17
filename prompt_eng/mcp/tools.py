"""MCP Tools implementation using FastMCP."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except (ImportError, ModuleNotFoundError):  # fmt: skip
    from mcp.server.mcpserver import MCPServer as FastMCP

from prompt_eng.models import RepoProfile
from prompt_eng.scanner import scan_repository
from prompt_eng.studio.linter import lint_prompt
from prompt_eng.studio.re.harvester import AppFeatureHarvester
from prompt_eng.studio.re.ledger import EvidenceLedger
from prompt_eng.studio.scaffolder import scaffold_prompt


def create_mcp_server(repos_root: Path | str = "repos") -> Any:
    mcp = FastMCP("prompt-engineer")
    ledger = EvidenceLedger(repos_root=repos_root)
    harvester = AppFeatureHarvester()

    @mcp.tool()
    def prompt_eng_get_evidence(repo_name: str, evidence_id: str) -> str:
        """Retrieve a canonical EvidenceRecord by repository name and evidence ID."""
        rec = ledger.get_evidence(repo_name, evidence_id)
        if not rec:
            return f"Evidence record '{evidence_id}' not found in repo '{repo_name}'."
        return json.dumps(rec.to_dict(), indent=2)

    @mcp.tool()
    def prompt_eng_list_unknowns(repo_name: str, status: str = "open") -> str:
        """List tracked unknowns for a repository (filtered by status: 'open', 'resolved')."""
        unknowns = ledger.list_unknowns(repo_name, status=status)
        return json.dumps([u.to_dict() for u in unknowns], indent=2)

    @mcp.tool()
    def prompt_eng_resolve_unknown(
        repo_name: str,
        unknown_id: str,
        evidence_id: str = "",
        resolution_text: str = "",
    ) -> str:
        """Resolve a tracked unknown with newly discovered evidence or explanation."""
        res = ledger.resolve_unknown(
            repo_name,
            unknown_id=unknown_id,
            evidence_id=evidence_id or None,
            resolution_text=resolution_text or None,
        )
        if not res:
            return f"Unknown '{unknown_id}' not found in repo '{repo_name}'."
        return json.dumps(res.to_dict(), indent=2)

    @mcp.tool()
    def prompt_eng_harvest(target_path: str, repo_name: str = "adhoc") -> str:
        """Harvest AST boundaries, API surfaces, or code interfaces from a local target file."""
        bundle = harvester.harvest_target(target_path, repo_name=repo_name)
        for r in bundle.records:
            ledger.save_evidence(repo_name, r)
        for u in bundle.unknowns:
            ledger.add_unknown(repo_name, question=u.question, domain=u.domain)
        return json.dumps(bundle.to_dict(), indent=2)

    @mcp.tool()
    def prompt_eng_lint(prompt_text: str, repo_name: str) -> str:
        """Lint a prompt against repository invariants, cognitive rules, and unresolved unknowns."""
        try:
            target = Path(repo_name)
            if not target.is_dir():
                target = Path(repos_root) / repo_name
            profile = scan_repository(target)
        except Exception:  # noqa: BLE001
            profile = RepoProfile(name=repo_name, path=f"/tmp/{repo_name}")
        results = lint_prompt(prompt_text, profile, repos_root=repos_root)
        return json.dumps(
            [
                {
                    "rule_id": r.rule_id,
                    "severity": getattr(r.severity, "value", str(r.severity)),
                    "message": r.message,
                }
                for r in results
            ],
            indent=2,
        )

    @mcp.tool()
    def prompt_eng_scaffold(repo_name: str, name: str, framework: str = "efre") -> str:
        """Generate a framework-structured prompt grounded with repo invariants and evidence."""
        try:
            target = Path(repo_name)
            if not target.is_dir():
                target = Path(repos_root) / repo_name
            profile = scan_repository(target)
        except Exception:  # noqa: BLE001
            profile = RepoProfile(name=repo_name, path=f"/tmp/{repo_name}")
        return scaffold_prompt(profile, name=name, framework=framework)

    return mcp
