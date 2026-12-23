"""Escuta contínua: Silero VAD + Faster Whisper, com fim de fala inteligente.

A transcrição começa já na primeira pausa curta, em paralelo. Se a frase parece
completa, o turno fecha rápido; se parece interrompida ("eu quero um..."), espera
mais. Se a pessoa retoma, o rascunho é descartado. Nada de áudio vai para o disco.
"""
import queue
import re
import threading
import time
import unicodedata
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import voz
from registro import reg

QUADRO = 512                      # 32 ms a 16 kHz
RASCUNHO = 13                     # 0,42 s de pausa: começa a transcrever
FIM_COMPLETA = 25                 # 0,80 s: frase completa (0,61 s cortava quem ainda ia continuar)
FIM_CURTA = 25                    # 0,80 s: resposta de uma ou duas palavras
FIM_INCOMPLETA = 50               # 1,60 s: criança pensando no meio da frase
MAXIMO = 620                      # ~20 s

DICA_CURTA = "Conversa com o Papai Noel sobre renas, trenó, presentes, luvas mágicas e gorro. Quer ver as renas? Sim!"
DICA = "Conversa com o Papai Noel sobre renas, trenó, presentes, luvas mágicas e gorro. Meu nome é Ana. Eu me chamo João. Quer ver as renas? Sim! Quero um PlayStation 5, PlayStation 4, Xbox, Nintendo Switch, bicicleta ou boneca."
DICA_ONDE = "O Papai Noel pergunta: onde você mora? Eu moro em Niterói. Moro em Copacabana, no Rio de Janeiro. São Gonçalo, Campinas, São Paulo, Belo Horizonte, Nova Iguaçu."
DICA_COR = "Conversa com o Papai Noel sobre luvas mágicas e gorro. De que cor você quer? Azul! Vermelho, verde, amarelo, rosa, roxo, laranja, branco, preto, dourado."

_FANTASMA = re.compile(r"amara\.org|legendas? (pela|por)|inscreva-se|obrigad[oa] por assistir|assista (ao|o) v[ií]deo|"
                       r"^\W*(m[úu]sica|aplausos|risos)\W*$|conversa com o papai noel sobre", re.I)
_SOLTAS = set("""e ou mas que de do da dos das um uma uns umas o a os as no na nos nas em com para pra pro por porque
eu ele ela meu minha seu sua quero queria gostaria quer eh ah hum tipo entao assim muito mais se quando chamo tambem
ser ter ver ir""".split())
_FRASES_ABERTAS = re.compile(r"(meu nome e|eu me chamo|eu quero|eu queria|eu gostaria( muito)?( de)?|eu tenho|eu acho|quero ganhar)$")


def simples(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall("[a-z0-9]+", s))


def incompleta(texto):
    s = simples(texto)
    if not s:
        return False
    if texto.rstrip().endswith(("...", "…", ",", "-")):
        return True
    p = s.split()
    return len(p) > 1 and p[-1] in _SOLTAS or bool(_FRASES_ABERTAS.search(s)) or p == ["eu"] or p == ["e"]


def valida(texto):
    return bool(re.search(r"[a-zà-ÿ]", texto, re.I)) and not _FANTASMA.search(texto)


# ----------------------------------------------------------- transcrição
class Transcritor:
    def __init__(self, forcar=None, modelo="small", threads=4):
        self.forcar, self.modelo, self.threads = forcar, modelo, threads
        self.m = None
        self.onde = None

    def carregar(self):
        if self.m is not None:
            return
        voz.preparar_gpu()
        from faster_whisper import WhisperModel
        opcoes = [("cuda", "int8_float16"), ("cpu", "int8")]
        for disp, tipo in [o for o in opcoes if self.forcar in (None, o[0])]:
            try:
                m = WhisperModel(self.modelo, device=disp, compute_type=tipo, cpu_threads=self.threads, local_files_only=True)
                self._usar(m, np.zeros(16000, "f4"))      # aquece e prova que as DLLs funcionam
                self.m, self.onde = m, disp
                return
            except Exception as e:
                print(f"[escuta] Whisper em {disp} falhou: {type(e).__name__}", flush=True)
        raise RuntimeError("Faster Whisper indisponível")

    @staticmethod
    def _usar(m, audio, dica=None):
        seg, _ = m.transcribe(audio, language="pt", beam_size=1, temperature=0, condition_on_previous_text=False,
                              without_timestamps=True, initial_prompt=dica or DICA)
        seg = list(seg)
        if any(audio[:1]) or seg:                          # o aquecimento, em silêncio, não entra no registro
            reg("escuta", "transcreveu", segundos_de_som=round(len(audio) / 16000, 2),
                trechos=[{"texto": s.text.strip()[:450], "certeza": round(float(np.exp(s.avg_logprob)), 2), "chance_de_nao_ser_voz": round(s.no_speech_prob, 2),
                          "usado": bool(s.no_speech_prob < .8 and s.avg_logprob > -1.2)} for s in seg])
        return " ".join(s.text.strip() for s in seg if s.no_speech_prob < .8 and s.avg_logprob > -1.2).strip()[:450]

    def __call__(self, audio, dica=None):
        self.carregar()
        pico = float(np.abs(audio).max())
        if pico > 1e-4:
            audio = audio * min(12., .5 / pico)            # voz baixa ou distante
        return self._usar(self.m, audio, dica) or self._usar(self.m, audio, DICA_CURTA)      # um "sim" curto às vezes só sai na segunda dica


# ------------------------------------------------------------- detector
class Detector:
    """Alimentado quadro a quadro. Devolve 'inicio', 'rascunho', 'retomou', 'fala' ou None."""

    def __init__(self):
        from faster_whisper.vad import get_vad_model
        self.s = get_vad_model().session
        self.musica = False                 # tocando música: só vale voz bem acima dela
        self.niveis = deque(maxlen=300)     # ~10 s do ambiente (música inclusive)
        self.zerar()

    def zerar(self):
        self.h = np.zeros((1, 1, 128), "f4")
        self.c = np.zeros((1, 1, 128), "f4")
        self.ant = np.zeros(64, "f4")
        self.pre = deque(maxlen=14)
        self.quadros = []
        self.ativos = self.pausa = self.voz = 0
        self.forca = []

    @property
    def fundo(self):
        return float(np.percentile(self.niveis, 55)) if len(self.niveis) > 30 else 0.

    def alimentar(self, q):
        prob, self.h, self.c = self.s.run(None, {"input": np.r_[self.ant, q][None, :].astype("f4"), "h": self.h, "c": self.c})
        self.prob = float(np.asarray(prob).ravel()[0])
        self.ant = q[-64:].copy()
        self.nivel = n = float(np.sqrt(np.mean(q ** 2)))
        fundo = self.fundo
        if not self.quadros:
            falando = self.prob > (.75 if self.musica else .6) and n > max(.0008, fundo * (2.2 if self.musica else 1.5))
            self.pre.append(q)
            self.ativos = self.ativos + 1 if falando else 0
            if self.ativos < 3:
                self.niveis.append(n)
                return None
            self.quadros = list(self.pre)
            self.voz, self.pausa, self.forca = 3, 0, [n]
            return "inicio"
        falando = self.prob > .38 and n > max(.0006, fundo * 1.15)
        self.quadros.append(q)
        if falando:
            retomou = self.pausa >= RASCUNHO
            self.pausa = 0
            self.voz += 1
            self.forca.append(n)
            return "fala" if len(self.quadros) >= MAXIMO else "retomou" if retomou else None
        self.pausa += 1
        return "rascunho" if self.pausa == RASCUNHO else None

    def audio(self):
        return np.concatenate(self.quadros[:len(self.quadros) - max(0, self.pausa - 7)])

    def descartar_como_fundo(self):
        """Era música ou conversa ao longe: passa a fazer parte do nível ambiente."""
        self.niveis.extend(self.forca[-60:])


class Escuta(threading.Thread):
    """avisar(tipo, dados) é chamado da thread: nivel, inicio, fala, nada."""

    def __init__(self, transcrever, avisar, fonte=None):
        super().__init__(daemon=True, name="escuta")
        self.transcrever, self.avisar = transcrever, avisar
        self.fonte = fonte                    # testes: callable(fila); None = microfone
        self.dica = None                      # callable: o que a conversa espera ouvir agora
        self.fila = queue.Queue(maxsize=400)
        self.aberta = False
        self.perdidos = 0                     # quadros jogados fora por falta de tempo
        self.parar = threading.Event()
        self._ex = ThreadPoolExecutor(1, "whisper")

    def com_musica(self, sim):
        if getattr(self, "det", None):
            self.det.musica = sim

    def abrir(self, sim):
        self.aberta = sim

    @property
    def ocupada(self):                        # alguém está no meio de uma fala
        return self.aberta and bool(getattr(self, "det", None) and self.det.quadros)

    def _por(self, dados):
        try:
            self.fila.put_nowait((time.perf_counter(), dados))
        except queue.Full:
            self.perdidos += 1

    def run(self):
        try:
            self.det = Detector()
            if self.fonte:
                self.fonte(self._por)
                self._laco()
                return
            import sounddevice as sd
            falhas = 0
            while not self.parar.is_set():
                try:
                    self.avisar("dispositivo", sd.query_devices(kind="input")["name"])
                    with sd.InputStream(samplerate=16000, channels=1, dtype="float32", blocksize=QUADRO,
                                        callback=lambda d, n, t, s: self._por(d[:, 0].copy())):
                        self.avisar("microfone", True)
                        falhas = 0
                        self._laco()
                except Exception as e:
                    falhas += 1
                    if falhas == 1:
                        self.avisar("microfone", False)
                        print("[escuta] microfone:", type(e).__name__, flush=True)
                    self.parar.wait(3)
        except Exception as e:
            self.avisar("erro", type(e).__name__)

    def _laco(self):
        d, fut, k = self.det, None, 0
        pico = prob = 0.
        aberta = False
        while not self.parar.is_set():
            try:
                t, q = self.fila.get(timeout=2)
            except queue.Empty:
                if self.fonte:
                    continue
                raise OSError("microfone parou de enviar")
            if not self.aberta:
                if aberta:
                    aberta = False
                    self.avisar("nivel", 0.)
                continue
            if not aberta:
                aberta = True
                d.zerar()
                fut = None
                while not self.fila.empty():        # descarta o que sobrou da voz do Noel
                    self.fila.get_nowait()
                continue
            ev = d.alimentar(q)
            k += 1
            pico, prob = max(pico, d.nivel), max(prob, d.prob)
            if k % 156 == 0:                         # ~5 s de microfone aberto
                self.avisar("ambiente", dict(nivel_max=round(pico, 5), fundo=round(d.fundo, 5), chance_de_voz=round(prob, 2), perdidos=self.perdidos))
                pico = prob = 0.
            if k % 3 == 0:
                self.avisar("nivel", round(min(1., d.nivel * 22), 3))
            if ev == "inicio":
                self.avisar("inicio", None)
                if getattr(self.transcrever, "onde", None) == "cuda":
                    self._ex.submit(self.transcrever, np.zeros(8000, "f4"))   # tira a placa do repouso
            if not d.quadros:
                continue
            if d.pausa == 0:
                t_voz = t
            if ev == "retomou":
                fut = None
            if ev in ("rascunho", "fala"):
                if d.voz < 5:                        # estalo, batida, tosse curta
                    d.zerar()
                    self.avisar("nada", "curto")
                    continue
                t_ras = time.perf_counter()
                fut = self._ex.submit(self._cronometrar, d.audio())
            if fut is None or not fut.done() or (d.pausa < FIM_COMPLETA and ev != "fala" and len(d.quadros) < MAXIMO):
                continue
            try:
                texto, gasto = fut.result()
            except Exception as e:
                self.avisar("erro", type(e).__name__)
                d.zerar()
                fut = None
                continue
            if valida(texto):
                curta = len(simples(texto).split()) <= 2
                espera = FIM_INCOMPLETA if incompleta(texto) else FIM_CURTA if curta else FIM_COMPLETA
                if d.pausa < espera and len(d.quadros) < MAXIMO:
                    continue
                agora = time.perf_counter()
                self.avisar("fala", dict(texto=texto, t_fim_voz=t_voz, t_pronto=agora,
                                         transcricao=round(gasto, 3), espera=round(d.pausa * .032, 3)))
            else:
                d.descartar_como_fundo()
                self.avisar("descartou", dict(texto=texto, quadros_de_voz=d.voz))
                self.avisar("nada", "ruido" if d.voz < 25 else "nao_entendi")
            d.zerar()
            fut = None

    def _cronometrar(self, audio):
        t = time.perf_counter()
        d = self.dica and self.dica()
        return (self.transcrever(audio, d) if d else self.transcrever(audio)), time.perf_counter() - t
