---
name: nature-family-optics
description: Use when drafting or revising optics papers in the Nature family, including external manuscript normalization from .tex/.md/.txt, manuscript-pack intake, summary-paragraph writing, section restructuring, figure legend editing, LaTeX packaging discipline, and style validation.
---

# Nature Family Optics

Use this skill when the active target profile is `nature_family_optics` or when the manuscript aims for Nature-family optics venues and needs broad-readership scientific style.

## Workflow

Before drafting or revising:
1. Ensure the target-local assets expected by the public repository are in place. If the official Nature template package or raw source downloads are missing, follow `../../docs/target-asset-setup.md` before proceeding.
2. If the source manuscript is `.tex` from another template, `.md`, or `.txt`, normalize it first with `scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`.
3. Read `references/input_normalization.md` when you need to understand what the normalization step preserves and what still needs follow-up editing.
4. If a `manuscript_pack` is available, read `manifest.json`, `target_profile.json`, `outline.md`, and `claims.json` first.
5. Validate the pack with `scripts/validate_manuscript_pack.py --pack-dir <manuscript_pack_dir>` before using it as drafting input.
6. Read `references/profile.md` for the operative rules.
7. Read `references/actions.md` to choose the right drafting action.
8. Read `references/corpus_patterns.md` when you need empirical cues distilled from the 20-paper sample-room corpus.
9. Read `references/examples.md` if you need compact writing patterns.
10. Read `references/section_rewrite_adapters.md` when you need a finer-grained rewrite plan for a specific section type.
11. Confirm that the active profile is `configs/style_profiles/nature_family_optics.json`.

During drafting:
1. Use the pack outline to preserve section order and the pack claims to preserve evidence anchors.
2. Render an action-specific brief with `scripts/render_writing_brief.py` before drafting titles, summaries, sections, or figure legends.
3. Write for cross-disciplinary scientific readers, not only domain insiders.
4. Treat the summary paragraph, figure legends, Methods placement, and reference style as hard constraints.
5. Prefer direct verbs such as `show`, `demonstrate`, `report`, `find`, and `observe`.
6. Avoid inflated AI-ish phrasing listed in the profile.

After drafting:
1. Run `scripts/validate_manuscript.py --manuscript <main.tex>`.
   In the current PaperStyle repository, this validator now performs both static style checks and a real LaTeX compilation check by default.
   Use `--skip-compile-check` only when you explicitly need a portability-only static pass.
2. If you started from a pack, keep figures, bibliography, and section order aligned with the pack manifest.
3. Fix all reported errors before finalizing.
4. Treat warnings as style debt unless there is a manuscript-specific justification.

## Quick Start

1. If the source is not already Nature-style single-file LaTeX, normalize it with `scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`.
2. Build a drafting pack from a section-corpus document with `scripts/build_manuscript_pack.py --document <section_doc.json> --output-dir <pack_dir>`.
3. Validate the resulting pack with `scripts/validate_manuscript_pack.py --pack-dir <pack_dir>`.
4. Render a drafting brief with `scripts/render_writing_brief.py --pack-dir <pack_dir> --action <title|summary|section|figure-legend>`.
5. Validate a manuscript with `scripts/validate_manuscript.py --manuscript <main.tex>`.
   If you want a direct compile-only pass, use `scripts/compile_latex_manuscript.py --manuscript <main.tex>`.
6. For a smoke test of the bundled sample-room flow, run `scripts/run_skill_pipeline.py --sample`.

## Files

- Primary rules: `references/profile.md`
- Input normalization: `references/input_normalization.md`
- Action guide: `references/actions.md`
- Empirical corpus cues: `references/corpus_patterns.md`
- Pattern prompts: `references/examples.md`
- Section rewrite adapters: `references/section_rewrite_adapters.md`
- Workflow runner: `scripts/run_skill_pipeline.py`
- Corpus-pattern distiller: `scripts/distill_corpus_writing_patterns.py`
- Validator: `scripts/validate_manuscript.py`
- Compiler: `scripts/compile_latex_manuscript.py`
- Pack builder: `scripts/build_manuscript_pack.py`
- Pack validator: `scripts/validate_manuscript_pack.py`
- Manuscript normalizer: `scripts/normalize_manuscript.py`
- Brief renderer: `scripts/render_writing_brief.py`
- Adapter seed: `scripts/render_adapters.py`
