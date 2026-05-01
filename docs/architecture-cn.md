# 架构说明

## 目标

PaperStyle 被设计成一个**风格蒸馏工厂**，而不是只服务某一个期刊或某一个 skill 的一次性仓库。

同一套工作流应该支持：

- 出版社或期刊家族目标
- 带主题约束的语料
- 作者风格语料
- 诸如 `publisher + topic + time range` 这样的混合约束

当前的 `nature_family_optics` 配置是第一个公开样板间。

## 四层配置结构

### 1. `target_specs/`

`target_specs/*.json` 描述**我们要蒸馏什么**。

常见字段包括：

- publishers
- journals 或 journal family
- topics
- authors
- time range
- 如 `require_latex_source` 这样的硬约束

示例：

- [configs/target_specs/nature_family_optics.json](../configs/target_specs/nature_family_optics.json)

### 2. `corpus_queries/`

`corpus_queries/*.json` 描述**如何检索候选经验论文**。

这一层比 `target_specs/` 更窄，主要承载面向 API 的检索细节，例如：

- source IDs
- recency windows
- sort rules
- topic filters
- source-availability constraints

示例：

- [configs/corpus_queries/nature_family_optics.json](../configs/corpus_queries/nature_family_optics.json)

### 3. `corpus_recipes/`

`corpus_recipes/*.json` 描述**如何组装真正用于蒸馏的语料**。

这一层会组合：

- 已经下载并索引的经验论文
- 模板、格式指南等规范性资料
- source precedence rules
- 结构化 section corpus 的输出位置

示例：

- [configs/corpus_recipes/nature_family_optics.json](../configs/corpus_recipes/nature_family_optics.json)

### 4. `style_profiles/`

`style_profiles/*.json` 是供 skills、validators 和 prompt adapters 使用的**可执行蒸馏输出**。

它们编码了：

- 适用范围
- 风格规则
- section 顺序规则
- 标题与摘要预算
- 图表与 caption 规则
- 校验检查项
- 与生成产物及交付面的关联链接

示例：

- [configs/style_profiles/nature_family_optics.json](../configs/style_profiles/nature_family_optics.json)

## Data 与 Artifacts

仓库现在明确区分了持久输入与生成输出。

### 输入数据

`data/targets/<target_id>/`

- `normative/`：官方模板、格式指南、作者说明
- `raw_sources/`：下载得到的论文原始源码及逐篇元数据

### 公开发布策略

公开 Git 仓库会比私有工作树更轻量。

- 第三方出版社模板包应由用户在本地下载。
- 原始论文源码归档及其解压目录应由用户在本地下载。
- `data/targets/` 中的占位 `README.md` 文件会说明应该放什么。
- 当前样板间保留了一个面向 Nature family 的 `Formatting guide.md` 镜像，但出版社模板包的其余部分仍被视为本地依赖。

关于准备步骤和官方模板链接，请参见 [docs/target-asset-setup-cn.md](target-asset-setup-cn.md)。

### 生成产物

`artifacts/targets/<target_id>/`

- `discovery/`：检索报告与下载 manifest
- `section_corpus/`：section-level 结构化 JSON 语料
- `manuscript_packs/`：可直接用于起草的输入契约
- `style_profile_artifacts/`：bootstrap 报告、写作模式总结与 adapter JSON
- `normalized_manuscripts/`：可选的标准化草稿输出

## 脚本理念

`codes/` 下的脚本目前仍然是普通 Python 入口，但已经与按目标分层的仓库布局对齐。

主要入口包括：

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

## Skill 交付

`skills/` 下的每个 skill 都是建立在某个 style profile 之上的交付面。

当前样板：

- [skills/nature-family-optics/README-cn.md](../skills/nature-family-optics/README-cn.md)
- [skills/nature-family-optics/SKILL-cn.md](../skills/nature-family-optics/SKILL-cn.md)

预期模式是：

1. 先蒸馏成 profile
2. 从 profile 派生 validators、adapters 与 references
3. 再交付一个保持轻量、偏运行时的 skill

在公开发布模式下，skill 与 scripts 应被理解为“配置 + 工作流”的交付面。它们可能依赖没有纳入 Git 跟踪的本地 target 资产，因此在重建 corpus 或归一化 manuscript 之前，需要先把这些资产准备到 `data/targets/` 中。

## 这样做的意义

这种分层使仓库在以下情况下仍然可复用：

- 论文数量继续增加
- 主题从 optics 变成 materials、electronics 或其他方向
- 出版社从 Nature 变成 APS、IEEE 或 Science
- 目标从期刊家族切换为某位作者的个人写作风格
