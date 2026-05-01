# 语料模式

[English version](corpus_patterns.md)

本参考文档总结了从当前 Nature-family optics section corpus 中蒸馏出的经验写作线索。

## 范围

- 经验文档数量：20
- 涉及期刊：Nature、Nature Nanotechnology、Nature Photonics、Nature Physics
- 请将这些模式视为写作线索，而不是规范性规则。

## 标题模式

- 标题长度中位数：8 个词 / 70 个字符
- 重复出现的标题开头：parity-doublet coherence times、coherent control of、a quantum-coherent photon--emitter、programmable 200 gops、entanglement assisted non-local

## Summary Paragraph 模式

- 19 篇文档中的 summary 中位长度：160 词
- summary 句子数中位数：6
- 显式使用 `Here we` 句式的比例：31.6%
- 显式使用 `we show/demonstrate/report/find/reveal` 的比例：57.9%
- 常见开头片段：polyatomic molecules provide complex internal、the amplitude of resonant oscillations、quantum dots stand out as、ising machines offer a compelling、the sensitivity of non-local optical
- 常见结尾片段：the parity-doublet coherence times achieved、the highly controllable nature of、the quality is assessed by、finally we show that embedding、demonstrating successful operation of the
- 经验 move block：
  - 先用一句宽口径的领域 framing 句开场
  - 再缩小到具体瓶颈或未解决问题
  - 在合适时用明确的 we-claim 句陈述主结果
  - 最后把意义外扩到直接子领域之外

## Section 模式

### unheaded_main_text

- 文档频次：13
- section 长度中位数：923 词
- citation 数中位数：35
- figure 引用数中位数：1
- 常见首句片段：ultracold molecules are powerful tools、coherent interactions between light and、photonics offers a unique opportunity、optical interferometry is a well-established、measuring the energy of electrons
- 写作提示：
  - 第一段用于建立领域背景、瓶颈与中心 claim
  - 后续段落承担证据链，不必强行拆成显式 Results/Discussion 标题

### introduction

- 文档频次：7
- section 长度中位数：1120 词
- citation 数中位数：29
- figure 引用数中位数：1
- 常见首句片段：sec intro the century-old ising、quantum networks have emerged as、the phase of an electromagnetic、sec introduction photonics is a、sec intro second-harmonic generation shg
- 写作提示：
  - 从宽口径科学背景推进到具体未解决问题
  - 在 section 结尾明确本工作要解决的问题或要实现的能力

### results

- 文档频次：4
- section 长度中位数：593 词
- citation 数中位数：1
- figure 引用数中位数：2
- 常见首句片段：using the model described above、to minimize the influence of、to implement the nano-interferometer we、toc section configuration for light-based、we developed a programmable nonlinear
- 写作提示：
  - 先给出主结果句，再立刻绑定图或测量锚点
  - 结果一旦说出，马上解释其意义，不要把 claim 埋在 setup 细节后面

### discussion_or_outlook

- 文档频次：13
- section 长度中位数：296 词
- citation 数中位数：6
- figure 引用数中位数：0
- 常见首句片段：we reported a quantum dot、sec discussion in addition to、our experiments demonstrate entanglement-assisted non-local、our work demonstrates a quantum、in summary we have directly
- 写作提示：
  - 先综合主结果改变了什么，再说明范围、边界或更广影响
  - 语气要克制、证据驱动，而不是愿景驱动

### methods

- 文档频次：4
- section 长度中位数：630 词
- citation 数中位数：0
- figure 引用数中位数：0
- 常见首句片段：microwave resonator the resonator was、here we present the detailed、in our experimental setup illustrated、device design and simulations ansys
- 写作提示：
  - 使用简短、操作性的子标题和过程句
  - 优先保留与可复现性相关的信息，而不是修辞性过渡

### methods_like

- 文档频次：15
- section 长度中位数：346 词
- citation 数中位数：1
- figure 引用数中位数：1
- 常见首句片段：the experimental apparatus has been、once in a single hyperfine、following the ramsey sequence we、the membrane thickness is simply、the sample is characterized in
- 写作提示：
  - 将这类 section 视为过程块，简洁描述 setup、校准或制备细节
  - 除非为了解释流程，否则不要引入 claims

### other

- 文档频次：19
- section 长度中位数：292 词
- citation 数中位数：1
- figure 引用数中位数：0
- 常见首句片段：in fig、this work was supported by、g s

## Figure Legend 模式

- legend 长度中位数：90 词
- panel marker 使用率：17.9%
- statistics 定义率：19.5%
- 常见开头片段：the final illumination patterns i、time trace of the sh、solid lines experimentally measured spatial
- 经验 move block：
  - 先给出整幅图的总标题句
  - 按展示顺序逐 panel 说明，使用简短的 panel 子句
  - 只要出现误差棒、样本量或统计量，就要在 legend 中定义
  - 保持 legend 自洽，但不要把它写成完整的 Methods section

## 使用方式

- 当你需要比 style profile 更多的 section-level 或 legend-level 写作线索时，加载本文件。
- 将 profile 与 formatting-guide 约束视为规范性规则；将本文件视为经验性写作指导。
