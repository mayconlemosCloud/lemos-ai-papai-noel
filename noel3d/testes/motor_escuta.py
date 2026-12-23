"""Escuta ponta a ponta em tempo real com WAV sintético no lugar do microfone.
   python motor_escuta.py [cpu|cuda]   Sem IA, sem cota, sem som."""
import asyncio, json, threading, time, numpy as np
from motor_apoio import *
import escuta as es, voz
D = Path(__file__).parent / "motor_dados"; fr = json.loads((D / "frases.json").read_text(encoding="utf-8"))
W = lambda n: voz.ler_wav(D / n)[0]
Z = lambda s: np.random.default_rng(0).normal(0, .001, int(s * 16000)).astype("f4")
def falas(cond, i):                       # só a voz + 0,3 s
    a = W(f"{i:02d}_{cond}.wav"); return a[8000:int((fr[i]["fim_fala"]) * 16000)]
tr = es.Transcritor(sys.argv[1] if len(sys.argv) > 1 else None); t = time.perf_counter(); tr.carregar(); print(f"whisper {tr.onde} {time.perf_counter()-t:.1f}s")
def rodar(audio):
    evs, fim = [], threading.Event()
    def fonte(por):
        def f():
            t0 = time.perf_counter()
            for k in range(0, len(audio) - 512, 512):
                por(audio[k:k + 512]); d = t0 + (k + 512) / 16000 - time.perf_counter()
                if d > 0: time.sleep(d)
            fim.set()
        threading.Thread(target=f, daemon=True).start()
    e = es.Escuta(tr, lambda a, b: evs.append((time.perf_counter(), a, b)), fonte); e.abrir(True)
    e.start(); fim.wait(); time.sleep(.3); e.parar.set(); e.join(3); return evs
# e.fila.queue descarta o 1o quadro ao abrir; por isso sempre há silêncio no início
def teste(nome, audio, esperado=None):
    ev = rodar(audio); fs = [b for _, a, b in ev if a == "fala"]; nd = [b for _, a, b in ev if a == "nada"]
    print(f"\n{nome}: {len(fs)} fala(s), descartes {nd}")
    for f in fs: print(f"   '{f['texto']}' espera {f['espera']}s transcrição {f['transcricao']}s fim->texto {f['t_pronto']-f['t_fim_voz']:.2f}s")
    if esperado is not None and len(fs) != esperado: print("   ### ESPERADO", esperado); ruim.append(nome)
ruim = []
for c in ("limpo", "musica"):
    mus = W("musica.wav")
    pecas = [Z(1.)]
    for i in (0, 1, 3, 7, 9): pecas += [falas("limpo", i), Z(2.2)]
    a = np.concatenate(pecas)
    if c == "musica": a = a + np.resize(mus, len(a)) * .5
    teste("cinco falas, " + c, a, 5)
eu, resto = falas("limpo", 4)[:0], None
v = voz.Voz(4); v.carregar(); k = v._k
def f16(s):
    a, _ = k.create(s, voice="pf_dora", speed=1., lang="pt-br"); x = np.linspace(0, len(a) - 1, len(a) * 2 // 3); return (np.interp(x, np.arange(len(a)), a) * .4).astype("f4")
teste("criança pausa 1,1 s no meio", np.concatenate([Z(1), f16("Eu quero ganhar uma"), Z(1.1), f16("bicicleta azul."), Z(2.2)]), 1)
teste("nome após pausa 1,1 s", np.concatenate([Z(1), f16("Meu nome é"), Z(1.1), f16("Pedro."), Z(2.2)]), 1)
teste("só música instrumental", np.concatenate([Z(.5), W("musica.wav")[:16000 * 10]]), 0)
teste("silêncio e batidas", np.concatenate([Z(1)] + [np.concatenate([Z(.02) * 200, Z(1)]) for _ in range(4)]), 0)
print("\nFALHAS:", ruim or "nenhuma")
