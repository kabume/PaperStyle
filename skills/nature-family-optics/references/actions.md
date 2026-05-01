# Drafting Actions

Use these actions when the manuscript already has a `manuscript_pack` and you want structured drafting context rather than free-form prompting.

## Input Normalization

Command:
`scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`

Optional:
- `--input-format <auto|latex|markdown|text>` to force parsing mode
- `--compile-check` to verify the generated `main.tex`

Use when:
- the user gives a `.tex` manuscript written for another template or class
- the user gives a Markdown draft
- the user gives a plain-text draft
- you need a single-file Nature-style LaTeX manuscript before validation or rewriting

## Title

Command:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action title`

Use when:
- drafting a new Nature-family title
- revising an overlong or overly technical title

## Summary Paragraph

Command:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action summary`

Use when:
- compressing a technical abstract into a Nature-style summary paragraph
- checking that the draft still tracks the main pack claims

## Section Draft

Command:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --section-id <id>`

Alternative:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --heading "Methods"`

Fine-grained rewrite:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --section-id <id> --rewrite-intent <auto|redraft|light_polish|clarify_for_broad_readership|compress_without_claim_loss|evidence_first|methods_normalize|discussion_restraint>`

Optional controls:
- `--target-word-count <n>` to push a concrete section budget
- `--audience-shift broader` to make the prose more cross-disciplinary
- `--source-text-file <path>` to embed the current section draft directly into the generated prompt adapter

Use when:
- drafting a section from the pack outline
- rewriting an existing section while preserving its evidence anchors
- rewriting a section with a more explicit adapter keyed by section role and rewrite intent

## Figure Legend

Command:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action figure-legend --figure-id figure_01`

Alternative:
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action figure-legend --figure-label fig:1`

Use when:
- drafting or tightening a figure legend
- checking that a legend still follows the Nature-family legend contract

## Recommended Loop

1. If needed, normalize the source manuscript into Nature-style LaTeX first.
2. Build or validate the `manuscript_pack`.
3. Render the relevant writing brief for the current action.
   For section rewrites, prefer the fine-grained adapter modes and read `references/section_rewrite_adapters.md` when the generic section brief is too coarse.
4. Draft or revise the text.
5. Run `scripts/validate_manuscript.py` before finalizing.
