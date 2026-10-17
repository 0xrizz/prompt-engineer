"""Prompt and Agent Session Decompiler."""

from __future__ import annotations

import re
from typing import Any

from prompt_eng.models import SessionSummary


class PromptDecompiler:
    def decompile_output(self, output_text: str, repo_name: str = "adhoc") -> dict[str, Any]:
        lines = [line.strip() for line in output_text.strip().splitlines() if line.strip()]

        # 1. Persona & Tone extraction
        persona = "Expert Analyst & Systems Architect"
        for line in lines[:5]:
            clean_line = re.sub(r"^[#*_]+\s*", "", line)
            if clean_line.lower().startswith(("you are", "i am", "as a")):
                persona = clean_line
                break

        # 2. Constraints extraction
        constraints: list[str] = []
        for line in lines:
            if re.search(
                r"\b(must|ensure|never|do not|cannot|always|prohibit)\b", line, re.IGNORECASE
            ):
                constraints.append(re.sub(r"^[-*•\d.]+\s*", "", line))

        # 3. Steps extraction
        steps: list[str] = []
        for line in lines:
            if re.match(r"^\d+\.\s+", line):
                steps.append(re.sub(r"^\d+\.\s+", "", line))

        candidate_prompt = (
            f"## Role\n{persona}\n\n"
            f"## Context & Repository\nTarget repository: {repo_name}\n"
            f"Reconstructed from verified model output.\n\n"
            f"## Invariant Constraints\n"
            + (
                "\n".join(f"- {c}" for c in constraints[:5])
                if constraints
                else "- Ensure strict behavioral adherence."
            )
            + "\n\n## Methodology & Steps\n"
            + (
                "\n".join(f"{i + 1}. {s}" for i, s in enumerate(steps[:5]))
                if steps
                else "1. Execute the primary objective."
            )
            + "\n\n## Output Expectation\nProduce output matching the verified schema and constraints without extraneous commentary."
        )

        return {
            "persona": persona,
            "constraints": constraints,
            "steps": steps,
            "candidate_prompt": candidate_prompt,
        }

    def decompile_session(self, summary: SessionSummary) -> dict[str, Any]:
        goal = summary.user_intent or "Execute system task"
        tools = summary.tools_used
        modified = summary.files_modified
        errors = summary.errors_encountered

        adr_p_prompt = (
            f"## Role & Reconstructed Goal\n"
            f"You are an Autonomous Specialist operating in `{summary.repo_name}`.\n"
            f"Primary Mission: {goal}\n\n"
            f"## Proven Tool Invariants & Trajectory\n"
            f"Target files: {', '.join(modified) if modified else 'Repository code'}\n"
            f"Required tools: {', '.join(tools) if tools else 'Standard toolchain'}\n\n"
            f"## Failure Gate & Recovery Policy\n"
        )
        if errors:
            adr_p_prompt += (
                "Avoid observed failure modes:\n" + "\n".join(f"- {e}" for e in errors[:3]) + "\n\n"
            )
        else:
            adr_p_prompt += "Verify all invariant gates pass before terminating.\n\n"

        adr_p_prompt += (
            "## Output Expectation\n"
            "Return clean, validated implementation matching verified test benchmarks."
        )

        return {
            "session_id": summary.session_id,
            "goal": goal,
            "tools": tools,
            "target_files": modified,
            "failure_modes": errors,
            "adr_p_prompt": adr_p_prompt,
        }
