---
name: nature-family-optics
description: 当需要按 Nature family optics 风格起草或修改光学论文时使用，包括外部稿件从 .tex/.md/.txt 归一化、manuscript-pack intake、summary paragraph 写作、章节重构、figure legend 编辑、LaTeX 打包约束与风格校验。
---

# Nature Family Optics

当当前目标 profile 是 `nature_family_optics`，或者稿件目标是 Nature family optics 相关期刊并且需要面向广泛科学读者的表达风格时，使用这个 skill。

## 工作流

在起草或修改之前：
1. 先确认公开仓库要求的本地 target 资产已经准备好。如果 Nature 官方模板包或原始源码下载缺失，请先阅读 `../../docs/target-asset-setup-cn.md`。
2. 如果源稿是来自其他模板的 `.tex`、`.md` 或 `.txt`，先用 `scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>` 完成归一化。
3. 如需了解归一化步骤会保留什么、还需要补什么，请阅读 `references/input_normalization-cn.md`。
4. 如果已经有 `manuscript_pack`，先阅读 `manifest.json`、`target_profile.json`、`outline.md` 和 `claims.json`。
5. 在把 pack 当作写作输入前，先用 `scripts/validate_manuscript_pack.py --pack-dir <manuscript_pack_dir>` 做校验。
6. 阅读 `references/profile-cn.md` 了解当前生效的核心规则。
7. 阅读 `references/actions-cn.md` 选择合适的写作动作。
8. 如果需要来自 20 篇样板论文的经验线索，请阅读 `references/corpus_patterns-cn.md`。
9. 如果需要更紧凑的写作骨架，请阅读 `references/examples-cn.md`。
10. 如果某类 section 需要更细粒度的 rewrite plan，请阅读 `references/section_rewrite_adapters-cn.md`。
11. 确认当前激活 profile 为 `configs/style_profiles/nature_family_optics.json`。

在起草过程中：
1. 使用 pack 的 outline 保持 section 顺序，使用 pack 的 claims 保持 evidence anchors。
2. 在起草标题、summary、section 或 figure legend 之前，先用 `scripts/render_writing_brief.py` 生成对应动作的 brief。
3. 写作对象应是跨学科科学读者，而不仅仅是该细分方向内部读者。
4. 将 summary paragraph、figure legends、Methods 放置位置与参考文献风格视为硬约束。
5. 优先使用直接动词，如 `show`、`demonstrate`、`report`、`find`、`observe`。
6. 避免使用 profile 中列出的膨胀式 AI 化措辞。

在起草完成之后：
1. 运行 `scripts/validate_manuscript.py --manuscript <main.tex>`。
   在当前 PaperStyle 仓库中，这个 validator 默认会同时执行静态风格检查和真实 LaTeX 编译检查。
   只有在你明确需要只做可移植性的静态检查时，才使用 `--skip-compile-check`。
2. 如果你是从 pack 开始工作的，请保持图、参考文献和 section 顺序与 pack manifest 一致。
3. 在定稿前修复所有报错。
4. 除非有明确的稿件级理由，否则应把 warning 视为需要偿还的 style debt。

## 快速开始

1. 如果源稿还不是 Nature 风格的单文件 LaTeX，先用 `scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>` 做归一化。
2. 使用 `scripts/build_manuscript_pack.py --document <section_doc.json> --output-dir <pack_dir>` 从 section-corpus 文档生成 drafting pack。
3. 用 `scripts/validate_manuscript_pack.py --pack-dir <pack_dir>` 校验生成出来的 pack。
4. 用 `scripts/render_writing_brief.py --pack-dir <pack_dir> --action <title|summary|section|figure-legend>` 渲染写作 brief。
5. 使用 `scripts/validate_manuscript.py --manuscript <main.tex>` 校验稿件。
   如果你只想直接做编译检查，可以用 `scripts/compile_latex_manuscript.py --manuscript <main.tex>`。
6. 如果需要跑完整的样板间 smoke test，可以执行 `scripts/run_skill_pipeline.py --sample`。

## 文件

- 核心规则：`references/profile-cn.md`
- 输入归一化说明：`references/input_normalization-cn.md`
- 动作指南：`references/actions-cn.md`
- 经验语料线索：`references/corpus_patterns-cn.md`
- 模式提示：`references/examples-cn.md`
- Section rewrite adapters：`references/section_rewrite_adapters-cn.md`
- 工作流运行器：`scripts/run_skill_pipeline.py`
- 语料写作模式蒸馏器：`scripts/distill_corpus_writing_patterns.py`
- Validator：`scripts/validate_manuscript.py`
- 编译器：`scripts/compile_latex_manuscript.py`
- Pack 构建器：`scripts/build_manuscript_pack.py`
- Pack 校验器：`scripts/validate_manuscript_pack.py`
- 稿件归一化器：`scripts/normalize_manuscript.py`
- Brief 渲染器：`scripts/render_writing_brief.py`
- Adapter 种子：`scripts/render_adapters.py`
