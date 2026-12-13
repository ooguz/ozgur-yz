#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Bir modeli sürüm ekinden indirir, SHA-256'sını denetler ve uret.py ile kısa bir metin üretir.
# Kullanım (depo kökünden): sh araclar/dene.sh [v0|v1|v2-98m|v2-24m|v3] ["istem"]
#   Varsayılan model v2-24m. Gerekenler: curl, sha256sum (ya da shasum), torch kurulu bir python.
#   Python sırası: $PYTHON, .venv, demo/.venv, python3 (torch'u olan ilki).
#   İndirilenler $OZGUR_ONBELLEK altında (varsayılan ~/.cache/ozgur-yz). Depo gizliyken GH_TOKEN verilirse GitHub API'si kullanılır.
#   Ollama kuruluysa ve modelin GGUF'u varsa (v2) GGUF yolu için komutları da yazar.
set -eu
MODEL=${1:-v2-24m}; ISTEM=${2:-"Türkiye Cumhuriyeti'nin başkenti"}
DEPO=ooguz/ozgur-yz; ON=${OZGUR_ONBELLEK:-$HOME/.cache/ozgur-yz}
KOK=$(cd "$(dirname "$0")/.." && pwd)
case "$MODEL" in
  v0)     ET=v0;           DOSYA=ozgur-tr-v0.pt;       SHA=035eaf9ea710e73f7102bd2d07e3b54d0df16400f4dc95261669c97c99589a4e; CFG=config.json;                    BPE=;              TUR=sd;   GGUF= ;;
  v1)     ET=model-v1;     DOSYA=ozgur-v1.pt;          SHA=0ff6154444931c8d3f29191964bfb9cf895cd6cd2a659fa3f9cfce526601696a; CFG=config_v1.json;                 BPE=bpe16k_v1;     TUR=sd;   GGUF= ;;
  v2-98m) ET=model-v2;     DOSYA=v2_98m_1234__ckpt.pt; SHA=ba46d523d1ffeaafe82e9e5de714807f11c3918c83aeeee1c2b817b6085788fd; CFG=config_v2_98m.json;             BPE=bpe16k_v2;     TUR=ckpt; GGUF=98m-1234 ;;
  v2-24m) ET=model-v2;     DOSYA=v2_24m_1001__ckpt.pt; SHA=a99c693cbd213a48478bab1a0bdcfc0a08e36d93a9db1803b299d21d81db5b68; CFG=config_v2_es_24m.json;          BPE=bpe16k_v2;     TUR=ckpt; GGUF=24m-1001 ;;
  v3)     ET=v3-218m-1234; DOSYA=agirlik_son.pt;       SHA=eb3f91913aedffa72dc1d39b590d6a0cdf56bc0af53749f99350df136c31460b; CFG=egitim/v3/config_v3_218m.json; BPE=bpe16k_v3_tr6; TUR=ckpt; GGUF= ;;
  *) echo "bilinmeyen model: $MODEL (v0, v1, v2-98m, v2-24m, v3)" >&2; exit 2 ;;
esac

# --- python: torch'u olan ilk aday ---
PY=
for aday in "${PYTHON:-}" "$KOK/.venv/bin/python" "$KOK/demo/.venv/bin/python" python3; do
  [ -n "$aday" ] || continue
  if "$aday" -c "import torch" >/dev/null 2>&1; then PY=$aday; break; fi
done
if [ -z "$PY" ]; then
  cat >&2 <<'MESAJ'
torch kurulu bir python bulunamadı ($PYTHON, .venv, demo/.venv, python3 denendi). Kilitli paketlerle kurulum (depo kökünden):
  Linux x86_64:  python3.12 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements.lock \
                   --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
  macOS arm64:   python3.12 -m venv .venv && .venv/bin/pip install --require-hashes --no-deps -r requirements-macos-arm64.lock
(sh demo/verify.sh de demo/.venv'i aynı kilit dosyasıyla kurar.)
MESAJ
  exit 3
fi

ozet() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
hata() { rm -f "$3.yarim"; echo "$1: $2 (sürüm $ET, depo $DEPO). Elle: gh release download $ET -R $DEPO -p $2" >&2; exit 5; }
indir() {  # indir <etiket> <dosya> <hedef>
  if [ -n "${GH_TOKEN:-}" ]; then   # gizli depo: API'den ek kimliğini bul, octet-stream olarak indir
    j=$(curl -fsSL -H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json" \
        "https://api.github.com/repos/$DEPO/releases/tags/$1") || hata "sürüm bilgisi alınamadı (GH_TOKEN geçerli mi?)" "$2" "$3"
    id=$(printf '%s' "$j" | "$PY" -c "import json,sys; d=json.load(sys.stdin); print(next((a['id'] for a in d.get('assets', []) if a['name']==sys.argv[1]), ''))" "$2")
    [ -n "$id" ] || hata "ek sürümde bulunamadı" "$2" "$3"
    curl -fsSL --retry 4 -H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/octet-stream" -o "$3.yarim" \
      "https://api.github.com/repos/$DEPO/releases/assets/$id" || hata "indirilemedi" "$2" "$3"
  else
    curl -fsSL --retry 4 -o "$3.yarim" "https://github.com/$DEPO/releases/download/$1/$2" \
      || hata "indirilemedi (depo gizliyse GH_TOKEN verin)" "$2" "$3"
  fi
  mv "$3.yarim" "$3"
}

mkdir -p "$ON/$ET"; F="$ON/$ET/$DOSYA"
if [ ! -f "$F" ] || [ "$(ozet "$F")" != "$SHA" ]; then echo "indiriliyor: $ET/$DOSYA"; indir "$ET" "$DOSYA" "$F"; fi
[ "$(ozet "$F")" = "$SHA" ] || { echo "SHA-256 tutmuyor: $F (dosyayı silip yeniden deneyin)" >&2; exit 4; }
echo "SHA-256 tamam: $DOSYA $SHA"
CK=$F
if [ "$TUR" = sd ]; then  # v0/v1 sürüm dosyası doğrudan state_dict; uret.py {"model": ...} bekler
  CK="$ON/$ET/${DOSYA%.pt}.ckpt.pt"
  [ -f "$CK" ] || "$PY" -c "import torch,sys; torch.save({'model': torch.load(sys.argv[1], map_location='cpu')}, sys.argv[2])" "$F" "$CK"
fi
cd "$KOK"
echo "--- uret.py (birebir yol; açgözlü, tekrar cezası 1.1: aynı platformda her seferinde aynı çıktı) ---"
"$PY" uret.py --config "$CFG" --ckpt "$CK" ${BPE:+--bpe "$BPE"} --istem "$ISTEM" --uzunluk 60 --tekrar-cezasi 1.1

if [ -n "$GGUF" ]; then
  if command -v ollama >/dev/null 2>&1; then
    echo "--- Ollama (GGUF, yaklaşık yol; ön bölme farkı: araclar/README.md) ---"
    for g in "ozgur-v2-$GGUF-f32.gguf" "Modelfile.$GGUF"; do [ -f "$ON/$ET/$g" ] || { echo "indiriliyor: $ET/$g"; indir "$ET" "$g" "$ON/$ET/$g"; }; done
    echo "cd $ON/$ET && ollama create ozgur-v2-$GGUF -f Modelfile.$GGUF"
    echo "ollama run ozgur-v2-$GGUF \"$ISTEM\""
  else
    echo "(Ollama kurulu değil; GGUF yolu için araclar/README.md)"
  fi
fi
