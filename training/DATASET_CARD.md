# Training dataset card

Sources: local RAG chunks (SAMPLE docs excluded), IETF RFCs, public Juniper PDFs, public Fortinet/Palo Alto/Arista pages attempted (see provenance_manifest.json for URL/date/hash/licence note; Cisco/Nokia fetches failed 403/404 and were skipped).

Publication note: the dataset JSONL, preference JSONL, and raw downloads are NOT published, because vendor docs remain their owners copyright and were used locally for training/eval with citations. The LoRA adapter weights, scripts, stats, provenance manifest, and A/B results are published in this repo with the owner approval.

Filters: citation doc+page for RAG QA, command present in chunk for command QA, vendor/topic terms for internet QA, dedupe by hash, length limits, boilerplate/cookie rejection, SAMPLE excluded.

Types: internet_qa, rag_qa, rag_command, diagnose, hard_negative. Preference JSONL prepared (chosen vs polluted/fake-citation rejected); no DPO/PPO run.

Counts: 1175 supervised examples, 300 preference pairs. See dataset_stats.json. Raw internet downloads in raw_internet/ are deleted after training+A/B; manifest, stats, adapters, configs/logs kept.
