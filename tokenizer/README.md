# Deterministik bayt düzeyi BPE tokenizer

`bpe.py` bayt düzeyi BPE eğitir, veriyi kodlar ve çözer. Sonuç tamamen deterministiktir: ön bölme sabit bir düzenli ifadeyle yapılır, eğitim örneklemi `crc32(satır) % orneklem == 0` ile seçilir, eşit sayılı çiftlerde bayt sırası belirleyicidir.

```sh
python tokenizer/bpe.py egit --girdi veri/train.bin --cikti bpe8k --sozluk 8192 --orneklem 16
python tokenizer/bpe.py kodla --bpe bpe8k --girdi veri --cikti veri_bpe
python egit.py --config config_bpe.json --veri veri_bpe --cikti kosu_bpe
python uret.py --config config_bpe.json --ckpt kosu_bpe/ckpt.pt --bpe bpe8k --istem "Türkiye"
```

- `bpe8k/merges.txt`: birleştirme listesi (satır başına `sol sağ` kimlik çifti). `bpe8k/bpe.json`: parametreler, girdi özeti ve `merges_sha256`.
- `veri_bpe/*.bin`: uint16 token dizileri. `egit.py`, `vocab_size` > 256 olduğunda veriyi uint16 olarak okur.
- 8192'lik sözlük seçildi, çünkü 16k sözlük 10,8M parametreli modelde gömme katmanını 6,3M parametreye çıkarır.
