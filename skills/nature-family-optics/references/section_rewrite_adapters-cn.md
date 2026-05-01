# Section Rewrite Adapters

[English version](section_rewrite_adapters.md)

本文件由标准 style profile 与经验写作模式产物生成。
当某个 section 需要比通用 section brief 更细粒度的改写计划时，请使用它。

## 全局默认项

- Claim scope：`do_not_expand_beyond_pack_claims_or_source_draft_evidence`
- Citation policy：`preserve_existing_bibtex_keys_and_numbering_flow`
- Figure/table anchor policy：`preserve_existing_figure_and_table_scope`
- Tone policy：`direct_broad_readership_scientific_prose`
- Preferred verbs：show、demonstrate、report、find、identify、observe、measure、reveal
- Banned lexicon sample：open a new avenue、shed light、gain a comprehensive understanding、crucial role、pivotal、profound、unprecedented、cornerstone

## Rewrite Intent

### redraft

- 显示名称：Redraft
- 摘要：在保持证据范围和科学含义不变的前提下，从头重写该 section。
- 编辑动作：
  - 如有需要，重建句子顺序以改善逻辑。
  - 所有 claims 都必须保持在原有证据范围之内。
  - 优先做干净、直接的重写，而不是对每个短语逐句打磨。
- 收紧或删除：
  - 不要因为源稿里出现过就强行保留笨拙措辞。
  - 在 section 角色已经明确后，删除重复的铺垫背景。

### light_polish

- 显示名称：Light polish
- 摘要：尽量保持原有结构，只优化流畅度、清晰度和局部措辞。
- 编辑动作：
  - 除非某段明显放错位置，否则保持段落顺序不变。
  - 简化过长句子，去掉 AI 式填充语。
  - 平滑相邻句子和段落之间的过渡。
- 收紧或删除：
  - 删掉重复的过渡句和空泛起势语。
  - 不要引入源稿证据不支持的新概念框架。

### clarify_for_broad_readership

- 显示名称：Clarify for broad readership
- 摘要：让这个 section 对本领域之外的科学家更易读，同时不削弱科学内容。
- 编辑动作：
  - 在必要时，用简短平实的解释替换圈内 shorthand。
  - 更早暴露 motivating question 或核心解释。
  - 技术术语必要时可以保留，但要快速给出定义或语境。
- 收紧或删除：
  - 删去不会推进局部论证的文献细节堆叠。
  - 如果一个简短解释从句就够，不要堆叠密集名词串。

### compress_without_claim_loss

- 显示名称：Compress without claim loss
- 摘要：在保持核心证据链和主 claims 不变的情况下压缩 section。
- 编辑动作：
  - 优先删除重复 setup 细节，再考虑压缩主结果或解释。
  - 当多个短句表达同一局部点时，合并它们。
  - 与其保留两个较弱的同义改写，不如保留一个强而证据绑定的句子。
- 收紧或删除：
  - 删除不会改变 claim 或复现价值的旁支说明。
  - 一旦 section 方向已经清楚，就删掉重复的 signposting。

### evidence_first

- 显示名称：Evidence first
- 摘要：先给出结果、测量或操作性结论，再立刻连接到支撑证据。
- 编辑动作：
  - 将 claim 句或操作性结果尽量提前到 section 开头附近。
  - 主句一旦说出，就立刻绑定到 figure、table 或 measurement anchor。
  - claim 之后应紧跟解释，而不是长篇 setup 绕路。
- 收紧或删除：
  - 除非理解 claim 所必需，否则把冗长 apparatus 细节后移。
  - 不要把结果埋在时间顺序或实现细节后面。

### methods_normalize

- 显示名称：Methods normalize
- 摘要：把 prose 转成以可复现性优先的 Methods 语言。
- 编辑动作：
  - 使用操作性动词和具体过程句。
  - 相比修辞推进，更偏向按时间顺序或模块顺序组织。
  - 聚焦 setup、calibration、fabrication、measurement 和 analysis 细节。
- 收紧或删除：
  - 删除解释性太强或带宣传色彩的句子。
  - 除非确实为了说明流程选择，否则不要加入广义意义 claims。

### discussion_restraint

- 显示名称：Discussion restraint
- 摘要：保留意义与展望，但把证据支持的 claims 与推测、夸张表述区分开。
- 编辑动作：
  - 用克制语言重述局部结论。
  - 在合适时明确范围、边界条件或限制。
  - 只有在证据支持的结论已经清楚后，才向更广意义扩展。
- 收紧或删除：
  - 删除与已报告结果没有紧密绑定的愿景式表述。
  - 避免在同一段里叠加多个未来承诺。

## Section Buckets

### unheaded_main_text

- 显示名称：无小标题主文
- Section 角色：一种把背景、结果和解释整合在一起的主文叙事，通常没有显式 Results/Discussion 边界。
- 默认 intent：`evidence_first`
- 推荐 intent：evidence_first、clarify_for_broad_readership、compress_without_claim_loss、redraft
- 经验词数中位数：923.0
- 经验首句片段：ultracold molecules are powerful tools、coherent interactions between light and、photonics offers a unique opportunity、optical interferometry is a well-established
- 段落计划：
  - 先给出领域问题、瓶颈或中心结果。
  - 快速进入局部证据链和解释。
  - 后续段落再扩展意义，或过渡到下一个结果块。
- 编辑动作：
  - 保持叙事持续向前推进，不要每段都重新铺背景。
  - 用 section 的早期句子把读者锚定到当前局部重点。
- 避免：
  - 如果整体流动顺畅，不要硬拆成伪造的子类型结构。
  - 主文一旦展开，就不要过度解释标准背景。
- 经验提示块：
  - 第一段用于建立领域背景、瓶颈和中心 claim。
  - 后续段落承担证据链，不必强行设置显式 Results/Discussion 标题。

### introduction

- 显示名称：Introduction
- Section 角色：面向广泛读者的 framing，从领域背景收束到具体未解决问题或能力缺口。
- 默认 intent：`clarify_for_broad_readership`
- 推荐 intent：clarify_for_broad_readership、compress_without_claim_loss、redraft、evidence_first
- 经验词数中位数：1120.0
- 经验首句片段：sec intro the century-old ising、quantum networks have emerged as、the phase of an electromagnetic、sec introduction photonics is a
- 段落计划：
  - 用平实但准确的语言从宽口径科学背景起步。
  - 再收束到瓶颈、未解决问题或缺失能力。
  - 在结尾说明本文具体处理的方法、测量或问题。
- 编辑动作：
  - 保持前几句对相邻领域科学家也可读。
  - 除非对激发问题至关重要，否则把密集技术细节留到后文。
- 避免：
  - 不要让引言变成文献堆砌。
  - 在知识缺口说清楚之前，不要先宣布重大意义。
- 经验提示块：
  - 从宽口径科学背景推进到具体未解决问题。
  - 在 section 结尾引出本文要回答的问题或要实现的能力。

### results

- 显示名称：Results
- Section 角色：结果导向 prose，应清楚陈述观察结果、绑定证据，并在不过度淹没于 setup 细节的前提下给出解释。
- 默认 intent：`evidence_first`
- 推荐 intent：evidence_first、compress_without_claim_loss、redraft、light_polish
- 经验词数中位数：593.0
- 经验首句片段：using the model described above、to minimize the influence of、to implement the nano-interferometer we、toc section configuration for light-based
- 段落计划：
  - 先给出结果或测量结果。
  - 紧接着绑定到 figure、table 或 experiment。
  - 再解释观察含义，然后只补最低限度的 setup 细节。
- 编辑动作：
  - 如果草稿把结果埋得太后，把 claim 句前移。
  - 让解释紧跟测量，而不是隔几句再说。
- 避免：
  - 在读者还不知道重点之前，不要先堆 apparatus 细节。
  - 不要在多个段落里重复解释同一个 figure panel。
- 经验提示块：
  - 先给出主结果句，再绑定到图或测量锚点。
  - 结果一旦说出就立刻解释，不要把 claim 埋在 setup 后面。

### discussion_or_outlook

- 显示名称：Discussion / outlook
- Section 角色：偏综合性 prose，用来说明结果改变了什么、仍受什么边界限制，以及为什么更广泛地重要。
- 默认 intent：`discussion_restraint`
- 推荐 intent：discussion_restraint、clarify_for_broad_readership、compress_without_claim_loss、light_polish
- 经验词数中位数：296.5
- 经验首句片段：we reported a quantum dot、sec discussion in addition to、our experiments demonstrate entanglement-assisted non-local、our work demonstrates a quantum
- 段落计划：
  - 重述中心结论或认知改变。
  - 说明范围、限制或剩余不确定性。
  - 最后用克制语气给出更广意义或具体下一步影响。
- 编辑动作：
  - 将证据支持的结论与前瞻性意义明确分开。
  - 即使结果重要，也保持克制语气。
- 避免：
  - 不要在不回到数据的情况下堆叠推测性 claims。
  - 不要用超出证据的“宏大结尾”收束。
- 经验提示块：
  - 先总结主结果改变了什么，再说明范围、限制或更广意义。
  - 保持克制、证据绑定，而不是愿景驱动。

### methods

- 显示名称：Methods
- Section 角色：位于 figure legends 之后的主 Methods section，服务复现性，而不是修辞说服。
- 默认 intent：`methods_normalize`
- 推荐 intent：methods_normalize、compress_without_claim_loss、light_polish、redraft
- 经验词数中位数：630.0
- 经验首句片段：microwave resonator the resonator was、here we present the detailed、in our experimental setup illustrated、device design and simulations ansys
- 段落计划：
  - 如有必要，用简短操作性小标题拆分 section。
  - 按照 setup/materials -> procedure -> analysis 的复现顺序展开。
  - 当需要时，显式保留 availability statements 和方法边界情况。
- 编辑动作：
  - 优先使用简洁过程句，而不是修辞过渡。
  - 只保留足以解释方法选择的少量说明性内容。
- 避免：
  - 不要在 Methods 中插入 figures 或 tables。
  - 不要把该 section 写成一个迷你 Results。
- 经验提示块：
  - 使用简短、操作性的小标题和过程句。
  - 优先保留与复现相关的信息，而不是修辞过渡。

### methods_like

- 显示名称：类 Methods section
- Section 角色：出现在补充性或细节性部分中的短过程块，例如 setup、calibration、fabrication 或 readout。
- 默认 intent：`methods_normalize`
- 推荐 intent：methods_normalize、compress_without_claim_loss、light_polish、redraft
- 经验词数中位数：346.0
- 经验首句片段：the experimental apparatus has been、once in a single hyperfine、following the ramsey sequence we、the membrane thickness is simply
- 段落计划：
  - 用 apparatus 或 procedure anchor 开头。
  - 简洁描述操作顺序或条件。
  - 用最低限度的 analysis 或 calibration 说明收尾，以支撑后续解释。
- 编辑动作：
  - 句子保持简短且操作性强。
  - 相比抽象 framing，更偏向准确的过程词汇。
- 避免：
  - 除非为解释流程所必需，否则不要写宽口径 claims。
  - 不要把主文中的修辞式过渡照搬进 methods-like block。
- 经验提示块：
  - 将这一类 section 当作过程块，简洁给出 setup、校准或制备细节。
  - 除非解释流程所必需，否则不要放入 claims。

### other

- 显示名称：Other / back matter
- Section 角色：非核心 section，例如 acknowledgements、availability statements 或其他 back matter，其中功能性比修辞更重要。
- 默认 intent：`light_polish`
- 推荐 intent：light_polish、compress_without_claim_loss、redraft
- 经验词数中位数：292.0
- 经验首句片段：in fig、this work was supported by、g s
- 段落计划：
  - 保持该 section 的功能和预期顺序。
  - 用尽量干净直接的方式陈述必须信息。
- 编辑动作：
  - 在合适时保持措辞直接、偏行政性。
  - 优先保证正确性、完整性以及与 target profile 的一致性。
- 避免：
  - 不要把 back matter 写成科学论证。
  - 避免装饰性或宣传性措辞。

## 配对示例

### introduction:clarify_for_broad_readership

- 开场动作：用平实但准确的语言从宽口径科学背景开始。
- 编辑动作：
  - 保持前几句对相邻领域科学家也可读。
  - 除非对激发问题必不可少，否则把密集技术细节留到后文。
  - 当需要时，用简短平实的解释替换圈内 shorthand。
  - 更早暴露 motivating question 或解释。
  - 技术术语必要时保留，但要快速定义或给出语境。
  - 在引入小众技术名词之前，先用平实语言解释知识缺口。
  - 将 citation 很重的背景段落压缩到只剩下支撑研究动机所必需的部分。
- 避免：
  - 不要让引言变成文献堆砌。
  - 在知识缺口说清楚前，不要先宣布重大意义。
  - 删去不会推进局部论证的文献细节链条。
  - 如果一个简短解释从句更好读，就不要堆叠密集名词串。

### results:evidence_first

- 开场动作：先给出结果或测量结果。
- 编辑动作：
  - 如果草稿把结果埋得太后，就把 claim 句前移。
  - 让解释紧跟测量，而不是隔几句再说。
  - 将 claim 句或操作性结果尽量前置到 section 开头附近。
  - 主句一旦说出，就立刻绑定到 figure、table 或 measurement anchor。
  - claim 句之后应紧跟解释，而不是长篇 setup 绕路。
  - 让第一句或第二句就承载局部结果。
  - 结果一出现，就尽快提到对应的图或测量锚点。
- 避免：
  - 在读者还不知道重点之前，不要先堆 apparatus 细节。
  - 不要在多个段落里重复解释同一个 figure panel。
  - 除非理解 claim 所必需，否则把冗长 apparatus 细节后移。
  - 不要把结果埋在时间顺序或实现细节中。

### discussion_or_outlook:discussion_restraint

- 开场动作：重述中心结论或认知改变。
- 编辑动作：
  - 将证据支持的结论与前瞻性意义明确分开。
  - 即使结果重要，也保持克制语气。
  - 用克制语言重述局部结论。
  - 在合适时明确范围、边界条件或限制。
  - 只有在证据支持的结论已经清楚后，才向更广意义扩展。
  - 可以用一句话说明“改变了什么”，再用一句话指出主要边界或限制。
  - 未来方向要尽量具体，而不是愿景化。
- 避免：
  - 不要在不回到数据的情况下堆叠推测性 claims。
  - 不要用超出证据的宏大收尾。
  - 删除与已报告结果没有紧密绑定的愿景式措辞。
  - 不要在同一段里叠加多个未来承诺。

### methods:methods_normalize

- 开场动作：在合适时用简短操作性小标题拆分 section。
- 编辑动作：
  - 优先使用简洁过程句，而不是修辞过渡。
  - 只保留足以解释方法选择的说明性内容。
  - 使用操作性动词和具体过程句。
  - 相比修辞推进，更偏向按时间顺序或模块顺序组织。
  - 聚焦 setup、calibration、fabrication、measurement 和 analysis 细节。
  - 将模糊叙事式过渡改写成带有具体动作与条件的过程句。
  - 如果方法包含多个操作块，优先使用简短粗体小标题。
- 避免：
  - 不要在 Methods 中插入 figures 或 tables。
  - 不要把该 section 写成迷你 Results。
  - 删除解释性过重或带宣传色彩的句子。
  - 除非解释流程选择所必需，否则不要写宽口径意义 claims。
