#!/usr/bin/env python3
"""Validate a manuscript_pack against the active style-profile contract."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from target_layout import sample_manuscript_pack_dir


DEFAULT_SAMPLE_PACK = str(sample_manuscript_pack_dir())


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description="Validate a manuscript_pack directory against the active style profile.")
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
        "--output-json",
        "--json-output",
        dest="output_json",
        type=Path,
        default=None,
        help="Optional path to a JSON validation report.",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def make_issue(level: str, check_id: str, message: str) -> dict[str, str]:
    return {"level": level, "check_id": check_id, "message": message}


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path.resolve()
    return (project_root() / path).resolve()


def infer_profile_path(pack_dir: Path, explicit_profile: Path | None) -> Path:
    if explicit_profile is not None:
        return explicit_profile.resolve()
    target_profile_path = pack_dir / "target_profile.json"
    target_profile = load_json(target_profile_path)
    style_profile_path = target_profile.get("style_profile_path")
    if not style_profile_path:
        raise KeyError("target_profile.json is missing style_profile_path")
    return resolve_repo_path(style_profile_path)


def has_latex_residue(text: str) -> bool:
    if not text.strip():
        return False
    if any(token in text for token in ("\\", "[CITATION:", "[REF:")):
        return True
    if text.count("$") % 2 == 1:
        return True
    if "{" in text or "}" in text:
        return True
    return False


def validate_pack(pack_dir: Path, profile: dict[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    contract = profile.get("manuscript_pack", {})

    required_root_files = contract.get("required_root_files", [])
    required_root_directories = contract.get("required_root_directories", [])
    for relative_path in required_root_files:
        if not (pack_dir / relative_path).is_file():
            issues.append(make_issue("error", "required_root_file", f"Missing required root file: {relative_path}"))
    for relative_path in required_root_directories:
        if not (pack_dir / relative_path).is_dir():
            issues.append(make_issue("error", "required_root_directory", f"Missing required root directory: {relative_path}"))

    manifest_path = pack_dir / "manifest.json"
    claims_path = pack_dir / "claims.json"
    outline_path = pack_dir / "outline.md"
    target_profile_path = pack_dir / "target_profile.json"
    bibliography_path = pack_dir / contract.get("bibliography_file", "refs/library.bib")

    manifest = load_json(manifest_path)
    claims = load_json(claims_path)
    target_profile = load_json(target_profile_path)
    outline_text = read_text(outline_path)

    if manifest.get("contract_name") != "manuscript_pack":
        issues.append(make_issue("error", "manifest_contract_name", "manifest.json contract_name must be 'manuscript_pack'."))
    if manifest.get("style_profile_name") != profile.get("profile_name"):
        issues.append(make_issue("error", "manifest_profile_name", "manifest.json style_profile_name does not match the active style profile."))
    if manifest.get("target_spec_id") != profile.get("target_spec_id"):
        issues.append(make_issue("warning", "manifest_target_spec", "manifest.json target_spec_id differs from the active style profile."))

    if target_profile.get("input_contract_version") != contract.get("contract_version"):
        issues.append(make_issue("error", "target_profile_contract_version", "target_profile.json input_contract_version does not match the style-profile contract."))
    if target_profile.get("style_profile_name") != profile.get("profile_name"):
        issues.append(make_issue("error", "target_profile_profile_name", "target_profile.json style_profile_name does not match the active style profile."))

    for field_name in contract.get("target_profile_fields", []):
        if field_name not in target_profile:
            issues.append(make_issue("error", "target_profile_fields", f"target_profile.json is missing required field '{field_name}'."))

    for label, relative_path in manifest.get("files", {}).items():
        if isinstance(relative_path, list):
            for item in relative_path:
                if not (pack_dir / item).exists():
                    issues.append(make_issue("error", "manifest_file_path", f"manifest.json lists a missing file for {label}: {item}"))
        else:
            if not (pack_dir / str(relative_path)).exists():
                issues.append(make_issue("error", "manifest_file_path", f"manifest.json lists a missing file for {label}: {relative_path}"))

    if not bibliography_path.exists():
        issues.append(make_issue("error", "bibliography_file", f"Bibliography file is missing: {bibliography_path.relative_to(pack_dir)}"))
    elif bibliography_path.stat().st_size == 0:
        issues.append(make_issue("error", "bibliography_file", "Bibliography file exists but is empty."))

    if "## Section Outline" not in outline_text:
        issues.append(make_issue("warning", "outline_structure", "outline.md does not contain the expected 'Section Outline' heading."))

    allowed_claim_roles = set(contract.get("claim_roles", []))
    claim_roles_present: set[str] = set()
    for claim in claims.get("claims", []):
        claim_id = claim.get("claim_id", "<unknown>")
        role = claim.get("role", "")
        text = claim.get("text", "")
        claim_roles_present.add(role)
        if role not in allowed_claim_roles:
            issues.append(make_issue("error", "claim_role", f"{claim_id} uses unsupported role '{role}'."))
        if not text.strip():
            issues.append(make_issue("error", "claim_text", f"{claim_id} has empty text."))
        elif has_latex_residue(text):
            issues.append(make_issue("warning", "claim_latex_residue", f"{claim_id} still contains LaTeX or placeholder residue."))
        elif len(text) < 40:
            issues.append(make_issue("warning", "claim_text_length", f"{claim_id} may be too short to serve as a drafting anchor."))
    for required_role in allowed_claim_roles:
        if required_role not in claim_roles_present:
            issues.append(make_issue("warning", "claim_role_missing", f"claims.json does not contain a '{required_role}' claim."))

    section_anchors = claims.get("section_anchors", [])
    if not section_anchors:
        issues.append(make_issue("error", "section_anchors", "claims.json does not contain section_anchors."))

    figure_paths = manifest.get("files", {}).get("figures", [])
    for relative_path in figure_paths:
        payload = load_json(pack_dir / relative_path)
        if not payload.get("figure_id"):
            issues.append(make_issue("error", "figure_payload", f"{relative_path} is missing figure_id."))
        if not payload.get("caption_text", "").strip():
            issues.append(make_issue("warning", "figure_caption", f"{relative_path} has empty caption_text."))
        if not payload.get("guardrails"):
            issues.append(make_issue("warning", "figure_guardrails", f"{relative_path} has no guardrails."))

    actual_figure_files = sorted(str(path.relative_to(pack_dir)) for path in (pack_dir / "figures").glob("figure_*.json"))
    if sorted(figure_paths) != actual_figure_files:
        issues.append(make_issue("warning", "figure_manifest_mismatch", "manifest.json figure list does not exactly match the files present under figures/."))

    stats = {
        "claim_count": len(claims.get("claims", [])),
        "section_anchor_count": len(section_anchors),
        "figure_count": len(actual_figure_files),
        "bibliography_size_bytes": bibliography_path.stat().st_size if bibliography_path.exists() else 0,
    }
    return {
        "pack_dir": str(pack_dir.resolve()),
        "profile_name": profile.get("profile_name"),
        "ok": not any(issue["level"] == "error" for issue in issues),
        "issues": issues,
        "stats": stats,
    }


def main() -> int:
    args = parse_args()
    pack_dir = args.pack_dir.resolve()
    profile_path = infer_profile_path(pack_dir, args.profile)
    profile = load_json(profile_path)
    report = validate_pack(pack_dir, profile)

    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output_json:
        args.output_json.resolve().write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
