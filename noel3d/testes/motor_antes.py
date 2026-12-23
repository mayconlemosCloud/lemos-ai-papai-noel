"""Mede as etapas da versão ANTERIOR (dialogo.py), sem alterá-la. Gasta 1 turno real com --real."""
import os, sys, time, threading, json
from pathlib import Path
O = Path(__file__).resolve().parents[2]; os.chdir(O); sys.path.insert(0, str(O)); sys.path.insert(0, str(O / "noel3d/motor")); sys.stdout.reconfigure(encoding="utf-8")
import codex; os.environ["PATH"] = str(Path(codex.achar_codex()).parent) + ";" + os.environ["PATH"]
import dialogo, atalhos, santa, voz
a, _ = voz.ler_wav(Path(__file__).parent / "motor_dados/03_limpo.wav")
def m(n, f):
    t = time.perf_counter(); r = f(); print(f"{n}: {time.perf_counter()-t:.2f}s", flush=True); return r
print("fim de fala: 23 quadros fixos = 0.74s (constante no código)")
dialogo._warm(); m("transcrição (small CPU)", lambda: dialogo.c.transcribe(a)); m("transcrição (2a)", lambda: dialogo.c.transcribe(a))
u = m("cota (node + app-server novo)", atalhos.check); print("cota lida:", u)
txt = "Que alegria, Pedro! Você quer pilotar o trenó comigo ou cuidar das renas antes da grande viagem?"
if "--real" in sys.argv and u is not None and u < 95: txt = m("codex exec (inicialização + IA)", lambda: dialogo._answer("Oi Papai Noel, meu nome é Pedro.", threading.Event())); print(txt)
m("síntese da resposta inteira", lambda: santa.render(txt))
