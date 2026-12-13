# SPDX-License-Identifier: GPL-3.0-or-later
"""GPT-2 model.safetensors -> standart.py'nin beklediği ckpt.pt ({"model": state_dict}); paket gerekmez."""
import json, struct, sys, torch
kaynak, hedef = sys.argv[1], sys.argv[2]
b = open(kaynak, "rb").read(); n = struct.unpack("<Q", b[:8])[0]; bas = json.loads(b[8:8 + n]); veri = memoryview(b)[8 + n:]
sd = {}
for ad, m in bas.items():
    if ad == "__metadata__" or ad.endswith(".attn.bias") or ad.endswith(".attn.masked_bias"):
        continue
    assert m["dtype"] == "F32", m
    i, j = m["data_offsets"]
    sd[ad.removeprefix("transformer.")] = torch.frombuffer(bytearray(veri[i:j]), dtype=torch.float32).reshape(m["shape"]).clone()
torch.save({"model": sd}, hedef); print(len(sd), "tensör ->", hedef)
