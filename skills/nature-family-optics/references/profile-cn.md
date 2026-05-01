# Nature Family Optics Profile

[English version](profile.md)

本参考文档总结了当前位于 `configs/style_profiles/nature_family_optics.json` 中的可执行 profile。

## 范围

- 出版社家族：Springer Nature / Nature family
- 领域重点：optics、photonics
- 当前样板间语料：20 篇经验论文 + 1 份官方模板 + 1 份 formatting guide
- 标准输入数据位于 `data/targets/nature_family_optics/`
- 标准生成产物位于 `artifacts/targets/nature_family_optics/`

## 输入契约

- 进行端到端写作时，优先使用可复用的 `manuscript_pack`，而不是临时拼接的 prompts。
- 一个最小 pack 应包含：
  `manifest.json`、`outline.md`、`claims.json`、`figures/*.json`、`refs/library.bib` 和 `target_profile.json`。
- pack 契约本身是通用的，应能在 publisher、field、journal family 或 author scope 改变时继续沿用。
- 当前样板 pack 可通过 `codes/build_manuscript_pack.py` 生成。
- 当前 20 篇经验论文的线索已总结在 `references/corpus_patterns-cn.md`。

## 标题

- 标题软上限控制在 75 个字符以内。
- 除非必要，避免数字、缩写词、简称和标点。
- 优先考虑平实英语和跨学科可读性，而不是圈内 shorthand。

## Summary Paragraph

- 将 abstract 视作面向广泛科学读者的 Nature 风格 summary paragraph。
- 目标长度大致为 150-200 词。
- 除非必要，不要放 citations、equations、abbreviations 和 measurements。
- 推荐结构：
  1. 基础领域引入
  2. 背景 / 动机
  3. 主结论
  4. 更广泛的意义

## Section 顺序

- 推荐的高层顺序：
  `title -> authors -> affiliations -> bold first paragraph -> main text -> references -> tables -> figure legends -> methods -> methods references -> acknowledgements -> funding -> author contributions -> competing interests -> additional information -> extended data legends`
- 子标题尽量控制在 40 个字符以内。

## Figure Legends

- 先给出简短的整图标题。
- 再逐个说明 panels 和 symbols。
- 所有 error bars 和 statistics 都要在 legend 中定义。
- legend 尽量控制在 300 词以内。
- 如果存在 Methods section，不要把方法细节堆到 legend 里。

## Figures 与 Tables

- 相比拥挤的 composite，优先选择小而清晰的图。
- Nature 标准目标宽度是单栏 90 mm、双栏 180 mm。
- 轴标签应使用首字母大写、整体小写、且不带句点的风格。
- 数字和单位之间保留空格。
- 表格应有一行简短标题，并保持紧凑。

## Methods

- Methods 放在 figure legends 之后。
- Methods 应使用简短的粗体小节标题。
- Methods 中不能放 figures 或 tables。
- Data availability 和 code availability 声明应明确给出。

## References

- 使用顺序编号。
- 正文中的 citation 应该用上标，而不是方括号数字。
- 优先使用 BibTeX key 和编译后的编号，而不是手写数字引用。
- 参考文献列表中应包含 article 标题。

## LaTeX 打包

- 最终文本内容应尽量放在单个 `.tex` 文件中。
- 最终投稿打包时避免使用 `\input` 和 `\include`。
- 图文件应作为独立资产管理，以便最终投稿。
- 在当前仓库中，编译已经被纳入默认校验闭环。
- 项目级 `.latexmkrc` 和 `scripts/compile_latex_manuscript.py` 会处理诸如 `data/targets/nature_family_optics/normative/sn-article-template/bst` 这类模板搜索路径。

## Manuscript Pack 契约

- 一旦有 `manuscript_pack`，应把它当作结构化写作输入，而不是可有可无的背景说明。
- 首先阅读 `manifest.json`，确认激活 profile、源文档、bibliography 路径和 figure inventory。
- 使用 `outline.md` 保持 section 顺序，使用 `claims.json` 保持 evidence anchors，使用 `figures/*.json` 保持 caption 范围与原始 figure 证据一致。
- 如果 pack 是手工生成或手工编辑的，在起草之前先用 `scripts/validate_manuscript_pack.py` 做校验。
- 在起草标题、summary、section 或 figure legends 之前，先用 `scripts/render_writing_brief.py` 渲染动作级 brief。
- 如果需要跑完整样板间 smoke test，执行 `scripts/run_skill_pipeline.py --sample`。
- 如果只需要单独做编译检查，执行 `scripts/compile_latex_manuscript.py --manuscript <main.tex>`。

## 语气

- 优先使用直接动词：`show`、`demonstrate`、`report`、`find`、`identify`、`observe`、`measure`、`reveal`、`enable`、`support`、`indicate`。
- 避免膨胀式表达，例如：
  `open a new avenue`、`shed light`、`gain a comprehensive understanding`、`crucial role`、`pivotal`、`profound`、`unprecedented`、`cornerstone`。
