# DBSN Architecture Locking Tickets & Spec Reorganization (Fase 3A) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author, lint, score, and deliver the prompt for **Fase 3A**, instructing the agent in `/home/rizz/dev/dbsn-new` to reorganize the 5 feature specs into dedicated domain folders (`docs/specs/<feature>/spec.md`) and generate formal architecture-locking tickets in `docs/specs/<feature>/tickets/TICKET-*.md` mapped by a central Task Graph (`docs/tickets/README.md`), preparing for deep 1-by-1 interactive locking in Fase 3B.

**Architecture:** Combine `prompt-engineer`'s Evidence-Led framework (`EFRE`) with `mattpocock-skills` domain modeling and task graph principles (`to-spec`, `implement-spec`). Instead of rushing through architecture decisions in a single shallow turn, this pattern breaks down the 94 user stories and 5 candidate ADRs into explicit, atomic tickets with open decision trade-offs, enabling exhaustive `/grill-me` locking per ticket.

**Tech Stack:** Prompt Engineering Studio (Python 3.14, `prompt-eng` CLI, FastMCP, Ruff, Pytest), Matt Pocock Task Graph & Ticket patterns, Next.js App Router, Prisma ORM.

**Spec:** [docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md](file:///home/rizz/dev/prompt-engineer/docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md)

## Global Constraints

- **Scope Boundary**: Covers **Fase 3A ONLY** (generating tickets and reorganizing folders). Fase 3B (interactive 1-by-1 ticket locking and ADR publication) will be executed collaboratively in chat following this prompt.
- **Folder Structure Invariant**: Specs move from loose `docs/specs/spec-<feature>.md` into:
  - `docs/specs/<feature>/spec.md`
  - `docs/specs/<feature>/tickets/TICKET-<NUM>-<slug>.md`
- **Central Task Graph**: Must emit `docs/tickets/README.md` listing all tickets, their dependencies, and initial status (`OPEN`).
- **Ticket Format Invariant**: Every ticket must contain:
  1. Metadata Header (`Status: OPEN`, `Feature: <name>`, `Related User Stories`)
  2. `## Context & Problem Statement`
  3. `## Decision to Lock`
  4. `## Options & Trade-offs (Option A vs Option B)`
  5. `## Resolution & Locked Decision` (Placeholder for Fase 3B)
  6. `## Target ADR Link` (Placeholder for Fase 3B)
- **Repo Isolation**: All prompt files and evidence remain inside `repos/dbsn-new/` in `prompt-engineer`. No mutating commands execute inside `/home/rizz/dev/DBSN` or `/home/rizz/dev/dbsn-new` from this workspace.
- **Read-Only Invariant**: The generated prompt strictly enforces read-only access to `/home/rizz/dev/DBSN`.
- **Toolchain Invariants**: `uv run prompt-eng lint` and `uv run prompt-eng score` must pass on the engineered prompt with zero errors and score >= 8.0.

---

### Task 1: Scaffold Fase 3A Prompt (Spec Reorganization & Ticket Decomposition)

**Files:**
- Create: `repos/dbsn-new/prompts/04-scaffold-architecture-tickets.md`

**Interfaces:**
- Consumes: Existing 5 specs in `dbsn-new/docs/specs/`, Matt Pocock ticket and task graph standards
- Produces: Engineered prompt instructing the agent in `dbsn-new` to:
  1. Reorganize the 5 specs into `docs/specs/<feature>/spec.md` (`rfq`, `hub-spokes`, `auth`, `client-dashboard`, `admin-notifications`).
  2. Generate 10-12 formal tickets in `docs/specs/<feature>/tickets/TICKET-*.md` capturing candidate ADRs, schemas, and seams.
  3. Generate `docs/tickets/README.md` as the central Dependency Task Graph.
  4. Git Commit: `git add docs/specs docs/tickets && git commit -m "docs(tickets): reorganize specs into feature folders and generate architecture locking tickets"`.

- [ ] **Step 1: Write engineered prompt adhering to Sandwich Architecture**
  Draft prompt incorporating primacy anchors, explicit reorganization commands, ticket schemas, and tail verification gate.

- [ ] **Step 2: Save prompt to catalog using prompt-eng CLI**
  Run:
  ```bash
  uv run prompt-eng save-prompt \
    --repo dbsn-new \
    --name 04-scaffold-architecture-tickets \
    --framework efre \
    --file <temp_path>
  ```

---

### Task 2: Lint and Score Prompt

**Files:**
- Modify: `repos/dbsn-new/prompts/04-scaffold-architecture-tickets.md` (if lint fixes required)

**Interfaces:**
- Consumes: Saved prompt in catalog
- Produces: Clean lint report and rubric score >= 8.0

- [ ] **Step 1: Run linter with strict flags**
  Run: `uv run prompt-eng lint repos/dbsn-new/prompts/04-scaffold-architecture-tickets.md --repo dbsn-new --strict --evidence`
  Expected: `✓ Lint passed: No issues found`

- [ ] **Step 2: Evaluate 6-dimension rubric score**
  Run: `uv run prompt-eng score --file repos/dbsn-new/prompts/04-scaffold-architecture-tickets.md`
  Expected: Overall score >= 8.0.

---

### Task 3: Present Walkthrough and Clean Deliverable

**Files:**
- Create Artifact: `<appDataDir>/brain/<conversation-id>/walkthrough-fase-3a.md`

**Interfaces:**
- Consumes: Verified prompt from Task 2
- Produces: User-facing prompt block ready to run in the `dbsn-new` workspace.

- [ ] **Step 1: Document walkthrough and prompt delivery**
  Present the copy-paste prompt block and explain the transition to Fase 3B (interactive 1-by-1 ticket locking).
