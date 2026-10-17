from pathlib import Path

from prompt_eng.studio.re.ledger import EvidenceLedger
from prompt_eng.studio.re.models import EvidenceRecord


def test_evidence_ledger_crud(tmp_path: Path):
    ledger = EvidenceLedger(repos_root=tmp_path)
    rec = EvidenceRecord(
        evidence_id="ev_abc1",
        target_path="lib/calc.py",
        target_sha256="sha123",
        facet="ast-boundary",
        observations={"functions": ["add", "subtract"]},
    )
    saved_path = ledger.save_evidence("test-repo", rec)
    assert saved_path.exists()
    assert "ev_abc1.json" in str(saved_path)

    loaded = ledger.get_evidence("test-repo", "ev_abc1")
    assert loaded is not None
    assert loaded.target_path == "lib/calc.py"
    assert loaded.observations["functions"] == ["add", "subtract"]

    all_evidence = ledger.list_evidence("test-repo")
    assert len(all_evidence) == 1
    assert all_evidence[0].evidence_id == "ev_abc1"


def test_unknowns_ledger_crud(tmp_path: Path):
    ledger = EvidenceLedger(repos_root=tmp_path)
    unk1 = ledger.add_unknown("test-repo", question="Missing database schema", domain="db")
    assert unk1.unknown_id == "unk_1"
    assert unk1.status == "open"

    unk2 = ledger.add_unknown("test-repo", question="Auth token format", domain="auth")
    assert unk2.unknown_id == "unk_2"

    open_unks = ledger.list_unknowns("test-repo", status="open")
    assert len(open_unks) == 2

    # Resolve unk_1
    resolved = ledger.resolve_unknown(
        "test-repo",
        unknown_id="unk_1",
        evidence_id="ev_abc1",
        resolution_text="Uses SQLite table with users schema",
    )
    assert resolved is not None
    assert resolved.status == "resolved"
    assert resolved.resolution_evidence_id == "ev_abc1"

    open_after = ledger.list_unknowns("test-repo", status="open")
    assert len(open_after) == 1
    assert open_after[0].unknown_id == "unk_2"


def test_evidence_ledger_edge_cases(tmp_path: Path):
    ledger = EvidenceLedger(repos_root=tmp_path)

    # Non-existent evidence returns None
    assert ledger.get_evidence("test-repo", "non_existent") is None

    # Empty evidence list when repo has no evidence
    assert ledger.list_evidence("test-repo") == []

    # Corrupted file in evidence directory is gracefully ignored
    ev_dir = tmp_path / "test-repo" / "evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    corrupted_file = ev_dir / "ev_corrupt.json"
    corrupted_file.write_text("invalid json content", encoding="utf-8")

    assert ledger.list_evidence("test-repo") == []

    # Non-existent unknown returns None when resolving
    assert (
        ledger.resolve_unknown("test-repo", unknown_id="unk_999", resolution_text="not found")
        is None
    )

    # Empty unknowns list when no unknowns file exists
    assert ledger.list_unknowns("fresh-repo") == []

    # Corrupted unknowns.json handled gracefully
    fresh_dir = tmp_path / "fresh-repo" / "evidence"
    fresh_dir.mkdir(parents=True, exist_ok=True)
    (fresh_dir / "unknowns.json").write_text("bad json", encoding="utf-8")
    assert ledger.list_unknowns("fresh-repo") == []
