#!/usr/bin/env python3
"""Canonical target-scoped repository paths used by release-facing scripts."""

from __future__ import annotations

from pathlib import Path


DEFAULT_TARGET_ID = "nature_family_optics"


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def target_data_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return project_root() / "data" / "targets" / target_id


def target_artifact_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return project_root() / "artifacts" / "targets" / target_id


def normative_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_data_root(target_id) / "normative"


def template_dir(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return normative_root(target_id) / "sn-article-template"


def template_tex_path(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return template_dir(target_id) / "sn-article.tex"


def formatting_guide_path(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return template_dir(target_id) / "Formatting guide.md"


def raw_sources_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_data_root(target_id) / "raw_sources"


def discovery_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_artifact_root(target_id) / "discovery"


def discovery_results_json_path(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return discovery_root(target_id) / "milestone1_results.json"


def discovery_results_text_path(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return discovery_root(target_id) / "milestone1_results.txt"


def download_manifest_path(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return discovery_root(target_id) / "download_manifest.json"


def section_corpus_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_artifact_root(target_id) / "section_corpus"


def manuscript_packs_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_artifact_root(target_id) / "manuscript_packs"


def sample_manuscript_pack_dir(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return manuscript_packs_root(target_id) / f"{target_id}_sample"


def style_profile_artifacts_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_artifact_root(target_id) / "style_profile_artifacts"


def normalized_manuscripts_root(target_id: str = DEFAULT_TARGET_ID) -> Path:
    return target_artifact_root(target_id) / "normalized_manuscripts"
