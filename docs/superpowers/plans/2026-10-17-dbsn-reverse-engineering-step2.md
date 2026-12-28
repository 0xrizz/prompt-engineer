# DBSN Reverse Engineering (Fase 2.1) Implementation Plan: High-Level RFC Outline

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Author, lint, and deliver the prompt for **Fase 2.1**, which directs an agent in `/home/rizz/dev/dbsn-new` to inspect `/home/rizz/dev/DBSN` (read-only) and produce a high-level, 1-2 page RFC outline in `dbsn-new/docs/SPEC.md`.

**Architecture:** Use `prompt-engineer`'s Evidence-Led reverse engineering framework (`EFRE`) to author a prompt with strict read-only constraints, toxic-waste filtering, and a concrete Markdown schema contract for the high-level RFC specification. The output `SPEC.md` serves as the panoramic baseline for developer review before decomposing into `mattpocock-skills` modular specs in Fase 2.2.

**Tech Stack:** Prompt Engineering Studio (Python 3.14, `prompt-eng` CLI, FastMCP, Ruff, Pytest), Next.js App Router, Prisma ORM, Markdown.

**Spec:** [docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md](file:///home/rizz/dev/prompt-engineer/docs/superpowers/specs/2026-10-17-reverse-engineering-studio-design.md)

## Global Constraints

- **Scope Floor**: This plan covers **Fase 2.1 ONLY** (generating the RFC outline `docs/SPEC.md`). Fase 2.2 (modular decomposition per `mattpocock-skills`) will be authored after `docs/SPEC.md` is reviewed and approved.
- **Repo Isolation**: All prompt files and evidence remain inside `repos/dbsn-new/` in `prompt-engineer`. No mutating commands execute inside `/home/rizz/dev/DBSN` or `/home/rizz/dev/dbsn-new` from this workspace.
- **Read-Only Invariant**: The generated prompt strictly enforces read-only access to `/home/rizz/dev/DBSN`.
- **Length Ceiling**: The target `docs/SPEC.md` must be a high-level RFC outline (1-2 pages / ~80-130 lines) covering system intent, core Prisma entities, route landscape, legacy anti-patterns, and open questions without code implementation.
- **Toolchain Invariants**: `uv run prompt-eng lint` and `uv run prompt-eng score` must pass on the engineered prompt with zero errors and score >= 8.0.

---

### Task 1: Harvest Core Grounded Facts from Legacy DBSN

**Files:**
- Output Evidence: `repos/dbsn-new/evidence/`
- Output Profile: `repos/dbsn-new/profile.yaml`

**Interfaces:**
- Consumes: `/home/rizz/dev/DBSN/prisma/schema.prisma`
- Produces: Canonical evidence record for Prisma schema (`ev_*`)

- [ ] **Step 1: Harvest Prisma schema into dbsn-new evidence ledger**
  Run: `uv run prompt-eng harvest /home/rizz/dev/DBSN/prisma/schema.prisma --repo dbsn-new`
  Verify: Evidence record generated with 7 models (`User`, `RfqSubmission`, `RfqLineItem`, `Account`, `Session`, `VerificationToken`, `NotificationJob`).

- [ ] **Step 2: Confirm dbsn-new profile exists**
  Run: `uv run prompt-eng scan --repo dbsn-new --root /home/rizz/dev`
  Verify: `repos/dbsn-new/profile.yaml` is clean and up to date.

---

### Task 2: Scaffold Fase 2.1 Prompt (RFC Outline `docs/SPEC.md`)

**Files:**
- Create: `repos/dbsn-new/prompts/02-reverse-engineer-dbsn-rfc.md`

**Interfaces:**
- Consumes: Harvested Prisma facts, Fase 2.1 RFC schema contract
- Produces: Engineered prompt instructing the agent in `dbsn-new` to generate `docs/SPEC.md` containing:
  1. **Executive Summary & Platform Intent** (B2B RFQ platform, personas: Buyer, Vendor, Admin)
  2. **High-Level Domain Models** (7 Prisma models with short 1-line business descriptions)
  3. **Route & Layout Architecture** (`(hub)`, `(spokes)`, `(studio)`, `admin/`, `dashboard/`, `api/`)
  4. **Post-Mortem & Anti-Patterns** (Why legacy DBSN failed: Cloudflare edge vs Prisma Node runtime, build scripts bloat, banned list: `single_worker.js`, `*.FullName`)
  5. **Immediate Architectural Questions** (Key decisions for developer review before Fase 2.2)
  6. **Commit Step**: `git add docs/SPEC.md && git commit -m "docs: draft high-level RFC reverse engineering specification"`

- [ ] **Step 1: Save engineered prompt using prompt-eng CLI**
  Run:
  ```bash
  uv run prompt-eng save-prompt \
    --repo dbsn-new \
    --name 02-reverse-engineer-dbsn-rfc \
    --framework efre \
    --content '<engineered_prompt_content>'
  ```

---

### Task 3: Lint and Score Prompt

**Files:**
- Modify: `repos/dbsn-new/prompts/02-reverse-engineer-dbsn-rfc.md` (if lint fixes required)

**Interfaces:**
- Consumes: Saved prompt in catalog
- Produces: Clean lint report and rubric score >= 8.0

- [ ] **Step 1: Run linter with strict flags**
  Run: `uv run prompt-eng lint repos/dbsn-new/prompts/02-reverse-engineer-dbsn-rfc.md --repo dbsn-new --strict`
  Expected: `✓ Lint passed: No issues found`

- [ ] **Step 2: Evaluate 6-dimension rubric score**
  Run: `uv run prompt-eng score --file repos/dbsn-new/prompts/02-reverse-engineer-dbsn-rfc.md`
  Expected: Overall score >= 8.0.

---

### Task 4: Present Walkthrough and Clean Deliverable

**Files:**
- Update Artifact: `<appDataDir>/brain/<conversation-id>/walkthrough-fase-2.1.md`

**Interfaces:**
- Consumes: Verified prompt from Task 3
- Produces: User-facing prompt block ready to run in the `dbsn-new` workspace.

- [ ] **Step 1: Document walkthrough and prompt delivery**
  Present the copy-paste prompt block and outline the transition to the review gate before Fase 2.2.
