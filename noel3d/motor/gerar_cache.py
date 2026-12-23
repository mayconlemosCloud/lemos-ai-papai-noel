"""Gera de uma vez as falas fixas em cache/ (rode após mudar textos em cerebro.py)."""
import asyncio, sys
import cerebro as cb, servidor as sv
async def main():
    m = sv.Motor(simulado=True, microfone=False)
    ts = cb.ABERTURAS + cb.ESPERA + cb.FALHA + cb.REPETIR + cb.VOLTAS + cb.RECOLHER + [cb.TCHAU]
    ts += [s[0] for s in cb.SILENCIO] + [f[0] for _, fs, _ in cb.ROTEIRO for f in fs] + [f[0] for f in cb.SOLTAS]
    m._cache_do_disco(ts)
    for t in ts: await m.som(t, guardar=True)
    print(len(ts), "falas em cache")
asyncio.run(main())
