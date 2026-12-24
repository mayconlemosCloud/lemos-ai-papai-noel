"""Voz do Noel: Kokoro pm_santa, 0.88, pt-br (igual à versão anterior) + visemas.

O modelo original não informa a duração de cada fonema, mas calcula essa duração
por dentro. Uma cópia do arquivo em motor/lib recebe só a declaração de mais uma
saída (alguns bytes no fim, pela regra de mesclagem do protobuf). Os pesos são os
mesmos e o áudio sai idêntico; o teste motor_voz.py confere amostra por amostra.
"""
import gc
import hashlib
import io
import os
import re
import sys
import threading
import wave
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
VOZ = RAIZ / "voz"
LIB = AQUI / "lib"
CACHE = AQUI / "cache"
SAIDA_DURACAO = "/encoder/Clip_output_0"
VOZ_NOME, VELOCIDADE, IDIOMA = "pm_santa", 0.88, "pt-br"

_HO = re.compile(r"(?i)\b(?:h[oóô]+[\s,.!?-]*){2,}")
_EMOJI = re.compile(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F*_#`]")


def limpar(texto):
    texto = _EMOJI.sub("", _HO.sub("", texto))
    return re.sub(r"\s+", " ", texto).strip()


# ---------------------------------------------------------------- modelo
def _varint(n):
    b = bytearray()
    while n > 127:
        b.append(n & 127 | 128)
        n >>= 7
    b.append(n)
    return bytes(b)


def modelo_com_duracao():
    """Copia o modelo acrescentando a saída de duração. Feito uma única vez."""
    origem = VOZ / "kokoro-v1.0.onnx"
    destino = LIB / "kokoro-duracao.onnx"
    nome = SAIDA_DURACAO.encode()
    info = b"\x0a" + _varint(len(nome)) + nome          # ValueInfoProto.name
    grafo = b"\x62" + _varint(len(info)) + info          # GraphProto.output
    extra = b"\x3a" + _varint(len(grafo)) + grafo        # ModelProto.graph
    certo = origem.stat().st_size + len(extra)
    if not destino.exists() or destino.stat().st_size != certo:
        LIB.mkdir(exist_ok=True)
        tmp = destino.with_suffix(".tmp")
        with open(origem, "rb") as a, open(tmp, "wb") as b:
            while bloco := a.read(1 << 22):
                b.write(bloco)
            b.write(extra)
        tmp.replace(destino)
    return destino


# --------------------------------------------------------------- visemas
_MAPA = {}
for _v, _fs in {
    "A": "aɐɑæʌ", "E": "eɛɜəɘ", "I": "iɪjy", "O": "oɔɒ", "U": "uʊwɯ",
    "M": "mbp", "F": "fv", "L": "lɫʎnɲɾrɹtdθð", "S": "szʃʒʧʤç",
}.items():
    for _f in _fs:
        _MAPA[_f] = _v
# k, g, h, x etc. não têm forma própria nos lábios: seguem a vogal vizinha.
_PESO = {"A": 1.0, "E": .8, "I": .65, "O": .9, "U": .75, "M": 1.0, "F": .85, "L": .5, "S": .55}
_VOGAIS = "AEIOU"
_PAUSA = set(" .,!?;:—…\"“”()")


def visemas(tempos, audio, sr):
    """tempos: [(fonema, inicio, fim)] -> [[t, codigo, peso]] do contrato."""
    dur = len(audio) / sr
    ref = max(.02, float(np.percentile(np.abs(audio), 97))) if len(audio) else 1.
    saida = [[0.0, "sil", 0.0]]
    tonica = False
    for f, a, b in tempos:
        if f in "ˈˌ":
            tonica = f == "ˈ"
            continue
        v = "sil" if f in _PAUSA else _MAPA.get(f)
        if v is None or b <= a:
            continue
        trecho = audio[int(a * sr):max(int(a * sr) + 1, int(b * sr))]
        forca = min(1., float(np.sqrt(np.mean(trecho ** 2))) / ref * 1.6) if len(trecho) else 0.
        if v == "sil":
            if b - a < .06:       # espaço entre palavras não fecha a boca
                continue
            peso = 0.
        else:
            peso = _PESO[v]
            if v in _VOGAIS:
                peso *= (.55 + .45 * forca) * (1. if tonica else .85)
                tonica = False
        a = max(0., a - .035)     # os lábios chegam um pouco antes do som
        if saida[-1][1] == v and v != "sil":
            saida[-1][2] = max(saida[-1][2], round(peso, 2))
            continue
        if a - saida[-1][0] < .03 and saida[-1][1] not in ("M", "F", "sil") and v not in ("M", "F"):
            if peso <= saida[-1][2]:
                continue
            saida.pop()
        saida.append([round(max(a, saida[-1][0] + .001 if saida else 0), 3), v, round(peso, 2)])
    if saida[-1][1] != "sil":
        saida.append([round(max(saida[-1][0] + .02, dur - .04), 3), "sil", 0.])
    return saida


def visemas_por_energia(audio, sr):
    """Para áudio sem fonemas (a risada): abre a boca conforme a energia."""
    n = int(sr * .06)
    q = np.pad(audio, (0, -len(audio) % n)).reshape(-1, n)
    e = np.sqrt((q ** 2).mean(1))
    e = np.clip(e / max(.02, float(np.percentile(e, 92))), 0, 1)
    saida, ant = [], None
    for i, x in enumerate(e):
        v = "sil" if x < .12 else "A" if x > .55 else "O"
        p = 0. if v == "sil" else round(float(x), 2)
        if ant is None or v != ant[1] or abs(p - ant[2]) > .15:
            ant = [round(i * .06, 3), v, p]
            saida.append(ant)
    if saida[-1][1] != "sil":
        saida.append([round(len(audio) / sr, 3), "sil", 0.])
    return saida


# --------------------------------------------------------------- síntese
def ler_wav(caminho):
    with wave.open(str(caminho)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("f4") / 32768, w.getframerate()


def para_wav(audio, sr):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, sr, 0, "NONE", ""))
        w.writeframes((np.clip(audio, -1, 1) * 32000).astype("<i2").tobytes())
    return buf.getvalue()


def preparar_gpu():
    """DLLs de CUDA (pacotes pip) e o onnxruntime-gpu próprio em motor/lib/gpu.
    Precisa rodar antes de qualquer `import onnxruntime`."""
    gpu = LIB / "gpu"
    nv = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    for d in (nv / "cublas/bin", nv / "cudnn/bin", gpu / "nvidia/cufft/bin", gpu / "nvidia/cuda_runtime/bin"):
        if d.exists() and str(d) not in os.environ["PATH"]:
            os.add_dll_directory(str(d))
            os.environ["PATH"] = f"{d};{os.environ['PATH']}"
    if (gpu / "onnxruntime").exists() and "onnxruntime" not in sys.modules and str(gpu) not in sys.path:
        sys.path.insert(0, str(gpu))


class Voz:
    def __init__(self, threads=4, onde=None):
        """onde: None tenta CUDA e cai para CPU; 'cpu' ou 'cuda' força."""
        self.threads, self.querer, self.onde = threads, onde, None
        self._k = None
        self._trava = threading.Lock()

    def carregar(self):
        with self._trava:
            if self._k is not None:
                return
            santa = str(VOZ / "santa")
            if santa not in sys.path:
                sys.path.append(santa)     # depois dos pacotes do Python principal
            import onnxruntime as rt
            from kokoro_onnx import Kokoro
            sess = None
            for onde, caminho in ((o, c) for o in ("cuda", "cpu") for c in (modelo_com_duracao, lambda: VOZ / "kokoro-v1.0.onnx")):
                if self.querer not in (None, onde) or onde == "cuda" and "CUDAExecutionProvider" not in rt.get_available_providers():
                    continue
                op = rt.SessionOptions()
                op.log_severity_level = 3
                op.intra_op_num_threads = self.threads
                op.add_session_config_entry("session.intra_op.allow_spinning", "0")
                prov = ["CPUExecutionProvider"]
                if onde == "cuda":
                    prov.insert(0, ("CUDAExecutionProvider", {"arena_extend_strategy": "kSameAsRequested",
                                                              "cudnn_conv_algo_search": "HEURISTIC", "gpu_mem_limit": 1 << 30}))
                try:
                    sess = rt.InferenceSession(str(caminho()), op, providers=prov)
                    if onde == "cuda" and sess.get_providers()[0] != "CUDAExecutionProvider":
                        sess = None
                        continue
                    self.onde = onde
                    break
                except Exception as e:
                    print(f"[voz] {onde}: {type(e).__name__}", flush=True)
            if sess is None:
                raise RuntimeError("Kokoro não carregou")
            k = Kokoro.from_session(sess, str(VOZ / "voices-v1.0.bin"))
            k.has_timings = len(sess.get_outputs()) > 1
            self._k = k

    def sintetizar(self, texto, voz=None, velocidade=None):
        """-> (audio float32, sr, visemas). Mesmo caminho de Kokoro.create."""
        self.carregar()
        estilo, vel = VOZ_NOME if voz is None else voz, velocidade or VELOCIDADE
        texto = limpar(texto) or "Feliz Natal!"
        with self._trava:
            k = self._k
            voz_, _, lotes = k._prepare(texto, estilo, vel, IDIOMA, False, .25, .1)
            try:
                audio, tempos = k._create_batches(lotes, voz_, vel, True)
            except Exception as e:
                if self.onde != "cuda" or self.querer:
                    raise
                # Placa de vídeo cheia (palco 3D): continua na CPU em vez de emudecer.
                print("[voz] CUDA falhou, passando para a CPU:", type(e).__name__, flush=True)
                self.querer, self._k = "cpu", None
                audio = None
        if audio is None:
            k = None
            gc.collect()                       # solta a memória da placa antes de carregar na CPU
            return Voz.sintetizar(self, texto, voz, velocidade)
        sr = 24000
        if tempos:
            vis = visemas([(t.phoneme, t.start, t.end) for t in tempos], audio, sr)
        else:
            vis = visemas_por_energia(audio, sr)
        return audio, sr, vis


def chave(texto):
    return hashlib.sha1(f"{VOZ_NOME}|{VELOCIDADE}|{IDIOMA}|v3|{limpar(texto)}".encode()).hexdigest()[:20]
