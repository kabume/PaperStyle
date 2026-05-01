# 输入归一化

[English version](input_normalization.md)

当源稿还不是 Nature 风格单文件 LaTeX 稿件时，请参考本说明。

## 支持的输入

- 来自其他模板或 class 的 `.tex`
- `.md` / `.markdown`
- `.txt`

## 主要命令

`scripts/normalize_manuscript.py --input <source> --output-dir <target_dir>`

转换器会输出：

- 使用 `sn-article` / `sn-jnl` 风格的 `main.tex`
- 模板运行时文件副本，例如 `sn-jnl.cls` 和 `bst/`
- 源稿中引用到的本地 bibliography 文件副本
- 通过 `\includegraphics` 或 Markdown 图片语法引用的本地图像资产副本
- `conversion_report.json`

## 它会保留什么

- 能识别出的 title
- 能识别出的 abstract
- section 结构
- `.tex` 输入中的公式和引用
- `.tex` 输入中的本地 bibliography 引用
- 磁盘上可解析到的本地图片引用

## 它会规范化什么

- 将稿件重写为单个 `main.tex`
- 将 documentclass 切换为带 `sn-nature` 选项的 `sn-jnl`
- 当源稿缺少 Nature 风格结构化元数据时，插入一个简化的作者 / 单位块
- 将 acknowledgements、data availability、code availability、additional information 等 backmatter 条目放到 `\backmatter` 中

## 注意事项

- 这一步是结构归一化，不是完整风格润色
- 对任意源模板的作者单位映射是刻意保守的，后续可能需要手动清理
- 某些源模板特有宏或布局命令可能仍需要额外修改
- 转换器的首要目标是保留科学内容，再交给后续 Nature 风格改写流程处理

## 建议的下一步

归一化之后：

1. 运行 `scripts/validate_manuscript.py --manuscript <target_dir>/main.tex`
2. 再进入常规的 section / summary / legend 改写流程，将标准化后的草稿继续对齐到 Nature-family 风格
