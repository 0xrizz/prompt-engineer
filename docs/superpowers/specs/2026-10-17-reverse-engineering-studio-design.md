# Design Specification: Evidence-Led Reverse Engineering Studio & Local MCP Server

- **Status**: Draft / Under Review
- **Date**: 2026-10-17
- **Author**: Prompt Studio Architect & 0xrizz
- **Target Repository**: `prompt-engineer` (`/home/rizz/dev/prompt-engineer`)
- **Main Skills Affected**: `.agents/skills/prompt-architect/` (v4.0.0 → v4.1.0), `.claude/skills/prompt-architect/`

---

## 1. Executive Summary & Background

### 1.1 Motivation
The `prompt-engineer` platform is a centralized hub and studio for repository profiling, invariant-based prompt scaffolding, 6-dimension rubric scoring, and prompt cataloging.

Inspired by [morluto/rea](https://github.com/morluto/rea) (Reverse Engineer Anything)—a state-of-the-art framework for inspecting software from native binaries down to application behaviors using evidence ledgers and unknown tracking—this specification defines an **Evidence-Led Reverse Engineering Studio** and **Local MCP Server** for `prompt-engineer`.

### 1.2 The Cross-Workspace Tool Gap & Dual-Layer Solution
When an engineered prompt is executed in a target repository/workspace (e.g., `/home/rizz/dev/<other-repo>/`), the target agent session may lack local access to the `prompt-eng` CLI or its evidence files. To solve this without friction:

1. **Layer 1: Self-Contained Grounded Prompts (Universal Zero-Tool Fallback)**:
   The Scaffolder embeds all critical verified evidence (AST signatures, API contracts, schemas) directly inside the 80% Body of the Sandwich architecture, and explicit open unknowns in the 10% Tail Anchor. Any agent in any workspace can immediately execute the prompt without needing external tools.
2. **Layer 2: Local MCP Server (`prompt-eng mcp`)**:
   `prompt-engineer` exposes a native Python stdlib JSON-RPC 2.0 Model Context Protocol (MCP) server over stdio. Agents running in Antigravity IDE, Claude Code, Cursor, or Codex can call `prompt-engineer` tools live across workspaces—retrieving evidence, listing unknowns, and reporting back resolved findings to the centralized studio.

---

## 2. Core Concepts & Invariants

### 2.1 The Evidence-First Invariant
Every architectural assertion, requirement, or contract generated during reverse engineering must link to a verifiable `evidence_id`. Unverified claims cannot be presented as verified facts.

### 2.2 The Unknowns Ledger
Where static inspection cannot determine runtime behavior or schema details, an explicit `UnknownItem` is recorded with an open status. The Scaffolder and Linter ensure that prompt scaffolds explicitly bound or isolate these unknowns rather than hallucinating assumptions.

### 2.3 Untrusted Target Content Provenance
Harvested target source strings, comments, API payloads, and decompiled snippets originate from untrusted external targets. They carry `{ "provenance": { "untrusted_content": true } }`. The cognitive linter enforces code-fence bounding to prevent prompt-injection attacks when embedding harvested snippets into prompts.

### 2.4 Per-Repo Persistence Invariant
All persistent evidence files and unknowns records are stored strictly within the target repository profile under `repos/<repo-name>/evidence/`, preserving repo isolation.

### 2.5 Runtime & Dependency Strategy
The reverse engineering engine and parsers run natively using standard Python 3.14+ libraries (`ast`, `json`, `sys`, `re`, `pathlib`, `dataclasses`). For the Model Context Protocol (MCP) server, `prompt-engineer` adopts the official SDK (`mcp>=1.0.0`) as a core project dependency in `pyproject.toml`, ensuring 100% protocol compliance, automatic Pydantic schema generation, and robust stdio integration across agent harnesses.

---

## 3. System Architecture & Component Design

```
                            [ External Target ]
                     (Python, JS/TS, Web/HAR, OpenAPI)
                                     │
                                     ▼
                     ┌───────────────────────────────┐
                     │     App Feature Harvester     │
                     │  (Native AST / API Parser)    │◄─── [ Optional REA MCP Bundle ]
                     └───────────────┬───────────────┘
                                     │
                                     ▼
                     ┌───────────────────────────────┐
                     │   Evidence & Unknowns Ledger  │
                     │ (repos/<repo>/evidence/*.json)│
                     └───────┬───────────────┬───────┘
                             ▲               │
                             │               ▼
        ┌────────────────────┴───┐       ┌───────────────────────────────┐
        │ Prompt & Agent         │       │    Local MCP Server (stdio)   │
        │ Decompiler (Outputs /  │       │  • prompt_eng_get_evidence    │
        │ Session Logs)          │       │  • prompt_eng_list_unknowns   │
        └────────────┬───────────┘       │  • prompt_eng_resolve_unknown │
                     │                   │  • prompt_eng_harvest         │
                     ▼                   │  • prompt_eng_lint            │
        ┌────────────────────────┐       │  • prompt_eng_scaffold        │
        │ Prompt Studio Pipeline │       └───────────────┬───────────────┘
        │ • Scaffolder (EFRE)    │                       │
        │ • Linter (WARN-UNRES)  │                       ▼
        │ • Scorer (Specificity) │             [ Cross-Workspace Agents ]
        └────────────┬───────────┘          (Antigravity, Claude Code, Cursor)
                     │
                     ▼
          [ Self-Contained Prompt ]
```

### 3.1 Module Organization

```
prompt_eng/
├── mcp/
│   ├── __init__.py      # MCP router and entrypoint
│   ├── server.py        # Zero-dependency stdio JSON-RPC 2.0 MCP server
│   ├── tools.py         # MCP tool handlers
│   └── setup.py         # Auto-config for Antigravity & Claude Code harnesses
├── studio/
│   ├── re/
│   │   ├── __init__.py  # Public exports (Harvester, Decompiler, Ledger)
│   │   ├── models.py    # EvidenceRecord, UnknownItem, EvidenceBundle data models
│   │   ├── harvester.py # Native AST/JS/API parsers & REA bundle importer
│   │   ├── decompiler.py# Output deconstruction & agent transcript decompiler
│   │   └── ledger.py    # Storage, querying, and updating per-repo evidence
│   ├── scaffolder.py
│   ├── linter.py
│   ├── scorer.py
│   └── catalog.py
└── cli.py
```

---

## 4. Detailed Data Models (`prompt_eng/studio/re/models.py`)

### 4.1 `EvidenceRecord`
```python
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvidenceRecord:
    evidence_id: str  # Unique ID e.g. "ev_6a8f1b92"
    target_path: str  # Relative target path or session identifier
    target_sha256: str  # SHA-256 integrity hash of source material
    facet: str  # e.g., "ast-boundary", "api-surface", "agent-trajectory", "prompt-pattern"
    coverage: dict[
        str, str
    ]  # {"scope": "module|subsystem|full", "status": "complete|unknown|truncated"}
    provenance: dict[str, Any]  # {"untrusted_content": True, "source": "target_code"}
    observations: dict[str, Any]  # Structured facts (classes, routes, calls, schemas)
    limitations: list[str] = field(
        default_factory=list
    )  # Explicit caveats (e.g. "static AST only, no runtime")
    created_at: str = ""
```

### 4.2 `UnknownItem`
```python
@dataclass
class UnknownItem:
    unknown_id: str  # Unique ID e.g. "unk_1"
    question: str  # Unanswered query (e.g. "How does token refresh work?")
    domain: str  # e.g. "auth", "database", "ui-state", "network", "business-logic"
    status: str = "open"  # "open", "resolved", "hypothesized"
    hypothesis: str | None = None
    resolution_evidence_id: str | None = None
```

### 4.3 `EvidenceBundle`
```python
@dataclass
class EvidenceBundle:
    repo_name: str
    records: list[EvidenceRecord] = field(default_factory=list)
    unknowns: list[UnknownItem] = field(default_factory=list)
```

---

## 5. Subsystem Implementations

### 5.1 App Feature Harvester (`prompt_eng/studio/re/harvester.py`)
1. **Python AST Extraction (`PythonHarvester`)**:
   - Uses standard library `ast` module.
   - Extracts: top-level classes, method signatures, return type annotations, docstrings, decorators, and internal module imports.
   - Fallback: Graceful syntax error handling with regex-based interface scanning.
2. **JavaScript / TypeScript Parser (`JavaScriptHarvester`)**:
   - Analyzes ES6 imports/exports, function declarations, React component boundaries, and HTTP request calls (`fetch`, `axios`).
   - Identifies boundary crossings (e.g. Next.js server actions, API routes).
3. **API & Network Specification Parser (`ApiHarvester`)**:
   - Ingests OpenAPI / Swagger JSON specifications and HTTP Archive (HAR) network capture logs.
   - Extracts endpoints, HTTP methods, status codes, query parameters, request bodies, and response structures.
4. **REA MCP Bundle Importer (`ReaBundleImporter`)**:
   - Imports canonical exported bundles from `morluto/rea` (`rea export_evidence_bundle`).
   - Maps REA normalized evidence into studio `EvidenceRecord` instances, preserving target content provenance.
5. **Automatic Unknowns Registration**:
   - Scans for untyped parameters (`Any`, missing TS types), unhandled HTTP error codes, and dynamic imports, automatically populating initial `UnknownItem` entries.

### 5.2 Prompt & Agent Decompiler (`prompt_eng/studio/re/decompiler.py`)
1. **Output Decompiler (`OutputDecompiler`)**:
   - Analyzes raw LLM output text across structural, lexical, and cognitive dimensions.
   - Reconstructs:
     - Primary Task & Persona
     - Latent Constraints (formatting, style, banned terms)
     - Reasoning Steps & Methodology
     - Few-Shot Exemplars
   - Outputs a candidate structured prompt scaffold.
2. **Session Transcript Decompiler (`SessionDecompiler`)**:
   - Ingests `SessionSummary` via `SessionResolver` (`prompt_eng/transcripts/`).
   - Traces the agent conversation trajectory: Initial User Prompt → Tool Execution Sequence → Error Encounters & Recovery Turns → Final Solution.
   - Filters out redundant intermediate turns and condenses the successful path into a high-performance **ADR-P** or **ReAct** reusable prompt.

### 5.3 Evidence Ledger Storage (`prompt_eng/studio/re/ledger.py`)
- Filesystem persistence:
  - `repos/<repo-name>/evidence/<evidence_id>.json`: Canonical storage for each evidence record.
  - `repos/<repo-name>/evidence/unknowns.json`: Ledger of open and resolved unknowns.
- Provides operations:
  - `save_evidence(repo_name, record)`
  - `load_evidence(repo_name, evidence_id)`
  - `list_evidence(repo_name)`
  - `add_unknown(repo_name, question, domain)`
  - `list_unknowns(repo_name, status="open")`
  - `resolve_unknown(repo_name, unknown_id, evidence_id, resolution_text)`

### 5.4 Local MCP Server Subsystem (`prompt_eng/mcp/`)
1. **FastMCP Server Architecture (`server.py`)**:
   - Built on the official SDK's `from mcp.server.fastmcp import FastMCP`.
   - Uses the standard decorator `@mcp.tool()` for all collaborative tools with docstring-derived descriptions and Pydantic-inferred schemas.
   - Lifecycle managed via `mcp.run(transport="stdio")`.
2. **Exposed Collaborative MCP Tools (`tools.py`)**:
   - `prompt_eng_get_evidence(repo_name: str, evidence_id: str) -> dict`: Read evidence records by repo and `evidence_id`.
   - `prompt_eng_list_unknowns(repo_name: str, status: str = "open") -> list[dict]`: Fetch open questions for a given repo.
   - `prompt_eng_resolve_unknown(repo_name: str, unknown_id: str, evidence_id: str, resolution: str) -> dict`: Submit an answer and mark an unknown resolved from the target session.
   - `prompt_eng_harvest(target_path: str, repo_name: str, entry_symbol: str = "") -> dict`: Trigger an on-demand AST/API harvest on files in the workspace.
   - `prompt_eng_lint(prompt_text: str, repo_name: str) -> dict`: Run cognitive & invariant linting on prompts before execution.
   - `prompt_eng_scaffold(repo_name: str, name: str, framework: str) -> str`: Generate a prompt template from repository profile and framework.
3. **Automated Setup & Harness Discovery (`setup.py`)**:
   - Discovers local config directories for Antigravity IDE (`~/.gemini/antigravity/mcp/`), Claude Code (`~/.claude.json`), and Claude Desktop (`claude_desktop_config.json`).
   - Generates or updates the tool entry:
     ```json
     "prompt-engineer": {
       "command": "uv",
       "args": ["run", "--directory", "/home/rizz/dev/prompt-engineer", "prompt-eng", "mcp"]
     }
     ```

---

## 6. Studio Pipeline Integration

### 6.1 Scaffolder Expansion (`prompt_eng/studio/scaffolder.py`)
- Registers new framework identifiers: `efre`, `adr-p`, `p-def`.
- Adds scaffolding templates:
  - **`efre`**:
    - Primacy Head (10%): Role, Objective, and Target Feature Evidence IDs.
    - Context Body (80%): Harvested AST Interfaces, Data Models, and Observed Schemas.
    - Recency Tail (10%): Unresolved Unknowns & Failure Invariants Checklist.
  - **`adr-p`**:
    - Primacy Head (10%): Persona, Target Mission, and Agent Tool Harness.
    - Context Body (80%): Reconstructed Trajectory, Validated Tool Schemas, and Edge-Case Recovery Rules.
    - Recency Tail (10%): Execution Stop-Conditions and Output Format.
  - **`p-def`**:
    - Primacy Head (10%): Reverse-Engineered Persona and Core Mandate.
    - Context Body (80%): Implicit Constraints and Cognitive Ladders.
    - Recency Tail (10%): Strict Negative Bounding and Emission Standard.
- When `--evidence` or `--unknowns` flag is provided, automatically reads the repo's evidence ledger and injects concrete IDs and open questions.

### 6.2 Cognitive & Boundary Linter (`prompt_eng/studio/linter.py`)
Adds three new rules to the linter engine:

| Rule ID | Severity | Description |
|---|---|---|
| `WARN-UNRESOLVED-UNKNOWNS` | WARNING | Prompt references a reverse-engineered feature but contains unresolved open unknowns without explicit hypothesis boundaries or fallbacks. |
| `WARN-UNTRUSTED-TARGET-INJECTION` | WARNING | Harvested external code embedded in the prompt contains potential prompt injection directives (e.g. `ignore previous`, `you are now`, `system override`) without code-fence bounding. |
| `WARN-EVIDENCE-DANGLING` | WARNING | Prompt cites an Evidence ID (`ev_...`) that does not exist in `repos/<repo>/evidence/`. |

### 6.3 Rubric Scorer (`prompt_eng/studio/scorer.py`)
- Enhances scoring heuristic for:
  - **Specificity**: Rewards prompts citing concrete `ev_*` IDs and typed interfaces (+1 to +2 points).
  - **Context**: Rewards prompts explicitly bounding unknowns and citing repository evidence (+1 to +2 points).

---

## 7. Main Skill Expansion (`.agents/skills/prompt-architect/SKILL.md`)

- **Version Bump**: `4.0.0` → `4.1.0`.
- **Framework Expansion**:
  The `RECOVER` category expands from 1 to 4 frameworks:

| Intent Category | Primary Purpose | Frameworks |
|---|---|---|
| **RECOVER** | Reconstruct prompts, architecture, or trajectories from outputs, apps, & sessions | **RPEF** (Classic Output-to-Prompt), **EFRE** (Evidence-Led Feature Reverse Engineering), **ADR-P** (Agent Deconstruction & Re-Prompting), **P-DEF** (Prompt Decompiler & Behavioral Extraction) |

- **New Workflow Documentation**:
  Includes full procedural instructions for the **Evidence-Led Reverse Engineering Workflow**:
  1. *Harvest Target*: Run `prompt-eng harvest <target> --repo <repo>`.
  2. *Audit Unknowns*: Review open questions in `unknowns.json` (or via MCP `prompt_eng_list_unknowns`).
  3. *Sanitize Untrusted Content*: Ensure scraped code is fenced and safe.
  4. *Scaffold Grounded Prompt*: Run `prompt-eng scaffold --repo <repo> --framework efre`.
  5. *Lint & Score*: Verify using `prompt-eng lint --repo <repo>` and `prompt-eng score`.

---

## 8. CLI Command Specification (`prompt_eng/cli.py`)

### 8.1 `prompt-eng harvest`
```bash
uv run prompt-eng harvest <target> \
  --repo <repo-name> \
  [--entry <symbol-or-route>] \
  [--rea-bundle <path-to-rea-export.json>] \
  [--json] \
  [--out <output-file>]
```

### 8.2 `prompt-eng decompile`
```bash
uv run prompt-eng decompile [<target-file-or-text>] \
  --repo <repo-name> \
  [--from-session] \
  [--session <id>] \
  [--framework efre|adr-p|p-def|got|risen] \
  [--scaffold] \
  [--name <prompt-name>]
```

### 8.3 `prompt-eng mcp`
```bash
# Start the stdio JSON-RPC 2.0 MCP server
uv run prompt-eng mcp

# Automatically configure or display configuration for Antigravity & Claude Code
uv run prompt-eng mcp setup
```

---

## 9. Error Handling & Edge Cases

1. **Syntax Invalidation in Target Code**:
   If Python or JavaScript source contains syntax errors, the parser gracefully captures an error limitation in the `EvidenceRecord` and falls back to regex token matching.
2. **Missing Repository Context**:
   If `--repo` is omitted, `prompt-eng` auto-detects from the current working directory or falls back to an `adhoc` profile.
3. **Corrupted REA MCP Bundles**:
   Validates JSON schema before import. Unrecognized fields are safely stored in `raw_result` without crashing the ledger.
4. **Untrusted Injection Attack Mitigation**:
   Strings matching known jailbreak or injection patterns in harvested files are enclosed in neutral raw data blocks and flagged with `WARN-UNTRUSTED-TARGET-INJECTION`.
5. **MCP Disconnection & Malformed JSON**:
   Stdio loop ignores empty/malformed lines and replies with standard JSON-RPC 2.0 error payloads (`-32700 Parse error`, `-32601 Method not found`) without exiting.

---

## 10. Testing & Verification Strategy

Following workspace invariants (`uv run pytest tests/`, `uv run ruff check .`):

1. **Unit Tests**:
   - `tests/test_re_models.py`: Verify `EvidenceRecord`, `UnknownItem`, and JSON serialization.
   - `tests/test_re_harvester.py`: Test AST extraction on Python and JS samples, test OpenAPI JSON parsing, test REA bundle conversion.
   - `tests/test_re_decompiler.py`: Test text decompiler pattern extraction and agent session transcript condensation into ADR-P.
   - `tests/test_re_ledger.py`: Test saving, querying, and updating evidence and unknowns.
   - `tests/test_re_linter.py`: Test rules `WARN-UNRESOLVED-UNKNOWNS`, `WARN-UNTRUSTED-TARGET-INJECTION`, and `WARN-EVIDENCE-DANGLING`.
   - `tests/test_mcp_server.py`: Test stdio JSON-RPC handshake, `tools/list`, and tool invocations.
2. **CLI Integration Tests**:
   - `tests/test_re_cli.py`: Execute `prompt-eng harvest`, `prompt-eng decompile`, and `prompt-eng mcp setup` end-to-end.
3. **Lint & Code Style**:
   - `uv run ruff check .`
   - `uv run ruff format .`
