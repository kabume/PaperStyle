# PaperStyle

[English README](README.md)

PaperStyle 是一个可复用的仓库，用于完成**顶级期刊写作风格蒸馏**与**Agent Skill 交付**。

这个项目并不局限于当前的 `nature-family-optics` 样板间。它面向的整体工作流是：

1. 定义一个目标约束集合，例如出版社家族、期刊组、研究方向或作者语料
2. 检索并组织具有代表性的经验语料
3. 将经验样本与模板、格式指南等规范性资料结合起来
4. 蒸馏出可执行的风格画像
5. 将结果打包为 Codex 原生 skill，并配套校验与写作辅助工具

当前公开样板间是 **Nature family optics**。

## 发布边界

公开仓库包含：

- 可复用脚本、配置和 skill 定义
- 蒸馏后的风格画像产物
- `data/targets/` 下的轻量占位说明文档
- 样板间使用的 Nature formatting guide 镜像

公开仓库**不会**依赖内置第三方出版社模板包，也不会内置下载好的论文原始源码归档。这些资产应由用户本人，或由获得用户授权的 agent，在本地放入 `data/targets/<target_id>/...` 下。

具体目录约定、出版社模板下载链接，以及 Nature family 样板间的 bootstrap 步骤，请参见 [docs/target-asset-setup-cn.md](docs/target-asset-setup-cn.md)。

## 仓库结构

- `configs/target_specs/`：定义我们要蒸馏什么
- `configs/corpus_queries/`：定义如何检索候选经验论文
- `configs/corpus_recipes/`：定义如何把经验样本和规范性资料组装成语料
- `configs/style_profiles/`：可执行的蒸馏风格画像
- `codes/`：用于检索、建库、画像初始化、起草和校验的可复用脚本
- `skills/`：可交付的 Codex skills
- `data/targets/`：按目标分层的输入资产与原始数据
- `artifacts/targets/`：生成出的 manifest、corpus、pack、报告与适配器
- `docs/`：公开架构与工作流文档

## 当前样板间

当前内置样板间的目标为：

- 出版社家族：Springer Nature / Nature family
- 研究方向：optics, photonics
- 经验语料：20 篇可获取 arXiv source 的已发表论文
- 规范语料：1 份需要本地准备的官方 LaTeX 模板 + 1 份仓库跟踪的 formatting guide 镜像

主要入口：

- 架构说明：[docs/architecture-cn.md](docs/architecture-cn.md)
- Nature skill 使用说明：[skills/nature-family-optics/README-cn.md](skills/nature-family-optics/README-cn.md)
- Skill 定义：[skills/nature-family-optics/SKILL-cn.md](skills/nature-family-optics/SKILL-cn.md)

## 快速开始

首先准备目标相关的本地资产：

1. 阅读 [docs/target-asset-setup-cn.md](docs/target-asset-setup-cn.md)
2. 将目标模板包放入 `data/targets/<target_id>/normative/`
3. 将论文原始源码下载或重新生成到 `data/targets/<target_id>/raw_sources/`

抓取或刷新样板间检索结果：

```bash
python codes/fetch_corpus_candidates.py
```

下载 arXiv source 包：

```bash
python codes/download_arxiv_sources.py
```

构建 section-level corpus：

```bash
python codes/build_section_corpus.py
```

初始化 style profile 与 adapters：

```bash
python codes/bootstrap_style_profile.py
python codes/distill_corpus_writing_patterns.py
python codes/render_adapters.py
```

构建并校验 manuscript pack：

```bash
python codes/build_manuscript_pack.py
python codes/validate_manuscript_pack.py
```

将外部草稿归一化为当前目标模板：

```bash
python codes/normalize_manuscript.py --input /path/to/draft.md --compile-check
```

## 发布说明

- 公开配置和生成产物中的本地绝对路径已经移除。
- 公开文档都放在 `notes/` 之外。
- 目标分层的输入数据与生成产物分别位于 `data/targets/` 和 `artifacts/targets/`。
- 第三方模板包和论文原始源码归档被视为本地 target 资产，而不是公开仓库自带内容。
- 仓库暂时保留 `codes/` 布局；后续可以进一步演进为 package 和 CLI。
