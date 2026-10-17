from pathlib import Path

import pytest

from prompt_eng.studio.re.harvester import AppFeatureHarvester


def test_harvest_python_code(tmp_path: Path):
    code = """
class UserService:
    \"\"\"Manages user lifecycle.\"\"\"
    def create_user(self, username: str, email: str) -> bool:
        return True

def standalone_helper(val: int):
    pass
"""
    p = tmp_path / "service.py"
    p.write_text(code, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    assert len(bundle.records) >= 1
    rec = bundle.records[0]
    assert rec.facet == "ast-boundary"
    assert "UserService" in rec.observations["classes"]
    assert "create_user" in rec.observations["methods"]
    assert "standalone_helper" in rec.observations["functions"]
    # Verify untyped parameter triggered unknown
    assert len(bundle.unknowns) >= 1
    assert any("standalone_helper" in u.question for u in bundle.unknowns)


def test_harvest_javascript_code(tmp_path: Path):
    js_code = """
import { useState } from 'react';
import axios from 'axios';

export async function fetchUserProfile(userId) {
    const res = await axios.get(`/api/users/${userId}`);
    return res.data;
}

export default function UserCard({ user }) {
    return <div>{user.name}</div>;
}
"""
    p = tmp_path / "UserCard.jsx"
    p.write_text(js_code, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    assert len(bundle.records) >= 1
    rec = bundle.records[0]
    assert "fetchUserProfile" in rec.observations["exports"]
    assert "UserCard" in rec.observations["exports"]
    assert "/api/users/${userId}" in rec.observations["http_calls"]


def test_harvest_openapi_spec(tmp_path: Path):
    spec = """{
  "openapi": "3.0.0",
  "paths": {
    "/auth/login": {
      "post": {
        "summary": "User Login",
        "responses": {
          "200": {"description": "OK"}
        }
      }
    }
  }
}"""
    p = tmp_path / "openapi.json"
    p.write_text(spec, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    assert len(bundle.records) >= 1
    rec = bundle.records[0]
    assert rec.facet == "api-surface"
    assert "/auth/login" in rec.observations["endpoints"]
    assert "post" in rec.observations["endpoints"]["/auth/login"]["methods"]


def test_import_rea_bundle(tmp_path: Path):
    rea_json = """{
  "schema_version": "1.0.0",
  "evidence": [
    {
      "evidence_id": "ev_rea_001",
      "target_sha256": "abcdef",
      "normalized_result": {
        "symbols": ["sub_401000", "main"],
        "calls": [{"from": "main", "to": "sub_401000"}]
      },
      "limitations": ["Decompiler unavailable"]
    }
  ]
}"""
    p = tmp_path / "rea_export.json"
    p.write_text(rea_json, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.import_rea_bundle(str(p), repo_name="test-repo")

    assert len(bundle.records) == 1
    rec = bundle.records[0]
    assert rec.evidence_id == "ev_rea_001"
    assert rec.provenance["source"] == "morluto/rea"
    assert "main" in rec.observations["symbols"]


def test_harvest_target_missing_file():
    harvester = AppFeatureHarvester()
    with pytest.raises(FileNotFoundError):
        harvester.harvest_target("non_existent_file_xyz.py")


def test_harvest_fallback_raw_text(tmp_path: Path):
    p = tmp_path / "notes.txt"
    p.write_text("line 1\nline 2\nline 3\n", encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    assert len(bundle.records) == 1
    rec = bundle.records[0]
    assert rec.facet == "raw-text"
    assert rec.observations["line_count"] == 3


def test_harvest_python_syntax_error_fallback(tmp_path: Path):
    code = """
class BrokenSyntax:
    def broken(
"""
    p = tmp_path / "broken.py"
    p.write_text(code, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    assert len(bundle.records) == 1
    rec = bundle.records[0]
    assert "BrokenSyntax" in rec.observations["classes"]
    assert "broken" in rec.observations["functions"]


def test_harvest_target_dispatch_rea(tmp_path: Path):
    rea_json = """{
  "evidence": [
    {
      "target_sha256": "abcdef",
      "normalized_result": {
        "symbols": ["main"]
      }
    }
  ]
}"""
    p = tmp_path / "rea.json"
    p.write_text(rea_json, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")
    assert len(bundle.records) == 1
    assert bundle.records[0].provenance["source"] == "morluto/rea"


def test_harvest_target_scalar_json(tmp_path: Path):
    p = tmp_path / "scalar.json"
    p.write_text("true\n", encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")
    assert len(bundle.records) == 1
    assert bundle.records[0].facet == "raw-text"


def test_harvest_python_lexical_scoping_and_cls(tmp_path: Path):
    code = """
class MyHandler:
    @classmethod
    def create(cls, name: str) -> "MyHandler":
        return MyHandler()

    def process(self, data: str) -> None:
        pass

def process(data: str) -> None:
    def inner_helper():
        pass
    pass
"""
    p = tmp_path / "handler.py"
    p.write_text(code, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    rec = bundle.records[0]
    assert rec.observations["classes"] == ["MyHandler"]
    assert "create" in rec.observations["methods"]
    assert "process" in rec.observations["methods"]
    # Standalone function 'process' should be in functions despite same name as method
    assert "process" in rec.observations["functions"]
    # Inner helper should not pollute top-level functions or methods
    assert "inner_helper" not in rec.observations["functions"]
    assert "inner_helper" not in rec.observations["methods"]
    # cls should not trigger missing type annotation unknown
    assert not any("cls" in u.question for u in bundle.unknowns)


def test_harvest_javascript_multiline_imports(tmp_path: Path):
    js_code = """
import {
    useState,
    useEffect
} from 'react';
import axios from 'axios';

export const doSomething = () => {};
"""
    p = tmp_path / "app.js"
    p.write_text(js_code, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    rec = bundle.records[0]
    assert "react" in rec.observations["imports"]
    assert "axios" in rec.observations["imports"]


def test_harvest_openapi_filters_non_http_methods(tmp_path: Path):
    spec = """{
  "openapi": "3.0.0",
  "paths": {
    "/items": {
      "summary": "Item list operations",
      "description": "Path level description",
      "get": {
        "summary": "List Items"
      }
    }
  }
}"""
    p = tmp_path / "spec.json"
    p.write_text(spec, encoding="utf-8")

    harvester = AppFeatureHarvester()
    bundle = harvester.harvest_target(str(p), repo_name="test-repo")

    rec = bundle.records[0]
    endpoints = rec.observations["endpoints"]
    assert "/items" in endpoints
    assert endpoints["/items"]["methods"] == ["get"]
    assert "summary" not in endpoints["/items"]["methods"]
    assert "description" not in endpoints["/items"]["methods"]
