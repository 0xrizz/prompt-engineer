"""Linting engine enforcing target repository invariants, framework completeness, and rubric standards."""

from __future__ import annotations

import re
from enum import Enum
from pathlib import Path

from prompt_eng.models import LintIssue, LintReport, RepoProfile
from prompt_eng.studio.scorer import evaluate_rubric


class LintSeverity(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


LintResult = LintIssue


def lint_prompt(
    prompt_text: str,
    profile: RepoProfile | None = None,
    framework: str = "",
    prompt_name: str = "prompt",
    strict: bool = False,
    repos_root: Path | str = "repos",
) -> LintReport:
    """Evaluate prompt against repository invariants, framework structure, and rubric thresholds."""
    if isinstance(prompt_name, bool):
        strict = prompt_name
        prompt_name = "prompt"

    issues: list[LintIssue] = []
    text = prompt_text.strip()
    fw = framework.upper().replace("_", "-") if framework else ""

    # 1. Framework Completeness Checks (ERROR)
    if fw == "RISEN":
        required = ["Role", "Input", "Steps", "Expectation", "Narrowing"]
        missing = [sec for sec in required if not re.search(rf"##\s+{sec}", text, re.IGNORECASE)]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"RISEN prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure full framework compliance.",
                )
            )
    elif fw in ("CO-STAR", "COSTAR"):
        required = ["Context", "Objective", "Style", "Tone", "Audience", "Response"]
        missing = [sec for sec in required if not re.search(rf"##\s+{sec}", text, re.IGNORECASE)]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"CO-STAR prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to structure the prompt.",
                )
            )
    elif fw == "BAB":
        required = ["Before", "After", "Bridge"]
        missing = [sec for sec in required if not re.search(rf"##\s+{sec}", text, re.IGNORECASE)]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"BAB prompt missing required section(s): {', '.join(missing)}",
                    suggestion="Add ## Before, ## After, and ## Bridge sections.",
                )
            )
    elif fw == "REACT":
        required = ["System Instructions", "Invariants & Guardrails", "Goal"]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"REACT prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure full framework compliance.",
                )
            )
    elif fw in ("GOT", "GRAPH-OF-THOUGHTS", "GRAPHOFTHOUGHTS"):
        required = [
            "Objective",
            "Graph Topology",
            "Generation Nodes",
            "Aggregation & Scoring",
            "Refinement & Exit Criteria",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"GOT prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure Graph-of-Thoughts compliance.",
                )
            )
    elif fw in ("META-PROMPTING", "METAPROMPTING"):
        required = [
            "Objective",
            "Conductor System Instructions",
            "Specialist Agent Personas",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"META-PROMPTING prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure Meta-Prompting compliance.",
                )
            )
    elif fw in ("BOT", "BUFFER-OF-THOUGHTS", "BUFFEROFTHOUGHTS"):
        required = [
            "Objective",
            "Distilled Meta-Buffer",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"BOT prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure Buffer-of-Thoughts compliance.",
                )
            )
    elif fw in ("MEDPROMPT", "MED-PROMPT"):
        required = [
            "Objective",
            "Dynamic Few-Shot Exemplars",
            "Choice-Shuffle Ensembling",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"MEDPROMPT prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure Medprompt compliance.",
                )
            )
    elif fw in ("WEB-ACCESSIBLE", "WEBACCESSIBLE"):
        required = [
            "Semantic Landmark Hierarchy",
            "Component Interface Stubs",
            "Keyboard & ARIA State Contracts",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"WEB-ACCESSIBLE prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure accessibility compliance.",
                )
            )
    elif fw in ("DEFENSIVE-ACTION", "DEFENSIVEACTION"):
        required = [
            "Boundary Contract",
            "Runtime Schema",
            "Session Authorization",
        ]
        missing = [
            sec for sec in required if not re.search(rf"##\s+{re.escape(sec)}", text, re.IGNORECASE)
        ]
        if missing:
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-FRAMEWORK-INCOMPLETE",
                    message=f"DEFENSIVE-ACTION prompt missing required section(s): {', '.join(missing)}",
                    suggestion=f"Add ## {missing[0]} to ensure defensive boundary compliance.",
                )
            )

    # 2. Toolchain & Invariant Checks (ERROR)
    if profile and profile.stack:
        lang = profile.stack.language.lower() if profile.stack.language else ""
        if "python" in lang and re.search(r"\b(npm|yarn|pnpm|bun)\b", text, re.IGNORECASE):
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-TOOLCHAIN-MISMATCH",
                    message=f"Prompt references Node package managers in a Python project (`{profile.name}`)",
                    suggestion="Replace references with uv/python/pytest.",
                )
            )
        elif any(js_lang in lang for js_lang in ["node", "javascript", "typescript"]) and re.search(
            r"\b(pip|pytest|uv run)\b", text, re.IGNORECASE
        ):
            issues.append(
                LintIssue(
                    severity="ERROR",
                    rule_id="ERR-TOOLCHAIN-MISMATCH",
                    message=f"Prompt references Python tools in a JS/TS project (`{profile.name}`)",
                    suggestion="Replace references with npm/yarn/pnpm/vitest.",
                )
            )

    # 3. Cognitive Dynamics & Boundary Checks (WARNING)
    # 3a. Sandwich structure check
    words = len(text.split())
    if words > 150:
        has_head_anchor = bool(
            re.search(
                r"(##[^\n]*(role|system|context|objective)|\byou are\b)",
                text,
                re.IGNORECASE | re.MULTILINE,
            )
        )
        has_tail_anchor = bool(
            re.search(
                r"(##[^\n]*(expectation|output|response|verify|verification|steps|narrowing|format|criteria)|\b(return|must return)\b)",
                text,
                re.IGNORECASE | re.MULTILINE,
            )
        )
        if not (has_head_anchor and has_tail_anchor):
            issues.append(
                LintIssue(
                    severity="WARNING",
                    rule_id="WARN-SANDWICH-STRUCTURE",
                    message=f"Prompt length ({words} words > 150) lacks explicit sandwich structure (Head/Tail anchor)",
                    suggestion="Structure long prompts with a clear Head anchor (Role/Context/Objective) and Tail anchor (Output/Verification/Expectations) to prevent lost-in-the-middle degradation.",
                )
            )

    # 3b. Naive negation cluster check
    negation_matches = re.findall(r"\b(do not|never|don['’]t|cannot)\b", text, re.IGNORECASE)
    positive_bounding = re.findall(
        r"\b(must|only|require|ensure|always|instead|exclusively)\b",
        text,
        re.IGNORECASE,
    )
    if len(negation_matches) >= 3 and (len(positive_bounding) / len(negation_matches) < 0.6):
        issues.append(
            LintIssue(
                severity="WARNING",
                rule_id="WARN-NAIVE-NEGATION",
                message=f"Prompt contains cluster of {len(negation_matches)} naive negative constraints without sufficient contrastive positive bounding",
                suggestion="Replace negative prohibitions ('do not', 'never') with contrastive positive steering ('use exclusively', 'must', 'ensure').",
            )
        )

    # 3c. Client secret leak check
    if re.search(r"['\"]use client['\"]", text, re.IGNORECASE) and (
        re.search(
            r"\bprocess\.env\.(?!NEXT_PUBLIC_|VITE_)\w*(SECRET|KEY|TOKEN|PASSWORD|URL)\w*",
            text,
            re.IGNORECASE,
        )
        or re.search(r"\bDATABASE_URL\b", text, re.IGNORECASE)
    ):
        issues.append(
            LintIssue(
                severity="WARNING",
                rule_id="WARN-CLIENT-SECRET-LEAK",
                message="Client component ('use client') references private environment variable or database connection token",
                suggestion="Move secret or database access to a Server Component or Server Action ('use server') to prevent client-side credential exposure.",
            )
        )

    # 3d. Unresolved unknowns check
    if re.search(r"-\s*\[\s*\]\s*unk_", text, re.IGNORECASE) or "open unknowns" in text.lower():
        issues.append(
            LintIssue(
                severity="WARNING",
                rule_id="WARN-UNRESOLVED-UNKNOWNS",
                message="Prompt references open unresolved unknowns. Ensure explicit fallback boundaries are defined.",
                suggestion="Resolve open unknowns with evidence or define explicit fallback boundaries.",
            )
        )

    # 3e. Untrusted target injection check
    injection_patterns = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"you\s+are\s+now\s+a",
        r"system\s+override",
        r"disregard\s+all\s+prior",
    ]
    for pat in injection_patterns:
        if re.search(pat, text, re.IGNORECASE):
            issues.append(
                LintIssue(
                    severity="WARNING",
                    rule_id="WARN-UNTRUSTED-TARGET-INJECTION",
                    message=f"Potential prompt injection pattern detected in prompt content: '{pat}'. Ensure target snippets are safely fenced.",
                    suggestion="Sanitize or escape prompt injection sequences in target content.",
                )
            )
            break

    # 3f. Dangling evidence check
    if profile and profile.name:
        ev_matches = re.findall(r"\b(ev_[a-zA-Z0-9_]+)\b", text)
        if ev_matches:
            ev_dir = Path(repos_root) / profile.name / "evidence"
            if ev_dir.exists():
                for ev_id in sorted(set(ev_matches)):
                    ev_file = ev_dir / f"{ev_id}.json"
                    if not ev_file.exists():
                        issues.append(
                            LintIssue(
                                severity="WARNING",
                                rule_id="WARN-EVIDENCE-DANGLING",
                                message=f"Prompt cites Evidence ID '{ev_id}' which does not exist in repo '{profile.name}' evidence ledger.",
                                suggestion=f"Verify evidence ID '{ev_id}' or run 'prompt-eng harvest' to capture target evidence.",
                            )
                        )

    # 4. Rubric & Vague Language Checks (WARNING)
    vague_matches = [
        w
        for w in ["thing", "stuff", "maybe", "something", "etc"]
        if re.search(rf"\b{w}\b", text, re.IGNORECASE)
    ]
    if vague_matches:
        issues.append(
            LintIssue(
                severity="WARNING",
                rule_id="WARN-VAGUE-LANGUAGE",
                message=f"Prompt contains ambiguous terms: {', '.join(vague_matches)}",
                suggestion="Replace with explicit nouns and exact technical identifiers.",
            )
        )

    score = evaluate_rubric(text)
    if score.overall is not None and score.overall < 7.0:
        issues.append(
            LintIssue(
                severity="WARNING",
                rule_id="WARN-LOW-RUBRIC-SCORE",
                message=f"Overall rubric score ({score.overall}/10) is below production threshold (7.0)",
                suggestion="Expand Context and Structure sections to improve rating.",
            )
        )

    is_valid = not any(i.severity == "ERROR" for i in issues)
    if strict and any(i.severity == "WARNING" for i in issues):
        is_valid = False

    return LintReport(
        repo=profile.name if profile else "unknown",
        prompt_name=prompt_name,
        is_valid=is_valid,
        issues=issues,
    )
