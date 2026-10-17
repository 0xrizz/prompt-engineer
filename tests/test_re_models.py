from prompt_eng.studio.re.models import EvidenceBundle, EvidenceRecord, UnknownItem


def test_evidence_record_serialization():
    rec = EvidenceRecord(
        evidence_id="ev_test123",
        target_path="src/auth.py",
        target_sha256="abc123hash",
        facet="ast-boundary",
        coverage={"scope": "module", "status": "complete"},
        provenance={"untrusted_content": True, "source": "target_code"},
        observations={"classes": ["AuthManager"], "functions": ["login", "logout"]},
        limitations=["static AST only"],
        created_at="2026-10-17T12:00:00Z",
    )
    data = rec.to_dict()
    assert data["evidence_id"] == "ev_test123"
    assert data["provenance"]["untrusted_content"] is True
    assert "AuthManager" in data["observations"]["classes"]

    restored = EvidenceRecord.from_dict(data)
    assert restored.evidence_id == rec.evidence_id
    assert restored.observations == rec.observations


def test_evidence_record_defaults():
    rec = EvidenceRecord("ev_1", "path", "sha", "facet")
    assert rec.evidence_id == "ev_1"
    assert rec.target_path == "path"
    assert rec.target_sha256 == "sha"
    assert rec.facet == "facet"
    assert rec.coverage == {"scope": "module", "status": "complete"}
    assert rec.provenance == {"untrusted_content": True, "source": "target_code"}
    assert rec.observations == {}
    assert rec.created_at


def test_unknown_item_serialization():
    unk = UnknownItem(
        unknown_id="unk_1",
        question="How does token refresh work?",
        domain="auth",
        status="open",
        hypothesis="May use HTTP-only cookies",
    )
    data = unk.to_dict()
    assert data["unknown_id"] == "unk_1"
    assert data["status"] == "open"

    restored = UnknownItem.from_dict(data)
    assert restored.question == unk.question
    assert restored.hypothesis == "May use HTTP-only cookies"


def test_evidence_bundle_serialization():
    rec = EvidenceRecord(
        evidence_id="ev_test123",
        target_path="src/auth.py",
        target_sha256="abc123hash",
        facet="ast-boundary",
        coverage={"scope": "module", "status": "complete"},
        provenance={"untrusted_content": True, "source": "target_code"},
        observations={},
    )
    unk = UnknownItem(unknown_id="unk_1", question="Missing schema", domain="api")
    bundle = EvidenceBundle(repo_name="demo-repo", records=[rec], unknowns=[unk])

    data = bundle.to_dict()
    assert data["repo_name"] == "demo-repo"
    assert len(data["records"]) == 1
    assert len(data["unknowns"]) == 1

    restored = EvidenceBundle.from_dict(data)
    assert restored.repo_name == "demo-repo"
    assert restored.records[0].evidence_id == "ev_test123"
    assert restored.unknowns[0].unknown_id == "unk_1"
