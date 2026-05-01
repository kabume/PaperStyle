#!/usr/bin/env python3
"""Distill empirical writing patterns from a section-level corpus."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from target_layout import section_corpus_root, style_profile_artifacts_root


DEFAULT_PROFILE = "configs/style_profiles/nature_family_optics.json"
DEFAULT_MANIFEST = str(section_corpus_root() / "manifest.json")
DEFAULT_OUTPUT_JSON = str(style_profile_artifacts_root() / "nature_family_optics_writing_patterns.json")
DEFAULT_OUTPUT_MD = "skills/nature-family-optics/references/corpus_patterns.md"


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Distill empirical writing patterns from a section-level corpus.")
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / DEFAULT_PROFILE,
        help="Path to the active style profile JSON.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=root / DEFAULT_MANIFEST,
        help="Path to the section-corpus manifest JSON.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=root / DEFAULT_OUTPUT_JSON,
        help="Output JSON path for distilled empirical writing patterns.",
    )
    parser.add_argument(
        "--output-markdown",
        type=Path,
        default=root / DEFAULT_OUTPUT_MD,
        help="Output markdown path for the human-readable corpus pattern reference.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = None
        if isinstance(existing, dict) and isinstance(payload, dict) and "generated_at_utc" in existing and "generated_at_utc" in payload:
            comparable_payload = dict(payload)
            comparable_payload["generated_at_utc"] = existing["generated_at_utc"]
            if comparable_payload == existing:
                return
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == rendered:
        return
    path.write_text(rendered, encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def relative_to_project(path: Path) -> str:
    return str(path.resolve().relative_to(project_root()))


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


def clean_phrase_text(text: str) -> str:
    cleaned = re.sub(r"\[CITATION:[^\]]+\]", "", text)
    cleaned = re.sub(r"\[REF:[^\]]+\]", "", cleaned)
    cleaned = cleaned.replace("{", "").replace("}", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9+\-]*", clean_phrase_text(text).casefold())


def opening_phrase(text: str, size: int = 4) -> str:
    words = tokenize(text)
    return " ".join(words[:size]).strip()


def summarize_numeric(values: list[int | float]) -> dict[str, float]:
    if not values:
        return {"count": 0.0, "min": 0.0, "median": 0.0, "mean": 0.0, "p75": 0.0, "p90": 0.0, "max": 0.0}
    ordered = sorted(values)
    def percentile(fraction: float) -> float:
        index = int(round((len(ordered) - 1) * fraction))
        return float(ordered[index])
    return {
        "count": float(len(values)),
        "min": float(min(values)),
        "median": float(st.median(values)),
        "mean": round(float(sum(values) / len(values)), 2),
        "p75": percentile(0.75),
        "p90": percentile(0.90),
        "max": float(max(values)),
    }


def top_counter_items(counter: Counter[str], limit: int = 6, min_count: int = 2) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for phrase, count in counter.most_common():
        if not phrase or count < min_count:
            continue
        results.append({"phrase": phrase, "count": count})
        if len(results) >= limit:
            break
    if results or min_count <= 1:
        return results
    for phrase, count in counter.most_common():
        if not phrase:
            continue
        results.append({"phrase": phrase, "count": count})
        if len(results) >= limit:
            break
    return results


def normalize_heading_key(heading: str) -> str:
    lowered = heading.casefold()
    cleaned = re.sub(r"[^a-z0-9]+", " ", lowered)
    normalized = re.sub(r"\s+", " ", cleaned).strip()
    aliases = {
        "acknowledgments": "acknowledgements",
        "acknowledgements": "acknowledgements",
        "competing interests": "competing_interests",
        "competing interest": "competing_interests",
        "author contributions": "author_contributions",
        "data availability": "data_availability",
        "code availability": "code_availability",
        "discussion and outlook": "discussion_or_outlook",
        "discussion": "discussion_or_outlook",
        "outlook": "discussion_or_outlook",
        "conclusions": "discussion_or_outlook",
        "conclusion": "discussion_or_outlook",
        "introduction": "introduction",
        "results": "results",
        "experimental results": "results",
        "methods": "methods",
        "unheaded main text": "unheaded_main_text",
    }
    return aliases.get(normalized, normalized)


def bucket_heading(heading: str) -> str:
    normalized = normalize_heading_key(heading)
    if normalized in {"unheaded_main_text", "introduction", "results", "discussion_or_outlook", "methods"}:
        return normalized
    if any(token in normalized for token in ("method", "experimental", "measurement", "fabrication", "calibration", "readout", "preparation", "analysis")):
        return "methods_like"
    if "result" in normalized:
        return "results"
    if "discussion" in normalized or "outlook" in normalized or "conclusion" in normalized or "challenge" in normalized:
        return "discussion_or_outlook"
    return "other"


def load_empirical_documents(manifest_path: Path) -> list[dict[str, Any]]:
    manifest = load_json(manifest_path)
    documents: list[dict[str, Any]] = []
    for item in manifest["documents"]:
        if item["kind"] != "empirical_paper":
            continue
        documents.append(load_json(resolve_repo_path(item["output_path"])))
    return documents


def collect_summary_patterns(documents: list[dict[str, Any]]) -> dict[str, Any]:
    sentence_counts: list[int] = []
    word_counts: list[int] = []
    opener_counter: Counter[str] = Counter()
    closer_counter: Counter[str] = Counter()
    here_we_count = 0
    we_claim_count = 0

    for doc in documents:
        abstract = clean_phrase_text(doc["content"].get("abstract_text", ""))
        if not abstract:
            continue
        sentences = sentence_split(abstract)
        if not sentences:
            continue
        sentence_counts.append(len(sentences))
        word_counts.append(len(abstract.split()))
        opener_counter[opening_phrase(sentences[0], 5)] += 1
        closer_counter[opening_phrase(sentences[-1], 5)] += 1
        lowered = f" {abstract.casefold()} "
        if " here we " in lowered:
            here_we_count += 1
        if any(marker in lowered for marker in (" we show ", " we demonstrate ", " we report ", " we find ", " we reveal ")):
            we_claim_count += 1

    total = len(sentence_counts) or 1
    return {
        "document_count": len(sentence_counts),
        "sentence_count": summarize_numeric(sentence_counts),
        "word_count": summarize_numeric(word_counts),
        "opening_phrases": top_counter_items(opener_counter),
        "closing_phrases": top_counter_items(closer_counter),
        "claim_marker_rates": {
            "contains_here_we": round(here_we_count / total, 3),
            "contains_explicit_we_claim": round(we_claim_count / total, 3),
        },
        "prompt_block": {
            "typical_sentence_count_range": [4, 7],
            "empirical_moves": [
                "Open with a broad field-level framing sentence.",
                "Narrow to a concrete bottleneck or unresolved question.",
                "State the main result with an explicit we-claim sentence when appropriate.",
                "Close by widening significance beyond the immediate subfield.",
            ],
        },
    }


def collect_title_patterns(documents: list[dict[str, Any]]) -> dict[str, Any]:
    word_counts: list[int] = []
    char_counts: list[int] = []
    opener_counter: Counter[str] = Counter()
    for doc in documents:
        title = clean_phrase_text(doc["content"].get("title_text", ""))
        if not title:
            continue
        word_counts.append(len(title.split()))
        char_counts.append(len(title))
        opener_counter[opening_phrase(title, 3)] += 1
    return {
        "document_count": len(word_counts),
        "word_count": summarize_numeric(word_counts),
        "character_count": summarize_numeric(char_counts),
        "opening_phrases": top_counter_items(opener_counter),
    }


def collect_section_patterns(documents: list[dict[str, Any]]) -> dict[str, Any]:
    buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "docs": set(),
            "sections": 0,
            "word_counts": [],
            "citation_counts": [],
            "figure_ref_counts": [],
            "table_ref_counts": [],
            "lead_phrases": Counter(),
        }
    )

    for doc in documents:
        for section in doc["content"].get("sections", []):
            if int(section.get("word_count_text", 0)) < 25:
                continue
            bucket = bucket_heading(section.get("heading_text", ""))
            data = buckets[bucket]
            data["docs"].add(doc["document_id"])
            data["sections"] += 1
            data["word_counts"].append(int(section.get("word_count_text", 0)))
            data["citation_counts"].append(len(section.get("citation_keys", [])))
            data["figure_ref_counts"].append(len(section.get("figure_refs", [])))
            data["table_ref_counts"].append(len(section.get("table_refs", [])))
            lead_sentence = section.get("content_text", "")
            lead_sentences = sentence_split(lead_sentence)
            if lead_sentences:
                data["lead_phrases"][opening_phrase(lead_sentences[0], 5)] += 1

    prompt_blocks = {
        "unheaded_main_text": [
            "Use the first paragraph to establish the field context, bottleneck, and central claim.",
            "Let later paragraphs carry the evidence chain without forcing explicit Results/Discussion headings.",
        ],
        "introduction": [
            "Move from broad scientific context to a concrete unresolved problem.",
            "End with the specific question or capability that motivates the work.",
        ],
        "results": [
            "Lead with the main result sentence, then tie it to the figure or measurement anchor.",
            "Interpret the observation immediately after stating it; do not bury the claim under setup detail.",
        ],
        "discussion_or_outlook": [
            "Synthesize what the main result changes, then state scope, limits, or broader implications.",
            "Keep the tone restrained and evidence-linked rather than aspirational.",
        ],
        "methods": [
            "Use short operational subheadings and procedural sentences.",
            "Prioritize reproducibility-relevant details over rhetorical transitions.",
        ],
        "methods_like": [
            "Treat the section as a procedural block with concise setup, calibration, or fabrication detail.",
            "Keep claims out unless they are strictly needed to explain the workflow.",
        ],
    }

    rendered: dict[str, Any] = {}
    for bucket, data in buckets.items():
        rendered[bucket] = {
            "document_frequency": len(data["docs"]),
            "section_count": data["sections"],
            "word_count": summarize_numeric(data["word_counts"]),
            "citation_count": summarize_numeric(data["citation_counts"]),
            "figure_ref_count": summarize_numeric(data["figure_ref_counts"]),
            "table_ref_count": summarize_numeric(data["table_ref_counts"]),
            "lead_phrases": top_counter_items(data["lead_phrases"]),
            "prompt_block": prompt_blocks.get(bucket, []),
        }
    return rendered


def collect_figure_legend_patterns(documents: list[dict[str, Any]]) -> dict[str, Any]:
    word_counts: list[int] = []
    opener_counter: Counter[str] = Counter()
    panel_markers = 0
    stats_mentions = 0
    captions_total = 0

    for doc in documents:
        for figure in doc["content"].get("figures", []):
            caption = clean_phrase_text(figure.get("caption_text", ""))
            if not caption:
                continue
            captions_total += 1
            word_counts.append(len(caption.split()))
            opener_counter[opening_phrase(caption, 5)] += 1
            if re.search(r"(^|[\s.;])a,", caption.casefold()) or re.search(r"(^|[\s.;])b,", caption.casefold()):
                panel_markers += 1
            if re.search(r"error bars?|standard deviation|standard error|s\.e\.m\.|s\.d\.|\bn\s*=|\bP\s*[<=>]", caption, re.IGNORECASE):
                stats_mentions += 1

    total = captions_total or 1
    return {
        "caption_count": captions_total,
        "word_count": summarize_numeric(word_counts),
        "opening_phrases": top_counter_items(opener_counter),
        "panel_marker_rate": round(panel_markers / total, 3),
        "statistics_mention_rate": round(stats_mentions / total, 3),
        "prompt_block": {
            "empirical_moves": [
                "Start with a whole-figure title sentence.",
                "Walk through panels in display order using concise panel clauses.",
                "Define error bars, sample sizes, or statistics whenever present.",
                "Keep the legend self-contained without turning it into a full methods section.",
            ]
        },
    }


def build_patterns(profile: dict[str, Any], manifest_path: Path, documents: list[dict[str, Any]]) -> dict[str, Any]:
    journals = Counter(doc["paper_metadata"]["journal"]["name"] for doc in documents)
    return {
        "profile_name": profile["profile_name"],
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "source_manifest": relative_to_project(manifest_path),
        "empirical_document_count": len(documents),
        "journals": dict(journals),
        "title_patterns": collect_title_patterns(documents),
        "summary_patterns": collect_summary_patterns(documents),
        "section_patterns": collect_section_patterns(documents),
        "figure_legend_patterns": collect_figure_legend_patterns(documents),
        "notes": [
            "These patterns are empirical cues distilled from the current section corpus, not hard publication rules.",
            "Normative constraints from the formatting guide and template should still override empirical tendencies when they conflict.",
            "No LaTeX compilation checks are assumed in this artifact generation workflow.",
        ],
    }


def render_markdown(patterns: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Corpus Patterns")
    lines.append("")
    lines.append("This reference summarizes empirical writing cues distilled from the current Nature-family optics section corpus.")
    lines.append("")
    lines.append("## Scope")
    lines.append("")
    lines.append(f"- Empirical documents: {patterns['empirical_document_count']}")
    lines.append(f"- Journals observed: {', '.join(sorted(patterns['journals']))}")
    lines.append("- Use these as drafting cues, not as normative rules.")
    lines.append("")

    title = patterns["title_patterns"]
    lines.append("## Title Patterns")
    lines.append("")
    lines.append(f"- Median title length: {title['word_count']['median']:.0f} words / {title['character_count']['median']:.0f} characters.")
    if title["opening_phrases"]:
        lines.append(f"- Repeated title openers: {', '.join(item['phrase'] for item in title['opening_phrases'][:5])}.")
    lines.append("")

    summary = patterns["summary_patterns"]
    lines.append("## Summary Paragraph Patterns")
    lines.append("")
    lines.append(f"- Median summary length: {summary['word_count']['median']:.0f} words across {summary['document_count']} documents.")
    lines.append(f"- Median summary sentence count: {summary['sentence_count']['median']:.0f}.")
    lines.append(f"- Explicit `Here we` move rate: {summary['claim_marker_rates']['contains_here_we']:.1%}.")
    lines.append(f"- Explicit `we show/demonstrate/report/find/reveal` rate: {summary['claim_marker_rates']['contains_explicit_we_claim']:.1%}.")
    if summary["opening_phrases"]:
        lines.append(f"- Repeated opening fragments: {', '.join(item['phrase'] for item in summary['opening_phrases'][:5])}.")
    if summary["closing_phrases"]:
        lines.append(f"- Repeated closing fragments: {', '.join(item['phrase'] for item in summary['closing_phrases'][:5])}.")
    lines.append("- Empirical move block:")
    for step in summary["prompt_block"]["empirical_moves"]:
        lines.append(f"  - {step}")
    lines.append("")

    lines.append("## Section Patterns")
    lines.append("")
    preferred_order = ["unheaded_main_text", "introduction", "results", "discussion_or_outlook", "methods", "methods_like", "other"]
    for bucket in preferred_order:
        if bucket not in patterns["section_patterns"]:
            continue
        data = patterns["section_patterns"][bucket]
        lines.append(f"### {bucket}")
        lines.append("")
        lines.append(f"- Document frequency: {data['document_frequency']}")
        lines.append(f"- Median section length: {data['word_count']['median']:.0f} words.")
        lines.append(f"- Median citation count: {data['citation_count']['median']:.0f}")
        lines.append(f"- Median figure refs: {data['figure_ref_count']['median']:.0f}")
        if data["lead_phrases"]:
            lines.append(f"- Repeated lead fragments: {', '.join(item['phrase'] for item in data['lead_phrases'][:5])}.")
        if data["prompt_block"]:
            lines.append("- Drafting cue block:")
            for step in data["prompt_block"]:
                lines.append(f"  - {step}")
        lines.append("")

    legend = patterns["figure_legend_patterns"]
    lines.append("## Figure Legend Patterns")
    lines.append("")
    lines.append(f"- Median legend length: {legend['word_count']['median']:.0f} words.")
    lines.append(f"- Panel marker rate: {legend['panel_marker_rate']:.1%}.")
    lines.append(f"- Statistics-definition rate: {legend['statistics_mention_rate']:.1%}.")
    if legend["opening_phrases"]:
        lines.append(f"- Repeated opening fragments: {', '.join(item['phrase'] for item in legend['opening_phrases'][:5])}.")
    lines.append("- Empirical move block:")
    for step in legend["prompt_block"]["empirical_moves"]:
        lines.append(f"  - {step}")
    lines.append("")

    lines.append("## Usage")
    lines.append("")
    lines.append("- Load this file when you need more section-level or legend-level writing cues than the style profile alone provides.")
    lines.append("- Treat profile and formatting-guide constraints as normative; treat this file as empirical drafting guidance.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    profile = load_json(args.profile.resolve())
    documents = load_empirical_documents(args.manifest.resolve())
    patterns = build_patterns(profile, args.manifest.resolve(), documents)
    write_json(args.output_json.resolve(), patterns)
    write_text(args.output_markdown.resolve(), render_markdown(patterns))
    print(f"Wrote empirical writing patterns JSON to {args.output_json.resolve()}")
    print(f"Wrote corpus pattern reference to {args.output_markdown.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
