#!/usr/bin/env python3
"""Render structured writing briefs from a manuscript_pack and style profile."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from render_adapters import (
    SECTION_REWRITE_INTENT_CHOICES,
    build_section_rewrite_adapter_payload,
)
from target_layout import sample_manuscript_pack_dir


DEFAULT_SAMPLE_PACK = str(sample_manuscript_pack_dir())


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Render a writing brief from a manuscript_pack and style profile.")
    parser.add_argument(
        "--pack-dir",
        type=Path,
        default=root / DEFAULT_SAMPLE_PACK,
        help="Path to the manuscript_pack directory.",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=None,
        help="Optional override for the style profile JSON. If omitted, target_profile.json is used.",
    )
    parser.add_argument(
        "--action",
        choices=("title", "summary", "section", "figure-legend"),
        required=True,
        help="Writing action to prepare.",
    )
    parser.add_argument("--section-id", default=None, help="Section id for --action section.")
    parser.add_argument("--heading", default=None, help="Section heading for --action section.")
    parser.add_argument(
        "--rewrite-intent",
        choices=("auto", *SECTION_REWRITE_INTENT_CHOICES),
        default="auto",
        help="Fine-grained rewrite intent for --action section.",
    )
    parser.add_argument(
        "--target-word-count",
        type=int,
        default=None,
        help="Optional target word count for --action section rewrites.",
    )
    parser.add_argument(
        "--audience-shift",
        choices=("keep", "broader"),
        default="keep",
        help="Optional audience shift for --action section rewrites.",
    )
    parser.add_argument(
        "--source-text-file",
        type=Path,
        default=None,
        help="Optional path to the current draft section text that should be rewritten.",
    )
    parser.add_argument("--figure-id", default=None, help="Figure id such as figure_01 for --action figure-legend.")
    parser.add_argument("--figure-label", default=None, help="Figure label such as fig:1 for --action figure-legend.")
    parser.add_argument("--output", type=Path, default=None, help="Optional markdown output path.")
    return parser.parse_args()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    return (project_root() / path).resolve()


def infer_profile_path(pack_dir: Path, explicit_profile: Path | None) -> Path:
    if explicit_profile is not None:
        return explicit_profile.resolve()
    target_profile = load_json(pack_dir / "target_profile.json")
    style_profile_path = target_profile.get("style_profile_path")
    if not style_profile_path:
        raise KeyError("target_profile.json is missing style_profile_path")
    return resolve_repo_path(style_profile_path)


def load_optional_writing_patterns(profile: dict[str, Any]) -> dict[str, Any] | None:
    raw_path = profile.get("config_links", {}).get("writing_pattern_artifact")
    if not raw_path:
        return None
    path = resolve_repo_path(raw_path)
    if not path.exists():
        return None
    return load_json(path)


def bullet_list(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def clean_anchor_text(text: str) -> str:
    cleaned = text.replace("[CITATION:", "(").replace("[REF:", "(")
    cleaned = cleaned.replace("]", ")")
    cleaned = " ".join(cleaned.split())
    return cleaned.strip()


def read_optional_text(path: Path | None) -> str | None:
    if path is None:
        return None
    return path.resolve().read_text(encoding="utf-8")


def empirical_phrase_list(items: list[dict[str, Any]], limit: int = 4) -> str:
    phrases = [item["phrase"] for item in items[:limit] if item.get("phrase")]
    return ", ".join(phrases) if phrases else "none"


def summarize_claims(claims: list[dict[str, Any]]) -> list[str]:
    rendered: list[str] = []
    for claim in claims:
        rendered.append(f"{claim['claim_id']} ({claim['role']}): {claim['text']}")
    return rendered


def load_pack(pack_dir: Path) -> dict[str, Any]:
    manifest = load_json(pack_dir / "manifest.json")
    claims = load_json(pack_dir / manifest["files"]["claims"])
    target_profile = load_json(pack_dir / manifest["files"]["target_profile"])
    figures = [load_json(pack_dir / relative_path) for relative_path in manifest["files"].get("figures", [])]
    return {
        "manifest": manifest,
        "claims": claims,
        "target_profile": target_profile,
        "figures": figures,
        "outline_path": pack_dir / manifest["files"]["outline"],
        "bibliography_path": pack_dir / manifest["files"]["bibliography"],
    }


def select_section_anchor(claims_payload: dict[str, Any], section_id: str | None, heading: str | None) -> dict[str, Any]:
    anchors = claims_payload.get("section_anchors", [])
    if section_id:
        for anchor in anchors:
            if anchor.get("section_id") == section_id:
                return anchor
        raise KeyError(f"No section anchor found for section_id={section_id}")
    if heading:
        wanted = heading.casefold()
        for anchor in anchors:
            if str(anchor.get("heading", "")).casefold() == wanted:
                return anchor
        raise KeyError(f"No section anchor found for heading={heading}")
    if not anchors:
        raise KeyError("claims.json has no section_anchors")
    return anchors[0]


def select_related_claims(claims_payload: dict[str, Any], heading: str) -> list[dict[str, Any]]:
    related: list[dict[str, Any]] = []
    for claim in claims_payload.get("claims", []):
        if heading in claim.get("supporting_sections", []):
            related.append(claim)
    return related


def select_figure(figures: list[dict[str, Any]], figure_id: str | None, figure_label: str | None) -> dict[str, Any]:
    if figure_id:
        for figure in figures:
            if figure.get("figure_id") == figure_id:
                return figure
        raise KeyError(f"No figure payload found for figure_id={figure_id}")
    if figure_label:
        for figure in figures:
            if figure.get("label") == figure_label:
                return figure
        raise KeyError(f"No figure payload found for figure_label={figure_label}")
    if not figures:
        raise KeyError("The manuscript pack does not contain figure payloads")
    return figures[0]


def bucket_heading(heading: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", " ", str(heading).casefold())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if normalized == "unheaded main text":
        return "unheaded_main_text"
    if normalized == "introduction":
        return "introduction"
    if normalized == "results" or "result" in normalized:
        return "results"
    if normalized in {"discussion", "discussion and outlook", "outlook", "conclusion", "conclusions"} or "discussion" in normalized or "outlook" in normalized or "challenge" in normalized:
        return "discussion_or_outlook"
    if normalized == "methods":
        return "methods"
    if any(token in normalized for token in ("method", "experimental", "measurement", "fabrication", "calibration", "readout", "preparation", "analysis")):
        return "methods_like"
    return "other"


def get_section_bucket_data(patterns: dict[str, Any] | None, section_bucket: str) -> dict[str, Any] | None:
    if not patterns:
        return None
    section_patterns = patterns.get("section_patterns", {})
    if section_bucket == "methods":
        return section_patterns.get("methods") or section_patterns.get("methods_like")
    return section_patterns.get(section_bucket)


def default_rewrite_intent(section_bucket: str, adapter_payload: dict[str, Any]) -> str:
    return adapter_payload["defaults"]["default_intent_by_bucket"].get(section_bucket, "redraft")


def resolve_rewrite_intent(raw_intent: str, section_bucket: str, adapter_payload: dict[str, Any]) -> str:
    if raw_intent == "auto":
        return default_rewrite_intent(section_bucket, adapter_payload)
    return raw_intent


def recommended_target_word_count(
    source_word_count: int,
    target_word_override: int | None,
    section_bucket: str,
    rewrite_intent: str,
    patterns: dict[str, Any] | None,
) -> int | None:
    if target_word_override is not None:
        return target_word_override

    bucket_data = get_section_bucket_data(patterns, section_bucket)
    empirical_median = None
    if bucket_data:
        empirical_median = bucket_data.get("word_count", {}).get("median")

    if source_word_count <= 0 and empirical_median is None:
        return None

    base = source_word_count if source_word_count > 0 else int(empirical_median or 0)
    if rewrite_intent == "light_polish":
        return base
    if rewrite_intent == "compress_without_claim_loss":
        if empirical_median:
            return max(120, int(round(min(base * 0.8, empirical_median * 1.05))))
        return max(120, int(round(base * 0.8)))
    if rewrite_intent == "clarify_for_broad_readership":
        if empirical_median:
            return max(140, int(round(min(base * 0.95, empirical_median * 1.05))))
        return max(140, int(round(base * 0.95)))
    if rewrite_intent == "discussion_restraint" and empirical_median:
        return max(120, int(round(min(base, empirical_median))))
    if rewrite_intent == "methods_normalize" and empirical_median:
        return max(140, int(round(min(base, empirical_median * 1.1))))
    if rewrite_intent == "evidence_first" and empirical_median:
        return max(140, int(round(min(base, empirical_median * 1.1))))
    if empirical_median:
        return max(140, int(round(min(base, empirical_median * 1.15))))
    return base


def build_section_pairing(
    adapter_payload: dict[str, Any],
    section_bucket: str,
    rewrite_intent: str,
) -> dict[str, Any]:
    pairing_key = f"{section_bucket}:{rewrite_intent}"
    if pairing_key in adapter_payload["pairings"]:
        return adapter_payload["pairings"][pairing_key]

    bucket_spec = adapter_payload["section_buckets"][section_bucket]
    intent_spec = adapter_payload["rewrite_intents"][rewrite_intent]
    return {
        "bucket_key": section_bucket,
        "intent_key": rewrite_intent,
        "recommended_opening_move": bucket_spec["paragraph_plan"][0],
        "editing_moves": [*bucket_spec["editing_moves"], *intent_spec["editing_moves"]],
        "avoid": [*bucket_spec["avoid"], *intent_spec["tighten_or_remove"]],
        "output_checklist": [*intent_spec["output_checklist"]],
    }


def render_prompt_adapter_block(
    section: dict[str, Any],
    section_bucket: str,
    rewrite_intent: str,
    target_words: int | None,
    audience_shift: str,
    adapter_payload: dict[str, Any],
    pairing: dict[str, Any],
    source_text: str | None,
) -> list[str]:
    bucket_spec = adapter_payload["section_buckets"][section_bucket]
    intent_spec = adapter_payload["rewrite_intents"][rewrite_intent]
    defaults = adapter_payload["defaults"]
    profile_label = adapter_payload.get("display_name") or adapter_payload["profile_name"]
    section_label = bucket_spec["display_name"]
    if "section" not in section_label.casefold():
        section_label = f"{section_label} section"
    audience_clause = (
        "Shift the prose slightly toward broader scientific readability."
        if audience_shift == "broader"
        else "Keep the current audience scope unless clearer broad-readership wording is needed."
    )

    lines = [
        "## Prompt Adapter",
        "",
        "Use the following prompt block when you want Codex or another agent to rewrite the current section draft directly.",
        "",
        "```text",
        (
            f"Rewrite the following {section_label} for a "
            f"{profile_label} manuscript."
        ),
        f"Primary rewrite intent: {intent_spec['display_name']}.",
        f"Section role: {bucket_spec['section_role']}",
        f"Opening move: {pairing['recommended_opening_move']}",
        "Non-negotiable constraints:",
        f"- Preserve the scientific meaning and evidence scope of the source draft.",
        f"- Preserve existing citations according to `{defaults['citation_policy']}`.",
        f"- Preserve figure/table scope according to `{defaults['figure_anchor_policy']}`.",
        f"- Avoid banned phrases such as: {', '.join(defaults['banned_lexicon']) or 'none'}.",
        f"- Prefer direct verbs such as: {', '.join(defaults['preferred_verbs']) or 'none'}.",
        f"- {audience_clause}",
    ]
    if target_words is not None:
        lines.append(f"- Target approximately {target_words} words.")
    lines.extend(
        [
            "Editing priorities:",
        ]
    )
    for item in pairing["editing_moves"][:6]:
        lines.append(f"- {item}")
    lines.append("Avoid:")
    for item in pairing["avoid"][:6]:
        lines.append(f"- {item}")
    lines.append("Output contract:")
    for item in pairing["output_checklist"][:6]:
        lines.append(f"- {item}")
    if source_text:
        lines.extend(
            [
                "",
                "Source draft:",
                source_text.strip(),
            ]
        )
    else:
        lines.extend(
            [
                "",
                "Source draft:",
                "[PASTE CURRENT SECTION DRAFT HERE]",
            ]
        )
    lines.append("```")
    return lines


def render_header(action: str, pack: dict[str, Any], profile: dict[str, Any], pack_dir: Path) -> list[str]:
    manifest = pack["manifest"]
    target_profile = pack["target_profile"]
    return [
        f"# {action.title()} Brief",
        "",
        f"- Pack: `{manifest['pack_name']}`",
        f"- Pack path: `{pack_dir}`",
        f"- Active profile: `{profile['profile_name']}`",
        f"- Target spec: `{target_profile.get('target_spec_id', profile.get('target_spec_id', 'unknown'))}`",
        f"- Source document: `{manifest['source_document_id']}`",
        "",
    ]


def render_title_brief(pack: dict[str, Any], profile: dict[str, Any], pack_dir: Path, patterns: dict[str, Any] | None) -> str:
    claims = pack["claims"].get("claims", [])
    title_rules = profile["title_rules"]
    prose_rules = profile["prose_rules"]
    lines = render_header("title", pack, profile, pack_dir)
    lines.extend(
        [
            "## Objective",
            "",
            "Draft or revise a Nature-family title for broad scientific readers while preserving the central contribution.",
            "",
            "## Evidence Anchors",
            "",
        ]
    )
    lines.extend(bullet_list(summarize_claims(claims)))
    lines.extend(
        [
            "",
            "## Empirical Cues",
            "",
        ]
    )
    if patterns and patterns.get("title_patterns"):
        title_patterns = patterns["title_patterns"]
        lines.extend(
            bullet_list(
                [
                    f"Empirical median title length: {title_patterns['word_count']['median']:.0f} words / {title_patterns['character_count']['median']:.0f} characters.",
                    f"Repeated title openers in the current corpus: {empirical_phrase_list(title_patterns.get('opening_phrases', []))}.",
                ]
            )
        )
    else:
        lines.extend(bullet_list(["No empirical title-pattern artifact is currently linked to the active profile."]))
    lines.extend(
        [
            "",
            "## Hard Constraints",
            "",
            *bullet_list(
                [
                    f"Stay within a soft ceiling of {title_rules['normative']['soft_character_ceiling']} characters.",
                    "Avoid numbers, acronyms, abbreviations, and punctuation unless scientifically essential.",
                    "Prioritize plain English and broad readability over insider shorthand.",
                ]
            ),
            "",
            "## Style Preferences",
            "",
            *bullet_list(
                [
                    "Prefer concise noun phrases or direct high-level claim statements.",
                    prose_rules["normative_constraints"]["clarity_policy"],
                    "Make the title intelligible to a scientist outside the immediate sub-discipline.",
                ]
            ),
            "",
            "## Output Checklist",
            "",
            *bullet_list(
                [
                    "One candidate title, not a menu of alternatives.",
                    "No hype words from the banned lexicon.",
                    "No unexplained abbreviations.",
                ]
            ),
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def render_summary_brief(pack: dict[str, Any], profile: dict[str, Any], pack_dir: Path, patterns: dict[str, Any] | None) -> str:
    claims = pack["claims"].get("claims", [])
    anchors = pack["claims"].get("section_anchors", [])
    abstract_rules = profile["abstract_rules"]
    prose_rules = profile["prose_rules"]
    lines = render_header("summary", pack, profile, pack_dir)
    lines.extend(
        [
            "## Objective",
            "",
            "Compress the manuscript into a Nature-style summary paragraph for cross-disciplinary scientific readers.",
            "",
            "## Evidence Anchors",
            "",
        ]
    )
    lines.extend(bullet_list(summarize_claims(claims)))
    lines.extend(
        [
            "",
            "## Supporting Section Leads",
            "",
        ]
    )
    lines.extend(
        bullet_list(
            [
                f"{anchor['section_id']} {anchor['heading']}: {clean_anchor_text(anchor['lead_sentence'])}"
                for anchor in anchors[:4]
                if anchor.get("lead_sentence")
            ]
        )
    )
    lines.extend(
        [
            "",
            "## Empirical Cues",
            "",
        ]
    )
    if patterns and patterns.get("summary_patterns"):
        summary = patterns["summary_patterns"]
        lines.extend(
            bullet_list(
                [
                    f"Empirical median summary length: {summary['word_count']['median']:.0f} words.",
                    f"Empirical median summary sentence count: {summary['sentence_count']['median']:.0f}.",
                    f"Repeated opening fragments: {empirical_phrase_list(summary.get('opening_phrases', []))}.",
                    f"Repeated closing fragments: {empirical_phrase_list(summary.get('closing_phrases', []))}.",
                    f"Explicit 'Here we' move rate: {summary['claim_marker_rates']['contains_here_we']:.1%}; explicit we-claim rate: {summary['claim_marker_rates']['contains_explicit_we_claim']:.1%}.",
                ]
            )
        )
    else:
        lines.extend(bullet_list(["No empirical summary-pattern artifact is currently linked to the active profile."]))
    lines.extend(
        [
            "",
            "## Hard Constraints",
            "",
            *bullet_list(
                [
                    f"Target {abstract_rules['generation_policy']['target_word_range'][0]}-{abstract_rules['generation_policy']['target_word_range'][1]} words.",
                    "No citations and no equations.",
                    "Avoid nonessential numbers, abbreviations, acronyms, and measurements.",
                    "Keep the summary separate from technical implementation detail unless essential to the claim.",
                ]
            ),
            "",
            "## Recommended Structure",
            "",
        ]
    )
    lines.extend(bullet_list(abstract_rules["normative"]["recommended_structure"]))
    lines.extend(
        [
            "",
            "## Style Guardrails",
            "",
            *bullet_list(
                [
                    prose_rules["normative_constraints"]["clarity_policy"],
                    prose_rules["normative_constraints"]["jargon_policy"],
                    f"Prefer direct verbs such as: {', '.join(profile['preferred_verbs'][:8])}.",
                    f"Avoid banned phrases such as: {', '.join(profile['banned_lexicon'][:8])}.",
                ]
            ),
            "",
            "## Output Checklist",
            "",
            *bullet_list(
                [
                    "Single polished paragraph.",
                    "Main claim is explicit and appears early enough to anchor the paragraph.",
                    "Final sentences widen significance beyond the narrow subfield.",
                ]
            ),
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def render_section_brief(
    args: argparse.Namespace,
    pack: dict[str, Any],
    profile: dict[str, Any],
    pack_dir: Path,
    section: dict[str, Any],
    patterns: dict[str, Any] | None,
) -> str:
    heading = section.get("heading", "")
    related_claims = select_related_claims(pack["claims"], heading)
    methods_rules = profile["methods_rules"]["normative"]
    prose_rules = profile["prose_rules"]
    section_bucket = bucket_heading(heading)
    adapter_payload = build_section_rewrite_adapter_payload(profile, patterns)
    rewrite_intent = resolve_rewrite_intent(args.rewrite_intent, section_bucket, adapter_payload)
    pairing = build_section_pairing(adapter_payload, section_bucket, rewrite_intent)
    target_words = recommended_target_word_count(
        section.get("word_count", 0),
        args.target_word_count,
        section_bucket,
        rewrite_intent,
        patterns,
    )
    source_text = read_optional_text(args.source_text_file)
    lines = render_header("section", pack, profile, pack_dir)
    lines.extend(
        [
            "## Target Section",
            "",
            f"- Section id: `{section.get('section_id', '')}`",
            f"- Heading: {heading}",
            f"- Source word count: {section.get('word_count', 0)}",
            f"- Figure refs: {', '.join(section.get('figure_refs', [])) or 'none'}",
            f"- Table refs: {', '.join(section.get('table_refs', [])) or 'none'}",
            f"- Citation key count: {len(section.get('citation_keys', []))}",
            f"- Section bucket: `{section_bucket}`",
            f"- Rewrite intent: `{rewrite_intent}`",
            f"- Recommended target words: {target_words if target_words is not None else 'n/a'}",
            "",
            "## Lead Sentence Anchor",
            "",
            clean_anchor_text(section.get("lead_sentence", "")),
            "",
            "## Related Claims",
            "",
        ]
    )
    lines.extend(bullet_list(summarize_claims(related_claims) or ["No direct claim mapping was found; preserve the section's argumentative role from the outline."]))
    lines.extend(
        [
            "",
            "## Empirical Cues",
            "",
        ]
    )
    section_patterns = patterns.get("section_patterns", {}) if patterns else {}
    if section_bucket == "methods":
        bucket_data = section_patterns.get("methods") or section_patterns.get("methods_like")
    else:
        bucket_data = section_patterns.get(section_bucket)
    if bucket_data:
        lines.extend(
            bullet_list(
                [
                    f"Empirical bucket: {section_bucket}. Document frequency: {bucket_data['document_frequency']}, median section length: {bucket_data['word_count']['median']:.0f} words.",
                    f"Empirical median citation count: {bucket_data['citation_count']['median']:.0f}; median figure refs: {bucket_data['figure_ref_count']['median']:.0f}.",
                    f"Repeated lead fragments: {empirical_phrase_list(bucket_data.get('lead_phrases', []))}.",
                ]
            )
        )
        if bucket_data.get("prompt_block"):
            lines.append("- Empirical drafting moves:")
            for step in bucket_data["prompt_block"]:
                lines.append(f"  - {step}")
    else:
        lines.extend(bullet_list(["No empirical section-pattern artifact is currently linked to this heading bucket."]))
    bucket_spec = adapter_payload["section_buckets"][section_bucket]
    intent_spec = adapter_payload["rewrite_intents"][rewrite_intent]
    lines.extend(
        [
            "",
            "## Rewrite Adapter",
            "",
            f"- Section role: {bucket_spec['section_role']}",
            f"- Intent summary: {intent_spec['summary']}",
            f"- Default intent for this bucket: `{bucket_spec['default_intent']}`",
            f"- Recommended intents for this bucket: {', '.join(bucket_spec['recommended_intents'])}",
            "",
            "## Paragraph Plan",
            "",
        ]
    )
    lines.extend(bullet_list(bucket_spec["paragraph_plan"]))
    lines.extend(
        [
            "",
            "## Rewrite Moves",
            "",
        ]
    )
    lines.extend(bullet_list(pairing["editing_moves"]))
    lines.extend(
        [
            "",
            "## Tighten Or Remove",
            "",
        ]
    )
    lines.extend(bullet_list(pairing["avoid"]))
    lines.extend(
        [
            "",
            "## Hard Constraints",
            "",
            *bullet_list(
                [
                    f"Keep subheadings within {profile['section_order_rules']['subheading_max_characters']} characters where possible.",
                    "Preserve the section's evidence scope; do not widen claims beyond the pack anchors.",
                    "Use bibliography keys and compiled numbering rather than hand-written numeric references.",
                    "Preserve figure and table scope already attached to the section.",
                ]
            ),
            "",
            "## Style Guardrails",
            "",
            *bullet_list(
                [
                    prose_rules["normative_constraints"]["clarity_policy"],
                    prose_rules["normative_constraints"]["jargon_policy"],
                    f"Prefer direct verbs such as: {', '.join(profile['preferred_verbs'][:8])}.",
                    f"Avoid banned phrases such as: {', '.join(profile['banned_lexicon'][:8])}.",
                ]
            ),
        ]
    )
    if heading.casefold() == "methods":
        lines.extend(
            [
                "",
                "## Methods-Specific Checks",
                "",
                *bullet_list(
                    [
                        "Methods must follow figure legends in the final manuscript structure.",
                        "Methods cannot contain figures or tables.",
                        "Use short bold subheadings.",
                        "Include explicit Data availability and Code availability statements when needed.",
                        f"Soft Methods budget: {methods_rules['soft_word_ceiling']} words.",
                    ]
                ),
            ]
        )
    lines.extend(
        [
            "",
            "## Output Checklist",
            "",
            *bullet_list(
                [
                    "Return a polished draft for this section only.",
                    "Keep the logic aligned with the cited figures and references already attached to the section.",
                    "Do not invent new references, panels, or claims outside the pack.",
                    *pairing["output_checklist"],
                ]
            ),
        ]
    )
    lines.extend(
        [
            "",
            f"## Audience Shift",
            "",
            (
                "Bias the rewrite toward broader scientific readability while preserving technical accuracy."
                if args.audience_shift == "broader"
                else "Keep the current audience scope unless broader wording clearly improves readability."
            ),
            "",
        ]
    )
    lines.extend(
        render_prompt_adapter_block(
            section=section,
            section_bucket=section_bucket,
            rewrite_intent=rewrite_intent,
            target_words=target_words,
            audience_shift=args.audience_shift,
            adapter_payload=adapter_payload,
            pairing=pairing,
            source_text=source_text,
        )
    )
    return "\n".join(lines).rstrip() + "\n"


def render_figure_legend_brief(pack: dict[str, Any], profile: dict[str, Any], pack_dir: Path, figure: dict[str, Any], patterns: dict[str, Any] | None) -> str:
    figure_rules = profile["figure_rules"]["normative"]
    legend_rules = profile["figure_legend_rules"]["normative"]
    lines = render_header("figure legend", pack, profile, pack_dir)
    lines.extend(
        [
            "## Target Figure",
            "",
            f"- Figure id: `{figure.get('figure_id', '')}`",
            f"- Source label: `{figure.get('label', '')}`",
            f"- Source caption word count: {figure.get('caption_word_count', 0)}",
            "",
            "## Source Caption Anchor",
            "",
            clean_anchor_text(figure.get("caption_text", "")),
            "",
            "## Empirical Cues",
            "",
        ]
    )
    if patterns and patterns.get("figure_legend_patterns"):
        legend = patterns["figure_legend_patterns"]
        lines.extend(
            bullet_list(
                [
                    f"Empirical median legend length: {legend['word_count']['median']:.0f} words.",
                    f"Panel-marker usage rate: {legend['panel_marker_rate']:.1%}; statistics-definition rate: {legend['statistics_mention_rate']:.1%}.",
                    f"Repeated opening fragments: {empirical_phrase_list(legend.get('opening_phrases', []))}.",
                ]
            )
        )
        lines.append("- Empirical drafting moves:")
        for step in legend["prompt_block"]["empirical_moves"]:
            lines.append(f"  - {step}")
    else:
        lines.extend(bullet_list(["No empirical figure-legend artifact is currently linked to the active profile."]))
    lines.extend(
        [
            "",
            "## Hard Constraints",
            "",
            *bullet_list(
                [
                    f"Keep the legend under {legend_rules['word_ceiling']} words.",
                    "Start with a brief whole-figure title.",
                    "Explain panels and symbols in a logical order.",
                    "Define error bars and statistics whenever they appear.",
                    "Do not overload the legend with methods detail if a Methods section exists.",
                ]
            ),
            "",
            "## Figure Formatting Awareness",
            "",
            *bullet_list(
                [
                    f"Nature standard widths: {figure_rules['standard_sizes_mm']['single_column_width']} mm single column and {figure_rules['standard_sizes_mm']['double_column_width']} mm double column.",
                    "Axis labels should use lower-case style with the first letter capitalized and no full stop.",
                    "Keep a space between numbers and units.",
                    "Move excessive explanatory text out of the figure graphic and into the legend when needed.",
                ]
            ),
            "",
            "## Output Checklist",
            "",
            *bullet_list(
                [
                    "Return one polished legend, not commentary about the legend.",
                    "Preserve the evidence scope of the source caption.",
                    "Keep the legend self-contained without becoming a methods dump.",
                ]
            ),
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def render_action_brief(args: argparse.Namespace, pack: dict[str, Any], profile: dict[str, Any], pack_dir: Path, patterns: dict[str, Any] | None) -> str:
    if args.action == "title":
        return render_title_brief(pack, profile, pack_dir, patterns)
    if args.action == "summary":
        return render_summary_brief(pack, profile, pack_dir, patterns)
    if args.action == "section":
        section = select_section_anchor(pack["claims"], args.section_id, args.heading)
        return render_section_brief(args, pack, profile, pack_dir, section, patterns)
    if args.action == "figure-legend":
        figure = select_figure(pack["figures"], args.figure_id, args.figure_label)
        return render_figure_legend_brief(pack, profile, pack_dir, figure, patterns)
    raise ValueError(f"Unsupported action: {args.action}")


def main() -> int:
    args = parse_args()
    pack_dir = args.pack_dir.resolve()
    profile_path = infer_profile_path(pack_dir, args.profile)
    profile = load_json(profile_path)
    pack = load_pack(pack_dir)
    patterns = load_optional_writing_patterns(profile)
    rendered = render_action_brief(args, pack, profile, pack_dir, patterns)

    if args.output:
        write_text(args.output.resolve(), rendered)
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
