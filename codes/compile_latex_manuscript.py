#!/usr/bin/env python3
"""Compile a LaTeX manuscript using the repository latexmk defaults."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def display_path(path: Path | None) -> str | None:
    if path is None:
        return None
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def sanitize_output_text(text: str) -> str:
    sanitized = text
    home = str(Path.home().resolve())
    repo = str(project_root().resolve())
    if home:
        sanitized = sanitized.replace(home, "~")
    if repo:
        sanitized = sanitized.replace(repo, ".")
    return sanitized


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Compile a LaTeX manuscript with project-level latexmk defaults.")
    parser.add_argument("--manuscript", type=Path, required=True, help="Path to the main LaTeX manuscript.")
    parser.add_argument(
        "--latexmkrc",
        type=Path,
        default=root / ".latexmkrc",
        help="Path to the repository latexmkrc file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional build directory. Defaults to a stable hidden build directory beside the manuscript.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
        help="Optional path to write the JSON report.",
    )
    parser.add_argument(
        "--engine",
        choices=("pdf", "xelatex"),
        default="pdf",
        help="Compilation engine mode passed to latexmk.",
    )
    parser.add_argument(
        "--no-clean-output-dir",
        action="store_true",
        help="Do not remove a pre-existing output directory before compiling.",
    )
    return parser.parse_args()


def stable_output_dir(manuscript_path: Path) -> Path:
    parent_fingerprint = hashlib.sha1(str(manuscript_path.parent.resolve()).encode("utf-8")).hexdigest()[:10]
    return manuscript_path.parent / ".latex-build" / f"{manuscript_path.stem}-{parent_fingerprint}"


def tail_lines(text: str, limit: int = 80) -> list[str]:
    return sanitize_output_text(text).splitlines()[-limit:]


def count_pattern(pattern: str, text: str) -> int:
    return len(re.findall(pattern, text, re.MULTILINE))


def summarize_log(log_text: str) -> dict[str, int]:
    return {
        "latex_warning_count": count_pattern(r"(^|\n)(LaTeX Warning:|Package .* Warning:|pdfTeX warning)", log_text),
        "overfull_hbox_count": count_pattern(r"Overfull \\hbox", log_text),
        "underfull_hbox_count": count_pattern(r"Underfull \\hbox", log_text),
        "underfull_vbox_count": count_pattern(r"Underfull \\vbox", log_text),
        "undefined_reference_mentions": count_pattern(r"undefined references?", log_text.casefold()),
        "undefined_citation_mentions": count_pattern(r"undefined citations?", log_text.casefold()),
    }


def extract_log_errors(log_text: str) -> list[str]:
    errors: list[str] = []
    for line in sanitize_output_text(log_text).splitlines():
        stripped = line.strip()
        if "LaTeX Error:" in stripped:
            errors.append(stripped)
        elif stripped.startswith("! "):
            errors.append(stripped)
    deduped: list[str] = []
    seen: set[str] = set()
    for item in errors:
        if item not in seen:
            deduped.append(item)
            seen.add(item)
    return deduped


def bibliography_requested(aux_path: Path) -> bool:
    if not aux_path.exists():
        return False
    aux_text = aux_path.read_text(encoding="utf-8", errors="ignore")
    return "\\bibdata{" in aux_text


def run_subprocess(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True)


def copy_workspace(source_dir: Path, workspace_dir: Path) -> None:
    def ignore(path: str, names: list[str]) -> set[str]:
        ignored: set[str] = set()
        for name in names:
            if name == ".latex-build":
                ignored.add(name)
        return ignored

    shutil.copytree(source_dir, workspace_dir, dirs_exist_ok=True, ignore=ignore)


def build_command(workspace_dir: Path, latexmkrc: Path, manuscript_name: str, engine: str) -> list[str]:
    engine_flag = "-pdf" if engine == "pdf" else "-xelatex"
    command_latexmkrc = os.path.relpath(latexmkrc.resolve(), workspace_dir.resolve())
    return [
        "latexmk",
        "-r",
        command_latexmkrc,
        "-g",
        engine_flag,
        "-interaction=nonstopmode",
        "-file-line-error",
        manuscript_name,
    ]


def build_bibtex_command(manuscript_stem: str) -> list[str]:
    return ["bibtex", manuscript_stem]


def is_recoverable_error(error_line: str) -> bool:
    recoverable_markers = (
        "LaTeX Error: Bad math environment delimiter.",
        "! Missing $ inserted.",
        "! Display math should end with $$.",
    )
    return any(marker in error_line for marker in recoverable_markers)


def run_compile(manuscript_path: Path, output_dir: Path, latexmkrc: Path, engine: str) -> dict[str, Any]:
    workspace_dir = output_dir / "workspace"
    copy_workspace(manuscript_path.parent, workspace_dir)
    workspace_manuscript = workspace_dir / manuscript_path.name
    if not workspace_manuscript.exists():
        raise FileNotFoundError(f"Workspace manuscript missing after copy: {workspace_manuscript}")

    preexisting_converted_eps = {path.name for path in workspace_dir.glob("*-eps-converted-to.pdf")}
    command = build_command(workspace_dir, latexmkrc, manuscript_path.name, engine)
    result = run_subprocess(command, workspace_dir)
    recovery_steps: list[dict[str, Any]] = []

    aux_path = workspace_dir / f"{manuscript_path.stem}.aux"
    bbl_path = workspace_dir / f"{manuscript_path.stem}.bbl"
    if bibliography_requested(aux_path) and not bbl_path.exists():
        bibtex_command = build_bibtex_command(manuscript_path.stem)
        bibtex_result = run_subprocess(bibtex_command, workspace_dir)
        recovery_steps.append(
            {
                "step": "bibtex",
                "command": bibtex_command,
                "returncode": bibtex_result.returncode,
                "stdout_tail": tail_lines(bibtex_result.stdout, limit=40),
                "stderr_tail": tail_lines(bibtex_result.stderr, limit=40),
            }
        )
        result = run_subprocess(command, workspace_dir)
        recovery_steps.append(
            {
                "step": "latexmk-rerun",
                "command": command,
                "returncode": result.returncode,
                "stdout_tail": tail_lines(result.stdout, limit=40),
                "stderr_tail": tail_lines(result.stderr, limit=40),
            }
        )
    for path in workspace_dir.glob("*-eps-converted-to.pdf"):
        if path.name not in preexisting_converted_eps:
            path.unlink(missing_ok=True)

    pdf_path = workspace_dir / f"{manuscript_path.stem}.pdf"
    log_path = workspace_dir / f"{manuscript_path.stem}.log"
    log_text = log_path.read_text(encoding="utf-8", errors="ignore") if log_path.exists() else ""
    log_errors = extract_log_errors(log_text) if log_text else []
    recoverable_only = bool(log_errors) and all(is_recoverable_error(item) for item in log_errors)
    ok = (result.returncode == 0 and pdf_path.exists()) or (pdf_path.exists() and recoverable_only)

    return {
        "manuscript": display_path(manuscript_path),
        "latexmkrc": display_path(latexmkrc),
        "command": command,
        "cwd": display_path(workspace_dir),
        "output_dir": display_path(output_dir),
        "workspace_dir": display_path(workspace_dir),
        "pdf_path": display_path(pdf_path) if pdf_path.exists() else None,
        "log_path": display_path(log_path) if log_path.exists() else None,
        "ok": ok,
        "returncode": result.returncode,
        "stdout_tail": tail_lines(result.stdout),
        "stderr_tail": tail_lines(result.stderr),
        "log_summary": summarize_log(log_text) if log_text else {},
        "log_errors": log_errors,
        "recovery_steps": recovery_steps,
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    manuscript_path = args.manuscript.resolve()
    latexmkrc = args.latexmkrc.resolve()
    output_dir = args.output_dir.resolve() if args.output_dir else stable_output_dir(manuscript_path)

    if not manuscript_path.exists():
        raise SystemExit(f"Manuscript not found: {manuscript_path}")
    if not latexmkrc.exists():
        raise SystemExit(f"latexmkrc not found: {latexmkrc}")

    if output_dir.exists() and not args.no_clean_output_dir:
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    report = run_compile(manuscript_path, output_dir, latexmkrc, args.engine)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)

    if args.json_output:
        write_json(args.json_output.resolve(), report)
    print(rendered)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
