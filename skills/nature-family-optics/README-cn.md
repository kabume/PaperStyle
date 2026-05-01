# Nature Family Optics Skill

[English version](README.md)

这个目录包含面向公开仓库交付的 Codex skill，用于起草与修改 **Nature family optics** 稿件。

它只是更大范围 PaperStyle 风格蒸馏工作流之上的一个 skill。

## 这个 Skill 能做什么

该 skill 支持：

- 将外部稿件从 `.tex`、`.md` 或 `.txt` 归一化
- 读取 manuscript pack
- 起草标题与 summary paragraph
- 使用更细粒度 adapter 执行 section rewrite
- 编辑 figure legend
- 做风格校验
- 默认执行 LaTeX 编译检查

它面向 **Nature family optics** 场景，而不是仓库里未来所有目标的通用 skill。

## 面向公开发布的前置条件

公开仓库保留了 skill、配置和蒸馏后的 references，但不会把出版社模板包和下载好的论文源码目录作为公开发行内容一起打包。

在重建语料或将稿件归一化到 Nature 官方模板之前：

1. 阅读 [docs/target-asset-setup-cn.md](../../docs/target-asset-setup-cn.md)
2. 将 Nature 官方模板包解压到 `data/targets/nature_family_optics/normative/sn-article-template/`
3. 通过检索脚本，或直接让 Codex 执行下载，填充 `data/targets/nature_family_optics/raw_sources/`

当前仓库跟踪的 Nature formatting guide 镜像位于：

- `data/targets/nature_family_optics/normative/sn-article-template/Formatting guide.md`

## Skill 目录结构

关键文件包括：

- `SKILL.md`：Codex 的运行时行为定义
- `agents/openai.yaml`：UI 元数据
- `references/profile.md`：蒸馏后的规则摘要
- `references/actions.md`：面向不同动作的使用方式
- `references/corpus_patterns.md`：从当前 20 篇样板论文中蒸馏出的经验写作线索
- `references/input_normalization.md`：normalizer 会保留什么、不会保留什么
- `references/section_rewrite_adapters.md`：更细粒度的改写指导
- `scripts/`：对仓库通用脚本的 skill 本地封装

## 安装到 Codex

在仓库根目录执行：

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/nature-family-optics
ln -s "$(pwd)/skills/nature-family-optics" ~/.codex/skills/nature-family-optics
```

如果你更喜欢复制而不是软链接：

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/nature-family-optics
cp -r skills/nature-family-optics ~/.codex/skills/nature-family-optics
```

安装完成后，请重启 Codex 会话，让本地 skill 注册表刷新。

## 典型用法

在 Codex 中，显式提到 skill 名称：

```text
Please use the nature-family-optics skill to revise this draft toward Nature-family optics style.
```

如果希望 Codex 先准备本地样板间资产：

```text
Please use the nature-family-optics skill.
First bootstrap the local target assets by following docs/target-asset-setup.md,
then normalize and revise my draft toward Nature-family optics style.
```

对于本地 LaTeX 稿件：

```text
Please use the nature-family-optics skill on /path/to/main.tex.
Prioritize:
1. abstract compression
2. introduction logic
3. figure legends
4. style validation
```

## 脚本工作流

归一化外部稿件：

```bash
python skills/nature-family-optics/scripts/normalize_manuscript.py \
  --input /path/to/draft.md \
  --compile-check
```

构建示例 manuscript pack：

```bash
python skills/nature-family-optics/scripts/build_manuscript_pack.py \
  --document artifacts/targets/nature_family_optics/section_corpus/documents/01_2602.17540.json \
  --profile configs/style_profiles/nature_family_optics.json \
  --output-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack
```

校验 pack：

```bash
python skills/nature-family-optics/scripts/validate_manuscript_pack.py \
  --pack-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack
```

渲染摘要写作 brief：

```bash
python skills/nature-family-optics/scripts/render_writing_brief.py \
  --pack-dir artifacts/targets/nature_family_optics/manuscript_packs/my_pack \
  --action summary
```

校验 manuscript：

```bash
python skills/nature-family-optics/scripts/validate_manuscript.py \
  --manuscript /path/to/main.tex
```

运行内置 smoke test 流程：

```bash
python skills/nature-family-optics/scripts/run_skill_pipeline.py --sample
```

## 背后依赖的资产

当前公开样板间使用：

- `data/targets/nature_family_optics/normative/` 作为官方模板包与 formatting guide 镜像的本地落地区
- `data/targets/nature_family_optics/raw_sources/` 作为下载得到的论文源码本地落地区
- `artifacts/targets/nature_family_optics/` 作为 discovery 输出、结构化 corpus、manuscript packs 和 style-profile artifacts 的存放位置

从公开发行角度看，这些目录属于仓库约定的一部分；但第三方模板文件和 raw source 归档仍应由用户在本地准备。

## 范围提醒

这个 skill 是刻意按目标定制的。

而整个仓库本身更通用：它应该能够在不改变整体工作流抽象的前提下，支持未来面向其他出版社、期刊家族、主题方向或作者语料的更多 skills。
