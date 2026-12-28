# DBSN Dynamic Feature Specs (Fase 2.2) Implementation Plan: Graphify Community Clustering & Matt Pocock 'to-spec' Standard

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author, lint, evaluate, and deliver the prompt for **Fase 2.2**, directing an agent in `/home/rizz/dev/dbsn-new` to interrogate DBSN's codemap using Graphify MCP (`get_community`, `god_nodes`, `query_graph`), automatically detect functional feature clusters, and generate modular feature specifications in `docs/specs/spec-<feature>.md` conforming 100% to the official Matt Pocock **`to-spec`** template.

**Architecture:** Combine `prompt-engineer`'s Evidence-Led reverse engineering framework (`EFRE`) with Graphify's community clustering algorithm (5,684 nodes, 8,830 edges) and Matt Pocock's official `to-spec` schema contract. Instead of hardcoding 4 arbitrary technical layers, Graphify dynamically groups legacy DBSN into cohesive functional subsystems (e.g., RFQ pipeline, multi-tenant showcase, auth/identity, admin portal), each documented with exhaustive User Stories, Deep Module Seams, Testing Decisions, and inline Candidate ADRs.

**Tech Stack:** Prompt Engineering Studio (Python 3.14, `prompt-eng` CLI, FastMCP, Ruff, Pytest), Graphify MCP (`graphify-mcp`), Matt Pocock `to-spec` skill specification template, Next.js App Router, Prisma ORM.

**Spec:** [docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md](file:///home/rizz/dev/prompt-engineer/docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md)

## Global Constraints

- **Scope Boundary**: Covers **Fase 2.2 ONLY** (modular decomposition of specifications into feature specs). Step 3 (interactive architecture locking via `/grill-me` and ADR finalization) occurs after this plan.
- **Dynamic Scoping via Graphify**: The number of specs is determined dynamically by Graphify's community detection (`get_community`) rather than hardcoded to 4 technical layers.
- **100% Matt Pocock `to-spec` Conformance**: Every generated file `docs/specs/spec-<feature>.md` must strictly contain:
  1. `## Problem Statement`
  2. `## Solution`
  3. `## User Stories` (Extensive numbered list in `As an <actor>, I want <feature>, so that <benefit>`)
  4. `## Implementation Decisions` (Deep Modules, Interfaces, Seams, Candidate ADRs, NO fragile file paths/code snippets except state machines/type shapes)
  5. `## Testing Decisions` (External behavior test surface, modules to test, prior art)
  6. `## Out of Scope`
  7. `## Further Notes`
- **Repo Isolation**: All prompt files and evidence remain inside `repos/dbsn-new/` in `prompt-engineer`. No mutating commands execute inside `/home/rizz/dev/DBSN` or `/home/rizz/dev/dbsn-new` from this workspace.
- **Read-Only Invariant**: The generated prompt strictly enforces read-only access to `/home/rizz/dev/DBSN`.
- **Toolchain Invariants**: `uv run prompt-eng lint` and `uv run prompt-eng score` must pass on the engineered prompt with zero errors and score >= 8.0.

---

### Task 1: Re-Scaffold Fase 2.2 Prompt with Graphify Dynamic Clustering & 'to-spec' Template

**Files:**
- Modify: `repos/dbsn-new/prompts/03-decompose-specs-modular.md`

**Interfaces:**
- Consumes: Graphify MCP community tools, Matt Pocock `<spec-template>` from `to-spec` skill
- Produces: Engineered prompt mandating:
  1. Discovery of feature boundaries via `graphify-dbsn` (`get_community()`, `god_nodes()`).
  2. Authoring of `docs/specs/spec-<feature>.md` for each discovered cluster using the exact `to-spec` markdown template.
  3. Inlining of Candidate ADRs inside `## Implementation Decisions` and `## Further Notes`.
  4. Git Commit: `git add docs/specs && git commit -m "docs: generate modular feature specs conforming to Matt Pocock to-spec standard via Graphify codemap"`.

- [ ] **Step 1: Write engineered prompt with strict to-spec template**
  Embed the exact `to-spec` template into the prompt instructions.

- [ ] **Step 2: Save updated prompt to catalog**
  Run:
  ```bash
  uv run prompt-eng save-prompt \
    --repo dbsn-new \
    --name 03-decompose-specs-modular \
    --framework efre \
    --file <temp_path>
  ```

---

### Task 2: Lint and Score Updated Prompt

**Files:**
- Modify: `repos/dbsn-new/prompts/03-decompose-specs-modular.md`

**Interfaces:**
- Consumes: Saved prompt in catalog
- Produces: Clean lint report and rubric score >= 8.0

- [ ] **Step 1: Run linter with strict flags**
  Run: `uv run prompt-eng lint repos/dbsn-new/prompts/03-decompose-specs-modular.md --repo dbsn-new --strict --evidence`
  Expected: `✓ Lint passed: No issues found`

- [ ] **Step 2: Evaluate 6-dimension rubric score**
  Run: `uv run prompt-eng score --file repos/dbsn-new/prompts/03-decompose-specs-modular.md`
  Expected: Overall score >= 8.0.

---

### Task 3: Present Walkthrough and Clean Deliverable

**Files:**
- Update Artifact: `<appDataDir>/brain/<conversation-id>/walkthrough-fase-2.2.md`

**Interfaces:**
- Consumes: Verified prompt from Task 2
- Produces: User-facing prompt block and MCP config instructions ready to run in the `dbsn-new` workspace.

- [ ] **Step 1: Document walkthrough and prompt delivery**
  Present the copy-paste prompt block and outline the transition to Step 3 (`/grill-me` for ADR locking).
