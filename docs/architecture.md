# Architecture

## Goal

PaperStyle is designed as a **style-distillation factory**, not as a one-off repository for a single journal or skill.

The same workflow should support:

- publisher or journal-family targets
- topic-constrained corpora
- author-style corpora
- mixed constraints such as `publisher + topic + time range`

The current `nature_family_optics` setup is the first public sample room.

## Four Configuration Layers

### 1. `target_specs/`

`target_specs/*.json` describe **what** we want to distill.

Typical fields include:

- publishers
- journals or journal family
- topics
- authors
- time range
- hard requirements such as `require_latex_source`

Example:

- [configs/target_specs/nature_family_optics.json](../configs/target_specs/nature_family_optics.json)

### 2. `corpus_queries/`

`corpus_queries/*.json` describe **how to retrieve candidate empirical papers**.

This layer is intentionally narrower than `target_specs/`: it captures API-facing retrieval details such as:

- source IDs
- recency windows
- sort rules
- topic filters
- source-availability constraints

Example:

- [configs/corpus_queries/nature_family_optics.json](../configs/corpus_queries/nature_family_optics.json)

### 3. `corpus_recipes/`

`corpus_recipes/*.json` describe **how to assemble the corpus actually used for distillation**.

This layer combines:

- empirical papers already downloaded and indexed
- normative sources such as templates and formatting guides
- source precedence rules
- output locations for the structured section corpus

Example:

- [configs/corpus_recipes/nature_family_optics.json](../configs/corpus_recipes/nature_family_optics.json)

### 4. `style_profiles/`

`style_profiles/*.json` are the **executable distilled outputs** consumed by skills, validators, and prompt adapters.

They encode:

- scope
- style rules
- section ordering rules
- title and abstract budgets
- figure and caption rules
- validation checks
- links to generated artifacts and delivery surfaces

Example:

- [configs/style_profiles/nature_family_optics.json](../configs/style_profiles/nature_family_optics.json)

## Data vs. Artifacts

The repository now distinguishes between persistent inputs and generated outputs.

### Input data

`data/targets/<target_id>/`

- `normative/`: official templates, guides, author instructions
- `raw_sources/`: downloaded raw paper sources and their per-paper metadata

### Public release policy

The public Git repository is intentionally lighter than a private working tree.

- Third-party publisher template bundles are expected to be downloaded locally.
- Raw paper source archives and extracted source trees are expected to be downloaded locally.
- Placeholder `README.md` files inside `data/targets/` explain what to place where.
- The current sample room keeps a mirrored `Formatting guide.md` for Nature-family work, but the rest of the publisher template package is treated as a local dependency.

Setup details and official template links live in
[docs/target-asset-setup.md](target-asset-setup.md).

### Generated artifacts

`artifacts/targets/<target_id>/`

- `discovery/`: retrieval reports and download manifests
- `section_corpus/`: structured section-level JSON corpus
- `manuscript_packs/`: drafting-ready input contracts
- `style_profile_artifacts/`: bootstrap reports, writing-pattern summaries, adapter JSON
- `normalized_manuscripts/`: optional normalized draft outputs

## Script Philosophy

The scripts under `codes/` are still plain Python entry points, but they now align to the target-scoped repository layout.

Key entry points:

- `fetch_corpus_candidates.py`
- `download_arxiv_sources.py`
- `build_section_corpus.py`
- `bootstrap_style_profile.py`
- `distill_corpus_writing_patterns.py`
- `render_adapters.py`
- `build_manuscript_pack.py`
- `validate_manuscript_pack.py`
- `normalize_manuscript.py`
- `compile_latex_manuscript.py`

## Skill Delivery

Each skill in `skills/` is a delivery surface built on top of a style profile.

The current sample:

- [skills/nature-family-optics/README.md](../skills/nature-family-optics/README.md)
- [skills/nature-family-optics/SKILL.md](../skills/nature-family-optics/SKILL.md)

The intended pattern is:

1. distill once into a profile
2. derive validators, adapters, and references from that profile
3. ship a skill that stays thin and operational

In public release mode, the skill and scripts should be understood as
configuration-plus-workflow surfaces. They may depend on target-local assets
that are not versioned in Git and must be provisioned into `data/targets/`
before corpus rebuilding or manuscript normalization.

## Why This Matters

This separation keeps the repository reusable when:

- the paper count grows
- the topic changes from optics to materials, electronics, or another field
- the publisher changes from Nature to APS, IEEE, or Science
- the target becomes an individual author's writing style instead of a journal family
