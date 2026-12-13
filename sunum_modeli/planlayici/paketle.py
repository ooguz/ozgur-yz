# SPDX-License-Identifier: GPL-3.0-or-later
"""Planlayıcı veri paketini deterministik tar.gz olarak kurar (sıralı adlar, sabit mtime/uid/gid, gzip mtime 0).

  python3 paketle.py --ad planlayici-veri-v2 --veri VERI --bpe-kodlu BPE --bpe-klasor bpe16k_v3_tr6 --benioku BENIOKU.md \
      [--ek veri/test_v1.jsonl=YOL ...] --cikti paket/ [--mtime 1796428800]
"""
import argparse, gzip, hashlib, io, os, tarfile


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--ad", required=True); a.add_argument("--veri", required=True); a.add_argument("--bpe-kodlu", required=True)
    a.add_argument("--bpe-klasor", required=True); a.add_argument("--benioku", required=True); a.add_argument("--cikti", required=True)
    a.add_argument("--ek", action="append", default=[], help="paketteki_yol=yerel_yol")
    a.add_argument("--mtime", type=int, default=1796428800)   # 2026-12-05 00:00 UTC
    g = a.parse_args()
    dosyalar = {"BENIOKU.md": g.benioku}
    for f in ("egitim.jsonl", "dogrulama.jsonl", "test.jsonl", "ozet.json"):
        dosyalar["veri/" + f] = os.path.join(g.veri, f)
    for f in sorted(os.listdir(g.bpe_kodlu)):
        dosyalar["bpe/" + f] = os.path.join(g.bpe_kodlu, f)
    for f in ("bpe.json", "merges.txt"):
        dosyalar["bpe16k_v3_tr6/" + f] = os.path.join(g.bpe_klasor, f)
    for e in g.ek:
        k, v = e.split("=", 1); dosyalar[k] = v
    klasorler = sorted({os.path.dirname(k) for k in dosyalar if "/" in k})
    os.makedirs(g.cikti, exist_ok=True)
    yol = os.path.join(g.cikti, g.ad + ".tar.gz")
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w", format=tarfile.GNU_FORMAT) as t:
        def bilgi(ad, tur, boy=0, kip=0o644):
            i = tarfile.TarInfo(ad); i.type = tur; i.size = boy; i.mode = kip; i.mtime = g.mtime
            i.uid = i.gid = 0; i.uname = i.gname = ""; return i
        t.addfile(bilgi(g.ad, tarfile.DIRTYPE, kip=0o755))
        girdiler = [(g.ad + "/" + k, None) for k in klasorler] + [(g.ad + "/" + k, v) for k, v in dosyalar.items()]
        for ad, kaynak in sorted(girdiler):
            if kaynak is None:
                t.addfile(bilgi(ad, tarfile.DIRTYPE, kip=0o755))
            else:
                veri = open(kaynak, "rb").read()
                t.addfile(bilgi(ad, tarfile.REGTYPE, len(veri)), io.BytesIO(veri))
    with open(yol, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="", compresslevel=9) as gz:
        gz.write(tampon.getvalue())
    h = hashlib.sha256(open(yol, "rb").read()).hexdigest()
    open(os.path.join(g.cikti, "SHA256SUMS"), "w").write(f"{h}  {g.ad}.tar.gz\n")
    print(yol, os.path.getsize(yol), h)


if __name__ == "__main__":
    main()
