# ttsim: tt-train determinism scripts

Used for `makale/kanit/ttsim_tenstorrent_2026-11-25.md`. Written for one machine and not portable as they are: they expect
everything under `$HOME/odak/ttsim_deneme` (ttsim, tt-metal trees, a conda environment for the compiler, a simulator directory).
They are kept as the record of how the runs were made.

- `kos.sh AD ADIM BLOK BOYUT BAS DIZI BATCH TOHUM`: one training run (v0.82.0, Blackhole); prints hashes. `DROP`, `SURE`, `PIN` are optional.
  Note: it deletes and recreates the run directory `kosu/AD`.
- `kos_rc1.sh` (same arguments): v0.83.0-rc1; set `ARCH=bh` or `ARCH=wh`. Same note.
- `kars_govde.py A HA B HB`: compare tensor payloads of two state directories, skipping HA/HB header bytes (384 for v0.82.0, 448 for v0.83.0-rc1).
- `kars.py A B`: byte comparison of whole state files.
- `derleme_ortami.sh`: build environment (needs `HOME_GERCEK`); `ortam.sh`, `ortam_bh.sh`: run environment.
