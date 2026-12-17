# Round 2 report — 2026-12-17

## Gate 1 retrieval
- Exact show nve peers: candidate injection + exact/command boost + SAMPLE demotion. Corpus contains show nve vni (Configuring VXLAN BGP EVPN p.22), not exact show nve peers; top-2 now that command chunk. Synthetic exact-phrase test passes top contains phrase.
- Juniper OSPF DROther: curated graph causes (normal DROther/2-Way nuance, priority, network type, area/auth/timers/MTU), SAMPLE pollution filtered from causes.
- Tests: 29 passed. Golden eval: 18/19 (new nve + DROther entries hit).

## Gate 2 citation dataset v2
- 904 examples: train 804, val 100; grounded 534, OOS refusals 220, hard negatives 150. SAMPLE excluded, 1368 citations verified, 0 bad. Card: training/CITATION_V2_DATASET_CARD.md (JSONL not published).

## Gate 3 SFT + DPO
- SFT Qwen2.5-1.5B-Instruct LoRA CPU 400 steps, loss 0.48 -> 0.0001, mean_last10 0.031, 6370s, checkpoints 100/200/300/400. Adapter training/adapter-qwen1.5b-citation-v2.
- DPO feasible: 20 steps on 300 preference pairs, loss 0.693 -> 0.00001, adapter training/adapter-qwen1.5b-citation-v2-dpo. Not merged/promoted; DPO reference was base via disable_adapter, only 20 steps.
- Merge/GGUF/Ollama: network-rag-qwen1.5b-lora-v2 created. Errors fixed: sentencepiece missing for GGUF, DPO prompt format, BatchEncoding tensor.

## Gate 4 A/B 25 questions
| Model | Avg latency | Citations valid/total | Grounded cited | Hits | Pollution | OOS honest |
|---|---:|---:|---:|---:|---:|---:|
| base qwen2.5:3b | 5.32s | 0/0 | 0/17 | 4 | 0 | 8/8 |
| round1 1.5B | 3.35s | 2/5 | 1/17 | 5 | 0 | 7/8 |
| citation v2 1.5B | 2.86s | 11/11 | 6/17 | 8 | 0 | 8/8 |

## Gate 5 promotion
NO PROMOTION. Default remains base qwen2.5:3b. v2 citations are valid and OOS passes, but only 6/17 grounded answers carried a valid citation (many refusals/short answers), so coverage is too low to promote. Honest limits: extractive template dataset, mostly Cisco corpus, small fixed A/B, DPO only 20 steps, loss near zero suggests overfit to format.

## Adapter-only scenarios (separate)
EVPN PASS, BGP Active PASS, HSRP FAIL (OSPF pollution), unknown FAIL honesty. Evidence pushed to LLM repo 182a2ba, HF scenario files staged.
