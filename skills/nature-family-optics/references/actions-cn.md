# 写作动作

[English version](actions.md)

当稿件已经有 `manuscript_pack`，并且你希望获得结构化写作上下文而不是自由提示时，请使用这些动作。

## 输入归一化

命令：
`scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`

可选项：
- `--input-format <auto|latex|markdown|text>`：强制指定解析模式
- `--compile-check`：校验生成的 `main.tex`

适用场景：
- 用户给的是基于其他模板或 class 的 `.tex` 稿件
- 用户给的是 Markdown 草稿
- 用户给的是纯文本草稿
- 在校验或改写之前，需要先得到单文件 Nature 风格 LaTeX 稿件

## 标题

命令：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action title`

适用场景：
- 起草新的 Nature family 风格标题
- 修改过长或过于技术化的标题

## Summary Paragraph

命令：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action summary`

适用场景：
- 将技术性 abstract 压缩为 Nature 风格 summary paragraph
- 检查草稿是否仍然紧扣 pack 中的主 claims

## Section Draft

命令：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --section-id <id>`

替代写法：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --heading "Methods"`

细粒度改写：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action section --section-id <id> --rewrite-intent <auto|redraft|light_polish|clarify_for_broad_readership|compress_without_claim_loss|evidence_first|methods_normalize|discussion_restraint>`

可选控制项：
- `--target-word-count <n>`：为 section 指定明确字数预算
- `--audience-shift broader`：让文风更偏跨学科读者
- `--source-text-file <path>`：把当前 section 草稿直接嵌入生成的 prompt adapter

适用场景：
- 根据 pack outline 起草一个 section
- 在保留 evidence anchors 的前提下改写已有 section
- 基于 section 角色和 rewrite intent 使用更明确的 adapter 改写 section

## Figure Legend

命令：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action figure-legend --figure-id figure_01`

替代写法：
`scripts/render_writing_brief.py --pack-dir <pack_dir> --action figure-legend --figure-label fig:1`

适用场景：
- 起草或收紧 figure legend
- 检查 legend 是否仍符合 Nature family 的 legend contract

## 推荐闭环

1. 如有需要，先把源稿归一化成 Nature 风格 LaTeX。
2. 构建或校验 `manuscript_pack`。
3. 为当前动作渲染对应的 writing brief。
   对于 section rewrite，优先使用细粒度 adapter 模式；如果通用 section brief 太粗，可结合阅读 `references/section_rewrite_adapters-cn.md`。
4. 起草或修改文本。
5. 在定稿前运行 `scripts/validate_manuscript.py`。
