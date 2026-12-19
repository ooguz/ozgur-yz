# Özgür Yapay Zeka (Free AI): a reproducible, free Turkish/English language model

A project that tries to carry the four freedoms of free software over to language models. Data, code, environment and weights are published, and openness is tested: **retraining from the published inputs on the reference machine reproduces the exact same weights.** A retrain on another architecture must land inside a stated statistical acceptance range.

- **Free AI definition:** [TANIM.en.md](TANIM.en.md), draft 0.2, open for comments; translation of the authoritative Turkish [TANIM.md](TANIM.md) (four freedoms + a reproducibility requirement, compared with the OSI OSAID)
- **Verify it yourself (15–40 minutes, a laptop is enough):** [`demo/`](demo/README.md)
- **Every claim with its evidence file:** [`fosdem/evidence.md`](fosdem/evidence.md); OSI Open Source AI Definition self-assessment: [`fosdem/osaid.md`](fosdem/osaid.md)
- **Model cards (Turkish):** [`MODEL_KARTI.md`](MODEL_KARTI.md)
- **Website:** [ozguryz.org.tr](https://ozguryz.org.tr/en/) (rights-holder search: [ozguryz.org.tr/hak-sahipleri](https://ozguryz.org.tr/hak-sahipleri/))
- Türkçe: [README.md](README.md)

## Models

| Version | Size | Data | Reference platform | Reproduction evidence | Status |
|---|---|---|---|---|---|
| v0 | 10.8M, byte-level | Turkish Wikipedia | HP Z240 (x86_64 CPU) | bit-identical on Z240; Apple M1 4/4 in range; [Colab T4](sonuclar/colab_t4_v0/sonuclar_t4.md) bit-identical + 6 seeds in range | open |
| v1 | 24.1M, 16k BPE | 14 Wikimedia projects, Turkish ×4 | HP Z240 | data pipeline byte-identical on M1, loss difference +0.07% | open |
| v2 | 98M (+24M proxy) | + documentation repos, LibreTexts, ParlaMint-TR, Turkish ×5 | NVIDIA DGX Spark | bit-identical on Spark; M1 80k-step checkpoint within 0.07%; 24M proxy within ±2σ on Z240; within 1% on Colab A100 (son_en just below ±2σ, single seed; [evidence](sonuclar/colab_a100_v2/README.md)) | open |
| v3 | 218M, QK-norm | + public-domain books, legislation, Debian (non-copyleft licences only), Turkish ×6; 10B tokens | NVIDIA DGX Spark | two runs bit-identical on Spark (all 76,294 steps, resumed across interruptions), fixed windows identical | preview |
| Code model | 235M, FIM, llama.cpp `qwen3` | kod-v1: Debian (non-copyleft licences only) 51%, English, Turkish, AFP/mathlib4/Metamath; 5.0B tokens | Colab A100 (released), NVIDIA DGX Spark | independent run on Spark: validation losses within 0.08%; resumes bit-identical on Spark | preview |
| Code model SFT | 235M, instruction-tuned | code model (Spark run) + human-written SFT data: tldr-pages, Exercism, Debian docstrings | NVIDIA DGX Spark | two full SFT runs bit-identical; HumanEval 3/164 (base 1) | preview |

Weights and encoded data are attached to the GitHub Releases, mirrored on Hugging Face <!-- link -->. The SHA-256 of every file is in the release notes and the manifests.

### Why are v3 and the code model "previews"?

The training data of v3 and of the code model (kod-v1 data for the code model) contains two small sources whose licence status is not settled: Bianet translation pairs distributed via OPUS under CC BY-SA while the source site says "All Rights Reserved", and 72.8 MB of Official Gazette / Constitutional Court text whose status under Article 31 of the Turkish copyright law (FSEK) is debated. They make our definition's "training data must be freely licensed" requirement contestable, so both are published as previews. v3.1 will follow without these sources (or with their licence settled); the clean code model will be trained on the kod-v2 data, which does not contain them. Details: [model cards](MODEL_KARTI.md).

## Quick try

```sh
git clone https://github.com/ooguz/ozgur-yz && cd ozgur-yz
sh araclar/dene.sh v3      # downloads the weights, checks the SHA-256, generates a short text with uret.py
```

Models: `v0`, `v1`, `v2-24m` (default), `v2-98m`, `v3`. Download size: v3 ≈880 MB, v2-98m ≈1.2 GB, the others 40–300 MB; downloads stay in `~/.cache/ozgur-yz`. For continued use: `araclar/sunucu.py`.

- **Exact path:** `araclar/sunucu.py` (OpenAI-compatible, uses the training tokenizer).
- **Ollama / llama.cpp (approximate):** v1 and v2 weights can be converted to GGUF (llama.cpp `gpt2` architecture) with [`araclar/gguf_aktar.py`](araclar/gguf_aktar.py); the code model matches the llama.cpp `qwen3` architecture exactly, so its GGUF ([`kod_ana/egit/gguf_qwen3.py`](kod_ana/egit/gguf_qwen3.py)) runs directly, not approximately: the [`kod-235m-onizleme`](https://github.com/ooguz/ozgur-yz/releases/tag/kod-235m-onizleme) release has the GGUF and an Ollama `Modelfile` with a FIM template (`llama-server --spm-infill` for `/infill`). The v2 GGUF files (98M and 24M, float32, with Modelfiles) are [`model-v2`](https://github.com/ooguz/ozgur-yz/releases/tag/model-v2) release assets. llama.cpp pre-tokenizes differently, so outputs are not identical (for v2, 7 of 8 prompts gave the same output; the difference is in words with apostrophe suffixes). v3 does not run in llama.cpp: its LayerNorm-style QK-norm exists in no llama.cpp architecture. Details: [`araclar/README.md`](araclar/README.md).
- **In the browser:** <!-- HF Space link -->

These models are small: they learn Turkish spelling and form well, but they are not factually reliable and do not follow instructions.

## Data and rights holders

Every data file is pinned in a manifest (source URL, licence, SHA-256). For code from Debian and package registries a per-file list of rights holders (e-mail addresses removed) is published and searchable: [ozguryz.org.tr/hak-sahipleri](https://ozguryz.org.tr/hak-sahipleri/) (full list: Hugging Face dataset [ooguz/ozgur-yz-veri](https://huggingface.co/datasets/ooguz/ozgur-yz-veri)). The search page's static data is not in this repository; to generate it, join the dataset's `hak_sahipleri/web/db.sqlite3.*` parts and run `python3 araclar/hak_sahipleri_statik.py --db db.sqlite3`.

If you think your work is in the training data and want it removed or its attribution corrected, fill in the [rights holder form](https://github.com/ooguz/ozgur-yz/issues/new?template=hak_sahibi.yml) or write to ozcan@oyd.org.tr.

GFDL texts with invariant sections and sources with doubtful licences are kept out of the training data, in separate lists.

## Layout

| Path | Contents |
|---|---|
| `egit.py`, `egit_gpu_v3.py` | training (pinned seeds, deterministic algorithms, MKL warm-up, bit-identical resume) |
| `tokenizer/` | deterministic byte-level BPE (two trainings give identical merges) |
| `veri_seti/` | data download, extraction, dedup (exact + MinHash), licence filtering, mixing, encoding |
| `egitim/` | per-version configs, run scripts and result summaries (`egitim/v3/` etc.) |
| `degerlendirme/` | deterministic evaluation suite (Turkish/English; Belebele with a contamination check) |
| `araclar/` | quick try (`dene.sh`), OpenAI-compatible server, GGUF export, rights-holder static data generator |
| `kod_ana/`, `kod_pilot/` | code completion model |
| `sunum_modeli/` | fine-tuning experiment that turns an outline into a Beamer presentation |
| `sonuclar/` | run reports, manifests, logs (weights and encoded data are release assets) |
| `arastirma/` | investigations, e.g. the Intel MKL `sqrt` race behind rare nondeterminism |
| `fosdem/` | claim/evidence table (`evidence.md`), OSI OSAID self-assessment (`osaid.md`) |

Most documentation is in Turkish, and so are file names (`egit` = train, `veri_seti` = dataset, `sonuclar` = results, `degerlendirme` = evaluation).

## Licences

- **Code:** GPL-3.0-or-later ([LICENSE](LICENSE)).
- **Model weights:** CC BY-SA 4.0 ([LICENSE-AGIRLIKLAR](LICENSE-AGIRLIKLAR)).
- **Training data:** under its own licences, recorded per source and, where available, per document or file.

The repository follows the [REUSE](https://reuse.software) specification (`REUSE.toml`, `LICENSES/`).

## Citation

Citation metadata is in [CITATION.cff](CITATION.cff). <!-- arXiv/Zenodo once the paper is out -->

Özcan Oğuz ([ORCID 0009-0009-6500-5738](https://orcid.org/0009-0009-6500-5738)), *Özgür Yapay Zeka*, 2026. https://github.com/ooguz/ozgur-yz

Contact: ozcan@oyd.org.tr
