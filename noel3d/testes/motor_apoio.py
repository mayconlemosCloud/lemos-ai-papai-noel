"""Palco falso para testes: fala com o motor pelo WebSocket como o palco 3D faria."""
import asyncio, json, sys, time
from pathlib import Path
import aiohttp
from aiohttp import web
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor")); sys.stdout.reconfigure(encoding="utf-8")
VIS = {"A", "E", "I", "O", "U", "M", "F", "L", "S", "sil"}

class Palco:
    def __init__(self, url, ritmo=1.0, baixar=True):
        self.url, self.ritmo, self.baixar, self.msgs, self.fila, self.novo = url, ritmo, baixar, [], asyncio.Queue(), asyncio.Event()
    async def __aenter__(self):
        self.s = aiohttp.ClientSession(); self.ws = await self.s.ws_connect(self.url.replace("http", "ws") + "/ws")
        self.t = [asyncio.create_task(self.ler()), asyncio.create_task(self.tocar())]; return self
    async def __aexit__(self, *a):
        for t in self.t: t.cancel()
        await self.ws.close(); await self.s.close()
    async def mandar(self, tipo, **k): await self.ws.send_json({"tipo": tipo, **k})
    async def ler(self):
        async for m in self.ws:
            d = json.loads(m.data); d["_t"] = time.perf_counter(); self.msgs.append(d)
            if d["tipo"] == "fala":
                assert all(v[1] in VIS and 0 <= v[2] <= 1 for v in d["visemas"]), d["visemas"]
                assert all(a[0] <= b[0] for a, b in zip(d["visemas"], d["visemas"][1:]))
                self.fila.put_nowait(d); print(f"   NOEL [{d['emocao']}] {d['texto']}  {d['acoes'] or ''}")
            elif d["tipo"] == "ouvido": print("   CONVIDADO:", d["texto"])
            elif d["tipo"] == "estado": print("   estado:", d["valor"], d.get("texto", ""))
            self.novo.set()
    async def tocar(self):
        while True:
            d = await self.fila.get()
            if self.baixar:
                async with self.s.get(self.url + d["audio"]) as r: assert r.status == 200 and (await r.read())[:4] == b"RIFF"
            await self.mandar("fala_inicio", id=d["id"]); await asyncio.sleep(d["dur"] * self.ritmo); await self.mandar("fala_fim", id=d["id"])
    async def ate(self, teste, desde=0, prazo=60):
        fim = time.perf_counter() + prazo
        while True:
            for m in self.msgs[desde:]:
                if teste(m): return m
            self.novo.clear()
            await asyncio.wait_for(self.novo.wait(), fim - time.perf_counter())
    async def ouvindo(self, desde=0, prazo=60): return await self.ate(lambda m: m["tipo"] == "estado" and m["valor"] == "ouvindo", desde, prazo)

async def subir(motor, porta):
    r = web.AppRunner(motor.app(), shutdown_timeout=1); await r.setup(); await web.TCPSite(r, "127.0.0.1", porta).start()
    return r, f"http://127.0.0.1:{porta}"
