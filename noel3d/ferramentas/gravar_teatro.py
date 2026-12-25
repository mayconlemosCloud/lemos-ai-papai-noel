"""Grava as falas das ceninhas (motor/teatro.py) em motor/cache, uma vez só. Som em FLAC: igual ao original, metade do tamanho.
Uso: python gravar_teatro.py [pasta com falas já gravadas]   (precisa do ffmpeg)"""
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
import graca                                                           # noqa: E402
import teatro                                                          # noqa: E402
import voz as vz                                                       # noqa: E402

prontas = Path(sys.argv[1]) if len(sys.argv) > 1 else None
voz, feitas, copiadas = vz.Voz(threads=4, onde="cpu"), 0, 0
for texto in dict.fromkeys(teatro.fixas() + graca.fixas()):
    k = vz.chave(texto)
    if vz.gravada(k):
        continue
    if prontas and (prontas / f"{k}.wav").exists():
        som, dados = (prontas / f"{k}.wav").read_bytes(), json.loads((prontas / f"{k}.json").read_text(encoding="utf-8"))
        assert dados["texto"] == texto
        copiadas += 1
    else:
        a, sr, boca = voz.sintetizar(texto)
        som, dados = vz.para_wav(a, sr), dict(texto=texto, dur=round(len(a) / sr, 3), visemas=boca)
        feitas += 1
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "-", "-compression_level", "8", "-fflags", "+bitexact", str(vz.CACHE / f"{k}.flac")], input=som, check=True)
    (vz.CACHE / f"{k}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
print("criadas:", feitas, "copiadas:", copiadas)
