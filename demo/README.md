# Verify it yourself

A 7.4M-parameter model (4 layers, 256 dims, 128-token context, the v1 16k BPE) trained for 1,000 steps on a fixed slice of the published v1 data: the first 10,000,000 training tokens and 500,000 validation tokens of `veri_bpe16k` (`train.bin` 81cf87d0…, `val.bin` c2145c0c…).

```sh
git clone https://github.com/ooguz/ozgur-yz && cd ozgur-yz
sh demo/verify.sh
```

The script downloads the slice (20 MB, release `demo-mini`), checks its SHA-256, creates a virtualenv from the locked wheels, trains twice and prints:

- whether the two runs on your machine give the same weight digest (they should, on any platform: same code, data, seed and `threads` = 2);
- whether the digest equals our reference from an HP Z240 (Intel Xeon E3-1245 v6, x86_64 Linux, torch 2.14.1+cpu with MKL);
- the validation loss against the reference.

Different CPUs and BLAS libraries can change the last bits of floating-point sums, so a different digest on, say, Apple Silicon is expected; the loss should then still be close to the reference. That is the same rule the project uses for full models (bitwise on the reference platform, statistical elsewhere).

| Reference | Value |
|---|---|
| Weight digest (x86_64, Z240) | `d848e672da047c4cc8b28adf9e8d8434264d84924bb04613ed319db2f113ad3b` (two runs identical) |
| Final validation loss | 5.098635 |
| Time on the Z240 | ~20 min per run (shared with another training job) |
