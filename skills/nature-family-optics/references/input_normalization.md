# Input Normalization

Use this reference when the source manuscript is not already a Nature-style single-file LaTeX manuscript.

## Supported Inputs

- `.tex` from another template or class
- `.md` / `.markdown`
- `.txt`

## Primary Command

`scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`

The converter produces:

- `main.tex` in `sn-article` / `sn-jnl` style
- copied template runtime files such as `sn-jnl.cls` and `bst/`
- copied local bibliography files when they are referenced from the source
- copied local figure assets referenced via `\includegraphics` or Markdown image syntax
- `conversion_report.json`

## What It Preserves

- title when it can be detected
- abstract when it can be detected
- section structure
- equations and citations in `.tex` inputs
- local bibliography references from `.tex` inputs
- local image references when they can be resolved on disk

## What It Normalizes

- rewrites the manuscript into a single `main.tex`
- switches the documentclass to `sn-jnl` with `sn-nature`
- inserts a simple author / affiliation block when the source lacks structured Nature-style metadata
- places backmatter items such as acknowledgements, data availability, code availability, and additional information into `\backmatter`

## Caveats

- this step is structural normalization, not full stylistic polishing
- author affiliation mapping from arbitrary source templates is intentionally conservative and may need manual cleanup
- some source-template-specific macros or layout commands may still need follow-up edits
- the converter aims to preserve scientific content before downstream Nature-style rewriting

## Recommended Next Step

After normalization:

1. Run `scripts/validate_manuscript.py --manuscript <target_dir>/main.tex`
2. Use the normal section / summary / legend rewriting flow to align the normalized draft with Nature-family style
