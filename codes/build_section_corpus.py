#!/usr/bin/env python3
"""Build a section-level JSON corpus from empirical papers and reference assets.

The workflow is intentionally corpus-agnostic:
1. Empirical paper exemplars come from a download manifest.
2. Static reference assets such as LaTeX templates or formatting guides come
   from a recipe file.
3. The output is a reusable corpus directory containing per-document JSON,
   a corpus manifest, and a JSONL bundle for downstream prompting or analytics.
"""

from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from target_layout import (
    download_manifest_path,
    formatting_guide_path,
    section_corpus_root,
    template_tex_path,
)


SECTION_COMMANDS = ("section", "subsection", "subsubsection", "paragraph")
EQUATION_ENVIRONMENTS = (
    "equation",
    "equation*",
    "align",
    "align*",
    "multline",
    "multline*",
    "gather",
    "gather*",
    "eqnarray",
    "eqnarray*",
)
SUPPLEMENTARY_NAME_HINTS = (
    "supp",
    "supplement",
    "appendix",
    "appendices",
    "si",
    "extended",
    "sn-article-sn",
    "to_be_delted",
    "to_be_deleted",
)
MAIN_NAME_HINTS = (
    "main",
    "manuscript",
    "article",
    "arxiv",
    "revised",
    "original",
)
FORMATTING_COMMANDS = (
    "textbf",
    "textit",
    "texttt",
    "textrm",
    "mathrm",
    "mathit",
    "mathbf",
    "emph",
    "underline",
    "url",
    "href",
    "enquote",
    "small",
    "bfseries",
    "boldmath",
    "ifHilight",
    "ifHilightt",
)


@dataclass(frozen=True)
class CandidateTexFile:
    path: Path
    title: str | None
    has_abstract: bool
    uses_input: bool
    section_count: int
    score: float
    score_breakdown: dict[str, float]


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def canonical_corpus_recipe_path(root: Path | None = None) -> Path:
    base = root or project_root()
    return base / "configs" / "corpus_recipes" / "nature_family_optics.json"


def relative_to_project(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def asset_setup_doc() -> str:
    return "docs/target-asset-setup.md"


def ensure_path_exists(path: Path, *, role: str, hint: str | None = None) -> None:
    if path.exists():
        return
    message = (
        f"Required {role} not found at {relative_to_project(path)}. "
        f"The public repository expects target-local assets to be provisioned before this step. "
        f"See {asset_setup_doc()}."
    )
    if hint:
        message = f"{message} {hint}"
    raise SystemExit(message)


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(
        description="Build a section-level JSON corpus from empirical papers and static reference assets."
    )
    parser.add_argument(
        "--recipe",
        type=Path,
        help=(
            "Optional corpus recipe JSON. Canonical sample: "
            "configs/corpus_recipes/nature_family_optics.json."
        ),
    )
    parser.add_argument(
        "--corpus-name",
        help="Optional corpus name override. Useful when reusing the same recipe with different subsets.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=download_manifest_path(),
        help="Fallback path to the download manifest produced by download_arxiv_sources.py.",
    )
    parser.add_argument(
        "--template-tex",
        type=Path,
        default=template_tex_path(),
        help="Fallback path to a LaTeX template when no recipe is provided.",
    )
    parser.add_argument(
        "--formatting-guide",
        type=Path,
        default=formatting_guide_path(),
        help="Fallback path to a Markdown formatting guide when no recipe is provided.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=section_corpus_root(),
        help="Fallback output directory when no recipe is provided.",
    )
    return parser.parse_args()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_title(value: str) -> str:
    lowered = value.casefold()
    alnum_only = re.sub(r"[^a-z0-9]+", " ", lowered)
    return re.sub(r"\s+", " ", alnum_only).strip()


def jaccard_title_similarity(left: str, right: str) -> float:
    left_tokens = set(normalize_title(left).split())
    right_tokens = set(normalize_title(right).split())
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def strip_comments(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        escaped = False
        cut_at: int | None = None
        for index, char in enumerate(line):
            if char == "\\" and not escaped:
                escaped = True
                continue
            if char == "%" and not escaped:
                cut_at = index
                break
            escaped = False
        if cut_at is not None:
            lines.append(line[:cut_at])
        else:
            lines.append(line)
    return "\n".join(lines)


def extract_comment_directives(text: str) -> list[str]:
    directives: list[str] = []
    for raw_line in text.splitlines():
        stripped = raw_line.lstrip()
        if not stripped.startswith("%"):
            continue
        directive = stripped.lstrip("%").strip()
        if not directive:
            continue
        if not re.search(r"[A-Za-z]{3,}", directive):
            continue
        directives.append(directive)
    return directives


def skip_whitespace(text: str, index: int) -> int:
    while index < len(text) and text[index].isspace():
        index += 1
    return index


def read_balanced(text: str, index: int, open_char: str, close_char: str) -> tuple[str, int] | None:
    if index >= len(text) or text[index] != open_char:
        return None
    depth = 0
    start = index + 1
    index += 1
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == open_char:
            depth += 1
        elif char == close_char:
            if depth == 0:
                return text[start:index], index + 1
            depth -= 1
        index += 1
    return None


def skip_optional_args(text: str, index: int) -> int:
    index = skip_whitespace(text, index)
    while index < len(text) and text[index] == "[":
        group = read_balanced(text, index, "[", "]")
        if group is None:
            break
        _, index = group
        index = skip_whitespace(text, index)
    return index


def extract_first_command_arg(text: str, command: str) -> str | None:
    match = re.search(rf"\\{re.escape(command)}\b", text)
    if not match:
        return None
    index = skip_optional_args(text, match.end())
    group = read_balanced(text, index, "{", "}")
    if group is None:
        return None
    return group[0].strip()


def extract_environment_content(text: str, env_name: str) -> str | None:
    pattern = re.compile(
        rf"\\begin\{{{re.escape(env_name)}\}}(.*?)\\end\{{{re.escape(env_name)}\}}",
        re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        return None
    return match.group(1).strip()


def extract_paragraph_abstract(text: str) -> str | None:
    match = re.search(
        r"\\paragraph\*?\{Abstract:?\}(.*?)(?=\\section\*?\{|\\subsection\*?\{|\\paragraph\*?\{|\\end\{document\})",
        text,
        re.DOTALL,
    )
    if not match:
        return None
    return match.group(1).strip()


def extract_title_from_tex(text: str) -> str | None:
    return extract_first_command_arg(text, "title")


def extract_abstract_from_tex(text: str) -> tuple[str | None, str | None]:
    abstract = extract_environment_content(text, "abstract")
    if abstract:
        return abstract, "abstract_environment"
    abstract = extract_first_command_arg(text, "abstract")
    if abstract:
        return abstract, "abstract_command"
    abstract = extract_paragraph_abstract(text)
    if abstract:
        return abstract, "abstract_paragraph"
    return None, None


def extract_keywords_from_tex(text: str) -> str | None:
    return extract_first_command_arg(text, "keywords")


def find_documentclass(text: str) -> dict[str, Any] | None:
    match = re.search(r"\\documentclass\b", text)
    if not match:
        return None
    index = skip_whitespace(text, match.end())
    options: str | None = None
    if index < len(text) and text[index] == "[":
        group = read_balanced(text, index, "[", "]")
        if group is not None:
            options, index = group
    index = skip_whitespace(text, index)
    class_group = read_balanced(text, index, "{", "}")
    if class_group is None:
        return None
    class_name, _ = class_group
    option_items = [item.strip() for item in (options or "").split(",") if item.strip()]
    return {
        "class_name": class_name.strip(),
        "options": option_items,
        "raw_options": options,
    }


def find_packages(text: str) -> list[dict[str, Any]]:
    packages: list[dict[str, Any]] = []
    for match in re.finditer(r"\\usepackage\b", text):
        index = skip_whitespace(text, match.end())
        options: str | None = None
        if index < len(text) and text[index] == "[":
            group = read_balanced(text, index, "[", "]")
            if group is not None:
                options, index = group
        index = skip_whitespace(text, index)
        package_group = read_balanced(text, index, "{", "}")
        if package_group is None:
            continue
        package_names = [item.strip() for item in package_group[0].split(",") if item.strip()]
        packages.append(
            {
                "packages": package_names,
                "options": [item.strip() for item in (options or "").split(",") if item.strip()],
            }
        )
    return packages


def extract_body(text: str) -> str:
    start_match = re.search(r"\\begin\{document\}", text)
    if not start_match:
        return text
    end_match = re.search(r"\\end\{document\}", text)
    end_index = end_match.start() if end_match else len(text)
    return text[start_match.end():end_index]


def extract_post_maketitle_body(text: str) -> str:
    body = extract_body(text)
    maketitle_match = re.search(r"\\maketitle\b", body)
    if not maketitle_match:
        return body.strip()
    return body[maketitle_match.end():].strip()


def strip_leading_body_abstract(text: str) -> str:
    stripped = text.lstrip()
    patterns = (
        re.compile(
            r"^\\paragraph\*?\{Abstract:?\}(.*?)(?=\\section\*?\{|\\subsection\*?\{|\\paragraph\*?\{|\\end\{document\}|$)",
            re.DOTALL,
        ),
        re.compile(
            r"^\\begin\{abstract\}(.*?)\\end\{abstract\}",
            re.DOTALL,
        ),
    )
    for pattern in patterns:
        match = pattern.search(stripped)
        if match:
            return stripped[match.end():].lstrip()
    return stripped


def strip_bibliography_blocks(text: str) -> str:
    stripped = re.sub(
        r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}",
        "\n",
        text,
        flags=re.DOTALL,
    )
    stripped = re.sub(r"\\bibliographystyle\{[^}]+\}", "\n", stripped)
    stripped = re.sub(r"\\bibliography(?:\[[^\]]*\])?\{[^}]+\}", "\n", stripped)
    return stripped


def prepare_body_for_section_parsing(text: str) -> str:
    body = extract_post_maketitle_body(text)
    body = strip_leading_body_abstract(body)
    body = strip_bibliography_blocks(body)
    return body.strip()


def extract_include_directives(text: str) -> list[str]:
    directives: list[str] = []
    for match in re.finditer(r"\\(?:input|include)\{([^}]+)\}", text):
        directives.append(match.group(1).strip())
    return directives


def looks_like_supplementary_include(path: Path, text: str) -> bool:
    name = path.stem.casefold()
    if name == "sn-article-sn":
        return True
    opening_window = text[:1200].casefold()
    supplementary_markers = (
        "supplementary note",
        "supplementary information",
        "supplementary material",
        "supplementary data",
    )
    return any(marker in opening_window for marker in supplementary_markers)


def resolve_includes(path: Path, visited: set[Path] | None = None) -> tuple[str, list[str], list[str], list[str]]:
    if visited is None:
        visited = set()
    resolved_path = path.resolve()
    if resolved_path in visited:
        return "", [], [f"cyclic-include:{path.name}"], []
    visited.add(resolved_path)

    original_text = strip_comments(read_text(path))
    include_targets: list[str] = []
    unresolved_includes: list[str] = []
    skipped_includes: list[str] = []

    def replace_include(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        include_targets.append(target)
        if "#" in target:
            unresolved_includes.append(target)
            return f"% unresolved include skipped: {target}"
        target_path = path.parent / target
        if target_path.suffix == "":
            target_path = target_path.with_suffix(".tex")
        if not target_path.exists():
            unresolved_includes.append(target)
            return f"% missing include skipped: {target}"
        child_source = strip_comments(read_text(target_path))
        if looks_like_supplementary_include(target_path, child_source):
            skipped_includes.append(target)
            return f"% supplementary include skipped: {target}"
        included_text, _, child_unresolved, child_skipped = resolve_includes(target_path, visited)
        unresolved_includes.extend(child_unresolved)
        skipped_includes.extend(child_skipped)
        return f"\n% begin included file: {target_path.name}\n{included_text}\n% end included file: {target_path.name}\n"

    resolved_text = re.sub(r"\\(?:input|include)\{([^}]+)\}", replace_include, original_text)
    return resolved_text, include_targets, unresolved_includes, skipped_includes


def extract_section_markers(text: str) -> list[dict[str, Any]]:
    markers: list[dict[str, Any]] = []
    pattern = re.compile(r"\\(section|subsection|subsubsection|paragraph)(\*?)(?=\s|\[|\{)")
    for match in pattern.finditer(text):
        index = skip_optional_args(text, match.end())
        group = read_balanced(text, index, "{", "}")
        if group is None:
            continue
        heading, next_index = group
        markers.append(
            {
                "command": match.group(1),
                "starred": bool(match.group(2)),
                "heading_latex": heading.strip(),
                "start": match.start(),
                "content_start": next_index,
            }
        )
    return markers


def extract_section_label(content: str) -> str | None:
    match = re.search(r"\\label\{([^}]+)\}", content[:200])
    if not match:
        return None
    return match.group(1).strip()


def extract_citation_keys(text: str) -> list[str]:
    keys: list[str] = []
    for match in re.finditer(r"\\cite\w*\*?(?:\[[^\]]*\])?(?:\[[^\]]*\])?\{([^}]+)\}", text):
        for key in match.group(1).split(","):
            key = key.strip()
            if key and key not in keys:
                keys.append(key)
    return keys


def extract_label_refs(text: str, prefix: str) -> list[str]:
    labels: list[str] = []
    for match in re.finditer(r"\\(?:ref|autoref|cref|Cref)\{([^}]+)\}", text):
        label = match.group(1).strip()
        if label.startswith(prefix) and label not in labels:
            labels.append(label)
    return labels


def count_equation_environments(text: str) -> int:
    count = 0
    for env_name in EQUATION_ENVIRONMENTS:
        count += len(re.findall(rf"\\begin\{{{re.escape(env_name)}\}}", text))
    return count


def simplify_latex_text(text: str) -> str:
    simplified = text
    simplified = re.sub(r"\\SI\{([^}]*)\}\{([^}]*)\}", r"\1 \2", simplified)
    simplified = re.sub(r"\\SIrange\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}", r"\1-\2 \3", simplified)
    simplified = re.sub(r"\\num\{([^}]*)\}", r"\1", simplified)
    simplified = re.sub(r"\\cite\w*\*?(?:\[[^\]]*\])?(?:\[[^\]]*\])?\{([^}]+)\}", r"[CITATION:\1]", simplified)
    simplified = re.sub(r"\\(?:ref|autoref|cref|Cref)\{([^}]+)\}", r"[REF:\1]", simplified)
    simplified = re.sub(r"\\(?:url|href)\{([^}]*)\}(?:\{([^}]*)\})?", lambda m: m.group(2) or m.group(1), simplified)
    for command in FORMATTING_COMMANDS:
        pattern = re.compile(rf"\\{re.escape(command)}(?:\[[^\]]*\])?\{{([^{{}}]*)\}}")
        while True:
            updated = pattern.sub(r"\1", simplified)
            if updated == simplified:
                break
            simplified = updated
    simplified = re.sub(r"\\begin\{[^}]+\}", " ", simplified)
    simplified = re.sub(r"\\end\{[^}]+\}", " ", simplified)
    simplified = simplified.replace("~", " ")
    simplified = simplified.replace("\\\\", "\n")
    simplified = re.sub(r"\\[A-Za-z@]+[*]?(?:\[[^\]]*\])?(?:\{([^{}]*)\})?", lambda m: m.group(1) or " ", simplified)
    simplified = re.sub(r"\$([^$]+)\$", r" \1 ", simplified)
    simplified = simplified.replace("{", " ").replace("}", " ")
    simplified = re.sub(r"\s+", " ", simplified)
    return simplified.strip()


def extract_caption_from_environment(environment_text: str) -> str | None:
    match = re.search(r"\\caption\b", environment_text)
    if not match:
        return None
    index = skip_optional_args(environment_text, match.end())
    group = read_balanced(environment_text, index, "{", "}")
    if group is None:
        return None
    return group[0].strip()


def extract_label_from_environment(environment_text: str) -> str | None:
    match = re.search(r"\\label\{([^}]+)\}", environment_text)
    if not match:
        return None
    return match.group(1).strip()


def extract_display_items(text: str, env_basename: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    pattern = re.compile(
        rf"\\begin\{{{re.escape(env_basename)}\*?\}}(.*?)\\end\{{{re.escape(env_basename)}\*?\}}",
        re.DOTALL,
    )
    for index, match in enumerate(pattern.finditer(text), start=1):
        environment_text = match.group(1)
        caption_latex = extract_caption_from_environment(environment_text)
        label = extract_label_from_environment(environment_text)
        items.append(
            {
                "index": index,
                "label": label,
                "caption_latex": caption_latex,
                "caption_text": simplify_latex_text(caption_latex or ""),
                "content_sha256": sha256_text(environment_text),
            }
        )
    return items


def split_latex_paragraphs(text: str) -> list[str]:
    return [chunk.strip() for chunk in re.split(r"\n\s*\n+", text) if chunk.strip()]


def extract_lead_paragraph(text: str) -> dict[str, Any]:
    paragraphs = split_latex_paragraphs(text)
    if not paragraphs:
        return {
            "lead_paragraph_latex": "",
            "lead_paragraph_text": "",
            "lead_paragraph_word_count": 0,
            "lead_paragraph_is_bold": False,
        }
    lead_paragraph = paragraphs[0]
    normalized = lead_paragraph.lstrip()
    is_bold = bool(
        re.match(r"(?:\\noindent\s*)?(?:\\textbf\{|{\s*\\bf\s+)", normalized)
    )
    lead_text = simplify_latex_text(lead_paragraph)
    return {
        "lead_paragraph_latex": lead_paragraph,
        "lead_paragraph_text": lead_text,
        "lead_paragraph_word_count": len(lead_text.split()),
        "lead_paragraph_is_bold": is_bold,
    }


def build_section_record(
    *,
    level: str,
    heading_latex: str,
    content_latex: str,
    starred: bool = False,
    section_origin: str = "latex_command",
) -> dict[str, Any]:
    heading_text = simplify_latex_text(heading_latex)
    content_text = simplify_latex_text(content_latex)
    return {
        "level": level,
        "starred": starred,
        "heading_latex": heading_latex,
        "heading_text": heading_text,
        "label": extract_section_label(content_latex),
        "content_latex": content_latex,
        "content_text": content_text,
        "citation_keys": extract_citation_keys(content_latex),
        "equation_environment_count": count_equation_environments(content_latex),
        "figure_refs": extract_label_refs(content_latex, "fig"),
        "table_refs": extract_label_refs(content_latex, "tab"),
        "word_count_text": len(content_text.split()),
        "section_origin": section_origin,
    }


def parse_latex_sections(body_text: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    markers = extract_section_markers(body_text)
    sections: list[dict[str, Any]] = []
    front_matter_end = markers[0]["start"] if markers else len(body_text)
    pre_section_latex = body_text[:front_matter_end].strip()
    lead_paragraph = extract_lead_paragraph(pre_section_latex)

    pre_section_text = simplify_latex_text(pre_section_latex)
    pre_section_word_count = len(pre_section_text.split())
    if pre_section_word_count >= 80:
        sections.append(
            build_section_record(
                level="implicit_section",
                starred=False,
                heading_latex="Unheaded main text",
                content_latex=pre_section_latex,
                section_origin="implicit_pre_section",
            )
        )

    for marker_index, marker in enumerate(markers):
        content_end = markers[marker_index + 1]["start"] if marker_index + 1 < len(markers) else len(body_text)
        content_latex = body_text[marker["content_start"]:content_end].strip()
        sections.append(
            build_section_record(
                level=marker["command"],
                starred=marker["starred"],
                heading_latex=marker["heading_latex"],
                content_latex=content_latex,
            )
        )

    for index, section in enumerate(sections, start=1):
        section["section_id"] = f"{index:02d}"

    front_matter = {
        "pre_section_latex": pre_section_latex,
        "pre_section_text": pre_section_text,
        "pre_section_word_count": pre_section_word_count,
        **lead_paragraph,
    }
    return sections, front_matter


def evaluate_candidate(path: Path, metadata_title: str | None) -> CandidateTexFile:
    raw_text = read_text(path)
    no_comments = strip_comments(raw_text)
    title = extract_title_from_tex(no_comments)
    abstract, _ = extract_abstract_from_tex(no_comments)
    uses_input = bool(re.search(r"\\(?:input|include)\{", no_comments))
    section_count = len(extract_section_markers(extract_body(no_comments)))

    breakdown: dict[str, float] = {
        "title_present": 80.0 if title else 0.0,
        "abstract_present": 50.0 if abstract else 0.0,
        "section_count": float(min(section_count, 12) * 3),
        "uses_input_bonus": 10.0 if uses_input else 0.0,
    }
    name = path.name.casefold()
    breakdown["main_name_bonus"] = 15.0 if any(hint in name for hint in MAIN_NAME_HINTS) else 0.0
    breakdown["supplement_penalty"] = -40.0 if any(hint in name for hint in SUPPLEMENTARY_NAME_HINTS) else 0.0
    if metadata_title and title:
        breakdown["title_similarity"] = round(jaccard_title_similarity(metadata_title, title) * 60, 4)
    else:
        breakdown["title_similarity"] = 0.0
    score = sum(breakdown.values())

    return CandidateTexFile(
        path=path,
        title=title,
        has_abstract=bool(abstract),
        uses_input=uses_input,
        section_count=section_count,
        score=score,
        score_breakdown=breakdown,
    )


def choose_main_tex(source_dir: Path, metadata_title: str | None) -> tuple[CandidateTexFile, list[CandidateTexFile]]:
    candidates = [evaluate_candidate(path, metadata_title) for path in sorted(source_dir.glob("*.tex"))]
    if not candidates:
        raise FileNotFoundError(f"No .tex files found in {source_dir}")
    best = sorted(candidates, key=lambda item: (item.score, item.section_count, item.path.name), reverse=True)[0]
    return best, candidates


def build_empirical_document(rank_entry: dict[str, Any]) -> dict[str, Any]:
    paper_dir = resolve_path(project_root(), rank_entry["paper_dir"])
    assert paper_dir is not None
    metadata = json.loads((paper_dir / "metadata.json").read_text(encoding="utf-8"))
    source_dir = paper_dir / "source"
    best_tex, candidates = choose_main_tex(source_dir, metadata["paper"]["title"])
    resolved_text, include_targets, unresolved_includes, skipped_includes = resolve_includes(best_tex.path)
    comment_directives = extract_comment_directives(read_text(best_tex.path))
    stripped_text = strip_comments(resolved_text)
    body_text = prepare_body_for_section_parsing(stripped_text)
    sections, front_matter = parse_latex_sections(body_text)
    abstract_latex, abstract_source = extract_abstract_from_tex(stripped_text)
    if not abstract_latex and front_matter["lead_paragraph_is_bold"]:
        abstract_latex = front_matter["lead_paragraph_latex"]
        abstract_source = "lead_bold_paragraph"
    title_latex = extract_title_from_tex(stripped_text)
    figures = extract_display_items(body_text, "figure")
    tables = extract_display_items(body_text, "table")

    warnings: list[str] = []
    if not abstract_latex:
        warnings.append("abstract-not-found")
    if unresolved_includes:
        warnings.extend(f"unresolved-include:{item}" for item in unresolved_includes)

    return {
        "document_id": f"{metadata['paper']['rank']:02d}_{metadata['paper']['arxiv']['id']}",
        "kind": "empirical_paper",
        "priority_class": "empirical_examples",
        "source_files": {
            "paper_dir": relative_to_project(paper_dir),
            "source_dir": relative_to_project(source_dir),
            "main_tex": relative_to_project(best_tex.path),
            "resolved_includes": include_targets,
            "skipped_supplementary_includes": skipped_includes,
        },
        "paper_metadata": metadata["paper"],
        "download_metadata": metadata["download"],
        "main_file_detection": {
            "selected_main_tex": relative_to_project(best_tex.path),
            "selected_score": best_tex.score,
            "selected_score_breakdown": best_tex.score_breakdown,
            "candidates": [
                {
                    "path": relative_to_project(candidate.path),
                    "title": candidate.title,
                    "has_abstract": candidate.has_abstract,
                    "uses_input": candidate.uses_input,
                    "section_count": candidate.section_count,
                    "score": candidate.score,
                }
                for candidate in candidates
            ],
        },
        "latex_metadata": {
            "documentclass": find_documentclass(stripped_text),
            "packages": find_packages(stripped_text),
            "comment_directives": comment_directives,
            "keywords_latex": extract_keywords_from_tex(stripped_text),
            "keywords_text": simplify_latex_text(extract_keywords_from_tex(stripped_text) or ""),
            "uses_input_or_include": bool(include_targets),
        },
        "content": {
            "title_latex": title_latex,
            "title_text": simplify_latex_text(title_latex or ""),
            "abstract_latex": abstract_latex,
            "abstract_text": simplify_latex_text(abstract_latex or ""),
            "abstract_source": abstract_source,
            "front_matter": front_matter,
            "sections": sections,
            "figures": figures,
            "tables": tables,
            "citation_keys_all": extract_citation_keys(body_text),
            "equation_environment_count_total": count_equation_environments(body_text),
        },
        "stats": {
            "section_count": len(sections),
            "figure_count": len(figures),
            "table_count": len(tables),
            "word_count_abstract": len(simplify_latex_text(abstract_latex or "").split()),
            "word_count_body_text": sum(section["word_count_text"] for section in sections),
        },
        "warnings": warnings,
    }


def parse_markdown_sections(text: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    heading_pattern = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)
    matches = list(heading_pattern.finditer(text))
    sections: list[dict[str, Any]] = []
    preamble_end = matches[0].start() if matches else len(text)
    preamble = text[:preamble_end].strip()

    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        heading = match.group(2).strip()
        level = len(match.group(1))
        sections.append(
            {
                "section_id": f"{idx + 1:02d}",
                "level": f"h{level}",
                "heading_markdown": heading,
                "heading_text": heading,
                "content_markdown": content,
                "content_text": re.sub(r"\s+", " ", content).strip(),
                "word_count_text": len(re.sub(r"\s+", " ", content).split()),
            }
        )

    front_matter = {
        "preamble_markdown": preamble,
        "preamble_text": re.sub(r"\s+", " ", preamble).strip(),
        "preamble_word_count": len(re.sub(r"\s+", " ", preamble).split()),
    }
    return sections, front_matter


def build_template_document(template_tex: Path) -> dict[str, Any]:
    raw_text = read_text(template_tex)
    stripped_text = strip_comments(raw_text)
    body_text = prepare_body_for_section_parsing(stripped_text)
    sections, front_matter = parse_latex_sections(body_text)
    abstract_latex, abstract_source = extract_abstract_from_tex(stripped_text)
    title_latex = extract_title_from_tex(stripped_text)

    return {
        "document_id": "template_sn_article",
        "kind": "latex_template",
        "priority_class": "latex_template",
        "source_files": {
            "template_tex": relative_to_project(template_tex),
            "template_dir": relative_to_project(template_tex.parent),
        },
        "latex_metadata": {
            "documentclass": find_documentclass(stripped_text),
            "packages": find_packages(stripped_text),
            "comment_directives": extract_comment_directives(raw_text),
            "keywords_latex": extract_keywords_from_tex(stripped_text),
            "keywords_text": simplify_latex_text(extract_keywords_from_tex(stripped_text) or ""),
            "uses_input_or_include": bool(extract_include_directives(stripped_text)),
            "include_directives": extract_include_directives(stripped_text),
        },
        "content": {
            "title_latex": title_latex,
            "title_text": simplify_latex_text(title_latex or ""),
            "abstract_latex": abstract_latex,
            "abstract_text": simplify_latex_text(abstract_latex or ""),
            "abstract_source": abstract_source,
            "front_matter": front_matter,
            "sections": sections,
            "figures": extract_display_items(body_text, "figure"),
            "tables": extract_display_items(body_text, "table"),
            "citation_keys_all": extract_citation_keys(body_text),
            "equation_environment_count_total": count_equation_environments(body_text),
        },
        "stats": {
            "section_count": len(sections),
            "figure_count": len(extract_display_items(body_text, "figure")),
            "table_count": len(extract_display_items(body_text, "table")),
            "word_count_abstract": len(simplify_latex_text(abstract_latex or "").split()),
            "word_count_body_text": sum(section["word_count_text"] for section in sections),
        },
        "warnings": [],
    }


def build_formatting_guide_document(formatting_guide: Path) -> dict[str, Any]:
    raw_text = read_text(formatting_guide)
    sections, front_matter = parse_markdown_sections(raw_text)
    return {
        "document_id": "guide_nature_formatting",
        "kind": "formatting_guide",
        "priority_class": "formatting_guide",
        "source_files": {
            "formatting_guide": relative_to_project(formatting_guide),
        },
        "content": {
            "title_text": "Nature Formatting Guide",
            "front_matter": front_matter,
            "sections": sections,
        },
        "stats": {
            "section_count": len(sections),
            "word_count_body_text": sum(section["word_count_text"] for section in sections),
        },
        "warnings": [],
    }


def resolve_path(base_dir: Path, raw_path: str | Path | None) -> Path | None:
    if raw_path is None:
        return None
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    local_candidate = (base_dir / path).resolve()
    project_candidate = (project_root() / path).resolve()
    if local_candidate.exists() or not project_candidate.exists():
        return local_candidate
    return project_candidate


def derive_source_precedence(static_sources: list[dict[str, Any]], has_empirical_manifest: bool) -> list[str]:
    precedence: list[str] = []
    for source in static_sources:
        priority_class = source.get("priority_class")
        if priority_class and priority_class not in precedence:
            precedence.append(priority_class)
    if has_empirical_manifest and "empirical_examples" not in precedence:
        precedence.append("empirical_examples")
    return precedence


def load_recipe(args: argparse.Namespace) -> dict[str, Any]:
    root = project_root()
    if args.recipe:
        recipe_path = resolve_path(root, args.recipe)
        assert recipe_path is not None
        raw_recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
        base_dir = root
        static_sources: list[dict[str, Any]] = []
        for source in raw_recipe.get("static_sources", []):
            normalized_source = dict(source)
            resolved_source = resolve_path(base_dir, source["path"])
            assert resolved_source is not None
            normalized_source["path"] = relative_to_project(resolved_source)
            static_sources.append(normalized_source)
        empirical_manifest = resolve_path(base_dir, raw_recipe.get("empirical_manifest"))
        output_dir = resolve_path(base_dir, raw_recipe.get("output_dir")) or args.output_dir.resolve()
        corpus_name = args.corpus_name or raw_recipe.get("corpus_name") or output_dir.name
        source_precedence = raw_recipe.get("source_precedence") or derive_source_precedence(
            static_sources,
            empirical_manifest is not None,
        )
        return {
            "recipe_path": str(recipe_path),
            "corpus_name": corpus_name,
            "output_dir": output_dir,
            "empirical_manifest": empirical_manifest,
            "static_sources": static_sources,
            "source_precedence": source_precedence,
        }

    static_sources = [
        {
            "document_id": "guide_nature_formatting",
            "kind": "formatting_guide",
            "priority_class": "formatting_guide",
            "parser": "markdown_guide",
            "path": relative_to_project(args.formatting_guide.resolve()),
            "title": "Nature Formatting Guide",
        },
        {
            "document_id": "template_sn_article",
            "kind": "latex_template",
            "priority_class": "latex_template",
            "parser": "latex_template",
            "path": relative_to_project(args.template_tex.resolve()),
            "title": "Springer Nature LaTeX Template",
        },
    ]
    return {
        "recipe_path": None,
        "corpus_name": args.corpus_name or "nature_family_optics_section_corpus",
        "output_dir": args.output_dir.resolve(),
        "empirical_manifest": args.manifest.resolve(),
        "static_sources": static_sources,
        "source_precedence": [
            "formatting_guide",
            "latex_template",
            "empirical_examples",
        ],
    }


def build_static_document(source: dict[str, Any]) -> dict[str, Any]:
    source_path = resolve_path(project_root(), source["path"])
    assert source_path is not None
    parser_name = source["parser"]
    if parser_name in {"latex_template", "latex_reference"}:
        document = build_template_document(source_path)
    elif parser_name in {"markdown_guide", "markdown_reference"}:
        document = build_formatting_guide_document(source_path)
    else:
        raise ValueError(f"Unsupported static source parser: {parser_name}")

    document["document_id"] = source.get("document_id", document["document_id"])
    document["kind"] = source.get("kind", document["kind"])
    document["priority_class"] = source.get("priority_class", document["priority_class"])
    document.setdefault("recipe_source", {})
    document["recipe_source"].update(
        {
            "parser": parser_name,
            "source_path": relative_to_project(source_path),
        }
    )
    if source.get("title"):
        document.setdefault("content", {})
        document["content"]["title_text"] = source["title"]
    return document


def ensure_output_dir(path: Path) -> None:
    documents_dir = path / "documents"
    if documents_dir.exists():
        shutil.rmtree(documents_dir)
    (path / "corpus.jsonl").unlink(missing_ok=True)
    (path / "manifest.json").unlink(missing_ok=True)
    path.mkdir(parents=True, exist_ok=True)
    documents_dir.mkdir(parents=True, exist_ok=True)


def write_document(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    recipe = load_recipe(args)
    output_dir = recipe["output_dir"]

    documents: list[dict[str, Any]] = []
    empirical_manifest = recipe["empirical_manifest"]
    if empirical_manifest is not None:
        ensure_path_exists(
            empirical_manifest,
            role="empirical manifest",
            hint="If you have not downloaded the sample-room raw sources yet, run python codes/download_arxiv_sources.py first.",
        )
        manifest = json.loads(empirical_manifest.read_text(encoding="utf-8"))
        for paper_entry in manifest["papers"]:
            paper_dir = resolve_path(project_root(), paper_entry.get("paper_dir"))
            source_dir = resolve_path(project_root(), paper_entry.get("extracted_dir"))
            if paper_dir is not None:
                ensure_path_exists(
                    paper_dir,
                    role="downloaded paper directory",
                    hint="Run python codes/download_arxiv_sources.py to repopulate data/targets/<target_id>/raw_sources/.",
                )
            if source_dir is not None:
                ensure_path_exists(
                    source_dir,
                    role="extracted paper source tree",
                    hint="Run python codes/download_arxiv_sources.py to extract the arXiv source packages locally.",
                )
            documents.append(build_empirical_document(paper_entry))
    for static_source in recipe["static_sources"]:
        source_path = resolve_path(project_root(), static_source["path"])
        assert source_path is not None
        source_kind = static_source.get("kind", "static source")
        if source_kind == "latex_template":
            hint = "Download and unpack the publisher template package into data/targets/<target_id>/normative/."
        elif source_kind == "formatting_guide":
            hint = "Mirror or place the target formatting guide under data/targets/<target_id>/normative/."
        else:
            hint = None
        ensure_path_exists(source_path, role=source_kind, hint=hint)
        documents.append(build_static_document(static_source))

    ensure_output_dir(output_dir)

    jsonl_lines: list[str] = []
    manifest_documents: list[dict[str, Any]] = []

    for document in documents:
        output_path = output_dir / "documents" / f"{document['document_id']}.json"
        write_document(output_path, document)
        jsonl_lines.append(json.dumps(document, ensure_ascii=False))
        manifest_documents.append(
            {
                "document_id": document["document_id"],
                "kind": document["kind"],
                "priority_class": document["priority_class"],
                "title": document.get("paper_metadata", {}).get("title")
                or document.get("content", {}).get("title_text"),
                "journal": document.get("paper_metadata", {}).get("journal", {}).get("name"),
                "section_count": document["stats"]["section_count"],
                "warning_count": len(document.get("warnings", [])),
                "output_path": relative_to_project(output_path),
            }
        )

    documents_by_kind = dict(Counter(document["kind"] for document in documents))
    corpus_manifest = {
        "corpus_name": recipe["corpus_name"],
        "schema_version": "1.0",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "document_count": len(documents),
        "documents_by_kind": documents_by_kind,
        "source_precedence": recipe["source_precedence"],
        "inputs": {
            "recipe_path": relative_to_project(Path(recipe["recipe_path"])) if recipe["recipe_path"] else None,
            "empirical_manifest": relative_to_project(empirical_manifest) if empirical_manifest else None,
            "static_sources": recipe["static_sources"],
            "output_dir": relative_to_project(output_dir),
        },
        "documents": manifest_documents,
    }

    (output_dir / "corpus.jsonl").write_text("\n".join(jsonl_lines) + "\n", encoding="utf-8")
    (output_dir / "manifest.json").write_text(
        json.dumps(corpus_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {len(documents)} structured documents to {output_dir / 'documents'}")
    print(f"Wrote corpus manifest to {output_dir / 'manifest.json'}")
    print(f"Wrote JSONL bundle to {output_dir / 'corpus.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
