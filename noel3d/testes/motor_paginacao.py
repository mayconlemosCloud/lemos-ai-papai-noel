"""Mede a síntese depois de um tempo parado (o Windows tira o modelo da RAM?)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor")); import voz
v = voz.Voz(4); v.carregar(); v.sintetizar("Olá!")
def m(n, s="Luvas mágicas, excelente escolha!"):
    t = time.perf_counter(); a, sr, _ = v.sintetizar(s); print(f"{n}: {time.perf_counter()-t:.2f}s para {len(a)/sr:.2f}s", flush=True)
for _ in range(3): m("seguidas")
for p in (8, 20): time.sleep(p); m(f"apos {p}s parado"); m("  logo depois")
time.sleep(20); m("aquecimento curto", "Oi."); m("  frase depois do aquecimento")
