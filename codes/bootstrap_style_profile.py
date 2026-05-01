#!/usr/bin/env python3
"""Bootstrap a first-pass style profile from section-level corpus artifacts.

This script is intentionally deterministic. It combines:
1. empirical statistics from the structured section corpus
2. explicit normative constraints from the official template and formatting guide
3. curated validation checks needed for later Skill and validator work

The current implementation seeds the Nature family optics sample-room profile.
Its structure is reusable for future target specs even if target-specific rule
tables need to be added incrementally.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
import re
from collections import Counter
from pathlib import Path
from typing import Any

from target_layout import style_profile_artifacts_root


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(
        description="Bootstrap a first-pass executable style profile from corpus artifacts."
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=root / "configs" / "style_profiles" / "nature_family_optics.json",
        help="Path to the canonical style profile JSON.",
    )
    parser.add_argument(
        "--recipe",
        type=Path,
        default=root / "configs" / "corpus_recipes" / "nature_family_optics.json",
        help="Path to the corpus recipe used to assemble the section corpus.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=style_profile_artifacts_root() / "nature_family_optics_bootstrap_report.json",
        help="Path to the generated bootstrap evidence report JSON.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def relative_to_project(path: Path) -> str:
    return str(path.resolve().relative_to(project_root()))


def resolve_project_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return (project_root() / path).resolve()


def discover_delivery_artifacts(profile_name: str) -> dict[str, Path]:
    slug = profile_name.replace("_", "-")
    skill_dir = project_root() / "skills" / slug
    return {
        "skill_dir": skill_dir,
        "skill_file": skill_dir / "SKILL.md",
        "profile_reference": skill_dir / "references" / "profile.md",
        "examples_reference": skill_dir / "references" / "examples.md",
        "validator_script": skill_dir / "scripts" / "validate_manuscript.py",
        "adapter_renderer_script": skill_dir / "scripts" / "render_adapters.py",
        "cursor_adapter": project_root() / ".cursor" / "rules" / f"{slug}.mdc",
    }


def percentile(values: list[int | float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int(round((len(ordered) - 1) * fraction))
    return float(ordered[index])


def summarize_numeric(values: list[int | float]) -> dict[str, float]:
    if not values:
        return {
            "count": 0,
            "min": 0.0,
            "median": 0.0,
            "mean": 0.0,
            "p75": 0.0,
            "p90": 0.0,
            "max": 0.0,
        }
    return {
        "count": float(len(values)),
        "min": float(min(values)),
        "median": float(st.median(values)),
        "mean": round(float(sum(values) / len(values)), 2),
        "p75": percentile(values, 0.75),
        "p90": percentile(values, 0.90),
        "max": float(max(values)),
    }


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
        "outlook": "discussion_or_outlook",
        "discussion": "discussion_or_outlook",
        "introduction": "introduction",
        "results": "results",
        "methods": "methods",
        "unheaded main text": "unheaded_main_text",
        "references": "references",
    }
    return aliases.get(normalized, normalized)


def canonical_label_for_heading_key(key: str) -> str:
    labels = {
        "acknowledgements": "Acknowledgements",
        "competing_interests": "Competing interests",
        "author_contributions": "Author contributions",
        "data_availability": "Data availability",
        "code_availability": "Code availability",
        "discussion_or_outlook": "Discussion / Outlook",
        "introduction": "Introduction",
        "results": "Results",
        "methods": "Methods",
        "unheaded_main_text": "Unheaded main text",
        "references": "References",
    }
    return labels.get(key, key.replace("_", " ").title())


def load_corpus_documents(recipe: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    output_dir = resolve_project_path(recipe["output_dir"])
    manifest = load_json(output_dir / "manifest.json")
    documents: list[dict[str, Any]] = []
    for item in manifest["documents"]:
        documents.append(load_json(resolve_project_path(item["output_path"])))
    return manifest, documents


def collect_empirical_summary(documents: list[dict[str, Any]]) -> dict[str, Any]:
    empirical_docs = [doc for doc in documents if doc["kind"] == "empirical_paper"]

    title_words: list[int] = []
    title_characters: list[int] = []
    abstract_words: list[int] = []
    body_words: list[int] = []
    section_counts: list[int] = []
    figure_counts: list[int] = []
    table_counts: list[int] = []
    equation_totals: list[int] = []
    reference_counts: list[int] = []
    figure_caption_words: list[int] = []
    table_caption_words: list[int] = []

    normalized_heading_counter: Counter[str] = Counter()
    journal_counter: Counter[str] = Counter()

    for doc in empirical_docs:
        journal_counter[doc["paper_metadata"]["journal"]["name"]] += 1
        title = doc["content"].get("title_text") or ""
        if title:
            title_words.append(len(title.split()))
            title_characters.append(len(title))
        abstract_word_count = int(doc["stats"].get("word_count_abstract", 0))
        if abstract_word_count > 0:
            abstract_words.append(abstract_word_count)
        body_words.append(int(doc["stats"].get("word_count_body_text", 0)))
        section_counts.append(int(doc["stats"].get("section_count", 0)))
        figure_counts.append(int(doc["stats"].get("figure_count", 0)))
        table_counts.append(int(doc["stats"].get("table_count", 0)))
        equation_totals.append(int(doc["content"].get("equation_environment_count_total", 0)))
        reference_counts.append(len(doc["content"].get("citation_keys_all", [])))

        for figure in doc["content"].get("figures", []):
            caption_text = figure.get("caption_text") or ""
            if caption_text:
                figure_caption_words.append(len(caption_text.split()))
        for table in doc["content"].get("tables", []):
            caption_text = table.get("caption_text") or ""
            if caption_text:
                table_caption_words.append(len(caption_text.split()))

        for section in doc["content"].get("sections", []):
            normalized_heading_counter[normalize_heading_key(section["heading_text"])] += 1

    common_headings = [
        {
            "heading_key": key,
            "label": canonical_label_for_heading_key(key),
            "document_frequency": count,
        }
        for key, count in normalized_heading_counter.most_common(15)
    ]

    return {
        "empirical_document_count": len(empirical_docs),
        "journals": dict(journal_counter),
        "title_word_count": summarize_numeric(title_words),
        "title_character_count": summarize_numeric(title_characters),
        "abstract_word_count": summarize_numeric(abstract_words),
        "body_word_count": summarize_numeric(body_words),
        "section_count": summarize_numeric(section_counts),
        "figure_count": summarize_numeric(figure_counts),
        "table_count": summarize_numeric(table_counts),
        "equation_environment_count_total": summarize_numeric(equation_totals),
        "reference_count_from_citation_keys": summarize_numeric(reference_counts),
        "figure_caption_word_count": summarize_numeric(figure_caption_words),
        "table_caption_word_count": summarize_numeric(table_caption_words),
        "common_headings": common_headings,
        "notes": [
            "Empirical body-word counts are inflated because many arXiv sources include Methods, appendices, or embedded supplementary sections.",
            "Normative article budgets from the formatting guide should override raw empirical body length distributions when they conflict.",
        ],
    }


def extract_template_evidence(template_doc: dict[str, Any]) -> list[dict[str, str]]:
    directives = template_doc["latex_metadata"].get("comment_directives", [])
    selected = []
    needles = (
        "do not use \\input",
        "single .tex document",
        "attached separately",
        "not embedded",
    )
    for directive in directives:
        lowered = directive.casefold()
        if any(needle in lowered for needle in needles):
            selected.append(
                {
                    "source_type": "latex_template",
                    "evidence": directive,
                }
            )
    return selected


def build_nature_family_rules(empirical: dict[str, Any], template_doc: dict[str, Any]) -> dict[str, Any]:
    title_median_words = empirical["title_word_count"]["median"]
    abstract_median_words = empirical["abstract_word_count"]["median"]
    figure_legend_p90 = empirical["figure_caption_word_count"]["p90"]
    reference_median = empirical["reference_count_from_citation_keys"]["median"]
    common_heading_labels = [item["label"] for item in empirical["common_headings"][:10]]

    return {
        "status": "bootstrap_distilled_v1",
        "distillation_method": {
            "mode": "deterministic_bootstrap",
            "description": "Bootstrapped from normative Nature guide/template constraints plus empirical corpus statistics.",
        },
        "abstract_rules": {
            "document_role": "summary_paragraph",
            "normative": {
                "ideal_word_ceiling": 200,
                "audience": "broad_scientific_readership",
                "must_be_separate_from_main_text": True,
                "avoid_numbers_unless_essential": True,
                "avoid_abbreviations_unless_essential": True,
                "avoid_acronyms_unless_essential": True,
                "avoid_measurements_unless_essential": True,
                "must_not_include_citations": True,
                "recommended_move_phrase": "Here we show",
                "recommended_structure": [
                    "2-3 sentences of basic-level field introduction",
                    "brief background and rationale",
                    "single-sentence statement of main conclusion",
                    "2-3 sentences of broader field context",
                ],
            },
            "empirical_reference": {
                "median_word_count": abstract_median_words,
                "p75_word_count": empirical["abstract_word_count"]["p75"],
                "max_word_count_in_corpus": empirical["abstract_word_count"]["max"],
            },
            "generation_policy": {
                "prefer_normative_over_empirical": True,
                "target_word_range": [150, 200],
                "compression_priority": [
                    "remove implementation detail before removing main claim",
                    "explain significance in plain language before adding technical qualifiers",
                ],
            },
        },
        "title_rules": {
            "normative": {
                "soft_character_ceiling": 75,
                "should_not_include_numbers": True,
                "should_not_include_acronyms": True,
                "should_not_include_abbreviations": True,
                "should_not_include_punctuation": True,
                "should_balance_indexability_and_broad_readability": True,
            },
            "empirical_reference": {
                "median_word_count": title_median_words,
                "max_word_count_in_corpus": empirical["title_word_count"]["max"],
                "median_character_count": empirical["title_character_count"]["median"],
            },
            "generation_policy": {
                "prefer_plain_english_for_cross-disciplinary_readers": True,
                "prefer_short_high-density noun phrases": True,
            },
        },
        "section_order_rules": {
            "normative_sequence": [
                "title",
                "authors",
                "affiliations",
                "bold_first_paragraph",
                "main_text",
                "main_references",
                "tables",
                "figure_legends",
                "methods",
                "methods_references",
                "acknowledgements",
                "funding_statement",
                "author_contributions",
                "competing_interests",
                "additional_information",
                "extended_data_legends",
            ],
            "subheading_max_characters": 40,
            "empirical_reference": {
                "most_common_headings": common_heading_labels,
            },
            "generation_policy": {
                "allow_journal_specific_overrides": True,
                "keep_methods_after_figure_legends": True,
            },
        },
        "figure_rules": {
            "normative": {
                "prefer_small_simple_figures": True,
                "avoid_unnecessary_panels": True,
                "standard_sizes_mm": {
                    "single_column_width": 90,
                    "double_column_width": 180,
                    "page_depth": 170,
                },
                "axis_label_style": "lower_case_with_first_letter_capitalized_no_full_stop",
                "units_require_space_after_number": True,
                "define_unusual_units_in_legend": True,
            },
            "generation_policy": {
                "prefer_text_over_micro-panels_when_claim_is_simple": True,
                "prefer_extended_data_for_supporting_complexity": True,
            },
        },
        "figure_legend_rules": {
            "normative": {
                "word_ceiling": 300,
                "must_start_with_brief_whole_figure_title": True,
                "must_describe_each_panel_and_symbols": True,
                "must_define_error_bars_and_statistics": True,
                "must_avoid_methods_detail_if_methods_section_exists": True,
            },
            "empirical_reference": {
                "median_word_count": empirical["figure_caption_word_count"]["median"],
                "p90_word_count": figure_legend_p90,
                "max_word_count_in_corpus": empirical["figure_caption_word_count"]["max"],
            },
            "generation_policy": {
                "prefer_claim_first_then_panel_walkthrough": True,
                "keep_legend_self-contained_without_becoming_methodology_dump": True,
            },
        },
        "table_rules": {
            "normative": {
                "require_short_one_line_bold_title": True,
                "keep_tables_as_small_as_possible": True,
            },
            "empirical_reference": {
                "median_caption_word_count": empirical["table_caption_word_count"]["median"],
                "max_caption_word_count_in_corpus": empirical["table_caption_word_count"]["max"],
            },
        },
        "equation_rules": {
            "normative": {
                "use_display_equations_only_when_they_carry_argumentative_weight": True,
                "move_heavy_derivations_to_methods_or_supplementary_material": True,
                "prefer_standard_latex_environments": [
                    "equation",
                    "align",
                ],
                "label_only_equations_that_will_be_referenced": True,
            },
            "empirical_reference": {
                "median_equation_environment_count": empirical["equation_environment_count_total"]["median"],
                "max_equation_environment_count_in_corpus": empirical["equation_environment_count_total"]["max"],
            },
        },
        "reference_rules": {
            "normative": {
                "main_text_reference_soft_max": 50,
                "numbering_is_sequential": True,
                "citation_style": "superscript_not_bracketed",
                "article_titles_required_in_reference_list": True,
                "article_titles_upright": True,
                "journal_titles_italic_and_abbreviated": True,
                "volume_numbers_bold": True,
                "recognized_preprints_allowed": True,
            },
            "empirical_reference": {
                "median_reference_key_count": reference_median,
                "max_reference_key_count_in_corpus": empirical["reference_count_from_citation_keys"]["max"],
            },
            "generation_policy": {
                "prefer_bibtex_keys_over_manually_written_numbers": True,
                "continue_numbering_through_methods_and_extended_data": True,
            },
        },
        "methods_rules": {
            "normative": {
                "must_follow_figure_legends": True,
                "soft_word_ceiling": 3000,
                "must_use_short_bold_subheadings": True,
                "methods_references_continue_main_numbering": True,
                "cannot_contain_figures": True,
                "cannot_contain_tables": True,
                "include_separate_data_and_code_availability_statements": True,
            },
            "empirical_reference": {
                "methods_heading_document_frequency": next(
                    (item["document_frequency"] for item in empirical["common_headings"] if item["heading_key"] == "methods"),
                    0,
                ),
            },
        },
        "submission_rules": {
            "normative": {
                "single_tex_file_required_for_final_textual_material": True,
                "avoid_input_or_include_in_final_submission": True,
                "figure_legends_listed_after_main_reference_list": True,
                "figure_files_submitted_separately": True,
                "include_line_numbers_for_review_text": True,
            },
            "template_evidence": extract_template_evidence(template_doc),
        },
        "caption_rules": {
            "figure_captions_follow_figure_legend_rules": True,
            "table_captions_require_short_title": True,
            "prefer_claim_first_structure": True,
        },
        "prose_rules": {
            "source_priority": "formatting_guide",
            "normative_constraints": {
                "audience": "Scientists outside the immediate sub-discipline.",
                "clarity_policy": "Write clearly and simply for broad scientific readership.",
                "jargon_policy": "Avoid technical jargon where possible; explain essential specialized terms concisely.",
                "abbreviation_policy": "Keep abbreviations to a minimum, especially in titles and summary paragraphs.",
                "nomenclature_policy": "Prefer internationally agreed nomenclature when such standards exist.",
            },
            "generation_policy": {
                "prefer_direct_evidence_linked_sentences": True,
                "avoid_marketing_or_hype_tone": True,
            },
        },
        "latex_conventions": {
            "template_family": "Springer Nature sn-article / sn-jnl",
            "submission_packaging": {
                "single_tex_file_required": True,
                "avoid_input_include_in_final_submission": True,
                "figures_attached_separately": True,
            },
            "recommended_environment_set": [
                "abstract",
                "section",
                "subsection",
                "figure",
                "table",
                "equation",
                "align",
            ],
            "template_directive_evidence": extract_template_evidence(template_doc),
        },
        "banned_lexicon": [
            "open a new avenue",
            "shed light",
            "gain a comprehensive understanding",
            "crucial role",
            "pivotal",
            "profound",
            "unprecedented",
            "cornerstone",
            "journey",
            "heartfelt",
            "empower",
            "ignite",
        ],
        "preferred_verbs": [
            "show",
            "demonstrate",
            "report",
            "find",
            "identify",
            "observe",
            "measure",
            "reveal",
            "enable",
            "support",
            "indicate",
        ],
        "validation_checks": [
            {
                "id": "title_length",
                "severity": "error",
                "description": "Flag titles above the Nature-family soft 75-character ceiling.",
            },
            {
                "id": "title_token_hygiene",
                "severity": "warning",
                "description": "Flag titles with numbers, acronyms, abbreviations, or punctuation unless explicitly justified.",
            },
            {
                "id": "summary_word_budget",
                "severity": "error",
                "description": "Flag summary paragraphs that exceed 200 words.",
            },
            {
                "id": "summary_structure",
                "severity": "warning",
                "description": "Check that the summary follows intro, rationale, main conclusion, and broader context structure.",
            },
            {
                "id": "summary_token_hygiene",
                "severity": "warning",
                "description": "Check that the summary avoids nonessential numbers, acronyms, abbreviations, and measurements.",
            },
            {
                "id": "subheading_length",
                "severity": "warning",
                "description": "Flag subheadings longer than 40 characters.",
            },
            {
                "id": "methods_position",
                "severity": "error",
                "description": "Ensure Methods appears after figure legends.",
            },
            {
                "id": "methods_no_display_items",
                "severity": "error",
                "description": "Ensure Methods contains no figures or tables.",
            },
            {
                "id": "data_availability_statement",
                "severity": "warning",
                "description": "Check that the manuscript includes a Data availability statement when required by the target profile.",
            },
            {
                "id": "code_availability_statement",
                "severity": "warning",
                "description": "Check that the manuscript includes a Code availability statement when required by the target profile.",
            },
            {
                "id": "figure_legend_word_budget",
                "severity": "error",
                "description": "Flag figure legends above 300 words.",
            },
            {
                "id": "figure_legend_statistics_defined",
                "severity": "warning",
                "description": "Check that error bars and statistics are defined in figure legends.",
            },
            {
                "id": "reference_sequential_numbering",
                "severity": "error",
                "description": "Ensure references are numbered in first-appearance order and continue through Methods if needed.",
            },
            {
                "id": "reference_superscript_style",
                "severity": "warning",
                "description": "Check that in-text references use superscript style rather than bracketed numbering.",
            },
            {
                "id": "single_tex_submission",
                "severity": "error",
                "description": "Flag multi-file text submissions that violate the single-.tex packaging rule.",
            },
            {
                "id": "no_input_include_in_final_submission",
                "severity": "error",
                "description": "Flag use of \\input or \\include in final text submissions.",
            },
            {
                "id": "figure_files_separate",
                "severity": "warning",
                "description": "Check that final accepted figure files are not treated as embedded-only assets.",
            },
            {
                "id": "figure_axis_label_style",
                "severity": "warning",
                "description": "Check figure axis labels for Nature-style capitalization and punctuation.",
            },
            {
                "id": "units_with_space",
                "severity": "warning",
                "description": "Check that numbers and units are separated by a space.",
            },
            {
                "id": "banned_lexicon_scan",
                "severity": "warning",
                "description": "Scan for AI-ish or inflated phrases that violate the distilled tone.",
            },
        ],
    }


def build_bootstrap_report(
    profile: dict[str, Any],
    recipe: dict[str, Any],
    corpus_manifest: dict[str, Any],
    documents: list[dict[str, Any]],
    empirical_summary: dict[str, Any],
) -> dict[str, Any]:
    template_doc = next(doc for doc in documents if doc["document_id"] == "template_sn_article")
    guide_doc = next(doc for doc in documents if doc["document_id"] == "guide_nature_formatting")
    target_journals = profile.get("scope", {}).get("journals", [])
    observed_journals = sorted(empirical_summary["journals"].keys())
    return {
        "profile_name": profile["profile_name"],
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "recipe_path": relative_to_project(resolve_project_path(profile["config_links"]["corpus_recipe"])),
        "source_precedence": recipe["source_precedence"],
        "corpus": {
            "corpus_name": corpus_manifest["corpus_name"],
            "document_count": corpus_manifest["document_count"],
            "documents_by_kind": corpus_manifest["documents_by_kind"],
        },
        "journal_coverage": {
            "targeted": target_journals,
            "observed_in_empirical_corpus": observed_journals,
            "missing_from_empirical_corpus": sorted(set(target_journals) - set(observed_journals)),
        },
        "empirical_summary": empirical_summary,
        "template_evidence": extract_template_evidence(template_doc),
        "guide_evidence": [
            {
                "source_type": "formatting_guide",
                "constraint": "summary_paragraph",
                "evidence": "Articles start with a fully referenced summary paragraph, ideally of no more than 200 words.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "title_length",
                "evidence": "Titles do not exceed two lines in print, equating to 75 characters including spaces.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "subheading_length",
                "evidence": "Subheadings may be up to 40 characters including spaces.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "methods_position",
                "evidence": "The Methods section is in the main text file, following the figure legends.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "methods_no_display_items",
                "evidence": "The Methods section cannot contain figures or tables.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "figure_legend_budget",
                "evidence": "Each figure legend should begin with a brief title and be fewer than 300 words.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "reference_style",
                "evidence": "References are numbered sequentially and cited as superscripts rather than brackets.",
            },
            {
                "source_type": "formatting_guide",
                "constraint": "figure_size",
                "evidence": "Nature standard figure sizes are 90 mm single column and 180 mm double column.",
            },
        ],
        "template_summary": {
            "documentclass": template_doc["latex_metadata"].get("documentclass"),
            "include_directives": template_doc["latex_metadata"].get("include_directives", []),
            "selected_comment_directives": extract_template_evidence(template_doc),
        },
        "guide_sections": [section["heading_text"] for section in guide_doc["content"]["sections"]],
    }


def bootstrap_profile(profile: dict[str, Any], recipe: dict[str, Any], report_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    corpus_manifest, documents = load_corpus_documents(recipe)
    empirical_summary = collect_empirical_summary(documents)
    template_doc = next(doc for doc in documents if doc["document_id"] == "template_sn_article")
    nature_rules = build_nature_family_rules(empirical_summary, template_doc)
    artifacts = discover_delivery_artifacts(profile["profile_name"])
    delivery_status = {
        "skill_authored": artifacts["skill_file"].exists(),
        "adapters_generated": artifacts["cursor_adapter"].exists(),
        "validators_complete": artifacts["validator_script"].exists(),
    }

    profile["status"] = nature_rules["status"]
    profile["schema_version"] = "0.2"
    config_links = profile.setdefault("config_links", {})
    config_links["bootstrap_report"] = relative_to_project(report_path)
    config_links["codex_skill_dir"] = relative_to_project(artifacts["skill_dir"])
    config_links["codex_skill"] = relative_to_project(artifacts["skill_file"])
    config_links["codex_skill_profile_reference"] = relative_to_project(artifacts["profile_reference"])
    config_links["codex_skill_examples_reference"] = relative_to_project(artifacts["examples_reference"])
    config_links["validator_script"] = relative_to_project(artifacts["validator_script"])
    config_links["adapter_renderer_script"] = relative_to_project(artifacts["adapter_renderer_script"])
    if artifacts["cursor_adapter"].exists():
        config_links["cursor_adapter"] = relative_to_project(artifacts["cursor_adapter"])
    profile["distillation_artifacts"] = {
        **profile.get("distillation_artifacts", {}),
        "bootstrap_generated_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "bootstrap_report": relative_to_project(report_path),
        "empirical_document_count": empirical_summary["empirical_document_count"],
        "distillation_method": nature_rules["distillation_method"],
        "journal_coverage": {
            "targeted": profile.get("scope", {}).get("journals", []),
            "observed_in_empirical_corpus": sorted(empirical_summary["journals"].keys()),
            "missing_from_empirical_corpus": sorted(set(profile.get("scope", {}).get("journals", [])) - set(empirical_summary["journals"].keys())),
        },
    }
    prior_state = profile.get("distillation_state", {})
    profile["distillation_state"] = {
        "section_corpus_ready": bool(prior_state.get("section_corpus_ready", True)),
        "teacher_distilled": True,
        "skill_authored": delivery_status["skill_authored"],
        "adapters_generated": delivery_status["adapters_generated"],
        "validators_complete": delivery_status["validators_complete"],
        "profile_bootstrapped": True,
        "validator_smoke_tested": bool(prior_state.get("validator_smoke_tested", False)),
    }
    for key in (
        "abstract_rules",
        "title_rules",
        "section_order_rules",
        "figure_rules",
        "figure_legend_rules",
        "table_rules",
        "equation_rules",
        "reference_rules",
        "methods_rules",
        "submission_rules",
        "caption_rules",
        "prose_rules",
        "latex_conventions",
        "banned_lexicon",
        "preferred_verbs",
        "validation_checks",
    ):
        profile[key] = nature_rules[key]
    profile["notes"] = [
        "Bootstrapped from the Nature family optics section corpus plus official template and formatting guide.",
        "This is a first executable profile. Future iterations can add journal-specific overrides or stronger teacher-model synthesis.",
    ]

    report = build_bootstrap_report(profile, recipe, corpus_manifest, documents, empirical_summary)
    return profile, report


def main() -> int:
    args = parse_args()
    profile_path = args.profile.resolve()
    recipe_path = args.recipe.resolve()
    report_path = args.report.resolve()

    profile = load_json(profile_path)
    recipe = load_json(recipe_path)

    updated_profile, report = bootstrap_profile(profile, recipe, report_path)
    write_json(profile_path, updated_profile)
    write_json(report_path, report)

    print(f"Updated style profile: {profile_path}")
    print(f"Wrote bootstrap report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
