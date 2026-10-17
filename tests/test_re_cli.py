import json
from pathlib import Path
from unittest.mock import patch

import pytest

from prompt_eng.cli import main
from prompt_eng.models import SessionSummary
from prompt_eng.studio.re.ledger import EvidenceLedger
from prompt_eng.studio.re.models import EvidenceRecord


def test_cli_harvest_python_file(tmp_path: Path, capsys: pytest.CaptureFixture):
    target = tmp_path / "app.py"
    target.write_text("class CoreApp:\n    pass\n", encoding="utf-8")

    code = main(["harvest", str(target), "--repo", "cli-test", "--out", str(tmp_path / "out.json")])
    assert code == 0
    captured = capsys.readouterr()
    assert "Harvested 1 evidence records" in captured.out or (tmp_path / "out.json").exists()


def test_cli_decompile_output(capsys: pytest.CaptureFixture):
    code = main(
        ["decompile", "You must always validate input. Steps: 1. Parse JSON", "--repo", "cli-test"]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "Role" in captured.out or "candidate_prompt" in captured.out


def test_cli_mcp_setup(capsys: pytest.CaptureFixture):
    code = main(["mcp", "setup"])
    assert code == 0
    captured = capsys.readouterr()
    assert "prompt-engineer" in captured.out
    assert "mcpServers" in captured.out


def test_cli_harvest_json_output(tmp_path: Path, capsys: pytest.CaptureFixture):
    target = tmp_path / "app.py"
    target.write_text("def run():\n    pass\n", encoding="utf-8")

    code = main(["harvest", str(target), "--repo", "cli-test", "--json"])
    assert code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["repo_name"] == "cli-test"
    assert len(data["records"]) == 1


def test_cli_harvest_rea_bundle(tmp_path: Path, capsys: pytest.CaptureFixture):
    bundle_file = tmp_path / "bundle.json"
    bundle_file.write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "evidence": [
                    {
                        "evidence_id": "ev_rea_test",
                        "target_sha256": "123456",
                        "normalized_result": {"symbols": ["fn1"]},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    code = main(["harvest", "--rea-bundle", str(bundle_file), "--repo", "cli-test"])
    assert code == 0
    captured = capsys.readouterr()
    assert "Harvested 1 evidence records" in captured.out


def test_cli_decompile_from_session(capsys: pytest.CaptureFixture):
    sample_summary = SessionSummary(
        session_id="sess_cli_1",
        repo_name="cli-test",
        user_intent="Fix race condition in worker threads",
        turns=5,
        tools_used=["run_command"],
        files_modified=["worker.py"],
        errors_encountered=[],
        raw_snippet="Worker loop fixed.",
    )

    with patch("prompt_eng.cli.SessionResolver.resolve_session", return_value=sample_summary):
        code = main(
            ["decompile", "--from-session", "--repo", "cli-test", "--session", "sess_cli_1"]
        )
        assert code == 0
        captured = capsys.readouterr()
        assert "Primary Mission: Fix race condition" in captured.out


def test_cli_decompile_scaffold(tmp_path: Path, capsys: pytest.CaptureFixture):
    # We test running decompile with --scaffold
    code = main(
        [
            "decompile",
            "You are a tester. Must verify inputs. Steps: 1. Run tests",
            "--repo",
            "cli-test",
            "--scaffold",
            "--name",
            "test-decompile-prompt",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "Saved decompiled" in captured.out or "test-decompile-prompt" in captured.out


def test_cli_mcp_start(capsys: pytest.CaptureFixture):
    with patch("prompt_eng.cli.run_mcp_server") as mock_run:
        code = main(["mcp", "start"])
        assert code == 0
        mock_run.assert_called_once()


def test_cli_scaffold_with_evidence_and_unknowns(tmp_path: Path, capsys: pytest.CaptureFixture):
    # Setup ledger with evidence and unknowns
    ledger = EvidenceLedger(repos_root=tmp_path)
    rec = EvidenceRecord(
        evidence_id="ev_scaff_1",
        target_path="app/core.py",
        target_sha256="abc123",
        facet="ast-boundary",
    )
    ledger.save_evidence("cli-test", rec)
    ledger.add_unknown("cli-test", question="Is TLS termination supported?", domain="net")

    code = main(
        [
            "scaffold",
            "--repo",
            "cli-test",
            "--name",
            "efre-test",
            "--framework",
            "efre",
            "--stdout",
            "--evidence",
            "--unknowns",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "efre-test" in captured.out


def test_cli_lint_with_flags(capsys: pytest.CaptureFixture):
    sample_prompt = """## Role
You are an expert engineer.
## Task
Implement feature.
"""
    code = main(["lint", sample_prompt, "--repo", "cli-test", "--evidence", "--unknowns"])
    # Should run lint cleanly without throwing argument error
    assert code in (0, 1)
