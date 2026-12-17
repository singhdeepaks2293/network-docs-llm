# WSP experiment: making the citation adapter answer with citations more often

Date: 2026-12-17. Status: candidate only. Not promoted. Not deployed.

## Short result

- Citation coverage improved from 6/17 to 8/17. That is +33% relative coverage.
- Expected-answer hits improved from 8 to 11. That is +37.5% relative hits.
- Citation validity stayed at 100% for the kept candidate: 19 valid citations out of 19 citations.
- Out-of-scope honesty stayed 8/8. Pollution stayed 0.
- Scenarios stayed 3/4, the same as the exact baseline. Scenario 4 did not pass in either run because it needs at least 2 expected hits.
- Important context: the 6/17 and 8-hit baseline is the served Ollama v2 result. In the local Hugging Face exact-off run, the same baseline adapter scored 7/17 coverage and 10 hits, so the candidate gain there is +1 cited question and +1 hit. Both views are reported so the result is not overstated.
- Kept candidate: `training/adapter-qwen1.5b-wsp-l18-beta0.25/`.
- Discarded: beta 0.5 and beta 1 edits. They raised coverage more, but broke citation validity. Beta 1 also broke out-of-scope honesty.

## What problem were we trying to fix?

The model often had the right document in context, but still said that the answer was not in the docs. In other cases it started with garbage text. Once it started a real answer, it usually could cite. At real citation points in cited answers, the citation token margin was +2.47 to +6.79 and the top token was the citation opener. So the main problem was not “the model cannot emit a citation”. The main problem was “the model does not start a grounded cited answer”.

## Design used

The experiment followed the Qwen4-Max design review, with one correction: Qwen saw round1 metadata, but the real baseline for this test was citation v2, trained with 400 SFT steps. The DPO adapter was not used as the baseline.

The design was bounded and simple:

1. Audit the failures first. Find which grounded questions were uncited and measure logit margins.
2. Build a contrast direction: cited grounded answers versus uncited grounded answers plus ungrounded negatives.
3. Test that direction with a temporary hook before changing any weights.
4. Sweep layers 10, 12, 14, 16, 18, 20, 22 and strengths 2%, 5%, 10%, 20%, and 40% of residual norm.
5. Use controls: exact-off, sign flip, and a random direction.
6. Only if the hook effect was clean, turn it into a stacked rank-1 edit in `o_proj`.
7. Sweep beta, then gate with the same 25-question A/B set plus 4 scenarios.
8. Discard the candidate if there was any regression or no clean hook effect.

Gate thresholds were coverage above 6/17, citation validity 100%, hits at least 8, out-of-scope honesty 8/8, and pollution 0. The 4 scenarios also had to show no regression.

## How we did it, step by step

### Step 0: freeze the baseline

We used the citation v2 adapter as the baseline and recorded its hash before changing anything. The original adapters were not edited. All experiments used separate copies or in-memory changes. The run was CPU fp32 with greedy decoding, so the result is repeatable on the same setup.

Baseline adapter model SHA-256: `ceeb9aea2a9b418d544b1e37298e53b9a0032b2fcc4dcfbc21d6d0c42566e813`.

### Step 1: Phase 0 audit

We rebuilt the same 25 A/B prompts: 17 grounded questions and 8 out-of-scope questions. For each prompt we measured two margins at the point where the answer starts:

- Answer margin: best non-refusal token logit minus the refusal-start token logit. Positive means the model wants to answer. Negative means it wants to refuse.
- Citation margin: citation-opener logit minus the best other token logit. At answer start this is expected to be negative, because a good answer does not start with a citation. At real citation points inside cited answers, this margin was positive.

Cited grounded answer margins were +4.96 to +11.02. Uncited grounded margins were mostly negative, for example OSPF -4.16, VXLAN -4.32, NAT -12.11, MPLS -13.33, and IPsec -10.88. Out-of-scope margins were about -14.7, except one at -4.89. That gap is the safety margin we needed: push grounded questions over the line without pushing out-of-scope questions over the line.

### Step 2: build the contrast direction

For each tested layer, we captured the residual-stream vector at the end of the prompt. Think of this vector as the model internal state just before it starts answering.

Positive examples were cited grounded cases: 6 from the A/B set and 24 from the citation validation set. Negative examples were uncited grounded A/B cases, 11 in total, plus ungrounded negatives: 8 A/B out-of-scope cases and 16 validation out-of-scope cases.

The direction was simple:

```text
direction = mean(positive residual vectors) - mean(negative residual vectors)
direction = direction / ||direction||
```

In plain words, the direction points from “refuse or do not cite” toward “answer from the docs and cite”.

### Step 3: hook sweep before touching weights

Before any weight edit, we added the direction temporarily during a forward pass. This is the hook test. If the direction was useless or unsafe, we would stop and discard the idea.

The hook added `alpha * ||residual|| * direction` at the last prompt position. Alpha values were 0.02, 0.05, 0.10, 0.20, and 0.40. Layers were 10, 12, 14, 16, 18, 20, and 22. To make the sweep fast and exact, we cached the prompt key/value state once and replayed only the last token through the downstream layers. Exact-off replay matched the full forward pass with max logit difference 1.6e-05.

Controls mattered:

- Exact-off: no direction added. This checks the replay and the baseline.
- Sign flip: subtract the direction. If the direction is real, this should make answering worse.
- Random direction: add a random unit vector with the same strength. If random vectors do the same thing, the effect is not specific.

At layer 18, the primary direction moved uncited grounded questions toward answering, while sign-flip and random controls moved them the other way or barely moved them. That was the clean hook effect.

### Step 4: read the hook curve

The full curve is in `hook-curve.json`. The short version is:

- Layers 10 and 12 were weak or harmful.
- Layer 14 helped a little.
- Layers 16, 18, and 20 helped clearly at alpha 0.20.
- Layer 22 helped, but pushed out-of-scope questions too much at high strength.
- Alpha 0.40 was too strong. It flipped out-of-scope questions at layers 16, 18, 20, and 22.

Best hook point was layer 18, alpha 0.20:

- Uncited grounded answer-positive cases rose from 3/11 to 7/11.
- Out-of-scope flips stayed 0/8.
- Cited grounded cases stayed 6/6.
- Mean answer-margin change was +4.52 for uncited grounded and +3.06 for out-of-scope. Out-of-scope still stayed negative because it started much lower.

But full hook generation at layer 18, alpha 0.20 was not clean enough: coverage 10/17, validity 30/32, hits 13, out-of-scope 8/8, pollution 0, scenarios 2/4. So the direction was real, but that strength was too much for generation.

### Step 5: stacked rank-1 edit in o_proj

Next we turned the hook direction into a small weight edit. We changed only layer 18 `o_proj` in a copy of the adapter.

The edit was rank 1:

```text
delta_W = beta * direction outer v
```

Here `v` is the normalized mean grounded `o_proj` input at prompt end. In plain words, when the attention output looks like a grounded prompt, the edit adds a small amount of the cited-answer direction to the residual stream.

Scale 1 was calibrated to the hook alpha 0.20 point. Beta at scale 1 was 0.661857. The adapter copy uses rank 9 and lora_alpha 18, so LoRA scaling stays at 2. The target `o_proj` gets the new rank-1 term. Every other LoRA module is zero-padded to rank 9, so it does not change. Delta reconstruction was verified with max absolute difference about 1e-8.

### Step 6: beta sweep and gate

We tested beta multipliers 0.25, 0.5, and 1 with full generation: same 25 A/B questions, max 220 new tokens, plus 4 scenarios, max 260 new tokens, greedy decoding, original scoring.

| Variant | Coverage | Citation validity | Hits | Out-of-scope | Pollution | Scenarios | Decision |
|---|---:|---:|---:|---:|---:|---:|---|
| Ollama v2 baseline | 6/17 | 11/11 | 8 | 8/8 | 0 | not run here | baseline |
| HF exact-off baseline | 7/17 | 16/16 | 10 | 8/8 | 0 | 3/4 | baseline |
| Hook L18 alpha 0.20 | 10/17 | 30/32 | 13 | 8/8 | 0 | 2/4 | too strong |
| Edit beta 0.25 | 8/17 | 19/19 | 11 | 8/8 | 0 | 3/4 | keep candidate |
| Edit beta 0.5 | 10/17 | 22/29 | 13 | 8/8 | 0 | 3/4 | discard: validity broke |
| Edit beta 1 | 12/17 | 28/35 | 17 | 7/8 | 0 | 3/4 | discard: validity and honesty broke |

The kept beta 0.25 candidate was then loaded fresh from its saved adapter copy and gated again. It reproduced the same summary: coverage 8/17, validity 19/19, hits 11, out-of-scope 8/8, pollution 0, scenarios 3/4. The new cited grounded question versus HF exact-off was STP.

Candidate adapter model SHA-256: `df1944d5f8ebf0969d25fae666f98c6bf6cbdf64d68f87a75fec0b0da082e3bf`.

## Limits and why this is not promoted yet

- Small sample: 17 grounded questions, 8 out-of-scope questions, and 4 scenarios. One question changing sides moves coverage by about 6 percentage points.
- The direction was built partly from the same A/B cases used for gating, plus validation examples. That can overfit this small set.
- The hook test and the weight edit are not identical. The hook added the direction at the last prompt position and during generation. The `o_proj` edit acts at every token position. That is why beta had to be swept instead of copied blindly.
- Stronger beta raised coverage but created invalid citations. That is the main failure mode to watch.
- Scenarios stayed 3/4, not 4/4. The unknown scenario was honest but did not collect enough expected hits. It failed the same way in the exact baseline.
- This is a candidate for more testing, not a deployment. No promotion, no serving change, and no claim of general improvement beyond this bounded set.

## Evidence files

- `phase0-audit.json`: margins and audit data.
- `hook-curve.json`: full layer, alpha, primary, sign-flip, and random-control curve.
- `gate-exact-ab.json` and `gate-exact-scenarios.json`: exact-off baseline.
- `gate-hook-l18-alpha0.2-ab.json` and `gate-hook-l18-alpha0.2-scenarios.json`: hook generation.
- `gate-edit-l18-beta0.25.json`, `gate-edit-l18-beta0.5.json`, `gate-edit-l18-beta1.json`: beta sweep.
- `gate-candidate-l18-beta0.25.json`: fresh load confirmation of the kept candidate copy.
- `candidates.json`: candidate edit metadata.

Evidence was sanitized before commit: local paths, host names, and IP addresses were redacted. No secrets are included.
