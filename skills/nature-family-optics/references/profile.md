# Nature Family Optics Profile

This reference summarizes the current executable profile in `configs/style_profiles/nature_family_optics.json`.

## Scope

- Publisher family: Springer Nature / Nature family
- Domain emphasis: optics, photonics
- Current sample-room corpus: 20 empirical papers + 1 official template + 1 formatting guide
- Canonical input data now live under `data/targets/nature_family_optics/`
- Canonical generated artifacts now live under `artifacts/targets/nature_family_optics/`

## Input Contract

- For end-to-end drafting, prefer a reusable `manuscript_pack` rather than ad hoc prompts.
- A minimal pack should contain:
  `manifest.json`, `outline.md`, `claims.json`, `figures/*.json`, `refs/library.bib`, and `target_profile.json`.
- The pack contract is generic and is meant to survive target changes such as publisher, field, journal family, or author scope.
- The current sample pack can be generated with `codes/build_manuscript_pack.py`.
- The current 20-paper empirical cue layer is summarized in `references/corpus_patterns.md`.

## Title

- Keep titles within a soft ceiling of 75 characters.
- Avoid numbers, acronyms, abbreviations, and punctuation unless essential.
- Prefer plain English and cross-disciplinary readability over insider shorthand.

## Summary Paragraph

- Treat the abstract as a Nature-style summary paragraph for broad scientific readers.
- Target roughly 150-200 words.
- Keep citations, equations, abbreviations, and measurements out unless essential.
- Prefer the structure:
  1. basic field introduction
  2. background / rationale
  3. main conclusion
  4. broader significance

## Section Order

- Preferred high-level order:
  `title -> authors -> affiliations -> bold first paragraph -> main text -> references -> tables -> figure legends -> methods -> methods references -> acknowledgements -> funding -> author contributions -> competing interests -> additional information -> extended data legends`
- Keep subheadings within 40 characters where possible.

## Figure Legends

- Start with a brief whole-figure title.
- Then walk through panels and symbols.
- Define all error bars and statistics in the legend.
- Keep legends under 300 words.
- Do not dump methods detail into legends when a Methods section exists.

## Figures And Tables

- Prefer small, simple figures over crowded composites.
- Nature standard target widths are 90 mm for single-column and 180 mm for double-column figures.
- Axis labels should use lower-case style with the first letter capitalized and no full stop.
- Keep a space between numbers and units.
- Tables should have a short one-line title and stay compact.

## Methods

- Methods belong after figure legends.
- Methods should use short bold subsections.
- Methods cannot contain figures or tables.
- Data availability and code availability statements should be explicit.

## References

- Use sequential numbering.
- In text, citations should be superscript rather than bracketed numbering.
- Prefer BibTeX keys and compiled numbering over hand-written numeric references.
- Article titles belong in the reference list.

## LaTeX Packaging

- Final textual material should live in a single `.tex` file.
- Avoid `\input` and `\include` in final submission packaging.
- Figure files should be managed as separate assets for final submission.
- In the current repository, compilation is part of the default validation loop.
- The project-level `.latexmkrc` and `scripts/compile_latex_manuscript.py` handle template search paths such as `data/targets/nature_family_optics/normative/sn-article-template/bst`.

## Manuscript Pack Contract

- When a `manuscript_pack` is available, treat it as the structured drafting input rather than as optional background notes.
- Read `manifest.json` first to confirm the active profile, source document, bibliography path, and figure inventory.
- Use `outline.md` to preserve section order, `claims.json` to preserve evidence anchors, and `figures/*.json` to keep caption scope aligned with the original figure evidence.
- Validate the pack with `scripts/validate_manuscript_pack.py` before drafting if the pack was generated or edited manually.
- Render action-specific briefs with `scripts/render_writing_brief.py` before drafting titles, summaries, sections, or figure legends.
- For an end-to-end smoke test of the bundled sample-room flow, run `scripts/run_skill_pipeline.py --sample`.
- If you need an isolated compile-only pass, run `scripts/compile_latex_manuscript.py --manuscript <main.tex>`.

## Tone

- Prefer direct verbs: `show`, `demonstrate`, `report`, `find`, `identify`, `observe`, `measure`, `reveal`, `enable`, `support`, `indicate`.
- Avoid inflated phrases such as:
  `open a new avenue`, `shed light`, `gain a comprehensive understanding`, `crucial role`, `pivotal`, `profound`, `unprecedented`, `cornerstone`.
