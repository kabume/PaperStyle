#!/usr/bin/env python3
"""Normalize external manuscript formats into a target LaTeX main file.

The converter is intentionally conservative:
1. preserve structure, equations, citations, and figure references when possible
2. normalize arbitrary source formats into a single sn-article/sn-jnl manuscript
3. leave style refinement to the downstream target-specific skill workflow
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from target_layout import DEFAULT_TARGET_ID, normalized_manuscripts_root, template_tex_path


SUPPORTED_INPUT_FORMATS = ("auto", "latex", "markdown", "text")
BACKMATTER_LABELS = {
    "supplementary_information": "Supplementary information",
    "acknowledgements": "Acknowledgements",
    "funding": "Funding",
    "author_contributions": "Author contributions",
    "competing_interests": "Competing interests",
    "data_availability": "Data availability",
    "code_availability": "Code availability",
    "additional_information": "Additional information",
}
BACKMATTER_ORDER = [
    "supplementary_information",
    "acknowledgements",
    "funding",
    "author_contributions",
    "competing_interests",
    "data_availability",
    "code_availability",
    "additional_information",
]
BASE_PACKAGE_LINES = [
    r"\usepackage{graphicx}%",
    r"\usepackage{multirow}%",
    r"\usepackage{amsmath,amssymb,amsfonts}%",
    r"\usepackage{amsthm}%",
    r"\usepackage{mathrsfs}%",
    r"\usepackage{xcolor}%",
    r"\usepackage{textcomp}%",
    r"\usepackage{manyfoot}%",
    r"\usepackage{booktabs}%",
    r"\usepackage{url}%",
]
KEEP_PREAMBLE_PREFIXES = (
    r"\newcommand",
    r"\renewcommand",
    r"\providecommand",
    r"\DeclareMathOperator",
    r"\DeclarePairedDelimiter",
    r"\DeclareSIUnit",
    r"\sisetup",
    r"\graphicspath",
    r"\newtheorem",
    r"\theoremstyle",
    r"\numberwithin",
    r"\setlength",
    r"\newcolumntype",
    r"\definecolor",
    r"\DeclareUnicodeCharacter",
    r"\def",
    r"\let",
)
INLINE_SPECIAL_CHARS = {
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
}
COMMON_TEXT_HEADINGS = {
    "abstract",
    "introduction",
    "background",
    "results",
    "discussion",
    "conclusion",
    "conclusions",
    "methods",
    "materials and methods",
    "experimental details",
    "acknowledgements",
    "acknowledgments",
    "funding",
    "author contributions",
    "competing interests",
    "conflict of interest",
    "data availability",
    "code availability",
    "additional information",
    "references",
    "figure legends",
    "supplementary information",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Normalize .tex/.md/.txt manuscripts into a target LaTeX main file.")
    parser.add_argument("--input", type=Path, required=True, help="Source manuscript path.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory where the normalized Nature-style manuscript will be written.",
    )
    parser.add_argument(
        "--input-format",
        choices=SUPPORTED_INPUT_FORMATS,
        default="auto",
        help="Optional input format override.",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / "configs" / "style_profiles" / "nature_family_optics.json",
        help="Active style profile JSON.",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=None,
        help="Optional explicit template path used as the conversion target.",
    )
    parser.add_argument(
        "--corresponding-email",
        default="corresponding.author@example.com",
        help="Fallback corresponding-author email when the source manuscript does not provide one.",
    )
    parser.add_argument(
        "--default-affiliation",
        default="Affiliation to be completed during target-template normalization.",
        help="Fallback affiliation when the source manuscript does not provide structured affiliation metadata.",
    )
    parser.add_argument(
        "--compile-check",
        action="store_true",
        help="Run the repository LaTeX compile helper on the generated main.tex.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
        help="Optional path for a JSON conversion report.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Remove a pre-existing output directory before writing the converted manuscript.",
    )
    return parser.parse_args()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def relative_display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def asset_setup_doc() -> str:
    return "docs/target-asset-setup.md"


def default_output_dir(source_path: Path) -> Path:
    return normalized_manuscripts_root(DEFAULT_TARGET_ID) / source_path.stem


def detect_input_format(path: Path, override: str) -> str:
    if override != "auto":
        return override
    suffix = path.suffix.casefold()
    if suffix == ".tex":
        return "latex"
    if suffix in {".md", ".markdown"}:
        return "markdown"
    if suffix == ".txt":
        return "text"
    raise ValueError(f"Unsupported input format for {path.name}; use --input-format to override.")


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def clean_blank_lines(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def make_slug(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip()).strip("-").lower()
    return cleaned or "item"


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


def extract_command_arguments(text: str, command_pattern: str) -> list[str]:
    values: list[str] = []
    pattern = re.compile(rf"\\(?:{command_pattern})(?=\s|\[|\{{)")
    for match in pattern.finditer(text):
        index = skip_optional_args(text, match.end())
        group = read_balanced(text, index, "{", "}")
        if group is None:
            continue
        values.append(group[0].strip())
    return values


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
        lines.append(line[:cut_at] if cut_at is not None else line)
    return "\n".join(lines)


def extract_abstract_from_tex(text: str) -> tuple[str | None, str | None]:
    env_match = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, re.DOTALL)
    if env_match:
        return env_match.group(1).strip(), "abstract_environment"
    command_abstract = extract_first_command_arg(text, "abstract")
    if command_abstract:
        return command_abstract, "abstract_command"
    paragraph_match = re.search(
        r"\\paragraph\*?\{Abstract:?\}(.*?)(?=\\section\*?\{|\\subsection\*?\{|\\paragraph\*?\{|\\end\{document\}|$)",
        text,
        re.DOTALL,
    )
    if paragraph_match:
        return paragraph_match.group(1).strip(), "abstract_paragraph"
    return None, None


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
        re.compile(r"^\\begin\{abstract\}(.*?)\\end\{abstract\}", re.DOTALL),
    )
    for pattern in patterns:
        match = pattern.search(stripped)
        if match:
            return stripped[match.end():].lstrip()
    return stripped


def strip_bibliography_blocks(text: str) -> str:
    stripped = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", "\n", text, flags=re.DOTALL)
    stripped = re.sub(r"\\bibliographystyle\{[^}]+\}", "\n", stripped)
    stripped = re.sub(r"\\bibliography(?:\[[^\]]*\])?\{[^}]+\}", "\n", stripped)
    stripped = re.sub(r"\\addbibresource(?:\[[^\]]*\])?\{[^}]+\}", "\n", stripped)
    return stripped


def extract_thebibliography_block(text: str) -> str | None:
    match = re.search(r"(\\begin\{thebibliography\}.*?\\end\{thebibliography\})", text, re.DOTALL)
    if not match:
        return None
    return match.group(1).strip()


def extract_environment_blocks(text: str, env_names: tuple[str, ...]) -> tuple[str, list[str]]:
    contents: list[str] = []
    updated_text = text
    for env_name in env_names:
        pattern = re.compile(
            rf"\\begin\{{{re.escape(env_name)}\}}(.*?)\\end\{{{re.escape(env_name)}\}}",
            re.DOTALL,
        )
        matches = pattern.findall(updated_text)
        if not matches:
            continue
        contents.extend(item.strip() for item in matches if item.strip())
        updated_text = pattern.sub("\n", updated_text)
    return updated_text, contents


def extract_include_directives(text: str) -> list[str]:
    return [match.group(1).strip() for match in re.finditer(r"\\(?:input|include)\{([^}]+)\}", text)]


def resolve_tex_includes(path: Path, visited: set[Path] | None = None) -> tuple[str, list[str], list[str]]:
    if visited is None:
        visited = set()
    resolved_path = path.resolve()
    if resolved_path in visited:
        return "", [], [f"cyclic-include:{path.name}"]
    visited.add(resolved_path)

    original_text = strip_comments(read_text(path))
    include_targets: list[str] = []
    unresolved_includes: list[str] = []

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
        included_text, _, child_unresolved = resolve_tex_includes(target_path, visited)
        unresolved_includes.extend(child_unresolved)
        return f"\n% begin included file: {target_path.name}\n{included_text}\n% end included file: {target_path.name}\n"

    resolved_text = re.sub(r"\\(?:input|include)\{([^}]+)\}", replace_include, original_text)
    return resolved_text, include_targets, unresolved_includes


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


def strip_verbatim_like_content(text: str) -> str:
    cleaned = re.sub(r"\\(?:verb|lstinline)\*?(.)[\s\S]*?\1", " ", text)
    for env_name in ("verbatim", "Verbatim", "lstlisting", "minted"):
        cleaned = re.sub(rf"\\begin\{{{env_name}\}}.*?\\end\{{{env_name}\}}", " ", cleaned, flags=re.DOTALL)
    return cleaned


def simplify_latex_text(text: str) -> str:
    simplified = strip_verbatim_like_content(text)
    simplified = re.sub(r"\\SI\{([^}]*)\}\{([^}]*)\}", r"\1 \2", simplified)
    simplified = re.sub(r"\\SIrange\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}", r"\1-\2 \3", simplified)
    simplified = re.sub(r"\\num\{([^}]*)\}", r"\1", simplified)
    simplified = re.sub(r"\\cite\w*\*?(?:\[[^\]]*\])?(?:\[[^\]]*\])?\{([^}]+)\}", r"[CITATION:\1]", simplified)
    simplified = re.sub(r"\\(?:ref|autoref|cref|Cref|eqref)\{([^}]+)\}", r"[REF:\1]", simplified)
    simplified = re.sub(r"\\(?:url|href)\{([^}]*)\}(?:\{([^}]*)\})?", lambda m: m.group(2) or m.group(1), simplified)
    simplified = re.sub(r"\\begin\{[^}]+\}", " ", simplified)
    simplified = re.sub(r"\\end\{[^}]+\}", " ", simplified)
    simplified = simplified.replace("~", " ")
    simplified = simplified.replace("\\\\", "\n")
    simplified = re.sub(r"\\[A-Za-z@]+[*]?(?:\[[^\]]*\])?(?:\{([^{}]*)\})?", lambda m: m.group(1) or " ", simplified)
    simplified = re.sub(r"\$([^$]+)\$", r" \1 ", simplified)
    simplified = simplified.replace("{", " ").replace("}", " ")
    simplified = re.sub(r"\s+", " ", simplified)
    return simplified.strip()


def split_people(raw_value: str) -> list[str]:
    normalized = raw_value.replace(r"\and", "\n")
    normalized = normalized.replace(";", "\n")
    chunks: list[str] = []
    for line in normalized.splitlines():
        line = normalize_whitespace(simplify_latex_text(line))
        if not line:
            continue
        pieces = re.split(r"\s+(?:and|&)\s+", line)
        for piece in pieces:
            cleaned = normalize_whitespace(piece.strip(" ,"))
            if cleaned:
                chunks.append(cleaned)
    return chunks


def strip_affiliation_markers(raw_name: str) -> str:
    cleaned = simplify_latex_text(raw_name)
    cleaned = re.sub(r"[\^*†‡§¶‖]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,;")
    tokens = [token for token in cleaned.split() if token]
    while tokens:
        token = tokens[-1].strip(" ,;")
        if re.fullmatch(r"[\d,]+", token):
            tokens.pop()
            continue
        break
    return " ".join(tokens).strip(" ,;")


def normalize_author_name(raw_name: str) -> dict[str, str]:
    cleaned_name = strip_affiliation_markers(raw_name)
    tokens = [token for token in cleaned_name.split() if token]
    if not tokens:
        return {"given": "Converted", "surname": "Author"}
    if len(tokens) == 1:
        return {"given": tokens[0], "surname": tokens[0]}
    return {"given": " ".join(tokens[:-1]), "surname": tokens[-1]}


def extract_authors_from_tex(text: str) -> list[str]:
    candidates: list[str] = []
    for raw_author in extract_command_arguments(text, "author"):
        candidates.extend(split_people(raw_author))
    deduped: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.casefold()
        if key not in seen:
            deduped.append(candidate)
            seen.add(key)
    return deduped


def extract_emails_from_tex(text: str) -> list[str]:
    emails: list[str] = []
    for raw in extract_command_arguments(text, "email"):
        email = normalize_whitespace(simplify_latex_text(raw))
        if email and email not in emails:
            emails.append(email)
    for match in re.finditer(r"[\w.\-+]+@[\w.\-]+\.\w+", text):
        email = match.group(0)
        if email not in emails:
            emails.append(email)
    return emails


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


def extract_transferable_preamble_blocks(preamble_text: str) -> list[str]:
    blocks: list[str] = []
    lines = preamble_text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if not stripped.startswith(KEEP_PREAMBLE_PREFIXES):
            index += 1
            continue

        block_lines = [line.rstrip()]
        balance = line.count("{") - line.count("}")
        index += 1
        while index < len(lines):
            if balance <= 0 and not block_lines[-1].rstrip().endswith("%"):
                break
            next_line = lines[index]
            block_lines.append(next_line.rstrip())
            balance += next_line.count("{") - next_line.count("}")
            index += 1
        blocks.append("\n".join(block_lines).strip())
    deduped: list[str] = []
    seen: set[str] = set()
    for block in blocks:
        if block not in seen:
            deduped.append(block)
            seen.add(block)
    return deduped


def extract_bibliography_entries(text: str) -> list[str]:
    entries: list[str] = []
    for raw in extract_command_arguments(text, r"bibliography|addbibresource"):
        for item in raw.split(","):
            cleaned = item.strip().strip("{}")
            if cleaned:
                entries.append(cleaned)
    return entries


def classify_heading_key(heading: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", " ", heading.casefold()).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    aliases = {
        "acknowledgments": "acknowledgements",
        "acknowledgements": "acknowledgements",
        "funding": "funding",
        "author contributions": "author_contributions",
        "author contribution": "author_contributions",
        "competing interest": "competing_interests",
        "competing interests": "competing_interests",
        "conflict of interest": "competing_interests",
        "conflicts of interest": "competing_interests",
        "data availability": "data_availability",
        "code availability": "code_availability",
        "additional information": "additional_information",
        "supplementary information": "supplementary_information",
        "references": "references",
        "reference": "references",
        "abstract": "abstract",
        "keywords": "keywords",
        "figure legends": "figure_legends",
        "figure legend": "figure_legends",
    }
    if normalized in aliases:
        return aliases[normalized]
    if normalized == "methods" or any(token in normalized for token in ("method", "experimental", "fabrication", "measurement", "calibration", "readout", "materials")):
        return "methods"
    return "body"


def parse_markdown_front_matter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    end_match = re.search(r"^---\s*$", text[4:], flags=re.MULTILINE)
    if not end_match:
        return {}, text

    front_matter = text[4:4 + end_match.start()]
    body = text[4 + end_match.end():].lstrip("\n")
    metadata: dict[str, Any] = {}
    current_key: str | None = None

    for raw_line in front_matter.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if re.match(r"^\s*-\s+", line) and current_key:
            metadata.setdefault(current_key, [])
            metadata[current_key].append(line.split("-", 1)[1].strip())
            continue
        match = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", line)
        if not match:
            continue
        key = match.group(1).strip().casefold().replace("-", "_")
        value = match.group(2).strip()
        if value.startswith("[") and value.endswith("]"):
            items = [item.strip().strip("'\"") for item in value[1:-1].split(",") if item.strip()]
            metadata[key] = items
        elif value:
            metadata[key] = value.strip("'\"")
        else:
            metadata[key] = []
        current_key = key

    return metadata, body


def parse_markdown_sections(text: str) -> tuple[list[dict[str, Any]], str]:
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
                "level": level,
                "heading_text": heading,
                "content_text": content,
            }
        )
    return sections, preamble


def escape_latex_non_math(text: str) -> str:
    pieces = re.split(r"(\$.*?\$)", text)
    escaped: list[str] = []
    for piece in pieces:
        if not piece:
            continue
        if piece.startswith("$") and piece.endswith("$"):
            escaped.append(piece)
            continue
        updated = piece.replace("\\", r"\textbackslash{}")
        for raw, replacement in INLINE_SPECIAL_CHARS.items():
            updated = updated.replace(raw, replacement)
        escaped.append(updated)
    return "".join(escaped)


def normalize_inline_markdown(text: str) -> str:
    updated = text
    updated = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f"{m.group(1)} (\\url{{{m.group(2)}}})", updated)
    updated = re.sub(r"`([^`]+)`", lambda m: r"\texttt{" + escape_latex_non_math(m.group(1)) + "}", updated)
    updated = re.sub(r"\*\*([^*]+)\*\*", r"\1", updated)
    updated = re.sub(r"__([^_]+)__", r"\1", updated)
    updated = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", updated)
    updated = re.sub(r"(?<!_)_([^_]+)_(?!_)", r"\1", updated)
    return updated


def convert_basic_text_to_latex(text: str) -> str:
    normalized = normalize_whitespace(text)
    normalized = normalize_inline_markdown(normalized)
    return escape_latex_non_math(normalized)


def convert_markdown_block_to_latex(content: str) -> str:
    lines = content.splitlines()
    blocks: list[str] = []
    index = 0

    while index < len(lines):
        line = lines[index].rstrip()
        stripped = line.strip()
        if not stripped:
            index += 1
            continue

        if stripped.startswith("```"):
            fence = stripped[:3]
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith(fence):
                code_lines.append(lines[index])
                index += 1
            index += 1
            blocks.append("\\begin{verbatim}\n" + "\n".join(code_lines) + "\n\\end{verbatim}")
            continue

        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            equation = stripped[2:-2].strip()
            blocks.append("\\begin{equation}\n" + equation + "\n\\end{equation}")
            index += 1
            continue

        image_match = re.match(r"^!\[(.*?)\]\(([^)]+)\)$", stripped)
        if image_match:
            caption = convert_basic_text_to_latex(image_match.group(1) or "Figure caption to refine")
            path = image_match.group(2).strip()
            blocks.append(
                "\n".join(
                    [
                        r"\begin{figure}[t]",
                        r"\centering",
                        rf"\includegraphics[width=\linewidth]{{{path}}}",
                        rf"\caption{{{caption}}}",
                        r"\end{figure}",
                    ]
                )
            )
            index += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while index < len(lines):
                candidate = lines[index].strip()
                if not re.match(r"^[-*]\s+", candidate):
                    break
                items.append(re.sub(r"^[-*]\s+", "", candidate))
                index += 1
            blocks.append(
                "\n".join(
                    [r"\begin{itemize}"]
                    + [rf"\item {convert_basic_text_to_latex(item)}" for item in items]
                    + [r"\end{itemize}"]
                )
            )
            continue

        if re.match(r"^\d+[.)]\s+", stripped):
            items = []
            while index < len(lines):
                candidate = lines[index].strip()
                if not re.match(r"^\d+[.)]\s+", candidate):
                    break
                items.append(re.sub(r"^\d+[.)]\s+", "", candidate))
                index += 1
            blocks.append(
                "\n".join(
                    [r"\begin{enumerate}"]
                    + [rf"\item {convert_basic_text_to_latex(item)}" for item in items]
                    + [r"\end{enumerate}"]
                )
            )
            continue

        paragraph_lines = [stripped]
        index += 1
        while index < len(lines):
            candidate = lines[index].strip()
            if not candidate:
                break
            if candidate.startswith("```") or candidate.startswith("$$"):
                break
            if re.match(r"^[-*]\s+", candidate) or re.match(r"^\d+[.)]\s+", candidate):
                break
            if re.match(r"^!\[(.*?)\]\(([^)]+)\)$", candidate):
                break
            paragraph_lines.append(candidate)
            index += 1
        blocks.append(convert_basic_text_to_latex(" ".join(paragraph_lines)))

    return clean_blank_lines("\n\n".join(blocks))


def is_text_heading(line: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]+", " ", line.casefold()).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    if normalized in COMMON_TEXT_HEADINGS:
        return True
    return bool(re.match(r"^[A-Z][A-Za-z0-9 /&()\-]{2,80}$", line.strip())) and len(line.split()) <= 8


def parse_text_sections(body_text: str) -> tuple[list[dict[str, Any]], str]:
    lines = body_text.splitlines()
    sections: list[dict[str, Any]] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    preamble_lines: list[str] = []

    def flush_current() -> None:
        nonlocal current_heading, current_lines
        if current_heading is None:
            return
        content = clean_blank_lines("\n".join(current_lines))
        sections.append(
            {
                "section_id": f"{len(sections) + 1:02d}",
                "level": 1,
                "heading_text": current_heading,
                "content_text": content,
            }
        )
        current_heading = None
        current_lines = []

    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        stripped = line.strip()
        if not stripped:
            if current_heading is not None:
                current_lines.append("")
            elif preamble_lines and preamble_lines[-1] != "":
                preamble_lines.append("")
            index += 1
            continue

        prev_blank = index == 0 or not lines[index - 1].strip()
        next_blank = index == len(lines) - 1 or not lines[index + 1].strip()
        if prev_blank and next_blank and is_text_heading(stripped):
            flush_current()
            current_heading = stripped
            index += 1
            continue

        if current_heading is None:
            preamble_lines.append(stripped)
        else:
            current_lines.append(stripped)
        index += 1

    flush_current()
    return sections, clean_blank_lines("\n".join(preamble_lines))


def build_tex_sections_from_body(body_text: str) -> list[dict[str, Any]]:
    markers = extract_section_markers(body_text)
    sections: list[dict[str, Any]] = []

    if not markers:
        stripped_body = body_text.strip()
        if stripped_body:
            sections.append(
                {
                    "section_id": "01",
                    "level_command": "section",
                    "heading_text": "Introduction",
                    "content_latex": stripped_body,
                }
            )
        return sections

    preamble_content = body_text[:markers[0]["start"]].strip()
    if preamble_content:
        sections.append(
            {
                "section_id": "01",
                "level_command": "section",
                "heading_text": "Introduction",
                "content_latex": preamble_content,
            }
        )

    section_index = len(sections) + 1
    for idx, marker in enumerate(markers):
        start = marker["content_start"]
        end = markers[idx + 1]["start"] if idx + 1 < len(markers) else len(body_text)
        sections.append(
            {
                "section_id": f"{section_index:02d}",
                "level_command": marker["command"],
                "heading_text": simplify_latex_text(marker["heading_latex"]) or marker["heading_latex"],
                "content_latex": body_text[start:end].strip(),
            }
        )
        section_index += 1
    return sections


def split_markdown_authors(raw_authors: Any) -> list[str]:
    if isinstance(raw_authors, list):
        items = raw_authors
    elif isinstance(raw_authors, str):
        items = re.split(r"\s*(?:,|;|\band\b)\s*", raw_authors)
    else:
        items = []
    cleaned = [normalize_whitespace(item) for item in items if normalize_whitespace(str(item))]
    return cleaned


def parse_latex_source(path: Path) -> dict[str, Any]:
    resolved_text, include_targets, unresolved_includes = resolve_tex_includes(path)
    preamble_match = re.search(r"^(.*?)\\begin\{document\}", resolved_text, re.DOTALL)
    preamble_text = preamble_match.group(1) if preamble_match else ""
    stripped = strip_comments(resolved_text)
    title = simplify_latex_text(extract_first_command_arg(stripped, "title") or "")
    abstract, abstract_source = extract_abstract_from_tex(stripped)
    keywords_raw = extract_first_command_arg(stripped, "keywords")
    body = extract_post_maketitle_body(stripped)
    body = strip_leading_body_abstract(body)
    raw_bibliography_block = extract_thebibliography_block(body)
    body = strip_bibliography_blocks(body)
    body, acknowledgements_blocks = extract_environment_blocks(body, ("acknowledgments", "acknowledgements"))
    parsed_sections = build_tex_sections_from_body(body)
    author_names = extract_authors_from_tex(stripped)
    emails = extract_emails_from_tex(stripped)
    packages = find_packages(preamble_text)
    preamble_blocks = extract_transferable_preamble_blocks(preamble_text)
    sections: list[dict[str, Any]] = []
    backmatter: dict[str, str] = {}
    raw_reference_sections: list[str] = []

    for section in parsed_sections:
        kind = classify_heading_key(section["heading_text"])
        if kind == "references":
            raw_reference_sections.append(section["content_latex"].strip())
            continue
        if kind in BACKMATTER_LABELS:
            backmatter[kind] = section["content_latex"].strip()
            continue
        sections.append(section)

    if acknowledgements_blocks and "acknowledgements" not in backmatter:
        backmatter["acknowledgements"] = "\n\n".join(acknowledgements_blocks)

    if raw_reference_sections and raw_bibliography_block is None:
        raw_bibliography_block = "\n\n".join(block for block in raw_reference_sections if block)

    warnings: list[str] = []
    warnings.extend([f"unresolved-include:{item}" for item in unresolved_includes])
    if not title:
        warnings.append("missing-title")
    if abstract is None:
        warnings.append("missing-abstract")
    if not author_names:
        warnings.append("missing-authors")

    return {
        "source_format": "latex",
        "title": title or path.stem.replace("_", " "),
        "authors": author_names,
        "emails": emails,
        "abstract": abstract,
        "abstract_source": abstract_source,
        "keywords": [item.strip() for item in (keywords_raw or "").split(",") if item.strip()],
        "sections": sections,
        "packages": packages,
        "preamble_blocks": preamble_blocks,
        "bibliography_entries": extract_bibliography_entries(stripped),
        "raw_bibliography_block": raw_bibliography_block,
        "include_targets": include_targets,
        "warnings": warnings,
        "backmatter": backmatter,
        "source_dir": str(path.parent.resolve()),
    }


def parse_markdown_source(path: Path) -> dict[str, Any]:
    raw_text = read_text(path)
    metadata, body_text = parse_markdown_front_matter(raw_text)
    sections, preamble = parse_markdown_sections(body_text)

    title = normalize_whitespace(str(metadata.get("title", "")))
    authors = split_markdown_authors(metadata.get("authors") or metadata.get("author") or [])
    abstract = normalize_whitespace(str(metadata.get("abstract", ""))) or None
    keywords_meta = metadata.get("keywords") or []
    if isinstance(keywords_meta, str):
        keywords = [item.strip() for item in keywords_meta.split(",") if item.strip()]
    else:
        keywords = [normalize_whitespace(str(item)) for item in keywords_meta if normalize_whitespace(str(item))]

    if not title and sections and sections[0]["level"] == 1:
        title = sections[0]["heading_text"]
        sections = sections[1:]

    if not abstract and preamble:
        abstract = normalize_whitespace(preamble.split("\n\n", 1)[0])

    normalized_sections: list[dict[str, Any]] = []
    backmatter: dict[str, str] = {}
    raw_references: list[str] = []

    for section in sections:
        kind = classify_heading_key(section["heading_text"])
        if kind == "abstract" and not abstract:
            abstract = normalize_whitespace(section["content_text"])
            continue
        if kind == "keywords" and not keywords:
            keywords = [item.strip() for item in re.split(r"[,;]", section["content_text"]) if item.strip()]
            continue
        converted = convert_markdown_block_to_latex(section["content_text"])
        if kind == "references":
            raw_references.append(converted)
            continue
        if kind in BACKMATTER_LABELS:
            backmatter[kind] = converted
            continue
        normalized_sections.append(
            {
                "section_id": section["section_id"],
                "level_command": {1: "section", 2: "subsection", 3: "subsubsection"}.get(section["level"], "paragraph"),
                "heading_text": section["heading_text"],
                "content_latex": converted,
            }
        )

    warnings: list[str] = []
    if not title:
        warnings.append("missing-title")
        title = path.stem.replace("_", " ")
    if abstract is None:
        warnings.append("missing-abstract")
    if not authors:
        warnings.append("missing-authors")

    return {
        "source_format": "markdown",
        "title": title,
        "authors": authors,
        "emails": [],
        "abstract": abstract,
        "abstract_source": "yaml_or_preamble" if abstract else None,
        "keywords": keywords,
        "sections": normalized_sections or [
            {
                "section_id": "01",
                "level_command": "section",
                "heading_text": "Introduction",
                "content_latex": convert_markdown_block_to_latex(body_text) or "Content to be rewritten into Nature-family prose.",
            }
        ],
        "packages": [],
        "preamble_blocks": [],
        "bibliography_entries": [],
        "raw_bibliography_block": "\n\n".join(item for item in raw_references if item.strip()) or None,
        "include_targets": [],
        "warnings": warnings,
        "backmatter": backmatter,
        "source_dir": str(path.parent.resolve()),
    }


def parse_text_source(path: Path) -> dict[str, Any]:
    raw_text = read_text(path)
    lines = raw_text.splitlines()
    metadata: dict[str, str] = {}
    consumed_until = 0

    for idx, line in enumerate(lines[:12]):
        match = re.match(r"^(Title|Authors?|Keywords?|Abstract|Correspondence):\s*(.*)$", line.strip(), flags=re.IGNORECASE)
        if not match:
            if line.strip():
                break
            consumed_until = idx + 1
            continue
        key = match.group(1).strip().casefold()
        metadata[key] = match.group(2).strip()
        consumed_until = idx + 1

    remaining_text = "\n".join(lines[consumed_until:]).strip()
    sections, preamble = parse_text_sections(remaining_text)

    title = metadata.get("title", "").strip()
    if not title:
        preamble_parts = [part.strip() for part in re.split(r"\n\s*\n", preamble) if part.strip()]
        if preamble_parts and len(preamble_parts[0].split()) <= 20:
            title = preamble_parts[0]
            preamble = "\n\n".join(preamble_parts[1:])
        else:
            title = path.stem.replace("_", " ")

    authors = split_markdown_authors(metadata.get("authors") or metadata.get("author") or [])
    abstract = metadata.get("abstract", "").strip() or None
    keywords = [item.strip() for item in re.split(r"[,;]", metadata.get("keywords", "")) if item.strip()]

    normalized_sections: list[dict[str, Any]] = []
    backmatter: dict[str, str] = {}
    raw_references: list[str] = []

    if not abstract and preamble:
        preamble_parts = [part.strip() for part in re.split(r"\n\s*\n", preamble) if part.strip()]
        if preamble_parts:
            abstract = normalize_whitespace(preamble_parts[0])
            if len(preamble_parts) > 1:
                normalized_sections.append(
                    {
                        "section_id": "00",
                        "level_command": "section",
                        "heading_text": "Introduction",
                        "content_latex": "\n\n".join(convert_basic_text_to_latex(part) for part in preamble_parts[1:]),
                    }
                )
    elif preamble:
        normalized_sections.append(
            {
                "section_id": "00",
                "level_command": "section",
                "heading_text": "Introduction",
                "content_latex": "\n\n".join(convert_basic_text_to_latex(part) for part in re.split(r"\n\s*\n", preamble) if part.strip()),
            }
        )

    for section in sections:
        kind = classify_heading_key(section["heading_text"])
        converted = "\n\n".join(
            convert_basic_text_to_latex(part)
            for part in re.split(r"\n\s*\n", section["content_text"])
            if part.strip()
        )
        if kind == "abstract" and not abstract:
            abstract = normalize_whitespace(section["content_text"])
            continue
        if kind == "keywords" and not keywords:
            keywords = [item.strip() for item in re.split(r"[,;]", section["content_text"]) if item.strip()]
            continue
        if kind == "references":
            raw_references.append(converted)
            continue
        if kind in BACKMATTER_LABELS:
            backmatter[kind] = converted
            continue
        normalized_sections.append(
            {
                "section_id": section["section_id"],
                "level_command": "section",
                "heading_text": section["heading_text"],
                "content_latex": converted,
            }
        )

    warnings: list[str] = []
    if abstract is None:
        warnings.append("missing-abstract")
    if not authors:
        warnings.append("missing-authors")

    if not normalized_sections:
        normalized_sections = [
            {
                "section_id": "01",
                "level_command": "section",
                "heading_text": "Introduction",
                "content_latex": convert_basic_text_to_latex(remaining_text) or "Content to be rewritten into Nature-family prose.",
            }
        ]

    return {
        "source_format": "text",
        "title": title,
        "authors": authors,
        "emails": [],
        "abstract": abstract,
        "abstract_source": "txt_heuristic" if abstract else None,
        "keywords": keywords,
        "sections": normalized_sections,
        "packages": [],
        "preamble_blocks": [],
        "bibliography_entries": [],
        "raw_bibliography_block": "\n\n".join(item for item in raw_references if item.strip()) or None,
        "include_targets": [],
        "warnings": warnings,
        "backmatter": backmatter,
        "source_dir": str(path.parent.resolve()),
    }


def parse_source_document(path: Path, input_format: str) -> dict[str, Any]:
    if input_format == "latex":
        return parse_latex_source(path)
    if input_format == "markdown":
        return parse_markdown_source(path)
    if input_format == "text":
        return parse_text_source(path)
    raise ValueError(f"Unsupported input format: {input_format}")


def unique_destination_name(source_path: Path, index: int) -> str:
    digest = hashlib.sha1(str(source_path.resolve()).encode("utf-8")).hexdigest()[:8]
    return f"{index:02d}_{digest}_{source_path.name}"


def infer_target_id(profile: dict[str, Any]) -> str:
    return str(profile.get("target_spec_id") or profile.get("profile_name") or DEFAULT_TARGET_ID)


def default_output_dir_for_target(source_path: Path, profile: dict[str, Any]) -> Path:
    return normalized_manuscripts_root(infer_target_id(profile)) / source_path.stem


def resolve_target_template_path(profile: dict[str, Any], explicit_template: Path | None) -> Path:
    if explicit_template is not None:
        return explicit_template.resolve()
    template_sources = profile.get("rule_sources", {}).get("template_sources", [])
    if template_sources:
        return (project_root() / template_sources[0]).resolve()
    return template_tex_path(infer_target_id(profile)).resolve()


def ensure_template_exists(template_path: Path) -> None:
    if template_path.exists():
        return
    raise SystemExit(
        "Target template not found at "
        f"{relative_display_path(template_path)}. "
        "The public repository expects publisher template assets to be provisioned locally before normalization. "
        f"See {asset_setup_doc()}."
    )


def copy_template_runtime_files(template_path: Path, output_dir: Path) -> list[dict[str, str]]:
    copied: list[dict[str, str]] = []
    template_dir = template_path.parent

    cls_source = template_dir / "sn-jnl.cls"
    if cls_source.exists():
        cls_destination = output_dir / "sn-jnl.cls"
        shutil.copy2(cls_source, cls_destination)
        copied.append(
            {
                "original": relative_display_path(cls_source),
                "copied_to": relative_display_path(cls_destination),
            }
        )

    bst_source = template_dir / "bst"
    if bst_source.exists():
        bst_destination = output_dir / "bst"
        shutil.copytree(bst_source, bst_destination, dirs_exist_ok=True)
        copied.append(
            {
                "original": relative_display_path(bst_source),
                "copied_to": relative_display_path(bst_destination),
            }
        )
        for bst_file in sorted(bst_source.glob("*.bst")):
            root_destination = output_dir / bst_file.name
            shutil.copy2(bst_file, root_destination)
            copied.append(
                {
                    "original": relative_display_path(bst_file),
                    "copied_to": relative_display_path(root_destination),
                }
            )

    return copied


def resolve_graphics_source(base_dir: Path, raw_target: str) -> Path | None:
    candidate = base_dir / raw_target
    if candidate.exists():
        return candidate.resolve()
    if candidate.suffix:
        return None
    for suffix in (".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg"):
        suffixed = candidate.with_suffix(suffix)
        if suffixed.exists():
            return suffixed.resolve()
    return None


def copy_graphics_assets(text: str, source_dir: Path, output_dir: Path) -> tuple[str, list[dict[str, str]], list[str]]:
    assets_dir = output_dir / "assets"
    copied_assets: list[dict[str, str]] = []
    warnings: list[str] = []
    resolved_mapping: dict[str, str] = {}

    def replace_graphics(match: re.Match[str]) -> str:
        raw_target = match.group(1).strip()
        if raw_target in resolved_mapping:
            new_target = resolved_mapping[raw_target]
        else:
            source_path = resolve_graphics_source(source_dir, raw_target)
            if source_path is None:
                warnings.append(f"missing-graphic:{raw_target}")
                return match.group(0)
            assets_dir.mkdir(parents=True, exist_ok=True)
            destination_name = unique_destination_name(source_path, len(copied_assets) + 1)
            destination_path = assets_dir / destination_name
            shutil.copy2(source_path, destination_path)
            new_target = f"assets/{destination_name}"
            resolved_mapping[raw_target] = new_target
            copied_assets.append(
                {
                    "original": relative_display_path(source_path),
                    "copied_to": relative_display_path(destination_path),
                    "latex_path": new_target,
                }
            )
        return match.group(0).replace(raw_target, new_target)

    updated_text = re.sub(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", replace_graphics, text)
    return updated_text, copied_assets, warnings


def sanitize_latex_fragment(text: str) -> str:
    sanitized = text
    sanitized = re.sub(r"\\begin\{widetext\}", "", sanitized)
    sanitized = re.sub(r"\\end\{widetext\}", "", sanitized)
    sanitized = re.sub(r"\\left(?=[\[\](){}|.])", r"\\bigl", sanitized)
    sanitized = re.sub(r"\\right(?=[\[\](){}|.])", r"\\bigr", sanitized)

    matrix_wrappers = [
        (r"\\bigl\[\s*\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\s*\\bigr\]", "bmatrix"),
        (r"\\bigl\(\s*\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\s*\\bigr\)", "pmatrix"),
        (r"\\bigl\\\{\s*\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\s*\\bigr\\\}", "Bmatrix"),
        (r"\\bigl\|\s*\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\s*\\bigr\|", "vmatrix"),
        (r"\\bigl\\\|\s*\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\s*\\bigr\\\|", "Vmatrix"),
    ]
    for pattern, replacement_env in matrix_wrappers:
        sanitized = re.sub(
            pattern,
            lambda match: f"\\begin{{{replacement_env}}}\n{match.group(1).strip()}\n\\end{{{replacement_env}}}",
            sanitized,
            flags=re.DOTALL,
        )

    def collapse_blank_lines_in_math(match: re.Match[str]) -> str:
        begin = match.group(1)
        body = match.group(2)
        end = match.group(3)
        compact_body = re.sub(r"\n\s*\n+", "\n", body.strip("\n"))
        return f"{begin}\n{compact_body}\n{end}"

    math_env_pattern = re.compile(
        r"(\\begin\{(?:equation\*?|align\*?|multline\*?|gather\*?|eqnarray\*?)\})(.*?)(\\end\{(?:equation\*?|align\*?|multline\*?|gather\*?|eqnarray\*?)\})",
        re.DOTALL,
    )
    sanitized = math_env_pattern.sub(collapse_blank_lines_in_math, sanitized)
    return clean_blank_lines(sanitized)


def resolve_bibliography_source(base_dir: Path, raw_target: str) -> Path | None:
    candidate = base_dir / raw_target
    candidates = [candidate] if candidate.suffix else [candidate.with_suffix(".bib"), candidate]
    for item in candidates:
        if item.exists():
            return item.resolve()
    return None


def copy_bibliography_files(entries: list[str], source_dir: Path, output_dir: Path) -> tuple[list[str], list[dict[str, str]], list[str]]:
    bibliography_stems: list[str] = []
    copied: list[dict[str, str]] = []
    warnings: list[str] = []

    for index, entry in enumerate(entries, start=1):
        source_path = resolve_bibliography_source(source_dir, entry)
        if source_path is None:
            warnings.append(f"missing-bibliography:{entry}")
            continue
        destination_name = unique_destination_name(source_path, index)
        if not destination_name.endswith(".bib"):
            destination_name = f"{destination_name}.bib"
        destination_path = output_dir / destination_name
        shutil.copy2(source_path, destination_path)
        bibliography_stems.append(destination_path.stem)
        copied.append(
            {
                "original": relative_display_path(source_path),
                "copied_to": relative_display_path(destination_path),
                "bib_stem": destination_path.stem,
            }
        )
    return bibliography_stems, copied, warnings


def shorten_title_for_optional_argument(title: str, limit: int) -> str:
    compact = normalize_whitespace(title)
    if len(compact) <= limit:
        return compact
    candidate = compact[:limit].rsplit(" ", 1)[0].strip()
    return candidate or compact[:limit].strip()


def escape_title_argument(title: str) -> str:
    return escape_latex_non_math(title)


def build_author_block(authors: list[str], corresponding_email: str, default_affiliation: str) -> list[str]:
    safe_authors = authors or ["Converted Author"]
    lines: list[str] = []
    for index, author_name in enumerate(safe_authors, start=1):
        normalized = normalize_author_name(author_name)
        if index == 1:
            lines.append(
                rf"\author*[1]{{\fnm{{{escape_latex_non_math(normalized['given'])}}} \sur{{{escape_latex_non_math(normalized['surname'])}}}}}\email{{{corresponding_email}}}"
            )
        else:
            lines.append(
                rf"\author[1]{{\fnm{{{escape_latex_non_math(normalized['given'])}}} \sur{{{escape_latex_non_math(normalized['surname'])}}}}}"
            )
    lines.append(
        rf"\affil*[1]{{\orgname{{{escape_latex_non_math(default_affiliation)}}}, \orgaddress{{\country{{To be completed}}}}}}"
    )
    return lines


def render_sections(sections: list[dict[str, Any]]) -> str:
    rendered: list[str] = []
    for section in sections:
        command = section.get("level_command", "section")
        heading = escape_latex_non_math(section["heading_text"])
        content = section["content_latex"].strip() or "Content to be completed."
        if command == "paragraph":
            rendered.append(rf"\paragraph{{{heading}}}")
        else:
            rendered.append(rf"\{command}{{{heading}}}")
        rendered.append("")
        rendered.append(content)
        rendered.append("")
    return "\n".join(rendered).rstrip()


def render_backmatter(backmatter: dict[str, str]) -> str:
    if not backmatter:
        backmatter = {
            "acknowledgements": "Not applicable.",
            "data_availability": "Data availability statement to be completed.",
            "code_availability": "Code availability statement to be completed.",
            "additional_information": "Correspondence and requests for materials should be addressed to the corresponding author.",
        }

    lines = [r"\backmatter", ""]
    for key in BACKMATTER_ORDER:
        content = backmatter.get(key)
        if not content:
            continue
        content = re.sub(r"(?m)^\s*\\(?:appendix|clearpage|newpage)\b\s*", "", content).strip()
        if not content:
            continue
        lines.append(rf"\bmhead{{{BACKMATTER_LABELS[key]}}}")
        lines.append("")
        lines.append(content)
        lines.append("")
    return "\n".join(lines).rstrip()


def render_conversion_comments(source_path: Path, document: dict[str, Any], warnings: list[str]) -> str:
    lines = [
        "% Auto-generated by PaperStyle Nature-family normalization.",
        f"% Source manuscript: {relative_display_path(source_path)}",
        f"% Detected input format: {document['source_format']}",
    ]
    if warnings:
        lines.append("% Conversion warnings:")
        for item in warnings:
            lines.append(f"% - {item}")
    return "\n".join(lines)


def build_main_tex(
    source_path: Path,
    document: dict[str, Any],
    profile: dict[str, Any],
    template_path: Path,
    corresponding_email: str,
    default_affiliation: str,
    warnings: list[str],
    bibliography_stems: list[str],
) -> str:
    del template_path
    docclass_line = r"\documentclass[pdflatex,sn-nature]{sn-jnl}% Style for submissions to Nature Portfolio journals"
    short_title = shorten_title_for_optional_argument(
        document["title"],
        profile["title_rules"]["normative"]["soft_character_ceiling"],
    )

    merged_package_lines = list(BASE_PACKAGE_LINES)
    seen_packages: set[str] = set()
    for package_line in BASE_PACKAGE_LINES:
        for package_name in re.findall(r"\{([^}]*)\}", package_line):
            seen_packages.update(item.strip() for item in package_name.split(",") if item.strip())

    for package_entry in document.get("packages", []):
        package_names = [item for item in package_entry.get("packages", []) if item and item not in seen_packages]
        if not package_names:
            continue
        options = package_entry.get("options", [])
        option_prefix = f"[{','.join(options)}]" if options else ""
        merged_package_lines.append(rf"\usepackage{option_prefix}{{{','.join(package_names)}}}%")
        seen_packages.update(package_names)

    abstract_text = document.get("abstract") or "Abstract to be rewritten into Nature-family summary-paragraph form."
    keywords = document.get("keywords", [])
    sections_block = render_sections(document["sections"])
    backmatter_block = render_backmatter(document.get("backmatter", {}))
    bibliography_block = ""
    if bibliography_stems:
        bibliography_block = rf"\bibliography{{{','.join(bibliography_stems)}}}"
    elif document.get("raw_bibliography_block"):
        bibliography_block = document["raw_bibliography_block"].strip()

    pieces: list[str] = [
        "% Version normalized for the Nature-family optics skill.",
        render_conversion_comments(source_path, document, warnings),
        "",
        docclass_line,
        "",
        *merged_package_lines,
        "",
        r"\raggedbottom",
        "",
    ]

    if document.get("preamble_blocks"):
        pieces.extend(document["preamble_blocks"])
        pieces.append("")

    pieces.extend(
        [
            r"\begin{document}",
            "",
            rf"\title[{escape_title_argument(short_title)}]{{{escape_title_argument(document['title'])}}}",
            "",
            *build_author_block(
                document.get("authors", []),
                document.get("emails", [corresponding_email])[0] if document.get("emails") else corresponding_email,
                default_affiliation,
            ),
            "",
            rf"\abstract{{{abstract_text.strip()}}}",
            "",
        ]
    )

    if keywords:
        pieces.extend(
            [
                rf"\keywords{{{', '.join(escape_latex_non_math(item) for item in keywords)}}}",
                "",
            ]
        )

    pieces.extend(
        [
            r"\maketitle",
            "",
            sections_block,
            "",
            backmatter_block,
            "",
        ]
    )

    if bibliography_block:
        pieces.extend([bibliography_block, ""])

    pieces.append(r"\end{document}")
    return clean_blank_lines("\n".join(piece for piece in pieces if piece is not None)) + "\n"


def run_compile_check(manuscript_path: Path) -> dict[str, Any]:
    compile_script = project_root() / "codes" / "compile_latex_manuscript.py"
    result = subprocess.run(
        [sys.executable, str(compile_script), "--manuscript", str(manuscript_path)],
        cwd=project_root(),
        capture_output=True,
        text=True,
    )
    payload: dict[str, Any] = {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
    }
    try:
        payload["report"] = json.loads(result.stdout)
    except json.JSONDecodeError:
        payload["stdout_tail"] = result.stdout.splitlines()[-80:]
        payload["stderr_tail"] = result.stderr.splitlines()[-80:]
    return payload


def main() -> int:
    args = parse_args()
    input_path = args.input.resolve()
    if not input_path.exists():
        raise SystemExit(f"Input manuscript not found: {input_path}")

    profile = json.loads(args.profile.resolve().read_text(encoding="utf-8"))
    output_dir = args.output_dir.resolve() if args.output_dir else default_output_dir_for_target(input_path, profile)
    if output_dir.exists():
        if not args.overwrite:
            raise SystemExit(f"Output directory already exists: {output_dir}. Use --overwrite to replace it.")
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    input_format = detect_input_format(input_path, args.input_format)
    template_path = resolve_target_template_path(profile, args.template)
    ensure_template_exists(template_path)
    document = parse_source_document(input_path, input_format)
    source_dir = Path(document["source_dir"])

    copied_sections: list[dict[str, Any]] = []
    copied_assets: list[dict[str, str]] = []
    warnings = list(document.get("warnings", []))

    for section in document["sections"]:
        normalized_content = sanitize_latex_fragment(section["content_latex"])
        updated_content, asset_records, asset_warnings = copy_graphics_assets(
            normalized_content,
            source_dir,
            output_dir,
        )
        copied_sections.append({**section, "content_latex": updated_content})
        copied_assets.extend(asset_records)
        warnings.extend(asset_warnings)
    document["sections"] = copied_sections

    copied_backmatter = {}
    for key, content in document.get("backmatter", {}).items():
        normalized_content = sanitize_latex_fragment(content)
        updated_content, asset_records, asset_warnings = copy_graphics_assets(
            normalized_content,
            source_dir,
            output_dir,
        )
        copied_backmatter[key] = updated_content
        copied_assets.extend(asset_records)
        warnings.extend(asset_warnings)
    if copied_backmatter:
        document["backmatter"] = copied_backmatter

    bibliography_stems, copied_bibliography, bibliography_warnings = copy_bibliography_files(
        document.get("bibliography_entries", []),
        source_dir,
        output_dir,
    )
    warnings.extend(bibliography_warnings)
    template_runtime_files = copy_template_runtime_files(template_path, output_dir)

    main_tex = build_main_tex(
        source_path=input_path,
        document=document,
        profile=profile,
        template_path=template_path,
        corresponding_email=args.corresponding_email,
        default_affiliation=args.default_affiliation,
        warnings=warnings,
        bibliography_stems=bibliography_stems,
    )
    main_tex_path = output_dir / "main.tex"
    write_text(main_tex_path, main_tex)

    compile_report = None
    if args.compile_check:
        compile_report = run_compile_check(main_tex_path)
        if not compile_report.get("ok", False):
            warnings.append("compile-check-failed")

    report = {
        "source_path": relative_display_path(input_path),
        "source_format": input_format,
        "profile_name": profile.get("profile_name"),
        "template_path": relative_display_path(template_path),
        "output_dir": relative_display_path(output_dir),
        "main_tex_path": relative_display_path(main_tex_path),
        "title": document["title"],
        "author_count": len(document.get("authors", [])),
        "section_count": len(document["sections"]),
        "bibliography_mode": "copied_bib_files" if bibliography_stems else ("raw_bibliography_block" if document.get("raw_bibliography_block") else "none"),
        "copied_assets": copied_assets,
        "copied_bibliography_files": copied_bibliography,
        "copied_template_runtime_files": template_runtime_files,
        "warnings": warnings,
        "compile_check": compile_report,
    }

    report_path = args.json_output.resolve() if args.json_output else output_dir / "conversion_report.json"
    write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not args.compile_check or (compile_report and compile_report.get("ok", False)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
