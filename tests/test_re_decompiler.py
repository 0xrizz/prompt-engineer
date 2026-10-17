from prompt_eng.models import SessionSummary
from prompt_eng.studio.re.decompiler import PromptDecompiler


def test_decompile_output():
    decompiler = PromptDecompiler()
    sample_output = """
# System Diagnostics Report
You are viewing the database latency breakdown.
Rules:
- Never exceed 50ms latency threshold
- Ensure zero connection pool drops

Steps executed:
1. Checked active pool
2. Cleaned orphaned connections

Conclusion: System operational.
"""
    result = decompiler.decompile_output(sample_output, repo_name="demo-repo")
    assert result["persona"] != ""
    assert len(result["constraints"]) >= 1
    assert (
        "never exceed" in result["constraints"][0].lower()
        or "connection" in result["constraints"][0].lower()
    )
    assert len(result["steps"]) >= 2
    assert "efre_scaffold" in result or "candidate_prompt" in result


def test_decompile_session():
    decompiler = PromptDecompiler()
    summary = SessionSummary(
        session_id="sess_123",
        repo_name="demo-repo",
        user_intent="Fix database pool exhaustion under load",
        turns=12,
        tools_used=["run_command", "view_file", "replace_file_content"],
        files_modified=["src/db/pool.py"],
        errors_encountered=["TimeoutError: pool exhausted after 30s"],
        raw_snippet="Database pool size increased from 5 to 20.",
    )
    result = decompiler.decompile_session(summary)
    assert result["goal"] == "Fix database pool exhaustion under load"
    assert "src/db/pool.py" in result["target_files"]
    assert "TimeoutError" in result["failure_modes"][0]
    assert "adr_p_prompt" in result
    assert "## Role & Reconstructed Goal" in result["adr_p_prompt"]


def test_decompile_output_empty():
    decompiler = PromptDecompiler()
    result = decompiler.decompile_output("", repo_name="empty-repo")
    assert result["persona"] == "Expert Analyst & Systems Architect"
    assert result["constraints"] == []
    assert result["steps"] == []
    assert "- Ensure strict behavioral adherence." in result["candidate_prompt"]
    assert "1. Execute the primary objective." in result["candidate_prompt"]


def test_decompile_session_clean():
    decompiler = PromptDecompiler()
    summary = SessionSummary(
        session_id="sess_clean",
        repo_name="clean-repo",
    )
    result = decompiler.decompile_session(summary)
    assert result["goal"] == "Execute system task"
    assert result["tools"] == []
    assert result["target_files"] == []
    assert result["failure_modes"] == []
    assert "Verify all invariant gates pass before terminating." in result["adr_p_prompt"]
