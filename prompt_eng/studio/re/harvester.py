"""App Feature Harvester: AST, JS, API specifications, and REA bundle importer."""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .models import EvidenceBundle, EvidenceRecord, UnknownItem

VALID_HTTP_METHODS = {"get", "post", "put", "delete", "patch", "options", "head"}


class AppFeatureHarvester:
    """Extracts structural observations from source files and imports external evidence."""

    def __init__(self) -> None:
        pass

    def _hash_content(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _make_evidence_id(self, content_hash: str, facet: str) -> str:
        short = hashlib.sha1(f"{content_hash}:{facet}".encode()).hexdigest()[:8]
        return f"ev_{short}"

    def harvest_python(self, file_path: str, repo_name: str = "adhoc") -> EvidenceBundle:
        p = Path(file_path)
        content = p.read_text(encoding="utf-8")
        c_hash = self._hash_content(content)
        ev_id = self._make_evidence_id(c_hash, "ast-boundary")

        classes: list[str] = []
        methods: list[str] = []
        functions: list[str] = []
        imports: list[str] = []
        unknowns: list[UnknownItem] = []

        def _inspect_function(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            for arg in fn.args.args:
                if arg.arg not in ("self", "cls") and arg.annotation is None:
                    unk_id = f"unk_{len(unknowns) + 1}"
                    unknowns.append(
                        UnknownItem(
                            unknown_id=unk_id,
                            question=f"Type annotation missing for parameter '{arg.arg}' in '{fn.name}'",
                            domain="types",
                            status="open",
                        )
                    )
            if fn.returns is None and fn.name != "__init__":
                unk_id = f"unk_{len(unknowns) + 1}"
                unknowns.append(
                    UnknownItem(
                        unknown_id=unk_id,
                        question=f"Type annotation missing for return in '{fn.name}'",
                        domain="types",
                        status="open",
                    )
                )

        try:
            tree = ast.parse(content, filename=str(p))
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            methods.append(item.name)
                            _inspect_function(item)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(node.name)
                    _inspect_function(node)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
        except SyntaxError:
            # Fallback to regex token scan
            classes = re.findall(r"class\s+([A-Za-z0-9_]+)", content)
            functions = re.findall(r"def\s+([A-Za-z0-9_]+)", content)

        record = EvidenceRecord(
            evidence_id=ev_id,
            target_path=str(p),
            target_sha256=c_hash,
            facet="ast-boundary",
            coverage={"scope": "module", "status": "complete"},
            provenance={"untrusted_content": True, "source": "python_ast"},
            observations={
                "classes": classes,
                "methods": methods,
                "functions": functions,
                "imports": sorted(set(imports)),
            },
            limitations=["Static AST parse; dynamic reflection and runtime dispatch unobserved"],
        )
        return EvidenceBundle(repo_name=repo_name, records=[record], unknowns=unknowns)

    def harvest_javascript(self, file_path: str, repo_name: str = "adhoc") -> EvidenceBundle:
        p = Path(file_path)
        content = p.read_text(encoding="utf-8")
        c_hash = self._hash_content(content)
        ev_id = self._make_evidence_id(c_hash, "js-boundary")

        exports = re.findall(
            r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let)\s+([A-Za-z0-9_]+)",
            content,
        )
        http_calls = re.findall(r"(?:axios\.[a-z]+|fetch)\s*\(\s*[`'\"]([^`'\"]+)[`'\"]", content)
        imports = re.findall(r"import\s+.*?from\s+['\"](.*?)['\"]", content, re.DOTALL)

        record = EvidenceRecord(
            evidence_id=ev_id,
            target_path=str(p),
            target_sha256=c_hash,
            facet="js-boundary",
            coverage={"scope": "module", "status": "complete"},
            provenance={"untrusted_content": True, "source": "javascript_regex"},
            observations={
                "exports": exports,
                "http_calls": http_calls,
                "imports": imports,
            },
            limitations=["Static regex pattern extraction"],
        )
        return EvidenceBundle(repo_name=repo_name, records=[record], unknowns=[])

    def harvest_api_spec(self, file_path: str, repo_name: str = "adhoc") -> EvidenceBundle:
        p = Path(file_path)
        content = p.read_text(encoding="utf-8")
        c_hash = self._hash_content(content)
        ev_id = self._make_evidence_id(c_hash, "api-surface")
        data = json.loads(content)

        endpoints: dict[str, Any] = {}
        if isinstance(data, dict) and "paths" in data and isinstance(data["paths"], dict):
            for path, path_item in data["paths"].items():
                if not isinstance(path_item, dict):
                    continue
                valid_methods = [m.lower() for m in path_item if m.lower() in VALID_HTTP_METHODS]
                endpoints[path] = {
                    "methods": valid_methods,
                    "summary": [
                        m.get("summary", "")
                        for k, m in path_item.items()
                        if k.lower() in VALID_HTTP_METHODS and isinstance(m, dict)
                    ],
                }

        record = EvidenceRecord(
            evidence_id=ev_id,
            target_path=str(p),
            target_sha256=c_hash,
            facet="api-surface",
            coverage={"scope": "specification", "status": "complete"},
            provenance={"untrusted_content": True, "source": "openapi_spec"},
            observations={"endpoints": endpoints},
            limitations=["Declarative spec only; implementation compliance not verified"],
        )
        return EvidenceBundle(repo_name=repo_name, records=[record], unknowns=[])

    def import_rea_bundle(self, file_path: str, repo_name: str = "adhoc") -> EvidenceBundle:
        p = Path(file_path)
        content = p.read_text(encoding="utf-8")
        data = json.loads(content)

        records: list[EvidenceRecord] = []
        raw_evidence = data.get("evidence", []) if isinstance(data, dict) else []
        for item in raw_evidence:
            ev_id = item.get("evidence_id", f"ev_rea_{len(records) + 1}")
            norm = item.get("normalized_result", {})
            symbols = norm.get("symbols", [])
            calls = norm.get("calls", [])
            rec = EvidenceRecord(
                evidence_id=ev_id,
                target_path=str(p),
                target_sha256=item.get("target_sha256", ""),
                facet="native-binary" if "symbols" in norm else "rea-inspection",
                coverage={"scope": "external-bundle", "status": "complete"},
                provenance={"untrusted_content": True, "source": "morluto/rea"},
                observations={"symbols": symbols, "calls": calls},
                limitations=item.get("limitations", []),
            )
            records.append(rec)

        return EvidenceBundle(repo_name=repo_name, records=records, unknowns=[])

    def harvest_target(self, target_path: str, repo_name: str = "adhoc") -> EvidenceBundle:
        p = Path(target_path)
        if not p.exists():
            raise FileNotFoundError(f"Target path does not exist: {target_path}")

        suffix = p.suffix.lower()
        if suffix == ".py":
            return self.harvest_python(str(p), repo_name=repo_name)
        elif suffix in (".js", ".jsx", ".ts", ".tsx"):
            return self.harvest_javascript(str(p), repo_name=repo_name)
        elif suffix == ".json":
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    if "openapi" in data or "swagger" in data:
                        return self.harvest_api_spec(str(p), repo_name=repo_name)
                    elif "evidence" in data:
                        return self.import_rea_bundle(str(p), repo_name=repo_name)
            except json.JSONDecodeError:
                pass

        # Fallback text record
        content = p.read_text(encoding="utf-8", errors="replace")
        c_hash = self._hash_content(content)
        ev_id = self._make_evidence_id(c_hash, "text-snippet")
        rec = EvidenceRecord(
            evidence_id=ev_id,
            target_path=str(p),
            target_sha256=c_hash,
            facet="raw-text",
            coverage={"scope": "file", "status": "complete"},
            provenance={"untrusted_content": True, "source": "file_reader"},
            observations={"line_count": len(content.splitlines())},
        )
        return EvidenceBundle(repo_name=repo_name, records=[rec], unknowns=[])
