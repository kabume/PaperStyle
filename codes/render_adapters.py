#!/usr/bin/env python3
"""Render derived adapters from a canonical style profile.

This script keeps the profile as the source of truth and generates lighter
artifacts for downstream tools, including:
1. editor-facing adapters such as Cursor rules
2. fine-grained section rewrite prompt adapters that can be reused by Codex
   briefs or future toolchains
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

from target_layout import style_profile_artifacts_root


SECTION_REWRITE_INTENT_CHOICES = (
    "redraft",
    "light_polish",
    "clarify_for_broad_readership",
    "compress_without_claim_loss",
    "evidence_first",
    "methods_normalize",
    "discussion_restraint",
)

INTENT_LIBRARY: dict[str, dict[str, Any]] = {
    "redraft": {
        "display_name": "Redraft",
        "summary": "Rewrite the section from the ground up while preserving evidence scope and scientific meaning.",
        "editing_moves": [
            "Rebuild sentence order if needed to improve logic.",
            "Keep all claims inside the original evidence scope.",
            "Prefer a clean, direct rewrite rather than line-editing every phrase.",
        ],
        "tighten_or_remove": [
            "Do not preserve awkward wording just because it appears in the source draft.",
            "Remove repeated scene-setting once the section role is established.",
        ],
        "output_checklist": [
            "The rewritten section should read as polished submission prose.",
            "The section should still map cleanly onto the original claims, citations, and figure anchors.",
        ],
    },
    "light_polish": {
        "display_name": "Light polish",
        "summary": "Keep the existing structure mostly intact and improve flow, clarity, and local wording.",
        "editing_moves": [
            "Preserve paragraph order unless a paragraph is obviously misplaced.",
            "Simplify long sentences and remove AI-ish filler.",
            "Smooth transitions between adjacent sentences and paragraphs.",
        ],
        "tighten_or_remove": [
            "Cut duplicated transitions and throat-clearing phrases.",
            "Avoid introducing new conceptual framing that the source draft did not support.",
        ],
        "output_checklist": [
            "Changes should feel conservative rather than transformative.",
            "Most citations and figure anchors should remain where a reader expects them.",
        ],
    },
    "clarify_for_broad_readership": {
        "display_name": "Clarify for broad readership",
        "summary": "Make the section more legible to scientists outside the immediate subfield without diluting the science.",
        "editing_moves": [
            "Replace insider shorthand with short, plain-English explanations where needed.",
            "Surface the motivating question or interpretation earlier.",
            "Keep technical terms when necessary, but define or contextualize them quickly.",
        ],
        "tighten_or_remove": [
            "Cut literature-detail cascades that do not advance the local argument.",
            "Avoid dense noun stacks when a short explanatory clause would read better.",
        ],
        "output_checklist": [
            "A neighboring-field scientist should be able to follow the section in one pass.",
            "The section should still sound like a research paper, not a popular-science summary.",
        ],
    },
    "compress_without_claim_loss": {
        "display_name": "Compress without claim loss",
        "summary": "Shorten the section while keeping its essential evidence chain and main claims intact.",
        "editing_moves": [
            "Delete repeated setup detail before trimming the main result or interpretation.",
            "Merge short sentences when they make the same local point.",
            "Prefer one strong evidence-linked sentence over two weaker paraphrases.",
        ],
        "tighten_or_remove": [
            "Remove side remarks that do not change the claim or reproducibility value.",
            "Cut redundant signposting once the section direction is clear.",
        ],
        "output_checklist": [
            "The compressed version should preserve the same scientific takeaway.",
            "Any shortening should come from repetition and low-value detail, not from deleting the evidence anchor.",
        ],
    },
    "evidence_first": {
        "display_name": "Evidence first",
        "summary": "Lead with the result, measurement, or operational point, then connect it immediately to the supporting evidence.",
        "editing_moves": [
            "Bring the claim sentence or operational outcome close to the start of the section.",
            "Tie the main statement to the figure, table, or measurement anchor immediately after stating it.",
            "Follow claim sentences with interpretation rather than long setup detours.",
        ],
        "tighten_or_remove": [
            "Push lengthy apparatus detail later unless it is required to understand the claim.",
            "Avoid burying the result under chronology or implementation detail.",
        ],
        "output_checklist": [
            "A reader should understand the section's local point within the first few sentences.",
            "Evidence references should feel tightly coupled to the sentences they support.",
        ],
    },
    "methods_normalize": {
        "display_name": "Methods normalize",
        "summary": "Convert the prose into short, reproducibility-first Methods language.",
        "editing_moves": [
            "Use operational verbs and concrete procedure statements.",
            "Prefer chronological or modular process order over rhetorical buildup.",
            "Keep the focus on setup, calibration, fabrication, measurement, and analysis detail.",
        ],
        "tighten_or_remove": [
            "Remove interpretation-heavy or promotional sentences.",
            "Avoid broad significance claims unless strictly needed to explain a procedure choice.",
        ],
        "output_checklist": [
            "A lab peer should be able to reconstruct the workflow from the section.",
            "The text should feel procedural and concrete rather than argumentative.",
        ],
    },
    "discussion_restraint": {
        "display_name": "Discussion restraint",
        "summary": "Keep implications and outlook, but separate evidence-backed claims from speculation and hype.",
        "editing_moves": [
            "Re-state the local conclusion in restrained language.",
            "Make scope, boundary conditions, or limitations explicit where useful.",
            "Widen significance only after the evidence-backed conclusion is clear.",
        ],
        "tighten_or_remove": [
            "Remove visionary phrasing that is not tightly linked to the reported result.",
            "Avoid stacking multiple future promises in one paragraph.",
        ],
        "output_checklist": [
            "The discussion should sound confident but not promotional.",
            "Future-looking sentences should be clearly downstream of the actual result.",
        ],
    },
}

SECTION_BUCKET_LIBRARY: dict[str, dict[str, Any]] = {
    "unheaded_main_text": {
        "display_name": "Unheaded main text",
        "section_role": "Integrated main-text narrative that often blends context, result, and interpretation without explicit Results/Discussion boundaries.",
        "default_intent": "evidence_first",
        "recommended_intents": ["evidence_first", "clarify_for_broad_readership", "compress_without_claim_loss", "redraft"],
        "paragraph_plan": [
            "Open with the field problem, bottleneck, or central result.",
            "Move quickly into the local evidence chain and interpretation.",
            "Let later paragraphs broaden implications or transition to the next result block.",
        ],
        "editing_moves": [
            "Keep the narrative moving forward instead of resetting context in every paragraph.",
            "Use early sentences to anchor the reader in the section's local point.",
        ],
        "avoid": [
            "Do not split the section into artificial subgenres if the integrated flow is working.",
            "Avoid over-explaining standard background once the main text is underway.",
        ],
    },
    "introduction": {
        "display_name": "Introduction",
        "section_role": "Broad-readership framing that narrows from field context to a concrete unresolved problem or capability gap.",
        "default_intent": "clarify_for_broad_readership",
        "recommended_intents": ["clarify_for_broad_readership", "compress_without_claim_loss", "redraft", "evidence_first"],
        "paragraph_plan": [
            "Start with the broad scientific context in plain but precise language.",
            "Narrow to the bottleneck, unresolved question, or missing capability.",
            "End the section by motivating the specific approach, measurement, or problem tackled here.",
        ],
        "editing_moves": [
            "Keep early sentences readable to adjacent-field scientists.",
            "Reserve dense technical detail for later sections unless it is essential to the motivating gap.",
        ],
        "avoid": [
            "Do not let the introduction become a literature dump.",
            "Avoid announcing significance before the knowledge gap is clear.",
        ],
    },
    "results": {
        "display_name": "Results",
        "section_role": "Result-forward prose that states the observation clearly, ties it to evidence, and interprets it without drowning in setup detail.",
        "default_intent": "evidence_first",
        "recommended_intents": ["evidence_first", "compress_without_claim_loss", "redraft", "light_polish"],
        "paragraph_plan": [
            "Lead with the result or measurement outcome.",
            "Anchor the statement to the figure, table, or experiment immediately after.",
            "Interpret the observation and only then supply the minimum setup detail needed for comprehension.",
        ],
        "editing_moves": [
            "Move claim sentences earlier when the draft buries the result.",
            "Keep interpretation close to the measurement rather than isolating it several sentences later.",
        ],
        "avoid": [
            "Do not front-load apparatus detail before the reader knows why it matters.",
            "Avoid duplicate explanation of the same figure panel across multiple paragraphs.",
        ],
    },
    "discussion_or_outlook": {
        "display_name": "Discussion / outlook",
        "section_role": "Synthesis-oriented prose that explains what the result changes, what remains bounded, and why the work matters more broadly.",
        "default_intent": "discussion_restraint",
        "recommended_intents": ["discussion_restraint", "clarify_for_broad_readership", "compress_without_claim_loss", "light_polish"],
        "paragraph_plan": [
            "Re-state the central conclusion or change in understanding.",
            "Mark scope, limits, or remaining uncertainties where relevant.",
            "Close with restrained broader significance or concrete next-step implications.",
        ],
        "editing_moves": [
            "Separate evidence-backed conclusion from forward-looking implication.",
            "Keep the tone measured even when the result is important.",
        ],
        "avoid": [
            "Do not stack speculative claims without returning to the data.",
            "Avoid grand-closing rhetoric that outruns the reported evidence.",
        ],
    },
    "methods": {
        "display_name": "Methods",
        "section_role": "Main Methods section placed after figure legends and written for reproducibility, not persuasion.",
        "default_intent": "methods_normalize",
        "recommended_intents": ["methods_normalize", "compress_without_claim_loss", "light_polish", "redraft"],
        "paragraph_plan": [
            "Break the section into short operational subheadings when useful.",
            "Move from setup/materials to procedure to analysis in a reproducible order.",
            "Keep availability statements and methodological edge cases explicit when needed.",
        ],
        "editing_moves": [
            "Favor concise procedural statements over rhetorical transitions.",
            "Retain only the amount of interpretation needed to justify a methodological choice.",
        ],
        "avoid": [
            "Do not insert figures or tables into Methods.",
            "Do not let the section read like a miniature Results section.",
        ],
    },
    "methods_like": {
        "display_name": "Methods-like section",
        "section_role": "A short procedural block inside supplementary or detailed sections such as setup, calibration, fabrication, or readout.",
        "default_intent": "methods_normalize",
        "recommended_intents": ["methods_normalize", "compress_without_claim_loss", "light_polish", "redraft"],
        "paragraph_plan": [
            "Open with the apparatus or procedure anchor.",
            "Describe the sequence of operations or conditions succinctly.",
            "Close with the minimum analysis or calibration note required for downstream interpretation.",
        ],
        "editing_moves": [
            "Keep sentences short and operational.",
            "Prefer exact procedure words over abstract framing.",
        ],
        "avoid": [
            "Avoid broad claims unless they are required to explain the procedure.",
            "Do not copy-paste main-text rhetorical transitions into a methods-like block.",
        ],
    },
    "other": {
        "display_name": "Other / back matter",
        "section_role": "A non-core section such as acknowledgements, availability statements, or other back matter where function matters more than flourish.",
        "default_intent": "light_polish",
        "recommended_intents": ["light_polish", "compress_without_claim_loss", "redraft"],
        "paragraph_plan": [
            "Preserve the function and expected ordering of the section.",
            "State the required information cleanly and with minimal rhetorical overlay.",
        ],
        "editing_moves": [
            "Keep wording direct and administrative where appropriate.",
            "Optimize for correctness, completeness, and consistency with the target profile.",
        ],
        "avoid": [
            "Do not make back matter sound like scientific argument.",
            "Avoid decorative or promotional phrasing.",
        ],
    },
}

PAIRING_OVERRIDES: dict[tuple[str, str], dict[str, list[str]]] = {
    ("introduction", "clarify_for_broad_readership"): {
        "editing_moves": [
            "Explain the gap in plain language before introducing niche technique names.",
            "Trim citation-heavy context paragraphs to the minimum needed to motivate the study.",
        ],
        "output_checklist": [
            "The last introductory paragraph should make the study question or capability gap explicit.",
        ],
    },
    ("results", "evidence_first"): {
        "editing_moves": [
            "Make the first or second sentence carry the local result.",
            "Mention the figure or measurement anchor as soon as the result appears.",
        ],
        "output_checklist": [
            "The section's local claim should be recoverable from the first paragraph.",
        ],
    },
    ("discussion_or_outlook", "discussion_restraint"): {
        "editing_moves": [
            "Use one sentence to re-state what changed, then one sentence to note the main boundary or limitation.",
            "Keep future directions concrete rather than aspirational.",
        ],
        "output_checklist": [
            "Broader significance should come after the evidence-backed synthesis, not before it.",
        ],
    },
    ("methods", "methods_normalize"): {
        "editing_moves": [
            "Recast vague narrative transitions into procedure statements with concrete actions and conditions.",
            "Prefer short bold subheadings when the method contains multiple operational blocks.",
        ],
        "output_checklist": [
            "A reader should be able to identify setup, procedure, and analysis steps quickly.",
        ],
    },
    ("methods_like", "methods_normalize"): {
        "editing_moves": [
            "Keep the block compact and procedural, especially if it supports a single measurement or calibration step.",
        ],
        "output_checklist": [
            "Remove claims that belong in Results or Discussion unless they are necessary for method choice.",
        ],
    },
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Render derived adapters from the canonical style profile.")
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / "configs" / "style_profiles" / "nature_family_optics.json",
        help="Path to the executable style profile JSON.",
    )
    parser.add_argument(
        "--cursor-output",
        type=Path,
        default=root / ".cursor" / "rules" / "nature-family-optics.mdc",
        help="Output path for the rendered Cursor/Windsurf adapter.",
    )
    parser.add_argument(
        "--section-json-output",
        type=Path,
        default=style_profile_artifacts_root() / "nature_family_optics_section_rewrite_adapters.json",
        help="Output path for the structured section rewrite adapter JSON.",
    )
    parser.add_argument(
        "--section-markdown-output",
        type=Path,
        default=root / "skills" / "nature-family-optics" / "references" / "section_rewrite_adapters.md",
        help="Output path for the human-readable section rewrite adapter reference.",
    )
    return parser.parse_args()


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    return (project_root() / path).resolve()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def relative_display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def load_optional_writing_patterns(profile: dict[str, Any]) -> dict[str, Any] | None:
    raw_path = profile.get("config_links", {}).get("writing_pattern_artifact")
    if not raw_path:
        return None
    path = resolve_repo_path(raw_path)
    if not path.exists():
        return None
    return load_json(path)


def empirical_phrase_list(items: list[dict[str, Any]], limit: int = 4) -> list[str]:
    return [item["phrase"] for item in items[:limit] if item.get("phrase")]


def get_section_bucket_data(patterns: dict[str, Any] | None, bucket_key: str) -> dict[str, Any] | None:
    if not patterns:
        return None
    section_patterns = patterns.get("section_patterns", {})
    if bucket_key == "methods":
        return section_patterns.get("methods") or section_patterns.get("methods_like")
    return section_patterns.get(bucket_key)


def build_section_rewrite_adapter_payload(profile: dict[str, Any], patterns: dict[str, Any] | None) -> dict[str, Any]:
    preferred_verbs = profile.get("preferred_verbs", [])[:8]
    banned_lexicon = profile.get("banned_lexicon", [])[:8]

    section_buckets: dict[str, Any] = {}
    for bucket_key, spec in SECTION_BUCKET_LIBRARY.items():
        bucket_data = get_section_bucket_data(patterns, bucket_key)
        empirical_summary: dict[str, Any] = {
            "document_frequency": None,
            "median_word_count": None,
            "median_citation_count": None,
            "median_figure_ref_count": None,
            "lead_phrases": [],
            "prompt_block": [],
        }
        if bucket_data:
            empirical_summary = {
                "document_frequency": bucket_data.get("document_frequency"),
                "median_word_count": bucket_data.get("word_count", {}).get("median"),
                "median_citation_count": bucket_data.get("citation_count", {}).get("median"),
                "median_figure_ref_count": bucket_data.get("figure_ref_count", {}).get("median"),
                "lead_phrases": empirical_phrase_list(bucket_data.get("lead_phrases", [])),
                "prompt_block": bucket_data.get("prompt_block", []),
            }
        section_buckets[bucket_key] = {
            **spec,
            "empirical_summary": empirical_summary,
        }

    pairings: dict[str, Any] = {}
    for bucket_key, bucket_spec in section_buckets.items():
        for intent_key in bucket_spec["recommended_intents"]:
            intent_spec = INTENT_LIBRARY[intent_key]
            override = PAIRING_OVERRIDES.get((bucket_key, intent_key), {})
            pairings[f"{bucket_key}:{intent_key}"] = {
                "bucket_key": bucket_key,
                "intent_key": intent_key,
                "recommended_opening_move": bucket_spec["paragraph_plan"][0],
                "editing_moves": [
                    *bucket_spec["editing_moves"],
                    *intent_spec["editing_moves"],
                    *override.get("editing_moves", []),
                ],
                "avoid": [
                    *bucket_spec["avoid"],
                    *intent_spec["tighten_or_remove"],
                ],
                "output_checklist": [
                    *intent_spec["output_checklist"],
                    *override.get("output_checklist", []),
                ],
            }

    default_intent_by_bucket = {
        bucket_key: bucket_spec["default_intent"]
        for bucket_key, bucket_spec in section_buckets.items()
    }

    return {
        "schema_version": "1.0",
        "profile_name": profile.get("profile_name"),
        "display_name": profile.get("display_name", profile.get("profile_name")),
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "artifact_role": "section_rewrite_prompt_adapter",
        "defaults": {
            "citation_policy": "preserve_existing_bibtex_keys_and_numbering_flow",
            "claim_scope_policy": "do_not_expand_beyond_pack_claims_or_source_draft_evidence",
            "figure_anchor_policy": "preserve_existing_figure_and_table_scope",
            "tone_policy": "direct_broad_readership_scientific_prose",
            "preferred_verbs": preferred_verbs,
            "banned_lexicon": banned_lexicon,
            "subheading_soft_limit": profile.get("section_order_rules", {}).get("subheading_max_characters"),
            "default_intent_by_bucket": default_intent_by_bucket,
        },
        "rewrite_intents": INTENT_LIBRARY,
        "section_buckets": section_buckets,
        "pairings": pairings,
    }


def render_cursor_adapter(profile: dict[str, Any], markdown_output: Path) -> str:
    relative_reference = relative_display_path(markdown_output)
    return f"""---
description: Nature-family optics adapter generated from the canonical style profile.
globs:
  - "*.tex"
alwaysApply: false
---

Use the `{profile["profile_name"]}` style profile when editing Nature-family optics manuscripts.

- Keep titles within ~{profile["title_rules"]["normative"]["soft_character_ceiling"]} characters.
- Keep the summary paragraph within ~{profile["abstract_rules"]["normative"]["ideal_word_ceiling"]} words.
- Keep figure legends under {profile["figure_legend_rules"]["normative"]["word_ceiling"]} words.
- Put Methods after figure legends.
- Avoid `\\input` and `\\include` in final submission packaging.
- Prefer direct verbs and avoid inflated phrases such as: {", ".join(profile["banned_lexicon"][:5])}.
- For section rewrites, follow the generated adapter reference at `{relative_reference}`.
"""


def render_section_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    defaults = payload["defaults"]

    lines.extend(
        [
            "# Section Rewrite Adapters",
            "",
            "This file is generated from the canonical style profile and empirical writing-pattern artifact.",
            "Use it when a section needs a finer-grained rewrite plan than the generic section brief alone provides.",
            "",
            "## Global Defaults",
            "",
            f"- Claim scope: `{defaults['claim_scope_policy']}`",
            f"- Citation policy: `{defaults['citation_policy']}`",
            f"- Figure/table anchor policy: `{defaults['figure_anchor_policy']}`",
            f"- Tone policy: `{defaults['tone_policy']}`",
            f"- Preferred verbs: {', '.join(defaults['preferred_verbs']) or 'none'}",
            f"- Banned lexicon sample: {', '.join(defaults['banned_lexicon']) or 'none'}",
            "",
            "## Rewrite Intents",
            "",
        ]
    )

    for intent_key in SECTION_REWRITE_INTENT_CHOICES:
        intent = payload["rewrite_intents"][intent_key]
        lines.extend(
            [
                f"### {intent_key}",
                "",
                f"- Display name: {intent['display_name']}",
                f"- Summary: {intent['summary']}",
                "- Editing moves:",
            ]
        )
        for item in intent["editing_moves"]:
            lines.append(f"  - {item}")
        lines.append("- Tighten or remove:")
        for item in intent["tighten_or_remove"]:
            lines.append(f"  - {item}")
        lines.append("")

    lines.extend(["## Section Buckets", ""])
    for bucket_key, bucket in payload["section_buckets"].items():
        empirical = bucket["empirical_summary"]
        lines.extend(
            [
                f"### {bucket_key}",
                "",
                f"- Display name: {bucket['display_name']}",
                f"- Section role: {bucket['section_role']}",
                f"- Default intent: `{bucket['default_intent']}`",
                f"- Recommended intents: {', '.join(bucket['recommended_intents'])}",
                f"- Empirical median word count: {empirical['median_word_count'] if empirical['median_word_count'] is not None else 'n/a'}",
                f"- Empirical lead phrases: {', '.join(empirical['lead_phrases']) if empirical['lead_phrases'] else 'none'}",
                "- Paragraph plan:",
            ]
        )
        for item in bucket["paragraph_plan"]:
            lines.append(f"  - {item}")
        lines.append("- Editing moves:")
        for item in bucket["editing_moves"]:
            lines.append(f"  - {item}")
        lines.append("- Avoid:")
        for item in bucket["avoid"]:
            lines.append(f"  - {item}")
        if empirical["prompt_block"]:
            lines.append("- Empirical cue block:")
            for item in empirical["prompt_block"]:
                lines.append(f"  - {item}")
        lines.append("")

    lines.extend(["## Pairing Examples", ""])
    for pair_key in (
        "introduction:clarify_for_broad_readership",
        "results:evidence_first",
        "discussion_or_outlook:discussion_restraint",
        "methods:methods_normalize",
    ):
        pairing = payload["pairings"].get(pair_key)
        if not pairing:
            continue
        lines.extend(
            [
                f"### {pair_key}",
                "",
                f"- Opening move: {pairing['recommended_opening_move']}",
                "- Editing moves:",
            ]
        )
        for item in pairing["editing_moves"]:
            lines.append(f"  - {item}")
        lines.append("- Avoid:")
        for item in pairing["avoid"]:
            lines.append(f"  - {item}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    profile = load_json(args.profile.resolve())
    patterns = load_optional_writing_patterns(profile)
    section_payload = build_section_rewrite_adapter_payload(profile, patterns)

    cursor_text = render_cursor_adapter(profile, args.section_markdown_output.resolve())
    write_text(args.cursor_output.resolve(), cursor_text)
    write_json(args.section_json_output.resolve(), section_payload)
    write_text(args.section_markdown_output.resolve(), render_section_markdown(section_payload))

    print(f"Rendered Cursor adapter: {args.cursor_output.resolve()}")
    print(f"Rendered section adapter JSON: {args.section_json_output.resolve()}")
    print(f"Rendered section adapter reference: {args.section_markdown_output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
