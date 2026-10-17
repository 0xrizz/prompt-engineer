"""Per-repository Evidence and Unknowns Ledger storage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import EvidenceRecord, UnknownItem


class EvidenceLedger:
    def __init__(self, repos_root: Path | str = "repos"):
        self.repos_root = Path(repos_root)

    def _evidence_dir(self, repo_name: str) -> Path:
        d = self.repos_root / repo_name / "evidence"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _unknowns_file(self, repo_name: str) -> Path:
        return self._evidence_dir(repo_name) / "unknowns.json"

    def save_evidence(self, repo_name: str, record: EvidenceRecord) -> Path:
        out_file = self._evidence_dir(repo_name) / f"{record.evidence_id}.json"
        out_file.write_text(json.dumps(record.to_dict(), indent=2), encoding="utf-8")
        return out_file

    def get_evidence(self, repo_name: str, evidence_id: str) -> EvidenceRecord | None:
        p = self._evidence_dir(repo_name) / f"{evidence_id}.json"
        if not p.exists():
            return None
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return EvidenceRecord.from_dict(data)
        except (json.JSONDecodeError, KeyError):  # fmt: skip
            return None

    def list_evidence(self, repo_name: str) -> list[EvidenceRecord]:
        d = self._evidence_dir(repo_name)
        records = []
        for f in sorted(d.glob("ev_*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                records.append(EvidenceRecord.from_dict(data))
            except (json.JSONDecodeError, KeyError):  # fmt: skip
                continue
        return records

    def _load_unknowns_raw(self, repo_name: str) -> list[dict[str, Any]]:
        f = self._unknowns_file(repo_name)
        if not f.exists():
            return []
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []

    def _save_unknowns_raw(self, repo_name: str, items: list[dict[str, Any]]) -> None:
        f = self._unknowns_file(repo_name)
        f.write_text(json.dumps(items, indent=2), encoding="utf-8")

    def add_unknown(
        self,
        repo_name: str,
        question: str,
        domain: str = "general",
        hypothesis: str | None = None,
    ) -> UnknownItem:
        items = self._load_unknowns_raw(repo_name)
        new_id = f"unk_{len(items) + 1}"
        item = UnknownItem(
            unknown_id=new_id,
            question=question,
            domain=domain,
            status="open",
            hypothesis=hypothesis,
        )
        items.append(item.to_dict())
        self._save_unknowns_raw(repo_name, items)
        return item

    def list_unknowns(self, repo_name: str, status: str | None = None) -> list[UnknownItem]:
        items = self._load_unknowns_raw(repo_name)
        unknowns = [UnknownItem.from_dict(i) for i in items]
        if status:
            return [u for u in unknowns if u.status == status]
        return unknowns

    def resolve_unknown(
        self,
        repo_name: str,
        unknown_id: str,
        evidence_id: str | None = None,
        resolution_text: str | None = None,
    ) -> UnknownItem | None:
        items = self._load_unknowns_raw(repo_name)
        target = None
        for i in items:
            if i.get("unknown_id") == unknown_id:
                i["status"] = "resolved"
                if evidence_id:
                    i["resolution_evidence_id"] = evidence_id
                if resolution_text:
                    i["resolution_text"] = resolution_text
                target = UnknownItem.from_dict(i)
                break
        if target:
            self._save_unknowns_raw(repo_name, items)
        return target
