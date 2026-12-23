"""python motor_bench_stt.py small cpu|cuda  -> tempo e erro por palavra em português."""
import sys, os, json, time, re, unicodedata, subprocess, ctypes, ctypes.wintypes as w
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "noel3d" / "motor")); sys.stdout.reconfigure(encoding="utf-8")
modelo, disp = sys.argv[1:3]; comp = sys.argv[3] if len(sys.argv) > 3 else "int8"
sp = Path(sys.executable).parent / "Lib/site-packages/nvidia"
if disp == "cuda":
    for p in ("cublas", "cudnn"):
        os.add_dll_directory(str(sp / p / "bin")); os.environ["PATH"] = str(sp / p / "bin") + ";" + os.environ["PATH"]
import voz
from faster_whisper import WhisperModel
def vram(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout)
def ram():
    class P(ctypes.Structure): _fields_ = [("cb", w.DWORD), ("pf", w.DWORD)] + [(n, ctypes.c_size_t) for n in "pico ws a b c d priv picopriv".split()]
    k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = w.HANDLE
    p = P(); p.cb = ctypes.sizeof(p); ctypes.windll.psapi.GetProcessMemoryInfo(w.HANDLE(k.GetCurrentProcess()), ctypes.byref(p), p.cb)
    return p.ws >> 20, p.pico >> 20, p.priv >> 20
v0 = vram(); t = time.perf_counter()
m = WhisperModel(modelo, device=disp, compute_type=comp, cpu_threads=4)
print(f"{modelo} {disp} {comp}: carregar {time.perf_counter()-t:.1f}s")
EXTRA = dict(initial_prompt="Conversa com o Papai Noel. Sim. Não. Quero ver as renas, o trenó, as luvas mágicas e o gorro.") if "--dica" in sys.argv else {}
def norm(s): return re.findall("[a-z0-9]+", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
def dist(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]
D = Path(__file__).parent / "motor_dados"; fr = json.loads((D / "frases.json").read_text(encoding="utf-8"))
for beam in ((1, 3) if disp == "cuda" else (1,)):
  for cond in ("limpo", "musica"):
    tempos, erros, tot, ruins = [], 0, 0, []
    for f in fr:
        a, _ = voz.ler_wav(D / f"{f['i']:02d}_{cond}.wav"); a = a[4000:int((f["fim_fala"] + .3) * 16000)]
        t = time.perf_counter()
        seg, _ = m.transcribe(a, language="pt", beam_size=beam, condition_on_previous_text=False, temperature=0, without_timestamps=True, **EXTRA)
        txt = " ".join(s.text.strip() for s in seg); tempos.append(time.perf_counter() - t)
        e = dist(norm(f["texto"]), norm(txt)); erros += e; tot += len(norm(f["texto"]))
        if e: ruins.append(f"{f['texto']} => {txt}")
    s = sorted(tempos[1:]); print(f" beam{beam} {cond:6}: mediana {s[len(s)//2]:.2f}s máx {s[-1]:.2f}s 1a {tempos[0]:.2f}s  WER {100*erros/tot:.0f}%")
    for r in ruins: print("    ", r)
print(f" VRAM +{vram()-v0} MB; RAM ws/pico/privada {ram()} MB")
