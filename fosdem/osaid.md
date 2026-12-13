# Self-assessment against the Open Source AI Definition (OSAID 1.0)

Draft, November 2026. OSAID 1.0 asks that the "preferred form to make modifications" be available under OSI-approved terms, in three parts: Data Information, Code, Parameters. This page maps each requirement to what the project publishes. Open questions are marked as such; nothing here is a legal opinion.

## Data Information

| OSAID asks for | What we provide | Where |
|---|---|---|
| Complete description of all training data, incl. provenance, scope, selection | Dated source lists, per-source licence, per-document provenance files (`*.koken.tsv`: page id / path, licence, SHA-256 of the text) | `veri_seti/kaynaklar_v1.json`, `veri_seti/KAYNAKLAR.md`, `sonuclar/*manifest*.json` |
| Listing of publicly available training data and where to obtain it | Exact dump URLs and SHA-256 per dump (Wikimedia 2025-12-29, ParlaMint-TR 4.1, Debian snapshot, git commits for docs repos) | `sonuclar/v1_kaynak_manifest.json`, v2/v3 manifests |
| Processing and filtering methodology | Text extraction, exact + MinHash dedup, reference cutting, licence filter (DEP-5), language weighting, document-level train/val split: all as code with fixed seeds | `veri_seti/*.py` |
| Unshareable data | None used. All sources are public and redistributable under their licences | — |
| Beyond OSAID: the processed data itself | Encoded train/val token files published as release assets with SHA256SUMS (veri-v2, veri-v3) | GitHub releases |

## Code

| OSAID asks for | What we provide | Licence |
|---|---|---|
| Data processing and filtering | `veri_seti/`, `tokenizer/bpe.py` (deterministic BPE: two independent trainings give identical merges) | GPL-3.0-or-later |
| Training, validation, testing | `egit.py` (pinned seeds, deterministic algorithms, MKL warm-up fix), `degerlendirme/` (deterministic eval suite) | GPL-3.0-or-later |
| Supporting libraries, environment | `requirements.lock` / `requirements-macos-arm64.lock` with wheel hashes | — |
| Inference and architecture | `uret.py`, `araclar/sunucu.py` (OpenAI-compatible), `araclar/gguf_aktar.py` (llama.cpp/Ollama export) | GPL-3.0-or-later |

## Parameters

| OSAID asks for | What we provide | Status |
|---|---|---|
| Model parameters (weights), incl. intermediate checkpoints where relevant | Final weights as release assets; weight digest in `rapor.json` matches a fresh retrain | Published for v0, v1 |
| Under OSI-approved terms | Weights under CC BY-SA 4.0 (`LICENSE-AGIRLIKLAR`) | **Open question:** CC BY-SA is not on the OSI software-licence list; OSAID's FAQ discusses parameter terms separately. Decide whether to keep CC BY-SA (chosen because most training text is CC BY-SA) or dual-license |

## Where we go beyond OSAID

- Reproducibility as an acceptance test: same platform must give the same weight digest; another architecture must land within ±2σ of the reference seeds (and within 1% of the same-seed run).
- Licence filtering at file granularity with published counts of what was excluded and why.
- Contamination checks reported alongside benchmark scores.

## Open items before claiming conformance

1. Repository is currently private; OSAID is about availability, so it must be public.
2. Weight licence question above.
3. v2/v3 model weights and model cards are not yet published.
4. Copyleft (GPL) training data policy is undecided (see the separate GPL thread); currently excluded.
