<!--
SPDX-FileCopyrightText: 2026 Özcan Oğuz
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Free AI Definition (Draft 0.2)

> **This is a draft and open for comment.** Please send views and objections by opening an issue in the repository. Version 1.0 will follow once the feedback has been worked in. The Turkish text ([TANIM.md](TANIM.md)) is authoritative; this is a translation.

*Version 0.2 (29 November 2026):* the cross-platform criterion changed from ±2σ to a 95% prediction interval, and the primary metric is now declared. Notes were added that statistical agreement is not source verification, and on proprietary maths libraries. *Version 0.1:* 8 October 2026.

An AI system is free if it gives its users the freedoms to run, study, change and share it, **and everything that makes those freedoms meaningful** (including the training data). This draft builds on the FSF's Free Software Definition. It uses the OSI's Open Source AI Definition (OSAID 1.0) only for comparison.

## Purpose and scope

In free software, what makes the user free is the source code, not the binary. In AI, model weights resemble a binary: they can be run, but on their own they cannot be studied or fundamentally changed. Publishing weights under a free licence is therefore not enough to make a system free.

This definition applies to:

- Language models and other machine learning models (image, audio, multimodal)
- Applications and services that contain these models
- Models derived by fine-tuning

The definition has a second role: the reproducible language model training run in the same project tests itself against these criteria.

## The four freedoms, for AI

The FSF's four freedoms are kept as they are. What changes is the precondition of each.

| Freedom | In free software | In free AI | Precondition |
|---|---|---|---|
| 0. Run | Run the program for any purpose | Run the model for any purpose, without use restrictions | Weights, inference code, tokenizer |
| 1. Study and change | Study the source code and change it as you wish | Study how the model was made, retrain it, change its data and architecture | Training data, data processing code, training code, configuration |
| 2. Share | Distribute copies | Redistribute the model and all its components | Licences that allow distributing every component |
| 3. Share modified versions | Distribute modified versions | Distribute fine-tuned or retrained models | Everything in 1 and 2 |

Three rules of interpretation complete this table:

1. **There are no use restrictions.** Licences with "ethical use" clauses (the RAIL family, the Llama licences) violate freedom 0. The way to prevent harm is law and public oversight, not licences. This is the same position the FSF takes for software.
2. **Studying is not looking at weights.** In free software, source code is "the preferred form for making modifications". For a model, that form is everything needed to produce it from scratch: data, code and recipe. A model that ships only weights is equivalent to a program that ships only a binary.
3. **Fine-tuning is not full modification.** Fine-tuning weights is possible. But removing a learned behaviour or a data-driven bias at its root cannot be done without the data. That is why freedom 1 requires access to the training data.

## The source of an AI system

For a system to count as free, all of the components below must be published under a free licence and be genuinely accessible. A single missing item in the "Required" column makes the system non-free.

| Component | Contents | Required | For which freedom |
|---|---|---|---|
| Training data | The pre-training, fine-tuning and preference (RLHF/DPO) data itself, not just a description | Yes | 1, 3 |
| Data processing code | Collection, filtering, deduplication, mixture ratios | Yes | 1, 3 |
| Tokenizer | Vocabulary, merge rules and the code that produced them | Yes | 0, 1 |
| Training code | Architecture, optimisation, distributed training scripts | Yes | 1, 3 |
| Training configuration | Hyperparameters, seeds, data order, environment definition | Yes | 1 |
| Weights | Final model and intermediate checkpoints | Final model yes, checkpoints recommended | 0, 2 |
| Inference code | Code sufficient to run the model | Yes | 0 |
| Evaluation | Tests, metrics and the code that runs them | Yes | 1 |
| Documentation | Model card, data card, known limitations | Yes | 1 |
| Training logs | Loss curves, hardware, duration, energy | Recommended | 1 |

**Why is data required?** Withholding the data and only describing it is like shipping "a document describing what the code does" instead of a program's source code. This draft does not accept that as sufficient.

**If the data itself cannot be distributed** (for example personal or medical data), the system is not free. This assumes no bad faith: in free software, too, a source file that cannot be distributed does not make a program free. There is no intermediate grade. A system is either free or it is not; even with open weights it is never called "partially free".

## Reproducibility

A free model must be reproducible by someone else from the published components; otherwise the "source" is not really the source. The draft requires bit-identical results on a declared reference platform: the same input must produce the same weights and the same output every time.

1. **Process reproducibility:** Training can be run end to end with the published data, code and configuration. There is no hidden step, manual fix or missing file.
2. **Bit-level equality on the reference platform (required):** The model card declares a reference platform. The declaration covers processor architecture, software environment and versions, thread count, the environment settings needed for bit-identity, and warm-up steps. Changing the thread count changes the summation order and therefore the weights. Lazy initialisation in libraries can also pick a different code path on the first call. On this platform, the same command produces weights with the same SHA-256 digest on every run.
3. **Statistical agreement on other platforms:** On a different architecture (for example ARM instead of x86), floating-point results diverge in the last digits. There, statistical agreement is required instead of bit-equality.
   - All metrics are computed on fixed validation subsets published with the model and identified by their hash.
   - The model card declares the primary metric: validation loss on these subsets. Other metrics are for information only.
   - The original model is trained on the reference platform with at least 5 different seeds. Their mean is x̄ and their sample standard deviation is s.
   - A run on another platform passes under two conditions. First, the primary metric must fall within the 95% prediction interval x̄ ± t(n−1; 0.975) · s · √(1 + 1/n); with 5 seeds this is about x̄ ± 3.04 s. Second, it must differ by at most 1% from the reference run with the same seed. The 1% bound is an engineering tolerance, not a statistical test.
   - If training the released model 5 times is impractical, the seed and cross-platform checks may be done on a proxy model declared in the model card. The proxy is trained with the same code, data and settings, and differs from the released model only in size and training length.
   - Where possible, the released model is also retrained once on a second platform with the same seed and must stay within 1%.

**Why not ±2σ?** The previous draft used x̄ ± 2s. With 5 seeds both the mean and the deviation are estimated, so that interval is too narrow. It rejects about 14% of the reference platform's own sound runs, against a target of 5%. The prediction interval accounts for this uncertainty. Earlier, 3 seeds were required. In v0, 3 seeds were found to underestimate the deviation, and a seed-dependent validation subset inflated it about fourfold.

**Statistical agreement is not source verification.** This check shows that the recipe carries over to other hardware. It does not show that the published components are the model's real source. In the v0 experiments, three changes passed this check: removing 1% of documents, raising the learning rate by 10%, and adding 1,000 foreign lines to the data. Only the weight digest caught all three. Source verification rests solely on bit-level equality on the reference platform.

Bit-level equality is achieved as follows:

- All randomness derives from a single seed. Data shuffling and the train/validation split also depend on this seed or on a content hash.
- Deterministic algorithms are enforced (in PyTorch, `torch.use_deterministic_algorithms(True)`). Fused kernels and kernels using atomic additions are disabled.
- Thread count, batch size and precision (for example float32) are fixed. Changing them changes the summation order and therefore the result.
- The software environment is pinned with versions (container, Nix or Guix).
- The SHA-256 digest of every data file and every checkpoint is published.
- There is a single verification script that runs training twice and compares the digests.

**Same input, same output at inference:** On the reference platform, the model must produce the same text for the same prompt every time. Decoding is therefore greedy, or sampling uses a fixed seed. Batch size is also fixed, because the same prompt can give a different result in a batch of a different size.

## Licences and toolchain

Each component is published under a licence suited to its type that respects the four freedoms. "Non-commercial" (NC), "no-derivatives" (ND) and use-restricted licences are not accepted.

| Component | Accepted examples | Rejected examples |
|---|---|---|
| Code | GPLv3, AGPLv3, LGPL, Apache-2.0, Expat (MIT) | SSPL, BSL, "source available" licences |
| Data | CC0, CC BY, CC BY-SA, ODbL, public domain | CC BY-NC, CC BY-ND, data restricted by terms of use |
| Weights | GPLv3, Apache-2.0, CC BY-SA, CC0 | OpenRAIL, Llama licence, Gemma terms |

**Personal data:** Whatever KVKK, the GDPR and other applicable law allow applies. If the law does not allow the data to be redistributed, that data is not used for training, because data that cannot be distributed makes the system non-free.

**Synthetic data:** Data produced by another model is accepted only if that model's output terms allow publishing it under one of the free licences above. Terms that forbid or restrict using outputs to train other models are not accepted.

**Copyleft is recommended, not required.** As in free software, both non-copyleft and copyleft licences are free. But because fine-tuned derivatives of models are easily made proprietary, a project may prefer a copyleft licence for its own model.

**Toolchain:** Training and inference must be possible over at least one fully free software path (for example on CPU or with AMD ROCm). Proprietary tools such as CUDA or Apple Metal may be used for acceleration, but cannot be the system's only path. This is the counterpart of the "system library" exception in the GPL. A CPU build linked against a proprietary maths library (for example Intel oneMKL) does not count as a fully free stack.

**Remote services:** If a model is offered only behind an API, the user has none of the freedoms. Following the logic of the AGPL, users of a free model offered as a service must be able to access its components.

## Difference from the OSI Open Source AI Definition

The fundamental difference is the training data. [OSAID 1.0](https://opensource.org/ai/open-source-ai-definition) (28 October 2024) asks only for "data information", not the data itself; this draft asks for the data itself. On other points the two definitions largely overlap.

| Topic | OSAID 1.0 | This draft |
|---|---|---|
| Four freedoms | Use, study, modify, share | The same (with FSF numbering) |
| Training data | A detailed description suffices; a list of public and paid third-party data is required | The data itself must be published under a free licence |
| Non-shareable data | Accepted if described | Makes the system non-free |
| Paid data | Accepted if source and price are stated | Not accepted if it cannot be redistributed |
| Code | Complete source code for training and running | The same, plus a fully free toolchain path |
| Parameters | Weights; checkpoints and optimiser state given as examples | Final weights required, checkpoints recommended |
| Reproducibility | Ability to build a "substantially equivalent system" | Bit-level equality required on the reference platform; 95% prediction interval and 1% elsewhere |
| Copyleft | Licence may allow it, not required | The same; may be preferred for the project's model |

**What we adopt:** OSAID's component list (data information, code, parameters) and its principle that the definition "applies to components individually" are kept in this draft. OSAID's data description requirements are also a good template for a data card.

**Why we diverge:** Building a "substantially equivalent" system from a data description means, in practice, collecting the same data again, which is impossible for most users. That brings back the "you may run it but not reproduce it" relationship that free software rejects.

## Checklist for a model

A model that wants to count as free under this definition must meet every item below before release.

- [ ] All training data is CC0, CC BY, CC BY-SA, ODbL or public domain, and every source's licence is stated in the data card. If there is synthetic data, the generating model and its output terms are stated too.
- [ ] The data is published at a permanent address with file digests.
- [ ] Data processing, tokenizer, training, inference and evaluation code is in the repository under a free licence.
- [ ] The software environment is pinned (container, Nix or Guix).
- [ ] Seeds, hyperparameters and data order are recorded in the configuration.
- [ ] Training has been run at least once on a fully free stack (CPU or ROCm).
- [ ] An independent retraining gave the same weight digest on the reference platform.
- [ ] Weights and intermediate checkpoints are published under a free licence.
- [ ] The model card and data card are written (including limitations, hardware, duration and energy).

## Open questions

- **Alignment:** The FSF's current position on this subject and Debian's discussions on machine learning models have not yet been compared in detail; the next draft will address them.

## Sources

- [The Free Software Definition](https://www.gnu.org/philosophy/free-sw.html), Free Software Foundation
- [The Open Source AI Definition 1.0](https://opensource.org/ai/open-source-ai-definition), Open Source Initiative
