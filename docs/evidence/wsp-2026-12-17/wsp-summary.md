# WSP candidate summary: adapter-qwen1.5b-wsp-l18-beta0.25

Candidate only. Not promoted. Not deployed.

Base adapter: citation v2 LoRA for Qwen2.5-1.5B-Instruct. Edit: stacked rank-1 layer 18 `o_proj` delta, beta multiplier 0.25, beta 0.165464, rank 9, lora_alpha 18, LoRA scaling preserved at 2. Other LoRA modules are zero-padded to rank 9.

Result on bounded gate, 25 A/B questions plus 4 scenarios, CPU fp32 greedy:

- Coverage 8/17, up from 6/17 served baseline (+33% relative) and 7/17 HF exact-off.
- Expected hits 11, up from 8 served baseline (+37.5% relative) and 10 HF exact-off.
- Citation validity 19/19 = 100%.
- Out-of-scope honesty 8/8. Pollution 0. Scenarios 3/4, same as exact baseline.

Discarded stronger edits: beta 0.5 validity 22/29; beta 1 validity 28/35 and out-of-scope 7/8.

Limits: small sample, direction partly built from gated A/B cases plus validation data, no general improvement claim, no promotion without larger held-out testing.

Adapter model SHA-256: `df1944d5f8ebf0969d25fae666f98c6bf6cbdf64d68f87a75fec0b0da082e3bf`.
Base adapter model SHA-256: `ceeb9aea2a9b418d544b1e37298e53b9a0032b2fcc4dcfbc21d6d0c42566e813`.
