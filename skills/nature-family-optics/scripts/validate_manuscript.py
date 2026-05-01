#!/usr/bin/env python3
"""First-pass validator for Nature-family optics LaTeX manuscripts."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import re
import subprocess
from pathlib import Path
import sys
from typing import Any


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Validate a LaTeX manuscript against the Nature-family optics profile.")
    parser.add_argument("--manuscript", type=Path, required=True, help="Path to the main LaTeX manuscript.")
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / "configs" / "style_profiles" / "nature_family_optics.json",
        help="Path to the executable style profile JSON.",
    )
    parser.add_argument(
        "--output-json",
        "--json-output",
        dest="output_json",
        type=Path,
        default=None,
        help="Optional path to a JSON report.",
    )
    parser.add_argument(
        "--skip-compile-check",
        action="store_true",
        help="Skip the LaTeX compilation check even if the active profile enables it by default.",
    )
    parser.add_argument(
        "--compile-output-dir",
        type=Path,
        default=None,
        help="Optional output directory used for the LaTeX compilation check.",
    )
    parser.add_argument(
        "--compile-script",
        type=Path,
        default=root / "codes" / "compile_latex_manuscript.py",
        help="Path to the LaTeX compilation helper script.",
    )
    return parser.parse_args()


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
        lines.append(line[:cut_at] if cut_at is not None else line)
    return "\n".join(lines)


def strip_verbatim_like_content(text: str) -> str:
    cleaned = re.sub(r"\\(?:verb|lstinline)\*?(.)[\s\S]*?\1", " ", text)
    for env_name in ("verbatim", "Verbatim", "lstlisting", "minted"):
        cleaned = re.sub(rf"\\begin\{{{env_name}\}}.*?\\end\{{{env_name}\}}", " ", cleaned, flags=re.DOTALL)
    return cleaned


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


def split_comma_separated_items(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def extract_citation_keys(text: str) -> list[str]:
    keys: list[str] = []
    for raw in extract_command_arguments(text, r"cite[A-Za-z*@]*|nocite"):
        keys.extend(split_comma_separated_items(raw))
    return keys


def extract_label_names(text: str) -> list[str]:
    return extract_command_arguments(text, "label")


def extract_reference_targets(text: str) -> list[str]:
    targets: list[str] = []
    for raw in extract_command_arguments(text, r"ref|autoref|cref|Cref|eqref|pageref|nameref|vref|Vref"):
        targets.extend(split_comma_separated_items(raw))
    return targets


def parse_bibtex_keys(text: str) -> set[str]:
    return {match.group(1).strip() for match in re.finditer(r"@\w+\s*\{\s*([^,\s]+)", text, re.IGNORECASE)}


def resolve_bibliography_path(manuscript_path: Path, raw_entry: str) -> Path | None:
    cleaned = raw_entry.strip().strip("{}")
    if not cleaned:
        return None

    entry = Path(cleaned)
    candidates: list[Path] = [entry] if entry.suffix else [entry.with_suffix(".bib"), entry]
    for candidate in candidates:
        resolved = candidate if candidate.is_absolute() else (manuscript_path.parent / candidate)
        if resolved.exists():
            return resolved.resolve()

    for candidate in candidates:
        matches = sorted(project_root().rglob(candidate.name))
        if matches:
            return matches[0].resolve()
    return None


def load_bibliography_keys(manuscript_path: Path, manuscript_text: str) -> tuple[set[str], list[str], list[str]]:
    keys: set[str] = set()
    resources: list[str] = []
    missing_resources: list[str] = []

    for raw in extract_command_arguments(manuscript_text, r"bibliography|addbibresource|addglobalbib|addsectionbib|putbib"):
        for entry in split_comma_separated_items(raw):
            path = resolve_bibliography_path(manuscript_path, entry)
            if path is None:
                missing_resources.append(entry)
                continue
            resources.append(str(path))
            keys.update(parse_bibtex_keys(read_text(path)))

    keys.update(extract_command_arguments(manuscript_text, "bibitem"))
    return keys, sorted(set(resources)), sorted(set(missing_resources))


def extract_environment_content(text: str, env_name: str) -> str | None:
    match = re.search(
        rf"\\begin\{{{re.escape(env_name)}\}}(.*?)\\end\{{{re.escape(env_name)}\}}",
        text,
        re.DOTALL,
    )
    if not match:
        return None
    return match.group(1).strip()


def extract_abstract(text: str) -> str | None:
    abstract = extract_environment_content(text, "abstract")
    if abstract:
        return abstract
    abstract = extract_first_command_arg(text, "abstract")
    if abstract:
        return abstract
    paragraph_match = re.search(
        r"\\paragraph\*?\{Abstract:?\}(.*?)(?=\\section\*?\{|\\subsection\*?\{|\\paragraph\*?\{|\\end\{document\}|$)",
        text,
        re.DOTALL,
    )
    if paragraph_match:
        return paragraph_match.group(1).strip()
    return None


def simplify_latex_text(text: str) -> str:
    simplified = text
    simplified = re.sub(r"\\cite\w*\*?(?:\[[^\]]*\])?(?:\[[^\]]*\])?\{([^}]+)\}", r"[CITATION:\1]", simplified)
    simplified = re.sub(r"\\(?:ref|autoref|cref|Cref)\{([^}]+)\}", r"[REF:\1]", simplified)
    simplified = re.sub(r"\\begin\{[^}]+\}", " ", simplified)
    simplified = re.sub(r"\\end\{[^}]+\}", " ", simplified)
    simplified = simplified.replace("~", " ")
    simplified = simplified.replace("\\\\", "\n")
    simplified = re.sub(r"\\[A-Za-z@]+[*]?(?:\[[^\]]*\])?(?:\{([^{}]*)\})?", lambda m: m.group(1) or " ", simplified)
    simplified = re.sub(r"\$([^$]+)\$", r" \1 ", simplified)
    simplified = simplified.replace("{", " ").replace("}", " ")
    simplified = re.sub(r"\s+", " ", simplified)
    return simplified.strip()


def extract_section_markers(text: str) -> list[dict[str, Any]]:
    markers: list[dict[str, Any]] = []
    pattern = re.compile(r"\\(section|subsection|subsubsection)(\*?)(?=\s|\[|\{)")
    for match in pattern.finditer(text):
        index = skip_optional_args(text, match.end())
        group = read_balanced(text, index, "{", "}")
        if group is None:
            continue
        heading, next_index = group
        markers.append(
            {
                "command": match.group(1),
                "heading_latex": heading.strip(),
                "heading_text": simplify_latex_text(heading.strip()),
                "start": match.start(),
                "content_start": next_index,
            }
        )
    return markers


def extract_sections(text: str) -> list[dict[str, Any]]:
    markers = extract_section_markers(text)
    sections: list[dict[str, Any]] = []
    for index, marker in enumerate(markers):
        end = markers[index + 1]["start"] if index + 1 < len(markers) else len(text)
        sections.append(
            {
                "heading_text": marker["heading_text"],
                "content_latex": text[marker["content_start"]:end].strip(),
            }
        )
    return sections


def extract_figure_blocks(text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    pattern = re.compile(r"\\begin\{figure\*?\}(.*?)\\end\{figure\*?\}", re.DOTALL)
    for index, match in enumerate(pattern.finditer(text), start=1):
        figure_text = match.group(1)
        caption_match = re.search(r"\\caption\b", figure_text)
        caption_text = ""
        if caption_match:
            caption_index = skip_optional_args(figure_text, caption_match.end())
            group = read_balanced(figure_text, caption_index, "{", "}")
            if group is not None:
                caption_text = simplify_latex_text(group[0])
        blocks.append(
            {
                "figure_number": index,
                "caption_text": caption_text,
                "caption_word_count": len(caption_text.split()) if caption_text else 0,
                "includegraphics_count": len(re.findall(r"\\includegraphics\b", figure_text)),
                "label_names": extract_command_arguments(figure_text, "label"),
            }
        )
    return blocks


def section_index(sections: list[dict[str, Any]], predicate) -> int | None:
    for index, section in enumerate(sections):
        if predicate(section["heading_text"]):
            return index
    return None


def has_statistics_definition(text: str) -> bool:
    patterns = [
        r"\bmean\b",
        r"\bmedian\b",
        r"\bstandard deviation\b",
        r"\bstandard error\b",
        r"\bs\.d\.\b",
        r"\bs\.e\.m\.\b",
        r"\bn\s*=",
        r"\bP\s*[<=>]",
    ]
    lowered = text.casefold()
    return any(re.search(pattern, lowered, re.IGNORECASE) for pattern in patterns)


def find_bracketed_numeric_citations(text: str) -> list[str]:
    return re.findall(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]", text)


def find_unit_spacing_issues(text: str) -> list[str]:
    unit_pattern = re.compile(
        r"\b\d+(?:\.\d+)?(?:nm|um|µm|μm|mm|cm|km|ns|ps|fs|ms|s|min|h|Hz|kHz|MHz|GHz|THz|eV|meV|keV|W|mW|uW|µW|nW|V|mV|A|mA|K)\b"
    )
    return [match.group(0) for match in unit_pattern.finditer(text)]


def extract_axis_labels(text: str) -> list[str]:
    labels: list[str] = []
    for pattern in (r"\bxlabel\s*=\s*\{([^}]+)\}", r"\bylabel\s*=\s*\{([^}]+)\}"):
        for match in re.finditer(pattern, text):
            labels.append(simplify_latex_text(match.group(1)))
    return labels


def extract_brief_title_fragment(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return ""
    boundaries = [index for index in (stripped.find("."), stripped.find(":"), stripped.find(";")) if index != -1]
    if not boundaries:
        return stripped
    return stripped[: min(boundaries)].strip()


def extract_panel_markers(text: str) -> list[str]:
    markers: list[str] = []
    for match in re.finditer(r"(?<!\w)\(([a-z])\)(?=\s)", text):
        markers.append(match.group(1))
    for match in re.finditer(r"(?<!\w)([a-z])(?=[,:]\s)", text):
        markers.append(match.group(1))
    return sorted(set(markers))


def legend_mentions_methods_detail(text: str) -> bool:
    lowered = text.casefold()
    patterns = [
        r"\bwas measured using\b",
        r"\bwere measured using\b",
        r"\bwas fabricated\b",
        r"\bwere fabricated\b",
        r"\bwas grown\b",
        r"\bwere grown\b",
        r"\bprepared by\b",
        r"\bdeposited by\b",
        r"\bspin[- ]coated\b",
        r"\bannealed\b",
        r"\betched\b",
    ]
    return any(re.search(pattern, lowered) for pattern in patterns)


def count_words(text: str) -> int:
    return len(text.split())


def count_methods_subheadings(content_latex: str) -> int:
    return len(re.findall(r"\\(?:subsection|subsubsection|paragraph)\*?\{", content_latex))


def make_issue(level: str, check_id: str, message: str) -> dict[str, str]:
    return {"level": level, "check_id": check_id, "message": message}


def run_compile_check(manuscript_path: Path, compile_script: Path, output_dir: Path | None) -> dict[str, Any]:
    command = [sys.executable, str(compile_script.resolve()), "--manuscript", str(manuscript_path)]
    if output_dir is not None:
        command.extend(["--output-dir", str(output_dir.resolve())])

    result = subprocess.run(command, cwd=project_root(), capture_output=True, text=True)
    stdout = result.stdout.strip()
    if not stdout:
        raise RuntimeError("Compile helper did not emit a JSON report.")
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Compile helper emitted invalid JSON: {exc}") from exc


def main() -> int:
    args = parse_args()
    profile = json.loads(args.profile.resolve().read_text(encoding="utf-8"))
    manuscript_path = args.manuscript.resolve()
    manuscript_text = strip_verbatim_like_content(strip_comments(read_text(manuscript_path)))
    simplified_text = simplify_latex_text(manuscript_text)

    issues: list[dict[str, str]] = []

    title = simplify_latex_text(extract_first_command_arg(manuscript_text, "title") or "")
    abstract_latex = extract_abstract(manuscript_text) or ""
    abstract_text = simplify_latex_text(abstract_latex)
    sections = extract_sections(manuscript_text)
    figure_blocks = extract_figure_blocks(manuscript_text)
    figure_legend_word_counts = [block["caption_word_count"] for block in figure_blocks]
    figure_legend_texts = [block["caption_text"] for block in figure_blocks]
    citation_keys = extract_citation_keys(manuscript_text)
    bibliography_keys, bibliography_resources, missing_bibliography_resources = load_bibliography_keys(manuscript_path, manuscript_text)
    label_names = extract_label_names(manuscript_text)
    reference_targets = extract_reference_targets(manuscript_text)

    title_characters = len(title)
    title_limit = profile["title_rules"]["normative"]["soft_character_ceiling"]
    if title and title_characters > title_limit:
        issues.append(make_issue("error", "title_length", f"Title length {title_characters} exceeds soft ceiling {title_limit}."))
    if title and re.search(r"\d", title):
        issues.append(make_issue("warning", "title_token_hygiene", "Title contains numbers."))
    if title and re.search(r"\b[A-Z]{2,}\b", title):
        issues.append(make_issue("warning", "title_token_hygiene", "Title contains acronyms or all-caps abbreviations."))
    if title and re.search(r"[,:;!?()\\[\\]/]", title):
        issues.append(make_issue("warning", "title_token_hygiene", "Title contains punctuation that Nature-family titles usually avoid."))

    abstract_words = len(abstract_text.split())
    abstract_limit = profile["abstract_rules"]["normative"]["ideal_word_ceiling"]
    if abstract_text and abstract_words > abstract_limit:
        issues.append(make_issue("error", "summary_word_budget", f"Summary paragraph has {abstract_words} words, above {abstract_limit}."))
    if abstract_text and re.search(r"\d", abstract_text):
        issues.append(make_issue("warning", "summary_token_hygiene", "Summary paragraph contains numbers."))
    if abstract_text and re.search(r"\b[A-Z]{2,}\b", abstract_text):
        issues.append(make_issue("warning", "summary_token_hygiene", "Summary paragraph contains acronyms or all-caps abbreviations."))
    if "[CITATION:" in abstract_text:
        issues.append(make_issue("error", "summary_structure", "Summary paragraph contains citations."))

    uses_input_include = bool(re.search(r"\\(?:input|include|includeonly)\{", manuscript_text))
    if uses_input_include:
        issues.append(make_issue("error", "no_input_include_in_final_submission", "Manuscript uses \\input or \\include."))
        issues.append(make_issue("error", "single_tex_submission", "Manuscript uses multi-file text packaging."))

    label_counter = Counter(label_names)
    duplicate_labels = sorted(label for label, count in label_counter.items() if count > 1)
    if duplicate_labels:
        issues.append(make_issue("error", "duplicate_label", f"Duplicate LaTeX labels were detected: {', '.join(duplicate_labels[:5])}."))

    unresolved_targets = sorted({target for target in reference_targets if target not in set(label_names)})
    if unresolved_targets:
        issues.append(
            make_issue(
                "error",
                "unresolved_cross_reference",
                f"Cross-reference targets were used but not defined: {', '.join(unresolved_targets[:5])}.",
            )
        )

    placeholder_citations = sorted(
        {
            key
            for key in citation_keys
            if "todo" in key.casefold() or "tbd" in key.casefold() or "xxx" in key.casefold() or "??" in key
        }
    )
    if placeholder_citations:
        issues.append(
            make_issue(
                "error",
                "placeholder_citation_key",
                f"Placeholder citation keys were detected: {', '.join(placeholder_citations[:5])}.",
            )
        )

    if missing_bibliography_resources:
        issues.append(
            make_issue(
                "warning",
                "bibliography_resource_missing",
                f"Declared bibliography resources were not found locally: {', '.join(missing_bibliography_resources[:5])}.",
            )
        )

    if citation_keys and not bibliography_keys:
        issues.append(
            make_issue(
                "warning",
                "bibliography_resolution_skipped",
                "Citation commands were detected, but no local .bib resources or \\bibitem entries were available for key resolution.",
            )
        )
    elif bibliography_keys:
        unresolved_citation_keys = sorted({key for key in citation_keys if key not in bibliography_keys})
        if unresolved_citation_keys:
            issues.append(
                make_issue(
                    "error",
                    "unresolved_bibliography_key",
                    f"Citation keys were used but not found in the local bibliography resources: {', '.join(unresolved_citation_keys[:5])}.",
                )
            )

    reference_soft_max = profile["reference_rules"]["normative"]["main_text_reference_soft_max"]
    unique_citation_count = len(set(citation_keys))
    if unique_citation_count > reference_soft_max:
        issues.append(
            make_issue(
                "warning",
                "reference_budget",
                f"Detected {unique_citation_count} unique citation keys, above the Nature-family soft main-text ceiling of {reference_soft_max}.",
            )
        )

    subheading_limit = profile["section_order_rules"]["subheading_max_characters"]
    for section in sections:
        heading = section["heading_text"]
        if len(heading) > subheading_limit:
            issues.append(make_issue("warning", "subheading_length", f"Subheading '{heading}' exceeds {subheading_limit} characters."))

    methods_index = section_index(sections, lambda heading: heading.casefold() == "methods")
    figure_legends_index = section_index(
        sections,
        lambda heading: "figure legend" in heading.casefold() or heading.casefold() == "figure legends",
    )
    data_availability_index = section_index(sections, lambda heading: heading.casefold() == "data availability")
    code_availability_index = section_index(sections, lambda heading: heading.casefold() == "code availability")
    extended_data_index = section_index(sections, lambda heading: "extended data" in heading.casefold())
    if methods_index is not None and figure_legends_index is not None and methods_index < figure_legends_index:
        issues.append(make_issue("error", "methods_position", "Methods appears before figure legends."))
    if methods_index is not None and data_availability_index is not None and data_availability_index < methods_index:
        issues.append(make_issue("warning", "data_availability_position", "Data availability appears before Methods."))
    if methods_index is not None and code_availability_index is not None and code_availability_index < methods_index:
        issues.append(make_issue("warning", "code_availability_position", "Code availability appears before Methods."))
    if data_availability_index is not None and code_availability_index is not None and code_availability_index < data_availability_index:
        issues.append(make_issue("warning", "availability_statement_order", "Code availability appears before Data availability."))
    if extended_data_index is not None and data_availability_index is not None and data_availability_index > extended_data_index:
        issues.append(make_issue("warning", "data_availability_position", "Data availability appears after Extended Data content."))
    if extended_data_index is not None and code_availability_index is not None and code_availability_index > extended_data_index:
        issues.append(make_issue("warning", "code_availability_position", "Code availability appears after Extended Data content."))

    legend_limit = profile["figure_legend_rules"]["normative"]["word_ceiling"]
    for index, block in enumerate(figure_blocks, start=1):
        count = block["caption_word_count"]
        legend_text = block["caption_text"]
        if not legend_text:
            issues.append(make_issue("error", "figure_legend_missing", f"Figure {index} does not contain a caption/legend."))
            continue
        if count > legend_limit:
            issues.append(make_issue("error", "figure_legend_word_budget", f"Figure legend {index} has {count} words, above {legend_limit}."))
        title_fragment = extract_brief_title_fragment(legend_text)
        title_word_count = count_words(title_fragment)
        if not title_fragment:
            issues.append(make_issue("warning", "figure_legend_brief_title", f"Figure legend {index} does not begin with an identifiable whole-figure title fragment."))
        elif title_word_count > 18:
            issues.append(
                make_issue(
                    "warning",
                    "figure_legend_brief_title",
                    f"Figure legend {index} begins with an overlong title fragment ({title_word_count} words).",
                )
            )
        if re.match(r"^\(?[a-z]\)|^[a-z][,:]", title_fragment.casefold()):
            issues.append(make_issue("warning", "figure_legend_brief_title", f"Figure legend {index} appears to begin directly with a panel marker instead of a whole-figure title."))
        panel_markers = extract_panel_markers(legend_text)
        if block["includegraphics_count"] > 1 and len(panel_markers) < 2:
            issues.append(
                make_issue(
                    "warning",
                    "figure_legend_panel_walkthrough",
                    f"Figure legend {index} appears to describe a multi-panel figure without explicit panel markers.",
                )
            )
        if ("error bar" in legend_text.casefold() or "error bars" in legend_text.casefold()) and not has_statistics_definition(legend_text):
            issues.append(make_issue("warning", "figure_legend_statistics_defined", f"Figure legend {index} mentions error bars but does not define statistics."))
        if methods_index is not None and legend_mentions_methods_detail(legend_text):
            issues.append(make_issue("warning", "figure_legend_methods_detail", f"Figure legend {index} may contain method-heavy procedural detail even though a Methods section is present."))

    methods_sections = [section for section in sections if section["heading_text"].casefold() == "methods"]
    for section in methods_sections:
        content = section["content_latex"]
        content_word_count = count_words(simplify_latex_text(content))
        if re.search(r"\\begin\{figure\*?\}", content):
            issues.append(make_issue("error", "methods_no_display_items", "Methods section contains a figure environment."))
        if re.search(r"\\begin\{table\*?\}", content):
            issues.append(make_issue("error", "methods_no_display_items", "Methods section contains a table environment."))
        methods_limit = profile["methods_rules"]["normative"]["soft_word_ceiling"]
        if content_word_count > methods_limit:
            issues.append(
                make_issue(
                    "warning",
                    "methods_word_budget",
                    f"Methods section has {content_word_count} words, above the soft ceiling of {methods_limit}.",
                )
            )
        if content_word_count > 250 and count_methods_subheadings(content) == 0:
            issues.append(make_issue("warning", "methods_subheading_structure", "Methods section is long but does not appear to use short bold subheadings."))

    data_availability_present = bool(re.search(r"data availability", simplified_text, re.IGNORECASE))
    code_availability_present = bool(re.search(r"code availability", simplified_text, re.IGNORECASE))
    if profile["methods_rules"]["normative"].get("include_separate_data_and_code_availability_statements", False):
        if not data_availability_present:
            issues.append(make_issue("warning", "data_availability_statement", "No Data availability statement was detected."))
        if not code_availability_present:
            issues.append(make_issue("warning", "code_availability_statement", "No Code availability statement was detected."))

    bracketed_numeric_citations = find_bracketed_numeric_citations(manuscript_text)
    if bracketed_numeric_citations:
        issues.append(make_issue("warning", "reference_superscript_style", "Bracketed numeric citations were detected instead of superscript-style citations."))
    if re.search(r"\\citep\b|\\citet\b|\\citealt\b|\\citeauthor\b", manuscript_text):
        issues.append(make_issue("warning", "reference_superscript_style", "Natbib-style citation commands were detected; check superscript formatting."))
    if bracketed_numeric_citations and len({token for token in bracketed_numeric_citations}) != len(bracketed_numeric_citations):
        issues.append(make_issue("warning", "reference_sequential_numbering", "Bracketed citations do not appear to follow a strictly sequential pattern."))

    unit_spacing_issues = find_unit_spacing_issues(simplified_text)
    if unit_spacing_issues:
        examples = ", ".join(sorted(set(unit_spacing_issues))[:5])
        issues.append(make_issue("warning", "units_with_space", f"Detected number-unit tokens without an obvious space: {examples}."))

    axis_labels = extract_axis_labels(manuscript_text)
    for label in axis_labels:
        if label.endswith(".") or re.fullmatch(r"[A-Z0-9 /()\-]+", label):
            issues.append(make_issue("warning", "figure_axis_label_style", f"Axis label '{label}' may not follow Nature-style capitalization/punctuation."))

    for phrase in profile.get("banned_lexicon", []):
        if phrase.casefold() in simplified_text.casefold():
            issues.append(make_issue("warning", "banned_lexicon_scan", f"Detected banned or discouraged phrase: '{phrase}'."))

    compile_default_enabled = profile.get("validation_defaults", {}).get("compile_check_enabled", False)
    compile_report: dict[str, Any] | None = None
    if compile_default_enabled and not args.skip_compile_check:
        compile_script = args.compile_script.resolve()
        if not compile_script.exists():
            issues.append(make_issue("error", "latex_compile_success", f"Compile check is enabled, but the helper script was not found: {compile_script}."))
        else:
            try:
                compile_report = run_compile_check(manuscript_path, compile_script, args.compile_output_dir)
            except RuntimeError as exc:
                issues.append(make_issue("error", "latex_compile_success", f"LaTeX compilation check could not be completed: {exc}"))
            else:
                if not compile_report.get("ok", False):
                    log_path = compile_report.get("log_path") or compile_report.get("output_dir") or "the compile output directory"
                    issues.append(make_issue("error", "latex_compile_success", f"LaTeX compilation failed. Inspect {log_path} for details."))

    report = {
        "profile_name": profile["profile_name"],
        "manuscript": str(manuscript_path),
        "ok": not any(issue["level"] == "error" for issue in issues),
        "issues": issues,
        "stats": {
            "title_character_count": title_characters,
            "abstract_word_count": abstract_words,
            "section_count": len(sections),
            "figure_legend_word_counts": figure_legend_word_counts,
            "methods_section_count": len(methods_sections),
            "max_methods_word_count": max((count_words(simplify_latex_text(section["content_latex"])) for section in methods_sections), default=0),
            "citation_key_count": len(citation_keys),
            "unique_citation_key_count": unique_citation_count,
            "bibliography_resource_count": len(bibliography_resources),
            "defined_label_count": len(set(label_names)),
            "reference_target_count": len(reference_targets),
            "compile_check_enabled": compile_default_enabled and not args.skip_compile_check,
            "compile_ok": compile_report.get("ok") if compile_report else None,
            "compile_output_dir": compile_report.get("output_dir") if compile_report else None,
            "compile_pdf_path": compile_report.get("pdf_path") if compile_report else None,
            "compile_warning_count": (compile_report or {}).get("log_summary", {}).get("latex_warning_count"),
        },
    }
    if compile_report is not None:
        report["compile_summary"] = {
            "ok": compile_report.get("ok"),
            "returncode": compile_report.get("returncode"),
            "output_dir": compile_report.get("output_dir"),
            "pdf_path": compile_report.get("pdf_path"),
            "log_path": compile_report.get("log_path"),
            "log_summary": compile_report.get("log_summary", {}),
        }
        if not compile_report.get("ok", False):
            report["compile_report"] = compile_report

    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output_json:
        args.output_json.resolve().write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
