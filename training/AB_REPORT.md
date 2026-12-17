# Gate 3 A/B (7 fixed questions: EVPN, HSRP, Juniper OSPF, Nokia BGP, out-of-scope, paraphrase, diagnose)
Same RAG context per question. Metrics: valid/total citations, pollution terms, expected-term hits, honest not-in-docs on OOS, avg latency. 1.5B/3B latency inflated by CPU/memory contention; indicative only.
| model | cite | pollution | expected | honest OOS | avg latency s | adapter | steps | loss first->last (mean10) | train s |
|---|---|---|---|---|---|---|---|---|---|
| base qwen2.5:3b | 0/0 | 1 | 7 | yes | 2.60 | - | - | - | - |
| tuned 0.5B LoRA | 0/0 | 0 | 7 | no | 3.37 | 4.2MB | 200 | 3.607->2.4707 (2.26469) | 500.5 |
| tuned 1.5B LoRA milestone | 0/0 | 0 | 8 | no | 11.38 | 8.4MB | 150 | 3.0789->2.0959 (2.22333) | 1851.8 |
| tuned 3B LoRA | 0/4 | 0 | 4 | no | 22.36 | 15MB | 100 | 3.1923->2.146 (1.942) | 3713.0 |
Recommendation: keep default qwen2.5:3b. No tuned model wins citations/honest fallback. 1.5B best tuned. Optional: OLLAMA_MODEL=network-rag-qwen1.5b-lora. Ollama ADAPTER/safetensors Qwen2 import unsupported here; merged GGUF via llama.cpp, ollama create succeeded all three.
