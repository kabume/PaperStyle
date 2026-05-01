#!/usr/bin/env python3
"""Build a reusable manuscript_pack from a section corpus document.

This script materializes the input contract described in section 8.9 of the
project plan. The result is intentionally generic so the same workflow can be
reused for different publishers, journal families, domains, or authors by
swapping the source corpus document and the active style profile.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any

from target_layout import manuscript_packs_root, section_corpus_root


DEFAULT_SAMPLE_DOCUMENT = str(section_corpus_root() / "documents" / "01_2602.17540.json")
DEFAULT_SAMPLE_OUTPUT = str(manuscript_packs_root() / "nature_family_optics_sample")


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Build a reusable manuscript pack from a section corpus document.")
    parser.add_argument(
        "--document",
        type=Path,
        default=root / DEFAULT_SAMPLE_DOCUMENT,
        help="Path to a section-corpus document JSON.",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / "configs" / "style_profiles" / "nature_family_optics.json",
        help="Path to the active style profile JSON.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=root / DEFAULT_SAMPLE_OUTPUT,
        help="Directory where the manuscript pack will be written.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def path_for_manifest(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    return (project_root() / path).resolve()


def sentence_split(text: str) -> list[str]:
    simplified = re.sub(r"\s+", " ", text.strip())
    if not simplified:
        return []
    parts = re.split(r"(?<=[.!?])\s+", simplified)
    return [part.strip() for part in parts if part.strip()]


def clean_claim_sentence(text: str) -> str:
    cleaned = re.sub(r"\[CITATION:[^\]]+\]", "", text)
    cleaned = re.sub(r"\[REF:[^\]]+\]", "", cleaned)
    cleaned = cleaned.replace("{", "").replace("}", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned.rstrip("$").strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    return cleaned


def claim_score(sentence: str) -> int:
    cleaned = clean_claim_sentence(sentence)
    lowered = f" {cleaned.casefold()} "

    score = 0
    strong_patterns = (
        " here we ",
        " we show ",
        " we demonstrate ",
        " we report ",
        " we find ",
        " we observe ",
        " we reveal ",
        " we present ",
        " we derive ",
        " we estimate ",
        " we predict ",
        " we identify ",
        " we achieve ",
        " we enable ",
    )
    moderate_patterns = (
        " this work ",
        " in this work ",
        " our results ",
        " our findings ",
        " we ",
    )
    if any(pattern in lowered for pattern in strong_patterns):
        score += 8
    if any(pattern in lowered for pattern in moderate_patterns):
        score += 3
    if re.search(r"\b(milestone|demonstrates?|reveals?|supports?|indicates?)\b", cleaned, re.IGNORECASE):
        score += 2
    if len(cleaned) >= 60:
        score += 1
    if len(cleaned) > 220:
        score -= 2
    if any(token in sentence for token in ("\\", "$", "_")):
        score -= 3
    if "[CITATION:" in sentence or "[REF:" in sentence:
        score -= 2
    return score


def choose_claim_sentence(sentences: list[str]) -> tuple[str, int]:
    if not sentences:
        return "", -1

    ranked = sorted(
        (
            (claim_score(sentence), index, clean_claim_sentence(sentence))
            for index, sentence in enumerate(sentences)
        ),
        key=lambda item: (item[0], -item[1]),
        reverse=True,
    )
    best_score, best_index, best_sentence = ranked[0]
    if best_score <= 0:
        fallback_index = len(sentences) - 1
        return clean_claim_sentence(sentences[fallback_index]), fallback_index
    return best_sentence, best_index


def choose_body_claim(sections: list[dict[str, Any]]) -> tuple[str, dict[str, Any] | None]:
    high_value_markers = (
        " here we show ",
        " we show ",
        " we demonstrate ",
        " we report ",
        " we find ",
        " we observe ",
        " we reveal ",
        " we measure ",
        " we achieve ",
        " these data show ",
        " our results show ",
    )

    preferred: list[tuple[int, str, dict[str, Any]]] = []
    for section in reversed(sections):
        for sentence in sentence_split(section.get("content_text", "")):
            cleaned = clean_claim_sentence(sentence)
            lowered = f" {cleaned.casefold()} "
            if any(marker in lowered for marker in high_value_markers) and not any(
                token in cleaned for token in ("\\", "$", "_", "[CITATION:", "[REF:")
            ):
                preferred.append(
                    (
                        claim_score(cleaned) + 6,
                        cleaned,
                        {
                            "section_id": section.get("section_id"),
                            "heading": section.get("heading_text"),
                        },
                    )
                )

    if preferred:
        preferred.sort(key=lambda item: item[0], reverse=True)
        _, best_sentence, best_section = preferred[0]
        return best_sentence, best_section

    ranked: list[tuple[int, str, dict[str, Any]]] = []
    for section in reversed(sections):
        for sentence in sentence_split(section.get("content_text", "")):
            cleaned = clean_claim_sentence(sentence)
            score = claim_score(sentence)
            lowered = f" {cleaned.casefold()} "
            if any(marker in lowered for marker in (" we derive ", " we predict ", " we estimate ")):
                score -= 4
            if "=" in cleaned or "free parameter" in cleaned.casefold():
                score -= 4
            ranked.append(
                (
                    score,
                    cleaned,
                    {
                        "section_id": section.get("section_id"),
                        "heading": section.get("heading_text"),
                    },
                )
            )

    if not ranked:
        return "", None

    ranked.sort(key=lambda item: item[0], reverse=True)
    best_score, best_sentence, best_section = ranked[0]
    if best_score <= 0:
        last_section = sections[-1] if sections else {}
        fallback_sentences = sentence_split(last_section.get("content_text", "")) if last_section else []
        fallback_sentence = clean_claim_sentence(fallback_sentences[0]) if fallback_sentences else ""
        return fallback_sentence, {
            "section_id": last_section.get("section_id"),
            "heading": last_section.get("heading_text"),
        } if last_section else None
    return best_sentence, best_section


def shorten(text: str, limit: int = 120) -> str:
    compact = re.sub(r"\s+", " ", text.strip())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def figure_filename(index: int) -> str:
    return f"figure_{index:02d}.json"


def build_outline(document: dict[str, Any], profile: dict[str, Any]) -> str:
    content = document["content"]
    paper_metadata = document["paper_metadata"]
    sections = content.get("sections", [])
    figures = content.get("figures", [])

    lines: list[str] = []
    lines.append(f"# {content.get('title_text', paper_metadata.get('title', document['document_id']))}")
    lines.append("")
    lines.append(f"- Source document: `{document['document_id']}`")
    lines.append(f"- Journal: {paper_metadata.get('journal', {}).get('name', 'unknown')}")
    lines.append(f"- ArXiv version: `{paper_metadata.get('arxiv', {}).get('versioned_id', 'unknown')}`")
    lines.append(f"- Active profile: `{profile.get('profile_name', profile.get('target_spec_id', 'unknown'))}`")
    lines.append("")
    lines.append("## Section Outline")
    lines.append("")
    lines.append("| ID | Heading | Words | Figures | Tables | Lead sentence |")
    lines.append("| --- | --- | ---: | ---: | ---: | --- |")
    for section in sections:
        lead_sentence = sentence_split(section.get("content_text", ""))
        lead_preview = shorten(lead_sentence[0] if lead_sentence else "", 110)
        lines.append(
            "| {section_id} | {heading} | {words} | {figures} | {tables} | {lead} |".format(
                section_id=section.get("section_id", ""),
                heading=section.get("heading_text", ""),
                words=section.get("word_count_text", 0),
                figures=len(section.get("figure_refs", [])),
                tables=len(section.get("table_refs", [])),
                lead=lead_preview.replace("|", "\\|"),
            )
        )

    lines.append("")
    lines.append("## Figure Inventory")
    lines.append("")
    if figures:
        lines.append("| Figure | Caption words | Caption preview |")
        lines.append("| --- | ---: | --- |")
        for figure in figures:
            caption_text = figure.get("caption_text", "")
            lines.append(
                "| {label} | {words} | {preview} |".format(
                    label=figure.get("label", ""),
                    words=len(caption_text.split()),
                    preview=shorten(caption_text, 120).replace("|", "\\|"),
                )
            )
    else:
        lines.append("No figure metadata was present in the source document.")

    return "\n".join(lines).rstrip() + "\n"


def build_claims(document: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    content = document["content"]
    sections = content.get("sections", [])
    abstract_sentences = sentence_split(content.get("abstract_text", ""))
    abstract_claim, abstract_index = choose_claim_sentence(abstract_sentences)

    closing_sentence, closing_source_section = choose_body_claim(sections)

    claims: list[dict[str, Any]] = []
    if abstract_claim:
        claims.append(
            {
                "claim_id": "claim_01",
                "role": "abstract_main_claim",
                "text": abstract_claim,
                "source": {
                    "kind": "abstract",
                    "sentence_index": abstract_index,
                },
                "supporting_sections": [
                    section.get("heading_text")
                    for section in sections[: min(3, len(sections))]
                    if section.get("heading_text")
                ],
                "guardrails": [
                    "Keep the claim within the evidence already present in the source document.",
                    "Use it as a summary anchor, not as a blanket rewrite of the whole paper.",
                ],
            }
        )
    if closing_sentence:
        closing_support_sections: list[str] = []
        if closing_source_section and closing_source_section.get("heading"):
            closing_support_sections.append(closing_source_section["heading"])
        claims.append(
            {
                "claim_id": "claim_02",
                "role": "closing_claim",
                "text": closing_sentence,
                "source": {
                    "kind": "section",
                    "section": closing_source_section,
                },
                "supporting_sections": closing_support_sections,
                "guardrails": [
                    "Treat the closing claim as a synthesis cue for drafting and not as a verbatim citation target.",
                    "Do not expand the claim beyond the evidence in the source section.",
                ],
            }
        )

    section_anchors: list[dict[str, Any]] = []
    for section in sections:
        section_sentences = sentence_split(section.get("content_text", ""))
        section_anchors.append(
            {
                "section_id": section.get("section_id"),
                "heading": section.get("heading_text"),
                "lead_sentence": section_sentences[0] if section_sentences else "",
                "word_count": section.get("word_count_text", 0),
                "citation_keys": section.get("citation_keys", []),
                "figure_refs": section.get("figure_refs", []),
                "table_refs": section.get("table_refs", []),
            }
        )

    return {
        "schema_version": "1.0",
        "source_document_id": document.get("document_id"),
        "profile_name": profile.get("profile_name"),
        "claim_generation_policy": "deterministic_first_pass",
        "claims": claims,
        "section_anchors": section_anchors,
        "notes": [
            "Claims are lightweight drafting anchors, not an automatic scientific truth extractor.",
            "Future targets can swap the source document, the profile, or the claim selection heuristic without changing the pack contract.",
        ],
    }


def build_target_profile(
    document: dict[str, Any],
    profile: dict[str, Any],
    profile_path: Path,
    pack_name: str,
) -> dict[str, Any]:
    scope = profile.get("scope", {})
    return {
        "pack_name": pack_name,
        "pack_role": "sample_room_reference",
        "input_contract_version": profile.get("manuscript_pack", {}).get("contract_version", "manuscript_pack_v1"),
        "target_spec_id": profile.get("target_spec_id"),
        "style_profile_name": profile.get("profile_name"),
        "style_profile_path": path_for_manifest(profile_path),
        "active_scope": scope,
        "source_document_id": document.get("document_id"),
        "source_journal": document.get("paper_metadata", {}).get("journal", {}).get("name"),
        "source_topic_filter": document.get("paper_metadata", {}).get("topic_filter", {}),
    }


def find_bibliography_file(source_dir: Path) -> Path:
    candidates = sorted(source_dir.glob("*.bib"))
    if not candidates:
        raise FileNotFoundError(f"No .bib file found in {source_dir}")
    return candidates[0]


def iter_bibtex_entries(text: str) -> list[str]:
    entries: list[str] = []
    index = 0
    while index < len(text):
        at_index = text.find("@", index)
        if at_index == -1:
            break

        brace_index = text.find("{", at_index)
        paren_index = text.find("(", at_index)
        opener_candidates = [item for item in (brace_index, paren_index) if item != -1]
        if not opener_candidates:
            break
        opener_index = min(opener_candidates)
        open_char = text[opener_index]
        close_char = "}" if open_char == "{" else ")"

        depth = 0
        cursor = opener_index
        while cursor < len(text):
            char = text[cursor]
            if char == open_char:
                depth += 1
            elif char == close_char:
                depth -= 1
                if depth == 0:
                    entries.append(text[at_index:cursor + 1].strip())
                    index = cursor + 1
                    break
            cursor += 1
        else:
            entries.append(text[at_index:].strip())
            break
    return entries


def select_bibliography_entries(bib_path: Path, citation_keys: list[str]) -> tuple[str, int]:
    text = bib_path.read_text(encoding="utf-8", errors="ignore")
    entries = iter_bibtex_entries(text)
    if not entries:
        return text, 0

    wanted = set(citation_keys)
    selected: list[str] = []
    matched_count = 0
    for entry in entries:
        type_match = re.match(r"@\s*([A-Za-z]+)\s*[\{\(]", entry)
        entry_type = type_match.group(1).casefold() if type_match else ""
        if entry_type in {"string", "preamble", "comment"}:
            selected.append(entry)
            continue

        key_match = re.match(r"@\s*[A-Za-z]+\s*[\{\(]\s*([^,\s]+)\s*,", entry)
        if key_match and key_match.group(1) in wanted:
            selected.append(entry)
            matched_count += 1

    if matched_count == 0:
        return text, 0
    return "\n\n".join(selected).rstrip() + "\n", matched_count


def main() -> int:
    args = parse_args()
    document = load_json(args.document.resolve())
    profile = load_json(args.profile.resolve())

    output_dir = args.output_dir.resolve()
    pack_name = output_dir.name
    output_dir.mkdir(parents=True, exist_ok=True)

    source_files = document.get("source_files", {})
    source_dir = resolve_repo_path(source_files.get("source_dir", ""))
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

    outline_text = build_outline(document, profile)
    claims = build_claims(document, profile)
    target_profile = build_target_profile(document, profile, args.profile.resolve(), pack_name)

    bibliography_source = find_bibliography_file(source_dir)
    bibliography_output = output_dir / "refs" / "library.bib"
    bibliography_output.parent.mkdir(parents=True, exist_ok=True)
    citation_keys = document.get("content", {}).get("citation_keys_all", [])
    bibliography_text, bibliography_entry_count = select_bibliography_entries(bibliography_source, citation_keys)
    if bibliography_entry_count == 0:
        shutil.copy2(bibliography_source, bibliography_output)
        bibliography_mode = "copied_full_bibliography"
    else:
        write_text(bibliography_output, bibliography_text)
        bibliography_mode = f"selected_{bibliography_entry_count}_entries"

    figures = document.get("content", {}).get("figures", [])
    figure_files: list[str] = []
    for index, figure in enumerate(figures, start=1):
        figure_payload = {
            "schema_version": "1.0",
            "figure_id": f"figure_{index:02d}",
            "index": figure.get("index", index),
            "label": figure.get("label"),
            "caption_text": figure.get("caption_text", ""),
            "caption_word_count": len(figure.get("caption_text", "").split()),
            "source_sha256": figure.get("content_sha256"),
            "source_document_id": document.get("document_id"),
            "source_journal": document.get("paper_metadata", {}).get("journal", {}).get("name"),
            "guardrails": [
                "Treat the caption as the minimum usable metadata for downstream writing and validation.",
                "Do not widen the caption scope beyond the content already present in the source figure legend.",
            ],
        }
        relative_path = Path("figures") / figure_filename(index)
        figure_files.append(str(relative_path))
        write_json(output_dir / relative_path, figure_payload)

    manifest = {
        "schema_version": "1.0",
        "contract_name": "manuscript_pack",
        "pack_name": pack_name,
        "source_document_id": document.get("document_id"),
        "source_document_path": path_for_manifest(args.document.resolve()),
        "source_bibliography_path": path_for_manifest(bibliography_source),
        "style_profile_path": path_for_manifest(args.profile.resolve()),
        "style_profile_name": profile.get("profile_name"),
        "target_spec_id": profile.get("target_spec_id"),
        "files": {
            "outline": "outline.md",
            "claims": "claims.json",
            "target_profile": "target_profile.json",
            "bibliography": "refs/library.bib",
            "figures": figure_files,
        },
        "stats": {
            "section_count": len(document.get("content", {}).get("sections", [])),
            "figure_count": len(figures),
            "claim_count": len(claims["claims"]),
            "bibliography_entry_count": bibliography_entry_count if bibliography_entry_count > 0 else None,
        },
        "notes": [
            "This pack is a concrete example of the reusable end-to-end writing input contract.",
            "Future targets can rebuild the same structure from different source documents without changing downstream Skill expectations.",
        ],
    }

    write_text(output_dir / "outline.md", outline_text)
    write_json(output_dir / "claims.json", claims)
    write_json(output_dir / "target_profile.json", target_profile)
    write_json(output_dir / "manifest.json", manifest)

    print(f"Wrote manuscript pack to {output_dir}")
    print(f"Bibliography mode: {bibliography_mode} from {bibliography_source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
