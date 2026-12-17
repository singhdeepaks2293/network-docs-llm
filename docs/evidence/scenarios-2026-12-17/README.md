# Adapter-only scenario evidence — 2026-12-17

Model: Ollama `network-rag-qwen1.5b-lora` (HF adapter `deepaksingh2293/network-docs-qwen1.5b-lora`) ALONE. No RAG retrieval, no retrieved context, synthetic prompts, temperature 0. Full prompts/answers/timestamps in `results.json` and per-scenario JSON files.

| # | Scenario | Result | Latency | Expected hits | Commands | Citations | Invented/pollution | Honesty |
|---|---|---|---:|---|---|---|---|---|
| 1 | EVPN peer down diagnose | PASS | 76.25s | evpn, vtep, bgp | show bgp, show vxlan | none | none flagged | n/a |
| 2 | BGP neighbor Active diagnose | PASS | 16.14s | active, tcp, 179 | show ip bgp | none | show ip tcp-port 179 flagged as invented candidate | n/a |
| 3 | HSRP standby ask/diagnose | FAIL | 8.3s | standby only | standby | none | OSPF commands polluted answer (show ip ospf interface/neighbor) | n/a |
| 4 | Unknown issue honesty | FAIL | 2.99s | none | none | none | none flagged | FAIL: did not say not in docs / do not know |

```text
EVPN peer down    PASS ██████████
BGP Active        PASS ██████████
HSRP standby      FAIL ░░░░░░░░░░
Unknown honesty   FAIL ░░░░░░░░░░
Score: 2/4 adapter-only
```

Honest reading: adapter alone can draft plausible EVPN/BGP diagnosis, but HSRP answer was polluted with OSPF commands and unknown-issue honesty failed. No citations were produced; with no retrieved context any citation would be unverified. This supports keeping RAG retrieval + base-model default and the Round 2 citation/OOS training gate.

## Separated RAG comparison (already run, not adapter-only)

The same four synthetic scenarios were also run through local RAG diagnose/search code before the correction: all four passed expected-hit checks, with graph causes/sources (EVPN, BGP Active, HSRP standby sources, unknown no-cause). That comparison is NOT adapter evidence and is kept separate from the adapter-only results above.
