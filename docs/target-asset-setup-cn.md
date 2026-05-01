# 目标资产准备说明

本文档说明公开版 `PaperStyle` 仓库如何准备目标相关资产。

## 哪些内容会进入 Git

公开仓库会保留：

- 配置、脚本和 skills
- 蒸馏后的风格画像产物
- `data/targets/` 下的轻量占位文件
- `nature_family_optics` 样板间使用的 Nature formatting guide 镜像

## 哪些内容只保留在本地

公开仓库不会内置：

- Nature、APS、ACS、IEEE 等出版社的模板包
- 下载得到的 arXiv source 归档
- 解压后的论文源码目录

这些资产应放在：

- `data/targets/<target_id>/normative/`
- `data/targets/<target_id>/raw_sources/`

## 出版社模板来源

推荐使用官方下载入口：

- Nature family：`https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/18782940/data/v12`
- APS：`https://cdn.journals.aps.org/test/345f0cd4-cab7-4271-9a46-7331fb57618a/revtex-tds-2023-05-30.zip?_gl=1*1nq5vqi*_gcl_au*MTkzOTA4ODMzOC4xNzc3MTMxNDQ4LjM1MzA5NzI1My4xNzc3MzAyOTQyLjE3NzczMDI5NDE.*_ga*OTA5NzM0NDE2LjE3MTI4MTU0OTA.*_ga_ZS5V2B2DR1*czE3Nzc2MzkwMjMkbzI4JGcwJHQxNzc3NjM5MDIzJGo2MCRsMCRoMjEyODg3ODQ0Nw..`
- ACS：`https://pubs.acs.org/pb-assets/documents/4authors/latex-style-package-1761674902973.zip`
- IEEE 模板选择器：`https://template-selector.ieee.org/secure/templateSelector/publicationType`

建议约定：

- 将下载的模板解压到 `data/targets/<target_id>/normative/<template_dir>/`
- 保留解压后的运行时文件在本地，不纳入 Git
- 在 target recipe 和 style profile 中指向预期的模板入口文件

## Nature Family Optics 样板间

该样板间期望以下资产存在：

- formatting guide 镜像：`data/targets/nature_family_optics/normative/sn-article-template/Formatting guide.md`
- 已解压好的 Nature 官方模板包，使 `sn-article.tex` 位于 `data/targets/nature_family_optics/normative/sn-article-template/sn-article.tex`
- 位于 `data/targets/nature_family_optics/raw_sources/` 下的 arXiv source 下载结果

典型 bootstrap 流程：

1. 将 Nature 官方模板包下载并解压到 `data/targets/nature_family_optics/normative/sn-article-template/`。
2. 抓取或刷新检索结果：

```bash
python codes/fetch_corpus_candidates.py
```

3. 下载 arXiv source 包：

```bash
python codes/download_arxiv_sources.py
```

4. 重建 section-level corpus：

```bash
python codes/build_section_corpus.py
```

5. 按需刷新 style profile 相关产物：

```bash
python codes/bootstrap_style_profile.py
python codes/distill_corpus_writing_patterns.py
python codes/render_adapters.py
```

## 使用 Agent 自动准备

如果你希望让 Codex 帮你自动准备本地 target 资产，可以使用类似下面的提示词：

```text
Use the repository workflow to bootstrap the target assets for nature_family_optics.
Download the official Nature template into data/targets/nature_family_optics/normative/,
download the arXiv source packages into data/targets/nature_family_optics/raw_sources/,
then rebuild the section corpus and refresh the style-profile artifacts.
```

如果是未来的新目标，将 `nature_family_optics` 换成相应 target id，并把出版社模板来源换成对应官方地址即可。

## 许可提醒

第三方模板、格式指南和原始论文源码仍然受各自原始许可或使用条款约束。仓库结构这样设计的目的，就是让这些资产可以保留在本地，而可复用的工作流仍然可以公开发布。
