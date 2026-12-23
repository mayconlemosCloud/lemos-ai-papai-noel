"""Diário da sessão: um arquivo por abertura em noel3d/logs, uma linha JSON por acontecimento.

Fica só neste computador (fora do git). Guarda textos ouvidos e falados, nunca áudio ou imagem.
Ler com: python testes/resumo_log.py
"""
import ctypes
import json
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "logs"
GUARDAR = 40                       # sessões mais antigas que isso são apagadas
_trava = threading.Lock()
_arq = None
_t0 = time.time()
caminho = None


def abrir(**dados):
    global _arq, caminho
    PASTA.mkdir(exist_ok=True)
    for velho in sorted(PASTA.glob("sessao-*.jsonl"))[:-(GUARDAR - 1)]:
        velho.unlink(missing_ok=True)
    caminho = PASTA / f"sessao-{datetime.now():%Y-%m-%d_%H-%M-%S}.jsonl"
    _arq = open(caminho, "a", encoding="utf-8", buffering=1)
    reg("motor", "sessao_abriu", **dados)
    sys.stdout, sys.stderr = _Copia(sys.stdout, "saida"), _Copia(sys.stderr, "erro_python")


def reg(quem, evento, quando=None, /, **dados):
    """quando = segundos desde 1970 (o palco manda o dele); sem ele, agora."""
    if _arq is None:
        return
    q = quando or time.time()
    linha = {"h": datetime.fromtimestamp(q).strftime("%H:%M:%S.%f")[:-3], "s": round(q - _t0, 2), "de": quem, "e": evento} | {k: v for k, v in dados.items() if k not in ("h", "s", "de", "e")}
    try:
        with _trava:
            _arq.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
    except (OSError, ValueError):
        pass                       # disco cheio ou fechando: o show continua


class _Copia:
    """Tudo o que já ia para motor.log vai também para o diário."""

    def __init__(self, saida, evento):
        self.saida, self.evento, self.resto = saida, evento, ""

    def write(self, s):
        if self.saida:
            self.saida.write(s)
        self.resto += s
        *linhas, self.resto = self.resto.split("\n")
        for x in linhas:
            if x.strip():
                reg("motor", self.evento, texto=x[:600])
        return len(s)

    def flush(self):
        if self.saida:
            self.saida.flush()

    def __getattr__(self, n):
        return getattr(self.saida, n)


# ---------------------------------------------------------------- computador
class _Mem(ctypes.Structure):
    _fields_ = [("tam", ctypes.c_ulong), ("uso", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                ("total", "livre", "pag_total", "pag_livre", "v_total", "v_livre", "v_ext")]


def _cpu():
    a, b, c = (ctypes.c_ulonglong() for _ in range(3))
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a), ctypes.byref(b), ctypes.byref(c))
    return a.value, b.value + c.value


def vigiar_computador(intervalo=5):
    """Memória, processador e placa de vídeo, numa thread que quase não gasta."""
    def laco():
        campos = "utilization.gpu,memory.used,temperature.gpu,clocks.gr,power.draw,clocks_event_reasons.sw_thermal_slowdown,clocks_event_reasons.sw_power_cap"
        try:
            p = subprocess.Popen(["nvidia-smi", "--query-gpu=" + campos, "--format=csv,noheader,nounits", "-l", str(intervalo)],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            p = None
        parado, total = _cpu()
        while True:
            linha = p.stdout.readline() if p else ""
            if not linha:
                p = None
                time.sleep(intervalo)
            m = _Mem()
            m.tam = ctypes.sizeof(m)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            i, t = _cpu()
            d = {"ram_livre_mb": m.livre >> 20, "cpu_pct": round(100 * (1 - (i - parado) / max(1, t - total)))}
            parado, total = i, t
            v = [x.strip() for x in linha.split(",")]
            if len(v) == 7:
                d.update(gpu_pct=v[0], vram_mb=v[1], gpu_graus=v[2], gpu_mhz=v[3], gpu_watts=v[4], freio_calor=v[5] == "Active", freio_energia=v[6] == "Active")
            reg("computador", "uso", **d)
    if sys.platform == "win32":
        threading.Thread(target=laco, daemon=True, name="computador").start()
