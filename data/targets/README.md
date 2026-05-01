# Target Data Layout

`data/targets/` is the local landing zone for target-specific assets used by the
PaperStyle workflow.

The public repository keeps only lightweight placeholders and selected mirrored
guidance text. Third-party publisher templates and downloaded raw paper sources
should usually stay local.

Per-target convention:

- `data/targets/<target_id>/normative/`: templates, formatting guides, author instructions
- `data/targets/<target_id>/raw_sources/`: downloaded source archives and extracted paper trees

See [docs/target-asset-setup.md](../../docs/target-asset-setup.md) for the
release policy and official template links.
