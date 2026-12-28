"""Central CLI router for prompt-engineer hub."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

import prompt_eng
from prompt_eng.mcp.server import run_mcp_server
from prompt_eng.mcp.setup import setup_mcp_harnesses
from prompt_eng.models import (
    HarnessInfo,
    LintIssue,
    RepoProfile,
    StackInfo,
    dump_frontmatter_markdown,
    load_yaml_simple,
    parse_frontmatter_markdown,
)
from prompt_eng.scanner import (
    save_repository_profile,
    scan_all_repositories,
    scan_repository,
)
from prompt_eng.studio.catalog import query_prompt_catalog
from prompt_eng.studio.diff import compare_prompt_diff
from prompt_eng.studio.linter import lint_prompt
from prompt_eng.studio.re.decompiler import PromptDecompiler
from prompt_eng.studio.re.harvester import AppFeatureHarvester
from prompt_eng.studio.re.ledger import EvidenceLedger
from prompt_eng.studio.scaffolder import scaffold_prompt
from prompt_eng.studio.scorer import evaluate_rubric, render_rubric_table
from prompt_eng.transcripts.resolver import SessionResolver, render_session_summary_markdown


def _read_file_or_str(val: str) -> str:
    try:
        p = Path(val)
        if p.exists() and p.is_file():
            return p.read_text(encoding="utf-8")
    except (OSError, ValueError):  # fmt: skip
        pass
    return val


FRAMEWORK_CHOICES = [
    "risen",
    "costar",
    "co-star",
    "bab",
    "react",
    "got",
    "meta-prompting",
    "bot",
    "medprompt",
    "web-accessible",
    "defensive-action",
    "graph-of-thoughts",
    "buffer-of-thoughts",
    "efre",
    "evidence-led",
    "adr-p",
    "adrp",
    "p-def",
    "pdef",
]

_ALIAS_MAP = {
    "costar": "co-star",
    "metaprompting": "meta-prompting",
    "med-prompt": "medprompt",
    "web_accessible": "web-accessible",
    "defensive_action": "defensive-action",
    "graph-of-thoughts": "got",
    "graph_of_thoughts": "got",
    "buffer-of-thoughts": "bot",
    "buffer_of_thoughts": "bot",
    "evidence-led": "efre",
    "evidence_led": "efre",
    "adrp": "adr-p",
    "adr_p": "adr-p",
    "pdef": "p-def",
    "p_def": "p-def",
}


def _normalize_framework(val: str) -> str:
    cleaned = val.strip().lower()
    return _ALIAS_MAP.get(cleaned, cleaned)


def _default_repos_root() -> str:
    candidate = Path(__file__).resolve().parents[2]
    if candidate.is_dir():
        return str(candidate)
    return "/home/rizz/dev"


def main(argv: list[str] | None = None, repos_dir: Path | str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="prompt-eng",
        description="Centralized Prompt Engineering Studio & Multi-Repo Hub CLI",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"prompt-eng {prompt_eng.__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", help="Studio commands")

    # scan command
    p_scan = subparsers.add_parser(
        "scan", help="Scan sibling repositories in the workspace root and generate profiles"
    )
    p_scan.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Specific repo name or path to scan (optional)",
    )
    p_scan.add_argument(
        "--repo",
        default=None,
        help="Specific repository name or path to scan",
    )
    p_scan.add_argument(
        "--root",
        default=_default_repos_root(),
        help="Root directory containing target repos (default: workspace parent dir)",
    )
    p_scan.add_argument(
        "--output", default=None, help="Output directory to store repo profiles (default: repos/)"
    )

    # transcript command
    p_trans = subparsers.add_parser("transcript", help="Extract and summarize session transcript")
    p_trans.add_argument("--repo", required=True, help="Target repository name")
    p_trans.add_argument("--session", help="Specific conversation ID or session name")
    p_trans.add_argument("--file", help="Explicit path to JSONL log file")
    p_trans.add_argument(
        "--format", choices=["md", "json"], default="md", help="Output format (md or json)"
    )

    # profile command
    p_prof = subparsers.add_parser("profile", help="Display profile for a target repository")
    p_prof.add_argument("repo", help="Repository name")

    # score command
    p_score = subparsers.add_parser("score", help="Evaluate prompt against 5-dimension rubric")
    p_score.add_argument("text", nargs="?", help="Prompt text to score")
    p_score.add_argument("--file", help="File containing prompt to score")

    # diff command
    p_diff = subparsers.add_parser("diff", help="Compare original vs optimized prompt")
    p_diff.add_argument("before", help="Path to original prompt file or string")
    p_diff.add_argument("after", help="Path to optimized prompt file or string")

    # list command
    subparsers.add_parser("list", help="List tracked repositories and prompts")

    # scaffold command
    p_scaffold = subparsers.add_parser(
        "scaffold", help="Generate prompt template from repo profile"
    )
    p_scaffold.add_argument("--repo", required=True, help="Target repository name")
    p_scaffold.add_argument("--name", required=True, help="Prompt name/slug")
    p_scaffold.add_argument(
        "--framework",
        "-f",
        choices=FRAMEWORK_CHOICES,
        type=_normalize_framework,
        default="risen",
        help="Prompt framework (SOTA reasoning: GoT, Meta-Prompting, BoT, Medprompt; Web contracts: Web-Accessible, Defensive-Action; Classic: RISEN, CO-STAR, BAB, ReAct)",
    )
    p_scaffold.add_argument(
        "--stdout",
        action="store_true",
        help="Print generated prompt to stdout instead of saving file",
    )
    p_scaffold.add_argument(
        "--evidence",
        action="store_true",
        help="Inject verified evidence records from repository evidence ledger",
    )
    p_scaffold.add_argument(
        "--unknowns",
        action="store_true",
        help="Inject open unknowns from repository evidence ledger",
    )

    # lint command
    p_lint = subparsers.add_parser(
        "lint", help="Lint prompt against repository invariants and framework rules"
    )
    p_lint.add_argument("target", help="Prompt text or file path to lint")
    p_lint.add_argument("--repo", required=True, help="Target repository name for invariant checks")
    p_lint.add_argument(
        "--framework",
        "-f",
        choices=FRAMEWORK_CHOICES,
        type=_normalize_framework,
        default="",
        help="Expected framework structure (SOTA reasoning: GoT, Meta-Prompting, BoT, Medprompt; Web contracts: Web-Accessible, Defensive-Action; Classic: RISEN, CO-STAR, BAB, ReAct)",
    )
    p_lint.add_argument("--strict", action="store_true", help="Fail on any warning (exit code 1)")
    p_lint.add_argument(
        "--evidence",
        action="store_true",
        help="Verify evidence grounding against repository ledger",
    )
    p_lint.add_argument(
        "--unknowns",
        action="store_true",
        help="Check open unknowns against repository ledger",
    )

    # search command
    p_search = subparsers.add_parser("search", help="Search prompt catalog across repos")
    p_search.add_argument("query", nargs="?", default="", help="Keyword or framework to search")
    p_search.add_argument("--repo", default=None, help="Filter by repository name")
    p_search.add_argument("--framework", default=None, help="Filter by framework")
    p_search.add_argument(
        "--min-score", type=float, default=None, help="Filter by minimum overall score"
    )
    p_search.add_argument("--json", action="store_true", help="Output results in JSON format")

    # save-prompt command
    p_save = subparsers.add_parser("save-prompt", help="Save engineered prompt with frontmatter")
    p_save.add_argument("--repo", required=True, help="Target repo name")
    p_save.add_argument("--name", required=True, help="Prompt slug name")
    p_save.add_argument(
        "--framework", required=True, help="Prompt framework used (e.g. RISEN, CO-STAR)"
    )
    p_save.add_argument("--content", help="Prompt body string")
    p_save.add_argument("--file", help="File containing prompt body")

    # harvest command
    p_harvest = subparsers.add_parser(
        "harvest", help="Harvest AST interfaces, API specs, or REA bundles into evidence ledger"
    )
    p_harvest.add_argument("target", nargs="?", default=None, help="Target file or spec to harvest")
    p_harvest.add_argument(
        "--repo", default="adhoc", help="Target repository name (default: adhoc)"
    )
    p_harvest.add_argument("--out", help="Optional output path for evidence JSON")
    p_harvest.add_argument("--rea-bundle", help="Optional path to REA exported bundle")
    p_harvest.add_argument("--json", action="store_true", help="Print raw JSON output")

    # decompile command
    p_decompile = subparsers.add_parser(
        "decompile",
        help="Decompile LLM output text or agent session transcript into reusable prompt",
    )
    p_decompile.add_argument(
        "target", nargs="?", default=None, help="Text or file path to decompile"
    )
    p_decompile.add_argument(
        "--from-session", action="store_true", help="Pull transcript from target repo"
    )
    p_decompile.add_argument("--session", help="Session ID to decompile from")
    p_decompile.add_argument(
        "--repo", default="adhoc", help="Target repository name (default: adhoc)"
    )
    p_decompile.add_argument(
        "--framework",
        "-f",
        choices=FRAMEWORK_CHOICES,
        type=_normalize_framework,
        default="",
        help="Target framework (e.g. adr-p, p-def, efre)",
    )
    p_decompile.add_argument(
        "--scaffold", action="store_true", help="Write directly to prompts catalog"
    )
    p_decompile.add_argument("--name", help="Prompt slug name (used when scaffolding)")

    # mcp command
    p_mcp = subparsers.add_parser("mcp", help="Run or configure FastMCP server")
    p_mcp.add_argument(
        "action",
        nargs="?",
        choices=["start", "setup"],
        default="start",
        help="MCP action: 'start' to run FastMCP stdio server, 'setup' to generate harness config (default: start)",
    )

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    app_root = Path(__file__).resolve().parent.parent
    repos_dir = Path(repos_dir) if repos_dir is not None else app_root / "repos"

    if args.command == "scan":
        dev_root = Path(args.root)
        out_repos_dir = Path(args.output) if args.output else repos_dir
        target_repo = args.repo or args.target

        if target_repo:
            target_path = Path(target_repo)
            if not target_path.is_absolute():
                if (dev_root / target_repo).exists():
                    target_path = dev_root / target_repo
                elif Path(target_repo).resolve().exists():
                    target_path = Path(target_repo).resolve()
                else:
                    target_path = dev_root / target_repo
            if not target_path.exists() or not target_path.is_dir():
                print(
                    f"Error: Target repository directory not found: {target_path}",
                    file=sys.stderr,
                )
                return 1

            profile = scan_repository(target_path)
            profile_file = save_repository_profile(profile, out_repos_dir)
            print(
                f"✓ Successfully scanned and updated profile for {profile.name} at {profile_file}"
            )
            return 0

        print(f"Scanning target repositories in {dev_root}...")
        profiles = scan_all_repositories(dev_root, out_repos_dir)
        print(
            f"✓ Successfully scanned and updated {len(profiles)} repository profiles in {out_repos_dir}/"
        )
        return 0

    if args.command == "transcript":
        file_path = Path(args.file) if args.file else None
        try:
            summary = SessionResolver.resolve_session(
                args.repo, session_id=args.session, file_path=file_path
            )
            if args.format == "json":
                print(json.dumps(dataclasses.asdict(summary), indent=2))
            else:
                print(render_session_summary_markdown(summary))
            return 0
        except Exception as e:  # noqa: BLE001
            print(f"Error resolving session: {e}", file=sys.stderr)
            return 1

    if args.command == "profile":
        prof_file = repos_dir / args.repo / "profile.yaml"
        if not prof_file.exists():
            print(
                f"Profile for '{args.repo}' not found. Run 'prompt-eng scan' first.",
                file=sys.stderr,
            )
            return 1
        print(prof_file.read_text(encoding="utf-8"))
        return 0

    if args.command == "score":
        text = args.text or ""
        if args.file:
            try:
                fp = Path(args.file)
                if fp.exists() and fp.is_file():
                    text = fp.read_text(encoding="utf-8")
            except (OSError, ValueError):  # fmt: skip
                pass
        if not text:
            print("Error: Must provide prompt text or --file", file=sys.stderr)
            return 1
        score = evaluate_rubric(text)
        print(render_rubric_table(score))
        return 0

    if args.command == "diff":
        b_text = _read_file_or_str(args.before)
        a_text = _read_file_or_str(args.after)
        print(compare_prompt_diff(b_text, a_text))
        return 0

    if args.command == "list":
        results = query_prompt_catalog(repos_dir, "")
        repo_names = (
            sorted([d.name for d in repos_dir.iterdir() if d.is_dir()])
            if repos_dir.exists()
            else []
        )
        print(f"=== Tracked Repositories ({len(repo_names)}) ===")
        for name in repo_names:
            p_count = (
                len(list((repos_dir / name / "prompts").glob("*.md")))
                if (repos_dir / name / "prompts").exists()
                else 0
            )
            print(f"- {name:<20} ({p_count} prompts)")
        print(f"\nTotal Prompts in Catalog: {len(results)}")
        return 0

    if args.command == "scaffold":
        profile_file = repos_dir / args.repo / "profile.yaml"
        profile = None
        if profile_file.exists():
            loaded = load_yaml_simple(profile_file.read_text(encoding="utf-8"))
            st = loaded.get("stack", {})
            ha = loaded.get("harness", {})
            profile = RepoProfile(
                name=loaded.get("name", args.repo),
                path=loaded.get("path", ""),
                description=loaded.get("description", ""),
                stack=StackInfo(
                    language=st.get("language", ""),
                    package_manager=st.get("package_manager", ""),
                    test_framework=st.get("test_framework", ""),
                    linter=st.get("linter", ""),
                ),
                harness=HarnessInfo(
                    instruction_files=ha.get("instruction_files", []),
                    active_skills=ha.get("active_skills", []),
                    rules=ha.get("rules", []),
                ),
                invariants=loaded.get("invariants", []),
                failure_gates=loaded.get("failure_gates", []),
                active_milestone=loaded.get("active_milestone", ""),
            )

        meta, body = scaffold_prompt(profile, args.repo, args.name, args.framework)
        ledger = EvidenceLedger(repos_root=repos_dir)
        if args.evidence:
            records = ledger.list_evidence(args.repo)
            if records:
                ev_lines = "\n".join(
                    f"- {r.evidence_id}: {r.target_path} ({r.facet})" for r in records
                )
                if "<!-- Injected from evidence ledger: ev_* -->" in body:
                    body = body.replace("<!-- Injected from evidence ledger: ev_* -->", ev_lines)
                else:
                    body += f"\n\n## Verified Evidence\n{ev_lines}\n"
        if args.unknowns:
            unknowns = ledger.list_unknowns(args.repo, status="open")
            if unknowns:
                unk_lines = "\n".join(
                    f"- [ ] {u.unknown_id}: {u.question} ({u.domain})" for u in unknowns
                )
                if "<!-- Injected unknowns: unk_* -->" in body:
                    body = body.replace("<!-- Injected unknowns: unk_* -->", unk_lines)
                else:
                    body += f"\n\n## Unresolved Unknowns\n{unk_lines}\n"

        if args.evidence or args.unknowns:
            score = evaluate_rubric(body)
            meta["score"] = {
                "clarity": score.clarity,
                "specificity": score.specificity,
                "context": score.context,
                "completeness": score.completeness,
                "structure": score.structure,
                "cognitive": score.cognitive,
                "overall": score.overall,
            }

        rendered = dump_frontmatter_markdown(meta, body)
        if args.stdout:
            print(rendered)
            return 0

        target_dir = repos_dir / args.repo / "prompts"
        target_dir.mkdir(parents=True, exist_ok=True)
        slug = args.name if args.name.endswith(".md") else f"{args.name}.md"
        out_file = target_dir / slug
        out_file.write_text(rendered, encoding="utf-8")
        print(f"✓ Scaffolded {args.framework} prompt at {out_file}")
        return 0

    if args.command == "lint":
        text = _read_file_or_str(args.target)
        profile_file = repos_dir / args.repo / "profile.yaml"
        profile = None
        if profile_file.exists():
            loaded = load_yaml_simple(profile_file.read_text(encoding="utf-8"))
            st = loaded.get("stack", {})
            profile = RepoProfile(
                name=loaded.get("name", args.repo),
                path=loaded.get("path", ""),
                description=loaded.get("description", ""),
                stack=StackInfo(
                    language=st.get("language", ""),
                    package_manager=st.get("package_manager", ""),
                    test_framework=st.get("test_framework", ""),
                    linter=st.get("linter", ""),
                ),
                invariants=loaded.get("invariants", []),
                failure_gates=loaded.get("failure_gates", []),
            )
        else:
            profile = RepoProfile(name=args.repo, path="")

        report = lint_prompt(
            text,
            profile,
            framework=args.framework,
            prompt_name=args.target,
            strict=args.strict,
            repos_root=repos_dir,
        )

        if args.unknowns and profile and profile.name:
            ledger = EvidenceLedger(repos_root=repos_dir)
            open_unks = ledger.list_unknowns(profile.name, status="open")
            for u in open_unks:
                if u.unknown_id not in text:
                    report.issues.append(
                        LintIssue(
                            severity="INFO",
                            rule_id="INFO-UNREFERENCED-UNKNOWN",
                            message=f"Repository has open unknown '{u.unknown_id}' ({u.question}) not referenced in prompt.",
                            suggestion=f"Consider addressing or bounding unknown '{u.unknown_id}' in the prompt.",
                        )
                    )

        if args.evidence and profile and profile.name:
            ledger = EvidenceLedger(repos_root=repos_dir)
            repo_evs = ledger.list_evidence(profile.name)
            if not repo_evs:
                report.issues.append(
                    LintIssue(
                        severity="INFO",
                        rule_id="INFO-NO-EVIDENCE-RECORDED",
                        message=f"No evidence records found for repo '{profile.name}'. Run 'prompt-eng harvest' to collect evidence.",
                        suggestion=f"Run 'prompt-eng harvest <target> --repo {profile.name}' to capture evidence.",
                    )
                )
        if not report.issues:
            print(f"✓ Lint passed: No issues found for '{args.target}'")
            return 0

        print(f"\n--- Lint Report: {args.target} ({report.repo}) ---")
        for issue in report.issues:
            color = "\033[31m" if issue.severity == "ERROR" else "\033[33m"
            print(f"{color}[{issue.severity}]\033[0m {issue.rule_id}: {issue.message}")
            if issue.suggestion:
                print(f"  ↳ Suggestion: {issue.suggestion}")
        print("--------------------------------------------------\n")

        if report.has_errors or (report.has_warnings and args.strict):
            return 1
        return 0

    if args.command == "search":
        matches = query_prompt_catalog(
            repos_dir,
            args.query,
            repo=args.repo,
            framework=args.framework,
            min_score=args.min_score,
        )
        if args.json:
            print(json.dumps(matches, indent=2))
            return 0

        print(f"Found {len(matches)} prompt(s) matching query:\n")
        for m in matches:
            print(f"[{m['repo']}] {m['file']} (FW: {m['framework']}, Score: {m['overall_score']})")
            print(f"  {m['preview']}\n")
        return 0

    if args.command == "save-prompt":
        body = args.content or ""
        if args.file:
            try:
                fp = Path(args.file)
                if fp.exists() and fp.is_file():
                    body = fp.read_text(encoding="utf-8")
            except (OSError, ValueError):  # fmt: skip
                pass
        if not body:
            print("Error: Must provide prompt content or --file", file=sys.stderr)
            return 1

        target_dir = repos_dir / args.repo / "prompts"
        target_dir.mkdir(parents=True, exist_ok=True)
        slug = args.name if args.name.endswith(".md") else f"{args.name}.md"
        out_file = target_dir / slug

        existing_meta, clean_body = parse_frontmatter_markdown(body)
        score = evaluate_rubric(clean_body)
        meta = {
            "name": args.name,
            "repo": args.repo,
            "framework": args.framework,
            "score": {
                "clarity": score.clarity,
                "specificity": score.specificity,
                "context": score.context,
                "completeness": score.completeness,
                "structure": score.structure,
                "overall": score.overall,
            },
        }
        for k, v in existing_meta.items():
            if k not in meta:
                meta[k] = v

        out_file.write_text(dump_frontmatter_markdown(meta, clean_body), encoding="utf-8")
        print(f"✓ Saved engineered prompt to {out_file}")
        return 0

    if args.command == "harvest":
        harvester = AppFeatureHarvester()
        ledger = EvidenceLedger(repos_root=repos_dir)
        repo_name = args.repo or "adhoc"

        try:
            if args.rea_bundle:
                bundle = harvester.import_rea_bundle(args.rea_bundle, repo_name=repo_name)
            elif args.target:
                bundle = harvester.harvest_target(args.target, repo_name=repo_name)
            else:
                print("Error: Must provide target path or --rea-bundle", file=sys.stderr)
                return 1
        except Exception as e:  # noqa: BLE001
            print(f"Error harvesting target: {e}", file=sys.stderr)
            return 1

        for r in bundle.records:
            ledger.save_evidence(repo_name, r)
        for u in bundle.unknowns:
            ledger.add_unknown(
                repo_name, question=u.question, domain=u.domain, hypothesis=u.hypothesis
            )

        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(bundle.to_dict(), indent=2), encoding="utf-8")

        if args.json:
            print(json.dumps(bundle.to_dict(), indent=2))
            return 0

        print(
            f"✓ Harvested {len(bundle.records)} evidence records and {len(bundle.unknowns)} unknowns for '{repo_name}'"
        )
        for r in bundle.records:
            print(f"  - [{r.evidence_id}] {r.facet}: {r.target_path}")
        if bundle.unknowns:
            print(f"  Open unknowns: {len(bundle.unknowns)}")
        if args.out:
            print(f"  Saved evidence bundle to {args.out}")
        return 0

    if args.command == "decompile":
        decompiler = PromptDecompiler()
        repo_name = args.repo or "adhoc"

        if args.from_session:
            try:
                summary = SessionResolver.resolve_session(repo_name, session_id=args.session)
            except Exception as e:  # noqa: BLE001
                print(f"Error resolving session: {e}", file=sys.stderr)
                return 1
            result = decompiler.decompile_session(summary)
            decompiled_body = result.get("adr_p_prompt", "")
            default_fw = "adr-p"
        else:
            if not args.target:
                print("Error: Must provide target text/file or --from-session", file=sys.stderr)
                return 1
            target_text = _read_file_or_str(args.target)
            result = decompiler.decompile_output(target_text, repo_name=repo_name)
            decompiled_body = result.get("candidate_prompt", "")
            default_fw = "p-def"

        fw = args.framework or default_fw

        if args.scaffold:
            prompt_slug = args.name or (
                f"decompiled-{args.session}" if args.session else "decompiled-prompt"
            )
            target_dir = repos_dir / repo_name / "prompts"
            target_dir.mkdir(parents=True, exist_ok=True)
            slug = prompt_slug if prompt_slug.endswith(".md") else f"{prompt_slug}.md"
            out_file = target_dir / slug

            score = evaluate_rubric(decompiled_body)
            meta = {
                "name": prompt_slug,
                "repo": repo_name,
                "framework": fw,
                "score": {
                    "clarity": score.clarity,
                    "specificity": score.specificity,
                    "context": score.context,
                    "completeness": score.completeness,
                    "structure": score.structure,
                    "cognitive": score.cognitive,
                    "overall": score.overall,
                },
            }
            out_file.write_text(dump_frontmatter_markdown(meta, decompiled_body), encoding="utf-8")
            print(f"✓ Saved decompiled {fw} prompt to {out_file}")
            return 0

        print(decompiled_body)
        return 0

    if args.command == "mcp":
        if args.action == "setup":
            info = setup_mcp_harnesses()
            print(info["snippet"])
            print(f"\n# {info['instructions']}")
            return 0

        run_mcp_server(repos_root=repos_dir)
        return 0

    return 0
