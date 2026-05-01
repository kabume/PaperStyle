# Nature Family Optics Skill

This directory contains the public, repo-shipped Codex skill for drafting and revising **Nature family optics** manuscripts.

It is one skill built on top of the broader PaperStyle distillation workflow.

## What This Skill Does

The skill supports:

- external manuscript normalization from `.tex`, `.md`, or `.txt`
- manuscript-pack intake
- title and summary-paragraph drafting
- section rewrite with finer-grained adapters
- figure legend editing
- style validation
- default LaTeX compilation checks

It is meant for **Nature family optics** work, not for every future target in the repository.

## Release-Aware Prerequisites

The public repository keeps the skill, configs, and distilled references, but it
does not treat publisher template bundles or downloaded paper source trees as
public release payload.

Before rebuilding the corpus or normalizing into the official Nature template:

1. read [docs/target-asset-setup.md](../../docs/target-asset-setup.md)
2. unpack the official Nature template package into `data/targets/nature_family_optics/normative/sn-article-template/`
3. populate `data/targets/nature_family_optics/raw_sources/` by running the retrieval scripts or by asking Codex to do so

The tracked Nature formatting guide mirror remains at:

- `data/targets/nature_family_optics/normative/sn-article-template/Formatting guide.md`

## Skill Directory

Key files:

- `SKILL.md`: operational behavior for Codex
- `agents/openai.yaml`: UI metadata
- `references/profile.md`: distilled rules summary
- `references/actions.md`: action-specific usage patterns
- `references/corpus_patterns.md`: empirical cues distilled from the current 20-paper sample
- `references/input_normalization.md`: what the normalizer preserves and what it does not
- `references/section_rewrite_adapters.md`: finer-grained rewrite guidance
- `scripts/`: skill-local wrappers around the reusable repository scripts

## Install Into Codex

From the repository root:

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/nature-family-optics
ln -s "$(pwd)/skills/nature-family-optics" ~/.codex/skills/nature-family-optics
```

If you prefer copying instead of symlinking:

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/nature-family-optics
cp -r skills/nature-family-optics ~/.codex/skills/nature-family-optics
```

Restart the Codex session after installation so the local skill registry is refreshed.

## Typical Usage

In Codex, explicitly mention the skill name:

```text
Please use the nature-family-optics skill to revise this draft toward Nature-family optics style.
```

To let Codex prepare the local sample-room assets first:

```text
Please use the nature-family-optics skill.
First bootstrap the local target assets by following docs/target-asset-setup.md,
then normalize and revise my draft toward Nature-family optics style.
```

For a local LaTeX manuscript:

```text
Please use the nature-family-optics skill on /path/to/main.tex.
Prioritize:
1. abstract compression
2. introduction logic
3. figure legends
4. style validation
```

## Script Workflow

Normalize an external manuscript:

```bash
python skills/nature-family-optics/scripts/normalize_manuscript.py \
  --input /path/to/draft.md \
  --compile-check
```

Build a sample manuscript pack:

```bash
python skills/nature-family-optics/scripts/build_manuscript_pack.py \
  --document artifacts/targets/nature_family_optics/section_corpus/documents/01_2602.17540.json \
  --profile configs/style_profiles/nature_family_optics.json \
  --output-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack
```

Validate the pack:

```bash
python skills/nature-family-optics/scripts/validate_manuscript_pack.py \
  --pack-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack
```

Render a summary-writing brief:

```bash
python skills/nature-family-optics/scripts/render_writing_brief.py \
  --pack-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack \
  --action summary
```

Validate a manuscript:

```bash
python skills/nature-family-optics/scripts/validate_manuscript.py \
  --manuscript /path/to/main.tex
```

Run the bundled smoke-test flow:

```bash
python skills/nature-family-optics/scripts/run_skill_pipeline.py --sample
```

## Backing Assets

The current public sample room uses:

- `data/targets/nature_family_optics/normative/` as the local landing zone for the official template package and the tracked formatting guide mirror
- `data/targets/nature_family_optics/raw_sources/` as the local landing zone for downloaded paper sources
- `artifacts/targets/nature_family_optics/` for discovery outputs, structured corpora, manuscript packs, and style-profile artifacts

In public-release terms, the landing zones are part of the repository contract,
but the third-party template files and raw source archives are expected to be
provisioned locally.

## Scope Reminder

This skill is intentionally target-specific.

The repository itself is broader: it is meant to support additional future skills for other publishers, journal families, topics, or author corpora without changing the overall workflow abstraction.
