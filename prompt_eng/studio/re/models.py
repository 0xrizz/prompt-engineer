"""Data models for Evidence-Led Reverse Engineering."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class EvidenceRecord:
    evidence_id: str
    target_path: str
    target_sha256: str
    facet: str
    coverage: dict[str, str] = field(
        default_factory=lambda: {"scope": "module", "status": "complete"}
    )
    provenance: dict[str, Any] = field(
        default_factory=lambda: {"untrusted_content": True, "source": "target_code"}
    )
    observations: dict[str, Any] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceRecord:
        return cls(
            evidence_id=data["evidence_id"],
            target_path=data.get("target_path", ""),
            target_sha256=data.get("target_sha256", ""),
            facet=data.get("facet", "ast-boundary"),
            coverage=data.get("coverage", {"scope": "module", "status": "complete"}),
            provenance=data.get("provenance", {"untrusted_content": True, "source": "target_code"}),
            observations=data.get("observations", {}),
            limitations=data.get("limitations", []),
            created_at=data.get("created_at", datetime.now(UTC).isoformat()),
        )


@dataclass
class UnknownItem:
    unknown_id: str
    question: str
    domain: str
    status: str = "open"  # "open", "resolved", "hypothesized"
    hypothesis: str | None = None
    resolution_evidence_id: str | None = None
    resolution_text: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UnknownItem:
        return cls(
            unknown_id=data["unknown_id"],
            question=data.get("question", ""),
            domain=data.get("domain", "general"),
            status=data.get("status", "open"),
            hypothesis=data.get("hypothesis"),
            resolution_evidence_id=data.get("resolution_evidence_id"),
            resolution_text=data.get("resolution_text"),
        )


@dataclass
class EvidenceBundle:
    repo_name: str
    records: list[EvidenceRecord] = field(default_factory=list)
    unknowns: list[UnknownItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_name": self.repo_name,
            "records": [r.to_dict() for r in self.records],
            "unknowns": [u.to_dict() for u in self.unknowns],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceBundle:
        return cls(
            repo_name=data.get("repo_name", "adhoc"),
            records=[EvidenceRecord.from_dict(r) for r in data.get("records", [])],
            unknowns=[UnknownItem.from_dict(u) for u in data.get("unknowns", [])],
        )
