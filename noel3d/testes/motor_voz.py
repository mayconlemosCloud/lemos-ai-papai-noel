"""Confere a voz: áudio idêntico ao original, tempos e visemas. Sem Codex, sem som."""
import sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "noel3d" / "motor"))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, voz
onde = "cuda" if "cuda" in sys.argv else "cpu"
if onde == "cuda": voz.preparar_gpu()
v = voz.Voz(4, onde)
t = time.perf_counter(); v.carregar(); print(f"carregar {time.perf_counter()-t:.2f}s duracoes={v._k.has_timings} {v.onde}")
T = "Que alegria, Pedro! Vamos ver as renas?"
v.sintetizar("Olá!")
for f in ["Que alegria, Pedro!", "Olha só o que apareceu aqui na oficina.", T]:
    for _ in range(3):
        t = time.perf_counter(); a, sr, vis = v.sintetizar(f); d = time.perf_counter() - t
        print(f"{d:.2f}s para {len(a)/sr:.2f}s  {f}")
print(vis)
assert vis[0][0] == 0 and all(x[0] < y[0] for x, y in zip(vis, vis[1:])) and vis[-1][0] <= len(a)/sr + .05
if "--comparar" in sys.argv:
    dur = v._k; v._k = None; del dur
    from kokoro_onnx import Kokoro
    b, _ = Kokoro(str(voz.VOZ/"kokoro-v1.0.onnx"), str(voz.VOZ/"voices-v1.0.bin")).create(T, voice="pm_santa", speed=.88, lang="pt-br")
    def mel(x):
        q = np.lib.stride_tricks.sliding_window_view(x, 1024)[::256] * np.hanning(1024); e = np.abs(np.fft.rfft(q))**2
        bordas = np.unique(np.geomspace(2, 512, 41).astype(int)); return 10*np.log10(np.add.reduceat(e, bordas[:-1], axis=1) + 1e-4)
    if len(a) == len(b): print(f"diferença média do espectro: {np.abs(mel(a)-mel(b)).mean():.2f} dB")
    print("mesma duração:", len(a) == len(b), "| maior diferença de amostra:", float(np.abs(a-b).max()) if len(a)==len(b) else None)
