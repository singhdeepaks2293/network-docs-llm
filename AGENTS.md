# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this is
LoRA fine-tuning experiment for network-docs-rag: training scripts, dataset card/stats/provenance, A/B results, Ollama Modelfiles, and adapter weights (0.5B/1.5B/3B) under training/.

## Rules
- Never commit dataset or preference JSONL, raw downloads, merged models, GGUF files, Ollama blobs, PDFs, databases, or secrets. See .gitignore.
- Adapter weights ARE committed here on purpose: training/adapter-qwen*/adapter_model.safetensors + adapter_config.json + training_meta.json only. Do not add tokenizer or merged files.
- Never put LAN IP addresses, account names, tokens, or passwords in code, docs, or commits. Use <server-ip> as a placeholder.
- Honest results only: no tuned model beat base qwen2.5:3b on citations/out-of-scope. Do not claim otherwise. 1.5B is best tuned (hits 8, pollution 0).
- Ollama ADAPTER does not work for Qwen2 here; merge -> GGUF -> ollama create is the supported path.
- hf-bundle/ is a prepared Hugging Face upload bundle and is git-ignored (duplicate weights). Do not commit it.

## Key paths
- training/train_lora.py, merge_adapter.py, ab_eval.py, fetch_internet.py, make_dataset.py
- training/AB_REPORT.md, ab-*.json, dataset_stats.json, provenance_manifest.json, DATASET_CARD.md
