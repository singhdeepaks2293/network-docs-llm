# network-docs-llm

Fine-tuning experiments for a local network-documentation assistant. This repo contains the training scripts, dataset documentation, A/B results, Ollama Modelfiles, and the trained LoRA adapter weights for three small Qwen2.5 models (0.5B, 1.5B, 3B).

The companion app repo is https://github.com/singhdeepaks2293/network-docs-rag . That app answers questions from your own network PDFs with citations. This repo is only about teaching a small language model to behave better inside that app.

This README assumes you know nothing. Read it top to bottom and run the commands in order.

## Plain-words glossary

- **LLM (large language model):** a program that predicts text. It learned patterns from a huge amount of writing. It does not look things up by itself, and it can sound confident while being wrong.
- **Base model:** the original model made by someone else. Here the base models are Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct, and Qwen2.5-3B-Instruct. B means billion parameters (see weights). Bigger usually means smarter and slower.
- **Weights:** the numbers inside a model. Training changes numbers; using a model means doing arithmetic with those numbers. A weights file is just a file full of numbers.
- **Fine-tuning:** extra training on your own examples, so the model copies your style and rules. Example rule here: answer only from the given context, cite like [doc.pdf p.12], and say you do not know when the context has no answer.
- **LoRA:** a cheap way to fine-tune. Instead of changing every number in the base model, LoRA adds a small set of new numbers and trains only those. Think of the base model as a textbook and LoRA as a thin notebook of sticky notes stuck on top.
- **Adapter:** the LoRA sticky-note notebook saved as files. In this repo each adapter folder has adapter_model.safetensors (the numbers), adapter_config.json (how the adapter was made), and training_meta.json (loss, steps, timing). An adapter is useless alone; it must be combined with its exact base model.
- **Merge:** permanently mixing the adapter numbers into a copy of the base model, producing one normal model folder. We merge because of an Ollama limitation explained in Troubleshooting.
- **GGUF:** a single-file model format that Ollama and llama.cpp can run fast on a normal computer. A merged model is converted to one .gguf file.
- **Ollama:** a program that runs models on your own machine and serves them at http://127.0.0.1:11434 . A Modelfile is a small recipe that tells Ollama which .gguf file to use and what system prompt and settings to apply.
- **RAG:** retrieval-augmented generation. The app first searches your PDFs for relevant pages, then gives those pages to the model and asks it to answer from them with citations. RAG is the lookup part; the LLM is the writing part.
- **Loss:** a training score. Lower is better. It only says the model got better at predicting the training answers; it does not prove the model is correct in real use. That is why we also ran A/B tests.
- **A/B test:** asking the same fixed questions to two models and scoring both the same way, so you can compare fairly.

## What was done, and why

Goal: make a small local model follow the citation and honesty rules of the network-docs-rag app better than the base model does.

What happened: we built a training dataset from public vendor documentation and from the app own PDF chunks, trained one LoRA adapter for each of the three base sizes on CPU, merged each adapter into its base, converted to GGUF, loaded each into Ollama, and A/B tested base versus tuned on the same questions.

Honest headline result: the tuned 1.5B was the best of the tuned models, but no tuned model beat the default base qwen2.5:3b on citations and out-of-scope honesty. So the app default stayed the base model. This repo publishes the adapters and the evidence anyway, so anyone can reproduce, inspect, or improve the experiment.

## Hardware used (and what you need)

- Training machine: a home server with a GTX 1050 graphics card with 4 GB of video memory. That card was NOT used for training: 4 GB is too small and the setup was simpler on CPU. All training ran on CPU.
- RAM: plan for at least 16 GB for the 1.5B run and more (32 GB is comfortable) for 3B merge/convert steps. If you run out of memory, close other programs and train the 0.5B first.
- Disk: base model downloads, merged models, and GGUF files are several GB each. Keep at least 30 GB free while reproducing. After the experiment, about 20.9 GB of merged/GGUF/Ollama blob files were deleted in cleanup; only the small adapters (4.2 MB, 8.4 MB, 15 MB) are kept here.
- Time: CPU training is slow. Expect tens of minutes per adapter, not seconds. The 3B run is the slowest. Do not start it five minutes before you need the machine.
- Software: Python 3, pip, git, and Ollama. Training uses PyTorch (CPU), transformers, peft, and safetensors. GGUF conversion uses llama.cpp.

## Data: sources, provenance, filters, counts

The training data itself (JSONL files) is NOT in this repo, because it contains copied vendor documentation text. What is in this repo is the evidence about the data: training/DATASET_CARD.md, training/dataset_stats.json, and training/provenance_manifest.json. The scripts let you rebuild a similar dataset yourself from public sources and your own PDFs.

Sources used:

1. Public vendor documentation fetched from the internet by training/fetch_internet.py. The provenance manifest lists 19 fetched sources with name, vendor, topic, URL, byte size, SHA-256 hash, and ok/failed status, so anyone can check exactly what was downloaded. Vendors/topics include Cisco, Juniper, Arista, MikroTik, Ubiquiti, Fortinet, Palo Alto, and general networking references (OSPF, BGP, VLAN, STP, DHCP, NAT, VPN, DNS, QoS, and similar).
2. Chunks from the local PDF library used by the network-docs-rag app (data/docs in that repo, not published).
3. Synthetic examples generated by training/make_dataset.py: grounded question/answer pairs, citation-format examples, and out-of-scope examples that teach the model to refuse when the context does not contain the answer.

Filters and cleaning in make_dataset.py (plain words):

- Text is normalized (whitespace collapsed) and very short or very long chunks are dropped.
- Duplicate chunks are removed so the same page does not teach the model many times.
- Examples are built in a fixed chat format with a system prompt that states the citation and honesty rules.
- Preference pairs are built separately: a good answer (grounded, cited, honest) versus a bad answer (invented, uncited, or polluted with unrelated text).

Final counts (see training/dataset_stats.json):

- 1175 supervised training examples (training/train.jsonl when you rebuild it; not committed).
- 300 preference pairs (training/preference.jsonl when you rebuild it; not committed).
- The preference pairs document the desired behavior; the LoRA runs in this repo trained on the 1175 supervised examples.

Licence / copyright note: vendor documentation belongs to its owners. That is why raw downloads, dataset JSONL, and preference JSONL are excluded from this repo. Rebuild data only from sources you have the right to use, and respect each vendor terms.

## Repository map

```text
README.md                         this file
AGENTS.md, CLAUDE.md              guidance for AI coding agents
training/fetch_internet.py        download public docs, write provenance manifest
training/make_dataset.py          build train.jsonl + preference.jsonl + stats
training/train_lora.py            CPU LoRA training for one base model
training/merge_adapter.py         merge an adapter into its base model
training/ab_eval.py               A/B score base vs tuned on fixed questions
training/DATASET_CARD.md          what the dataset is and is not
training/dataset_stats.json       counts
training/provenance_manifest.json fetched-source evidence (URL, hash, size)
training/AB_REPORT.md             human-readable A/B summary
training/ab-*.json                machine-readable A/B rows
training/Modelfile.qwen0.5b       Ollama recipe for merged 0.5B GGUF
training/Modelfile.qwen1.5b       Ollama recipe for merged 1.5B GGUF
training/Modelfile.qwen3b         Ollama recipe for merged 3B GGUF
training/adapter-qwen0.5b/        LoRA weights + config + training_meta (4.2 MB)
training/adapter-qwen1.5b/        LoRA weights + config + training_meta (8.4 MB)
training/adapter-qwen3b/          LoRA weights + config + training_meta (15 MB)
```

Not in this repo: dataset/preference JSONL, raw downloads, merged model folders, GGUF files, Ollama blobs, PDFs, databases, secrets, and LAN addresses.

## Reproduce from scratch, step by step

Run these steps in order. Do not skip ahead. Each step says what you should see.

### Step 0 - Clone both repos side by side and install tools

```bash
git clone https://github.com/singhdeepaks2293/network-docs-rag.git
git clone https://github.com/singhdeepaks2293/network-docs-llm.git
cd network-docs-rag
python3 -m pip install --user torch --index-url https://download.pytorch.org/whl/cpu
python3 -m pip install --user transformers peft safetensors accelerate
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

Expected: both folders exist next to each other; pip finishes without errors; Ollama downloads the two models. Most commands below run from inside network-docs-rag, because the scripts read data/docs and write training/ files there (that training folder in the RAG repo is git-ignored scratch space). The scripts themselves live in ../network-docs-llm/training/.

### Step 1 - Fetch public documentation

```bash
cd network-docs-rag
python3 ../network-docs-llm/training/fetch_internet.py
```

Expected: it downloads public pages into training/raw_internet/ and writes training/provenance_manifest.json. Compare your manifest with ../network-docs-llm/training/provenance_manifest.json (19 sources). Some URLs may fail or change over time; that is normal, and the manifest records ok/failed per source.

### Step 2 - Build the dataset

Optional: put your own vendor PDFs in data/docs/ first, like the RAG app uses.

```bash
python3 ../network-docs-llm/training/make_dataset.py
wc -l training/train.jsonl training/preference.jsonl
cat training/dataset_stats.json
```

Expected: training/train.jsonl, training/preference.jsonl, and training/dataset_stats.json are created. In the original run the counts were 1175 supervised examples and 300 preference pairs. Your counts may differ if your PDFs or fetched pages differ. Never commit these JSONL files.

### Step 3 - Train the 0.5B adapter (smallest first)

```bash
python3 ../network-docs-llm/training/train_lora.py --base Qwen/Qwen2.5-0.5B-Instruct --out ../network-docs-llm/training/adapter-qwen0.5b-repro
```

Expected: the base model downloads once, then loss lines print and slowly go down. CPU training takes a while. At the end the output folder contains adapter_model.safetensors (about 4.2 MB), adapter_config.json, and training_meta.json. Original run: loss 3.607 -> 2.4707.

### Step 4 - Train the 1.5B adapter

```bash
python3 ../network-docs-llm/training/train_lora.py --base Qwen/Qwen2.5-1.5B-Instruct --out ../network-docs-llm/training/adapter-qwen1.5b-repro
```

Expected: same as Step 3, slower, adapter about 8.4 MB. Original milestone run: loss 3.0789 -> 2.0959. This was the best tuned model in A/B testing.

### Step 5 - Train the 3B adapter

```bash
python3 ../network-docs-llm/training/train_lora.py --base Qwen/Qwen2.5-3B-Instruct --out ../network-docs-llm/training/adapter-qwen3b-repro
```

Expected: slowest run, adapter about 15 MB. Original run: loss 3.1923 -> 2.146. If you run out of memory, stop here; the 1.5B is the useful one.

Note: the published adapters in this repo are training/adapter-qwen0.5b, training/adapter-qwen1.5b, and training/adapter-qwen3b (no -repro suffix). The -repro suffix above stops you overwriting them while experimenting.

### Step 6 - Merge an adapter into its base model

Do this for the size you want to run. Example for 1.5B (repeat with 0.5B / 3B names for the others):

```bash
cd network-docs-rag
python3 ../network-docs-llm/training/merge_adapter.py --base Qwen/Qwen2.5-1.5B-Instruct --adapter ../network-docs-llm/training/adapter-qwen1.5b --out training/merged-qwen1.5b
ls training/merged-qwen1.5b
```

Expected: a normal model folder with config.json and safetensors shards (several GB). This folder is scratch space; never commit it. To merge your own repro adapter, point --adapter at the -repro folder instead.

### Step 7 - Convert the merged model to GGUF

GGUF conversion uses llama.cpp, which is not in this repo:

```bash
git clone https://github.com/ggml-org/llama.cpp.git ../llama.cpp
python3 -m pip install --user -r ../llama.cpp/requirements.txt
python3 ../llama.cpp/convert_hf_to_gguf.py training/merged-qwen1.5b --outfile ../network-docs-llm/training/network-rag-qwen1.5b-lora.gguf --outtype q8_0
ls -lh ../network-docs-llm/training/*.gguf
```

Expected: one large .gguf file. The Modelfile for each size expects exactly these file names in training/: network-rag-qwen0.5b-lora.gguf, network-rag-qwen1.5b-lora.gguf, network-rag-qwen3b-lora.gguf. GGUF files are git-ignored; never commit them.

### Step 8 - Create the Ollama model

```bash
cd ../network-docs-llm/training
ollama create network-rag-qwen1.5b -f Modelfile.qwen1.5b
ollama list
ollama run network-rag-qwen1.5b "Say hello in one sentence."
```

Expected: ollama create copies the GGUF into Ollama storage and prints success; ollama list shows network-rag-qwen1.5b; the run command prints a short reply. For the other sizes use Modelfile.qwen0.5b / Modelfile.qwen3b and names network-rag-qwen0.5b / network-rag-qwen3b.

### Step 9 - Attach the tuned model to the RAG app

```bash
cd ../../network-docs-rag
OLLAMA_MODEL=network-rag-qwen1.5b python3 app.py serve --port 8765
```

Expected: the app starts on port 8765 and uses your tuned Ollama model for answers. Open http://localhost:8765 (or http://<server-ip>:8765 from another machine; replace <server-ip> with your server address). To go back to the default base model, start without OLLAMA_MODEL: `python3 app.py serve --port 8765` uses qwen2.5:3b.

### Step 10 - A/B test base versus tuned

```bash
cd network-docs-rag
python3 ../network-docs-llm/training/ab_eval.py --label base3b --ollama-model qwen2.5:3b --out ../network-docs-llm/training/ab-base3b-repro.json
python3 ../network-docs-llm/training/ab_eval.py --label qwen1.5b-lora --base-hf Qwen/Qwen2.5-1.5B-Instruct --adapter ../network-docs-llm/training/adapter-qwen1.5b --out ../network-docs-llm/training/ab-1.5b-repro.json
```

Expected: each run asks the same fixed questions through the RAG pipeline and writes a JSON file with per-question rows (hits, pollution, citation and out-of-scope checks). Compare the summaries, and compare with the published training/AB_REPORT.md and training/ab-*.json files. Repeat with the 0.5B and 3B base/adapter pairs for the full table.

## Results (loss and A/B)

| Model | Base | Loss start -> end | Adapter size | A/B note |
|---|---|---|---|---|
| adapter-qwen0.5b | Qwen2.5-0.5B-Instruct | 3.607 -> 2.4707 | 4.2 MB | Smallest and fastest; weakest answers. |
| adapter-qwen1.5b | Qwen2.5-1.5B-Instruct | 3.0789 -> 2.0959 | 8.4 MB | Best tuned model: hits 8, pollution 0 in A/B. |
| adapter-qwen3b | Qwen2.5-3B-Instruct | 3.1923 -> 2.146 | 15 MB | Bigger did not mean better here. |
| base qwen2.5:3b (default) | Qwen2.5-3B-Instruct via Ollama | n/a | n/a | Stayed the app default: tuned models did not beat it on citations and out-of-scope honesty. |

How to read this: loss went down for every adapter, so training worked as a training exercise. But the A/B test is the real-world check, and there the tuned models failed to beat the base default on the two behaviors that matter most for this app: citing sources correctly and refusing out-of-scope questions. The 1.5B adapter is the milestone worth keeping (hits 8, pollution 0, best tuned), which is why it is also prepared as a Hugging Face bundle. Full evidence: training/AB_REPORT.md and training/ab-0.5b.json, training/ab-1.5b.json, training/ab-3b.json, training/ab-base3b.json. Per-run loss/steps/timing: each adapter folder training_meta.json.

## Troubleshooting

### Ollama ADAPTER is not supported for Qwen2 (the big one)

Ollama Modelfiles have an ADAPTER instruction that looks like the obvious way to load a LoRA adapter. For Qwen2-family models it does not work in this setup: Ollama rejects or ignores the adapter. Workaround used here, and the reason Steps 6-8 exist: merge the adapter into the base model (merge_adapter.py), convert the merged model to GGUF (llama.cpp), then create a normal Ollama model from the GGUF with the Modelfile. Do not waste hours debugging ADAPTER with these adapters.

### Training is very slow

That is expected on CPU. The GTX 1050 4 GB card was not used. Train 0.5B first to check the pipeline end to end, then 1.5B. Leave 3B for overnight. Loss printing slowly is normal; no output for a long time during base-model download or merge is also normal.

### Out of memory / killed process

Close browsers and other heavy programs, train a smaller size, and make sure swap exists. Merge and GGUF conversion also need several GB of RAM and disk. If the 3B merge dies, the 1.5B path still gives you the best tuned model.

### Adapter will not load

An adapter only works with its exact base model. adapter-qwen1.5b needs Qwen/Qwen2.5-1.5B-Instruct, not the 3B and not a GGUF file. Check adapter_config.json for the base name.

### Ollama model not found in the app

Run `ollama list` and copy the name exactly into OLLAMA_MODEL. Check Ollama is running: `curl -s http://127.0.0.1:11434/api/tags`. The app default without OLLAMA_MODEL is qwen2.5:3b.

### Answers have no citations or invent commands

That is the known failure mode this experiment measured. Use the base qwen2.5:3b default, make sure your PDFs are ingested in the RAG app, and check retrieval health before blaming the model. Never run network commands from any model without checking the cited page yourself.

## Cleanup

Merged model folders, GGUF files, and Ollama blobs are large and reproducible from the adapters, so they are not kept. Cleanup after the original experiment freed about 20.9 GB. Safe to delete after you finish: training/merged-*/ in the RAG repo, training/*.gguf here, training/raw_internet/ and the JSONL files in the RAG repo, and unused Ollama models (`ollama rm <name>`). Keep the adapter folders; they are small and are the actual result.

## Honest limits

- This is a small home experiment: 1175 supervised examples and 300 preference pairs, trained on CPU, evaluated on a small fixed question set. Results may not generalize.
- No tuned model beat the base qwen2.5:3b default on citations and out-of-scope honesty. The app default is unchanged for that reason.
- Loss going down is not proof of correctness. Always verify network commands against vendor documentation before use.
- The dataset is not published (vendor text). Rebuilt datasets will differ, so exact loss numbers may not reproduce.
- Adapters are tied to exact Qwen2.5 base models and inherit base-model licence terms. Check the Qwen2.5 licence for your use case; the 1.5B base is Qwen2.5-1.5B-Instruct.
- Nothing here is production-ready or safety-certified. It is a learning project with published evidence, including the negative result.
