# Target Asset Setup

This document explains how the public `PaperStyle` repository expects
target-specific assets to be provisioned.

## What Ships In Git

The public repository keeps:

- configs, scripts, and skills
- distilled profile artifacts
- lightweight placeholder files under `data/targets/`
- the mirrored Nature formatting guide used by the `nature_family_optics` sample room

## What Stays Local

The public repository does not bundle:

- publisher template packages such as Nature, APS, ACS, or IEEE LaTeX bundles
- downloaded arXiv source archives
- extracted raw paper source trees

Those assets should live under:

- `data/targets/<target_id>/normative/`
- `data/targets/<target_id>/raw_sources/`

## Publisher Template Sources

Recommended official download points:

- Nature family: `https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12`
- APS: `https://cdn.journals.aps.org/test/345f0cd4-cab7-4271-9a46-7331fb57618a/revtex-tds-2023-05-30.zip?_gl=1*1nq5vqi*_gcl_au*MTkzOTA4ODMzOC4xNzc3MTMxNDQ4LjM1MzA5NzI1My4xNzc3MzAyOTQyLjE3NzczMDI5NDE.*_ga*OTA5NzM0NDE2LjE3MTI4MTU0OTA.*_ga_ZS5V2B2DR1*czE3Nzc2MzkwMjMkbzI4JGcwJHQxNzc3NjM5MDIzJGo2MCRsMCRoMjEyODg3ODQ0Nw..`
- ACS: `https://pubs.acs.org/pb-assets/documents/4authors/latex-style-package-1761674902973.zip`
- IEEE template selector: `https://template-selector.ieee.org/secure/templateSelector/publicationType`

Suggested convention:

- unpack the downloaded template into `data/targets/<target_id>/normative/<template_dir>/`
- keep the unzipped runtime files locally, not in Git
- point the target recipe and style profile at the expected template entry file

## Nature Family Optics Sample Room

The sample room expects:

- formatting guide mirror at `data/targets/nature_family_optics/normative/sn-article-template/Formatting guide.md`
- official Nature template package unpacked so that `sn-article.tex` exists at `data/targets/nature_family_optics/normative/sn-article-template/sn-article.tex`
- arXiv source downloads under `data/targets/nature_family_optics/raw_sources/`

Typical bootstrap sequence:

1. Download and unpack the official Nature template package into `data/targets/nature_family_optics/normative/sn-article-template/`.
2. Fetch or refresh the discovery report:

```bash
python codes/fetch_corpus_candidates.py
```

3. Download the arXiv source packages:

```bash
python codes/download_arxiv_sources.py
```

4. Rebuild the section-level corpus:

```bash
python codes/build_section_corpus.py
```

5. Refresh the distilled profile artifacts when needed:

```bash
python codes/bootstrap_style_profile.py
python codes/distill_corpus_writing_patterns.py
python codes/render_adapters.py
```

## Agent-Assisted Bootstrap

If you prefer to let Codex prepare the local target assets, a prompt like this is
reasonable:

```text
Use the repository workflow to bootstrap the target assets for nature_family_optics.
Download the official Nature template into data/targets/nature_family_optics/normative/,
download the arXiv source packages into data/targets/nature_family_optics/raw_sources/,
then rebuild the section corpus and refresh the style-profile artifacts.
```

For a future target, replace `nature_family_optics` with the target id and update
the publisher template source accordingly.

## Licensing Reminder

Third-party templates, formatting guides, and raw paper sources remain subject to
their original licensing or usage terms. The repository structure is designed so
that these assets can stay local while the reusable workflow remains public.
