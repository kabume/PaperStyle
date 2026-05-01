#!/usr/bin/env python3
"""Run a practical Nature-family optics skill workflow."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


DEFAULT_SAMPLE_DOCUMENT = "artifacts/targets/nature_family_optics/section_corpus/documents/01_2602.17540.json"
DEFAULT_SAMPLE_PACK = "artifacts/targets/nature_family_optics/manuscript_packs/nature_family_optics_sample"
DEFAULT_SAMPLE_MANUSCRIPT = "data/targets/nature_family_optics/normative/sn-article-template/sn-article.tex"
DEFAULT_PROFILE = "configs/style_profiles/nature_family_optics.json"
DEFAULT_NORMALIZED_OUTPUT_ROOT = "artifacts/targets/nature_family_optics/normalized_manuscripts"


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Run a practical workflow for the Nature-family optics skill.")
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Run the skill smoke-test flow using the bundled sample document, sample pack, and Nature template manuscript.",
    )
    parser.add_argument("--document", type=Path, default=None, help="Optional section-corpus document used to build a manuscript pack.")
    parser.add_argument("--pack-dir", type=Path, default=None, help="Optional manuscript_pack directory to validate or populate.")
    parser.add_argument("--manuscript", type=Path, default=None, help="Optional LaTeX manuscript to validate.")
    parser.add_argument(
        "--source-manuscript",
        type=Path,
        default=None,
        help="Optional .tex/.md/.txt manuscript that should be normalized into a Nature-style main.tex before validation.",
    )
    parser.add_argument(
        "--normalized-output-dir",
        type=Path,
        default=None,
        help="Optional output directory for --source-manuscript normalization.",
    )
    parser.add_argument(
        "--input-format",
        choices=("auto", "latex", "markdown", "text"),
        default=None,
        help="Optional format override passed through to manuscript normalization.",
    )
    parser.add_argument(
        "--normalize-compile-check",
        action="store_true",
        help="Run a compile check inside the normalization step.",
    )
    parser.add_argument(
        "--brief-action",
        choices=("title", "summary", "section", "figure-legend"),
        default=None,
        help="Optional drafting brief to render after pack validation.",
    )
    parser.add_argument(
        "--distill-patterns",
        action="store_true",
        help="Refresh empirical writing-pattern artifacts before rendering the drafting brief.",
    )
    parser.add_argument("--section-id", default=None, help="Section id used with --brief-action section.")
    parser.add_argument("--heading", default=None, help="Section heading used with --brief-action section.")
    parser.add_argument(
        "--rewrite-intent",
        default=None,
        help="Optional fine-grained rewrite intent passed through to --brief-action section.",
    )
    parser.add_argument(
        "--target-word-count",
        type=int,
        default=None,
        help="Optional section target word count passed through to the brief renderer.",
    )
    parser.add_argument(
        "--audience-shift",
        choices=("keep", "broader"),
        default=None,
        help="Optional audience shift passed through to --brief-action section.",
    )
    parser.add_argument(
        "--source-text-file",
        type=Path,
        default=None,
        help="Optional current section draft passed through to the brief renderer.",
    )
    parser.add_argument("--figure-id", default=None, help="Figure id used with --brief-action figure-legend.")
    parser.add_argument("--figure-label", default=None, help="Figure label used with --brief-action figure-legend.")
    parser.add_argument(
        "--skip-compile-check",
        action="store_true",
        help="Skip the LaTeX compilation step inside manuscript validation.",
    )
    parser.add_argument(
        "--compile-output-dir",
        type=Path,
        default=None,
        help="Optional output directory used by the LaTeX compilation check.",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / DEFAULT_PROFILE,
        help="Active style profile JSON.",
    )
    return parser.parse_args()


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    return (project_root() / path).resolve()


def run_step(label: str, command: list[str]) -> None:
    print(f"[step] {label}")
    result = subprocess.run(command, cwd=project_root())
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    args = parse_args()
    root = project_root()
    skill_scripts = root / "skills" / "nature-family-optics" / "scripts"

    profile = args.profile.resolve()
    document = args.document.resolve() if args.document else None
    pack_dir = args.pack_dir.resolve() if args.pack_dir else None
    manuscript = args.manuscript.resolve() if args.manuscript else None
    source_manuscript = args.source_manuscript.resolve() if args.source_manuscript else None
    normalized_output_dir = args.normalized_output_dir.resolve() if args.normalized_output_dir else None

    if args.sample:
        document = resolve_repo_path(DEFAULT_SAMPLE_DOCUMENT)
        pack_dir = resolve_repo_path(DEFAULT_SAMPLE_PACK)
        manuscript = resolve_repo_path(DEFAULT_SAMPLE_MANUSCRIPT)
        if args.brief_action is None:
            args.brief_action = "summary"
        args.distill_patterns = True

    if document and not pack_dir:
        pack_dir = root / "data" / "manuscript_packs" / document.stem

    if source_manuscript:
        if normalized_output_dir is None:
            normalized_output_dir = resolve_repo_path(DEFAULT_NORMALIZED_OUTPUT_ROOT) / source_manuscript.stem
        command = [
            sys.executable,
            str(skill_scripts / "normalize_manuscript.py"),
            "--input",
            str(source_manuscript),
            "--profile",
            str(profile),
            "--output-dir",
            str(normalized_output_dir),
            "--overwrite",
        ]
        if args.input_format:
            command.extend(["--input-format", args.input_format])
        if args.normalize_compile_check:
            command.append("--compile-check")
        run_step("normalize manuscript to nature latex", command)
        if manuscript is None:
            manuscript = normalized_output_dir / "main.tex"

    if document:
        run_step(
            "build manuscript pack",
            [
                sys.executable,
                str(skill_scripts / "build_manuscript_pack.py"),
                "--document",
                str(document),
                "--profile",
                str(profile),
                "--output-dir",
                str(pack_dir),
            ],
        )

    if pack_dir:
        run_step(
            "validate manuscript pack",
            [
                sys.executable,
                str(skill_scripts / "validate_manuscript_pack.py"),
                "--pack-dir",
                str(pack_dir),
                "--profile",
                str(profile),
            ],
        )

    if args.distill_patterns:
        run_step(
            "distill corpus writing patterns",
            [
                sys.executable,
                str(skill_scripts / "distill_corpus_writing_patterns.py"),
                "--profile",
                str(profile),
            ],
        )

    if pack_dir and args.brief_action:
        command = [
            sys.executable,
            str(skill_scripts / "render_writing_brief.py"),
            "--pack-dir",
            str(pack_dir),
            "--profile",
            str(profile),
            "--action",
            args.brief_action,
        ]
        if args.section_id:
            command.extend(["--section-id", args.section_id])
        if args.heading:
            command.extend(["--heading", args.heading])
        if args.rewrite_intent:
            command.extend(["--rewrite-intent", args.rewrite_intent])
        if args.target_word_count is not None:
            command.extend(["--target-word-count", str(args.target_word_count)])
        if args.audience_shift:
            command.extend(["--audience-shift", args.audience_shift])
        if args.source_text_file:
            command.extend(["--source-text-file", str(args.source_text_file.resolve())])
        if args.figure_id:
            command.extend(["--figure-id", args.figure_id])
        if args.figure_label:
            command.extend(["--figure-label", args.figure_label])
        run_step("render writing brief", command)

    if manuscript:
        command = [
            sys.executable,
            str(skill_scripts / "validate_manuscript.py"),
            "--manuscript",
            str(manuscript),
            "--profile",
            str(profile),
        ]
        if args.skip_compile_check:
            command.append("--skip-compile-check")
        if args.compile_output_dir:
            command.extend(["--compile-output-dir", str(args.compile_output_dir.resolve())])
        run_step(
            "validate manuscript style",
            command,
        )

    if not any((document, pack_dir, manuscript)):
        raise SystemExit("Nothing to do. Provide --sample or at least one of --document, --pack-dir, --manuscript.")

    print("[ok] Nature-family optics skill workflow completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
