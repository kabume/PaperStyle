# Target Data 布局

`data/targets/` 是 PaperStyle 工作流中用于存放目标相关资产的本地落地区。

公开仓库只保留轻量占位文件以及少量镜像的说明性文本。第三方出版社模板和下载得到的论文原始源码通常应保留在本地。

按目标分层的约定如下：

- `data/targets/<target_id>/normative/`：模板、格式指南、作者说明
- `data/targets/<target_id>/raw_sources/`：下载到的源码归档及其解压后的论文目录

关于发布策略和官方模板链接，请参见 [docs/target-asset-setup-cn.md](../../docs/target-asset-setup-cn.md)。
