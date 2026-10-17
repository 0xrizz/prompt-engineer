import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from prompt_eng.mcp.setup import generate_mcp_config_snippet, setup_mcp_harnesses
from prompt_eng.mcp.tools import create_mcp_server


def test_mcp_tool_registration(tmp_path: Path):
    server = create_mcp_server(repos_root=tmp_path)
    assert server.name == "prompt-engineer"

    # Verify registered tool names
    tool_names = [t.name for t in server._tool_manager.list_tools()]
    expected = {
        "prompt_eng_get_evidence",
        "prompt_eng_list_unknowns",
        "prompt_eng_resolve_unknown",
        "prompt_eng_harvest",
        "prompt_eng_lint",
        "prompt_eng_scaffold",
    }
    assert expected.issubset(set(tool_names))


def test_mcp_config_snippet_generator():
    snippet = generate_mcp_config_snippet(project_dir="/home/rizz/dev/prompt-engineer")
    assert "prompt-engineer" in snippet
    assert "uv" in snippet
    assert "/home/rizz/dev/prompt-engineer" in snippet

    parsed = json.loads(snippet)
    assert "mcpServers" in parsed
    assert "prompt-engineer" in parsed["mcpServers"]
    assert parsed["mcpServers"]["prompt-engineer"]["command"] == "uv"
    assert "mcp" in parsed["mcpServers"]["prompt-engineer"]["args"]

    # Test default path
    default_snippet = generate_mcp_config_snippet()
    assert "prompt-engineer" in default_snippet


def test_setup_mcp_harnesses():
    harnesses = setup_mcp_harnesses()
    assert harnesses["status"] == "ready"
    assert "prompt-engineer" in harnesses["snippet"]
    assert "Claude Desktop" in harnesses["instructions"]


def test_mcp_tools_execution(tmp_path: Path):
    server = create_mcp_server(repos_root=tmp_path)
    tools = {t.name: t.fn for t in server._tool_manager.list_tools()}

    # 1. Harvest target file
    sample_file = tmp_path / "sample.py"
    sample_file.write_text("def calculate_sum(a, b):\n    return a + b\n", encoding="utf-8")

    harvest_tool = tools["prompt_eng_harvest"]
    harvest_json = harvest_tool(target_path=str(sample_file), repo_name="demo_repo")
    harvest_data = json.loads(harvest_json)
    assert harvest_data["repo_name"] == "demo_repo"
    assert len(harvest_data["records"]) >= 1

    ev_id = harvest_data["records"][0]["evidence_id"]

    # 2. Get evidence
    get_ev_tool = tools["prompt_eng_get_evidence"]
    ev_json = get_ev_tool(repo_name="demo_repo", evidence_id=ev_id)
    ev_data = json.loads(ev_json)
    assert ev_data["evidence_id"] == ev_id

    # Test missing evidence
    missing_ev = get_ev_tool(repo_name="demo_repo", evidence_id="ev_missing")
    assert "not found" in missing_ev

    # 3. List unknowns
    list_unk_tool = tools["prompt_eng_list_unknowns"]
    unk_json = list_unk_tool(repo_name="demo_repo", status="open")
    unk_list = json.loads(unk_json)
    assert len(unk_list) >= 1
    unk_id = unk_list[0]["unknown_id"]

    # 4. Resolve unknown
    resolve_unk_tool = tools["prompt_eng_resolve_unknown"]
    res_json = resolve_unk_tool(
        repo_name="demo_repo",
        unknown_id=unk_id,
        evidence_id=ev_id,
        resolution_text="Types defined as int",
    )
    res_data = json.loads(res_json)
    assert res_data["status"] == "resolved"
    assert res_data["resolution_evidence_id"] == ev_id

    # Test missing unknown resolution
    missing_res = resolve_unk_tool(repo_name="demo_repo", unknown_id="unk_nonexistent")
    assert "not found" in missing_res

    # 5. Lint prompt
    lint_tool = tools["prompt_eng_lint"]
    lint_json = lint_tool(prompt_text="Short prompt", repo_name="demo_repo")
    lint_data = json.loads(lint_json)
    assert isinstance(lint_data, list)

    # 6. Scaffold prompt
    scaffold_tool = tools["prompt_eng_scaffold"]
    scaffold_res = scaffold_tool(repo_name="demo_repo", name="test_feature", framework="efre")
    assert "test_feature" in scaffold_res
    assert "Observed AST & Interfaces" in scaffold_res
    assert getattr(scaffold_res, "meta", {}).get("framework") == "EFRE"


def test_run_mcp_server():
    from prompt_eng.mcp.server import run_mcp_server

    with patch("prompt_eng.mcp.server.create_mcp_server") as mock_create:
        mock_server = MagicMock()
        mock_create.return_value = mock_server

        run_mcp_server(repos_root="/tmp/repos")

        mock_create.assert_called_once_with(repos_root="/tmp/repos")
        mock_server.run.assert_called_once_with(transport="stdio")
