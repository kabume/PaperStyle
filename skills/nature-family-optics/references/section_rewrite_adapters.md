# Section Rewrite Adapters

This file is generated from the canonical style profile and empirical writing-pattern artifact.
Use it when a section needs a finer-grained rewrite plan than the generic section brief alone provides.

## Global Defaults

- Claim scope: `do_not_expand_beyond_pack_claims_or_source_draft_evidence`
- Citation policy: `preserve_existing_bibtex_keys_and_numbering_flow`
- Figure/table anchor policy: `preserve_existing_figure_and_table_scope`
- Tone policy: `direct_broad_readership_scientific_prose`
- Preferred verbs: show, demonstrate, report, find, identify, observe, measure, reveal
- Banned lexicon sample: open a new avenue, shed light, gain a comprehensive understanding, crucial role, pivotal, profound, unprecedented, cornerstone

## Rewrite Intents

### redraft

- Display name: Redraft
- Summary: Rewrite the section from the ground up while preserving evidence scope and scientific meaning.
- Editing moves:
  - Rebuild sentence order if needed to improve logic.
  - Keep all claims inside the original evidence scope.
  - Prefer a clean, direct rewrite rather than line-editing every phrase.
- Tighten or remove:
  - Do not preserve awkward wording just because it appears in the source draft.
  - Remove repeated scene-setting once the section role is established.

### light_polish

- Display name: Light polish
- Summary: Keep the existing structure mostly intact and improve flow, clarity, and local wording.
- Editing moves:
  - Preserve paragraph order unless a paragraph is obviously misplaced.
  - Simplify long sentences and remove AI-ish filler.
  - Smooth transitions between adjacent sentences and paragraphs.
- Tighten or remove:
  - Cut duplicated transitions and throat-clearing phrases.
  - Avoid introducing new conceptual framing that the source draft did not support.

### clarify_for_broad_readership

- Display name: Clarify for broad readership
- Summary: Make the section more legible to scientists outside the immediate subfield without diluting the science.
- Editing moves:
  - Replace insider shorthand with short, plain-English explanations where needed.
  - Surface the motivating question or interpretation earlier.
  - Keep technical terms when necessary, but define or contextualize them quickly.
- Tighten or remove:
  - Cut literature-detail cascades that do not advance the local argument.
  - Avoid dense noun stacks when a short explanatory clause would read better.

### compress_without_claim_loss

- Display name: Compress without claim loss
- Summary: Shorten the section while keeping its essential evidence chain and main claims intact.
- Editing moves:
  - Delete repeated setup detail before trimming the main result or interpretation.
  - Merge short sentences when they make the same local point.
  - Prefer one strong evidence-linked sentence over two weaker paraphrases.
- Tighten or remove:
  - Remove side remarks that do not change the claim or reproducibility value.
  - Cut redundant signposting once the section direction is clear.

### evidence_first

- Display name: Evidence first
- Summary: Lead with the result, measurement, or operational point, then connect it immediately to the supporting evidence.
- Editing moves:
  - Bring the claim sentence or operational outcome close to the start of the section.
  - Tie the main statement to the figure, table, or measurement anchor immediately after stating it.
  - Follow claim sentences with interpretation rather than long setup detours.
- Tighten or remove:
  - Push lengthy apparatus detail later unless it is required to understand the claim.
  - Avoid burying the result under chronology or implementation detail.

### methods_normalize

- Display name: Methods normalize
- Summary: Convert the prose into short, reproducibility-first Methods language.
- Editing moves:
  - Use operational verbs and concrete procedure statements.
  - Prefer chronological or modular process order over rhetorical buildup.
  - Keep the focus on setup, calibration, fabrication, measurement, and analysis detail.
- Tighten or remove:
  - Remove interpretation-heavy or promotional sentences.
  - Avoid broad significance claims unless strictly needed to explain a procedure choice.

### discussion_restraint

- Display name: Discussion restraint
- Summary: Keep implications and outlook, but separate evidence-backed claims from speculation and hype.
- Editing moves:
  - Re-state the local conclusion in restrained language.
  - Make scope, boundary conditions, or limitations explicit where useful.
  - Widen significance only after the evidence-backed conclusion is clear.
- Tighten or remove:
  - Remove visionary phrasing that is not tightly linked to the reported result.
  - Avoid stacking multiple future promises in one paragraph.

## Section Buckets

### unheaded_main_text

- Display name: Unheaded main text
- Section role: Integrated main-text narrative that often blends context, result, and interpretation without explicit Results/Discussion boundaries.
- Default intent: `evidence_first`
- Recommended intents: evidence_first, clarify_for_broad_readership, compress_without_claim_loss, redraft
- Empirical median word count: 923.0
- Empirical lead phrases: ultracold molecules are powerful tools, coherent interactions between light and, photonics offers a unique opportunity, optical interferometry is a well-established
- Paragraph plan:
  - Open with the field problem, bottleneck, or central result.
  - Move quickly into the local evidence chain and interpretation.
  - Let later paragraphs broaden implications or transition to the next result block.
- Editing moves:
  - Keep the narrative moving forward instead of resetting context in every paragraph.
  - Use early sentences to anchor the reader in the section's local point.
- Avoid:
  - Do not split the section into artificial subgenres if the integrated flow is working.
  - Avoid over-explaining standard background once the main text is underway.
- Empirical cue block:
  - Use the first paragraph to establish the field context, bottleneck, and central claim.
  - Let later paragraphs carry the evidence chain without forcing explicit Results/Discussion headings.

### introduction

- Display name: Introduction
- Section role: Broad-readership framing that narrows from field context to a concrete unresolved problem or capability gap.
- Default intent: `clarify_for_broad_readership`
- Recommended intents: clarify_for_broad_readership, compress_without_claim_loss, redraft, evidence_first
- Empirical median word count: 1120.0
- Empirical lead phrases: sec intro the century-old ising, quantum networks have emerged as, the phase of an electromagnetic, sec introduction photonics is a
- Paragraph plan:
  - Start with the broad scientific context in plain but precise language.
  - Narrow to the bottleneck, unresolved question, or missing capability.
  - End the section by motivating the specific approach, measurement, or problem tackled here.
- Editing moves:
  - Keep early sentences readable to adjacent-field scientists.
  - Reserve dense technical detail for later sections unless it is essential to the motivating gap.
- Avoid:
  - Do not let the introduction become a literature dump.
  - Avoid announcing significance before the knowledge gap is clear.
- Empirical cue block:
  - Move from broad scientific context to a concrete unresolved problem.
  - End with the specific question or capability that motivates the work.

### results

- Display name: Results
- Section role: Result-forward prose that states the observation clearly, ties it to evidence, and interprets it without drowning in setup detail.
- Default intent: `evidence_first`
- Recommended intents: evidence_first, compress_without_claim_loss, redraft, light_polish
- Empirical median word count: 593.0
- Empirical lead phrases: using the model described above, to minimize the influence of, to implement the nano-interferometer we, toc section configuration for light-based
- Paragraph plan:
  - Lead with the result or measurement outcome.
  - Anchor the statement to the figure, table, or experiment immediately after.
  - Interpret the observation and only then supply the minimum setup detail needed for comprehension.
- Editing moves:
  - Move claim sentences earlier when the draft buries the result.
  - Keep interpretation close to the measurement rather than isolating it several sentences later.
- Avoid:
  - Do not front-load apparatus detail before the reader knows why it matters.
  - Avoid duplicate explanation of the same figure panel across multiple paragraphs.
- Empirical cue block:
  - Lead with the main result sentence, then tie it to the figure or measurement anchor.
  - Interpret the observation immediately after stating it; do not bury the claim under setup detail.

### discussion_or_outlook

- Display name: Discussion / outlook
- Section role: Synthesis-oriented prose that explains what the result changes, what remains bounded, and why the work matters more broadly.
- Default intent: `discussion_restraint`
- Recommended intents: discussion_restraint, clarify_for_broad_readership, compress_without_claim_loss, light_polish
- Empirical median word count: 296.5
- Empirical lead phrases: we reported a quantum dot, sec discussion in addition to, our experiments demonstrate entanglement-assisted non-local, our work demonstrates a quantum
- Paragraph plan:
  - Re-state the central conclusion or change in understanding.
  - Mark scope, limits, or remaining uncertainties where relevant.
  - Close with restrained broader significance or concrete next-step implications.
- Editing moves:
  - Separate evidence-backed conclusion from forward-looking implication.
  - Keep the tone measured even when the result is important.
- Avoid:
  - Do not stack speculative claims without returning to the data.
  - Avoid grand-closing rhetoric that outruns the reported evidence.
- Empirical cue block:
  - Synthesize what the main result changes, then state scope, limits, or broader implications.
  - Keep the tone restrained and evidence-linked rather than aspirational.

### methods

- Display name: Methods
- Section role: Main Methods section placed after figure legends and written for reproducibility, not persuasion.
- Default intent: `methods_normalize`
- Recommended intents: methods_normalize, compress_without_claim_loss, light_polish, redraft
- Empirical median word count: 630.0
- Empirical lead phrases: microwave resonator the resonator was, here we present the detailed, in our experimental setup illustrated, device design and simulations ansys
- Paragraph plan:
  - Break the section into short operational subheadings when useful.
  - Move from setup/materials to procedure to analysis in a reproducible order.
  - Keep availability statements and methodological edge cases explicit when needed.
- Editing moves:
  - Favor concise procedural statements over rhetorical transitions.
  - Retain only the amount of interpretation needed to justify a methodological choice.
- Avoid:
  - Do not insert figures or tables into Methods.
  - Do not let the section read like a miniature Results section.
- Empirical cue block:
  - Use short operational subheadings and procedural sentences.
  - Prioritize reproducibility-relevant details over rhetorical transitions.

### methods_like

- Display name: Methods-like section
- Section role: A short procedural block inside supplementary or detailed sections such as setup, calibration, fabrication, or readout.
- Default intent: `methods_normalize`
- Recommended intents: methods_normalize, compress_without_claim_loss, light_polish, redraft
- Empirical median word count: 346.0
- Empirical lead phrases: the experimental apparatus has been, once in a single hyperfine, following the ramsey sequence we, the membrane thickness is simply
- Paragraph plan:
  - Open with the apparatus or procedure anchor.
  - Describe the sequence of operations or conditions succinctly.
  - Close with the minimum analysis or calibration note required for downstream interpretation.
- Editing moves:
  - Keep sentences short and operational.
  - Prefer exact procedure words over abstract framing.
- Avoid:
  - Avoid broad claims unless they are required to explain the procedure.
  - Do not copy-paste main-text rhetorical transitions into a methods-like block.
- Empirical cue block:
  - Treat the section as a procedural block with concise setup, calibration, or fabrication detail.
  - Keep claims out unless they are strictly needed to explain the workflow.

### other

- Display name: Other / back matter
- Section role: A non-core section such as acknowledgements, availability statements, or other back matter where function matters more than flourish.
- Default intent: `light_polish`
- Recommended intents: light_polish, compress_without_claim_loss, redraft
- Empirical median word count: 292.0
- Empirical lead phrases: in fig, this work was supported by, g s
- Paragraph plan:
  - Preserve the function and expected ordering of the section.
  - State the required information cleanly and with minimal rhetorical overlay.
- Editing moves:
  - Keep wording direct and administrative where appropriate.
  - Optimize for correctness, completeness, and consistency with the target profile.
- Avoid:
  - Do not make back matter sound like scientific argument.
  - Avoid decorative or promotional phrasing.

## Pairing Examples

### introduction:clarify_for_broad_readership

- Opening move: Start with the broad scientific context in plain but precise language.
- Editing moves:
  - Keep early sentences readable to adjacent-field scientists.
  - Reserve dense technical detail for later sections unless it is essential to the motivating gap.
  - Replace insider shorthand with short, plain-English explanations where needed.
  - Surface the motivating question or interpretation earlier.
  - Keep technical terms when necessary, but define or contextualize them quickly.
  - Explain the gap in plain language before introducing niche technique names.
  - Trim citation-heavy context paragraphs to the minimum needed to motivate the study.
- Avoid:
  - Do not let the introduction become a literature dump.
  - Avoid announcing significance before the knowledge gap is clear.
  - Cut literature-detail cascades that do not advance the local argument.
  - Avoid dense noun stacks when a short explanatory clause would read better.

### results:evidence_first

- Opening move: Lead with the result or measurement outcome.
- Editing moves:
  - Move claim sentences earlier when the draft buries the result.
  - Keep interpretation close to the measurement rather than isolating it several sentences later.
  - Bring the claim sentence or operational outcome close to the start of the section.
  - Tie the main statement to the figure, table, or measurement anchor immediately after stating it.
  - Follow claim sentences with interpretation rather than long setup detours.
  - Make the first or second sentence carry the local result.
  - Mention the figure or measurement anchor as soon as the result appears.
- Avoid:
  - Do not front-load apparatus detail before the reader knows why it matters.
  - Avoid duplicate explanation of the same figure panel across multiple paragraphs.
  - Push lengthy apparatus detail later unless it is required to understand the claim.
  - Avoid burying the result under chronology or implementation detail.

### discussion_or_outlook:discussion_restraint

- Opening move: Re-state the central conclusion or change in understanding.
- Editing moves:
  - Separate evidence-backed conclusion from forward-looking implication.
  - Keep the tone measured even when the result is important.
  - Re-state the local conclusion in restrained language.
  - Make scope, boundary conditions, or limitations explicit where useful.
  - Widen significance only after the evidence-backed conclusion is clear.
  - Use one sentence to re-state what changed, then one sentence to note the main boundary or limitation.
  - Keep future directions concrete rather than aspirational.
- Avoid:
  - Do not stack speculative claims without returning to the data.
  - Avoid grand-closing rhetoric that outruns the reported evidence.
  - Remove visionary phrasing that is not tightly linked to the reported result.
  - Avoid stacking multiple future promises in one paragraph.

### methods:methods_normalize

- Opening move: Break the section into short operational subheadings when useful.
- Editing moves:
  - Favor concise procedural statements over rhetorical transitions.
  - Retain only the amount of interpretation needed to justify a methodological choice.
  - Use operational verbs and concrete procedure statements.
  - Prefer chronological or modular process order over rhetorical buildup.
  - Keep the focus on setup, calibration, fabrication, measurement, and analysis detail.
  - Recast vague narrative transitions into procedure statements with concrete actions and conditions.
  - Prefer short bold subheadings when the method contains multiple operational blocks.
- Avoid:
  - Do not insert figures or tables into Methods.
  - Do not let the section read like a miniature Results section.
  - Remove interpretation-heavy or promotional sentences.
  - Avoid broad significance claims unless strictly needed to explain a procedure choice.
