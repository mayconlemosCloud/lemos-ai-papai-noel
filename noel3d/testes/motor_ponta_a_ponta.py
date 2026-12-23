"""Voz sintética -> VAD -> Whisper -> IA -> voz -> palco falso, em tempo real.
   python motor_ponta_a_ponta.py [--real] i j k   (índices de motor_dados/frases.json). --real gasta 1 turno por frase."""
import asyncio, threading, numpy as np
from motor_apoio import *
import servidor as sv, voz
D = Path(__file__).parent / "motor_dados"; fr = json.loads((D / "frases.json").read_text(encoding="utf-8"))
fila = []; mus = voz.ler_wav(D / "musica.wav")[0]; com_musica = "--musica" in sys.argv
def fonte(por):
    """Microfone falso: ambiente contínuo; toca a próxima frase quando houver."""
    def f():
        rng = np.random.default_rng(0); t0 = time.perf_counter(); k = 0; atual = np.zeros(0, "f4")
        while True:
            if fila and not len(atual): atual = fila.pop(0)
            q = rng.normal(0, .001, 512).astype("f4")
            if com_musica: j = k * 512 % (len(mus) - 512); q += mus[j:j + 512] * .5
            n = min(512, len(atual)); q[:n] += atual[:n]
            if n and n == len(atual): fim.append(time.perf_counter())
            atual = atual[n:]; por(q); k += 1; d = t0 + k * .032 - time.perf_counter()
            if d > 0: time.sleep(d)
    threading.Thread(target=f, daemon=True).start()
fim = []
async def main():
    m = sv.Motor(simulado="--real" not in sys.argv, fonte=fonte); r, url = await subir(m, 8791)
    async with Palco(url, 1.) as p:
        await p.mandar("iniciar"); await p.ouvindo(prazo=90)
        for i in [int(x) for x in sys.argv[1:] if x.isdigit()]:
            await asyncio.sleep(1); n = len(p.msgs); fim.clear()
            a = voz.ler_wav(D / f"{i:02d}_limpo.wav")[0][8000:int(fr[i]["fim_fala"] * 16000)]; fila.append(a)
            f = await p.ate(lambda x: x["tipo"] == "fala", n); print(f"   >>> fim do áudio até a fala chegar ao palco: {f['_t'] - fim[0]:.2f}s")
            await p.ate(lambda x: x["tipo"] == "estado" and x["valor"] in ("ouvindo", "ocioso"), n)
        print("turnos reais:", m.codex.turnos, "| cota:", m.codex._cota and m.codex._cota[0], "| VRAM:", __import__("subprocess").run(["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip())
    m.escuta.parar.set(); await r.cleanup()
asyncio.run(main())
