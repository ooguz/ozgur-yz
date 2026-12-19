# Evidence table: what we can show, and where it lives

Every claim below points to a file in this repository. Hashes are SHA-256; "weight digest" is `agirlik_ozeti()` in `egit.py` (SHA-256 over the sorted state dict).

## 1. Bit-for-bit reproducibility on the same platform

| Claim | Result | Evidence |
|---|---|---|
| v0 (10.8M byte-level, Turkish Wikipedia) retrained gives the same weights | `47e877f7…` every run | `MODEL_KARTI.md`, `sonuclar/kosu1/` |
| v1 (24.1M, 16k BPE, tr+en, 100k steps) uninterrupted 3.4-day rerun equals the published model | `824cbea8…` = published | `sonuclar/makale_kosulari/adim4.txt`, `adim4_rapor.json` |
| Resume from checkpoint is bit-identical to an uninterrupted run (v1.2 `--devam`) | 96k→100k resume, same digest | `sonuclar/v1_kosu/tekrar.log`, `isler/README.md` |
| Short-run determinism at different thread counts (each count is self-consistent) | threads 1/2/4/8 | `sonuclar/makale_kosulari/adim1.txt`, `adim2.txt`, `adim3b.txt` |
| A different MKL build (torch 2.2.2, MKL 2022.2) gives the same digest after warm-up | 16 + 4 runs identical | `sonuclar/makale_kosulari/adim3b.txt` |

## 2. A real nondeterminism bug, found and fixed

| | |
|---|---|
| Symptom | ~12% of 4-thread 100-step runs produced a different digest |
| Root cause | Intel MKL VML lazily selects its `sqrt` code path on first call; when the first call happens concurrently on several OpenMP threads the selection races, and one thread computes its slice on a less accurate path (1 ulp off for ~17% of its elements), only at step 0 |
| Fix | single-threaded warm-up `torch.ones(1<<17).sqrt()` before `set_num_threads` |
| Verification | 6/6, 4/4, 4/4 identical runs at threads 4, 2, 8 |
| Evidence | `arastirma/kok_neden_mkl_sqrt/README.md` and the diagnostic scripts `diag*.py` |

## 3. Cross-architecture reproduction (statistical, not bitwise)

Acceptance rule: a retrain on another architecture must fall inside the reference platform's mean ±2σ over seeds, and within 1% of the same-seed reference run.

| Model | Platforms | Result | Evidence |
|---|---|---|---|
| v0 | HP Z240 (x86_64, MKL) vs Mac Mini M1 (arm64, Accelerate) | 4/4 runs in range, all within 1% (−0.09% … +0.32%) | `MODEL_KARTI.md`, `sonuclar/m1/` |
| v1 | Z240 vs M1, also full data pipeline rebuilt on M1 | Every pipeline stage byte-identical (14 dumps → text → dedup → BPE merges → encoded data); training +0.07% vs Z240 | `sonuclar/m1/v1_veri/`, `sonuclar/m1/v1_1234/` |
| v2 98M | M1 vs NVIDIA DGX Spark, 80k-step checkpoint | son_tr −0.067%, son_en +0.061% | `sonuclar/m1/v2_98m_80k/README.md` |

## 4. Measurement noise, made visible

| | Old validation (20 random batches, seed-dependent) | Fixed 8,192-window set |
|---|---|---|
| v0, 6 seeds, σ (n−1) | 0.0145 | 0.0035 (≈4× smaller) |

Evidence: `sonuclar/makale_kosulari/sabit_dogrulama.json`; method in `arastirma/v2_dogrulama_onerisi.md`.

## 5. Data provenance and licence filtering

| | |
|---|---|
| Wikimedia dumps | 14 dated cirrussearch dumps (2025-12-29), per-file SHA-256, per-document provenance (`*.koken.tsv`) |
| Debian (v3) | 7,880,669 files with DEP-5 per-file licences; 3,600,324 kept (Expat (MIT), BSD-2/3-Clause, Apache-2.0, ISC, CC0); 4,280,345 excluded across 1,149 licence expressions (GPL-2+ 821k, GPL-3+ 472k, MPL-2.0 401k, …) |
| Turkish `.po` files in Debian | 1,185 found; 39 under non-copyleft licences; 1,146 excluded |
| Dedup | exact (SHA-256) and MinHash (128 perms, 32×4 LSH, 0.8) against all earlier data |
| Evidence | `veri_seti/`, `sonuclar/v1_*_manifest.json`, `sonuclar/v3_veri/debian_ozet.json`, `sonuclar/v3_veri_tr6/` |

## 6. Evaluation that admits its own leaks

- Deterministic, licence-clean Turkish/English suite (`degerlendirme/`), two runs byte-identical.
- Belebele (CC BY-SA 4.0) added in v0.3. We checked contamination: 327 of 465 English passages (70%) appear verbatim in our training text, because FLORES draws from en.wikibooks/wikinews/wikivoyage. The Turkish side is translated, so it is clean. `degerlendirme/maddeler_v03/manifest.json`.
- Current small models sit at chance on Belebele (0.26), as expected for 24M parameters with a 256-token context.
