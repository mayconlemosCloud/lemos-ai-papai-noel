"""Abre o app-server, lê a cota e abre uma conversa. NÃO gasta turno."""
import sys, asyncio, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor")); sys.stdout.reconfigure(encoding="utf-8")
import codex
async def main():
    c = codex.Codex(); t = time.perf_counter()
    def m(n):
        nonlocal t; print(f"{n}: {time.perf_counter()-t:.2f}s"); t = time.perf_counter()
    await c.iniciar(); m("abrir app-server")
    print(await c.cota()); m("cota (1a)"); print({k: (v or {}).get("usedPercent") for k, v in c.janelas.items()}, "janelas(min)", {k: (v or {}).get("windowDurationMins") for k, v in c.janelas.items()})
    print(await c.cota(0)); m("cota (repetida)"); print(await c.cota()); m("cota (cache)")
    r = await c.nova_conversa("Você é o Papai Noel."); m("abrir conversa")
    r = await c.pedir("mcpServerStatus/list", {}); print("mcp:", [x.get("name") for x in r.get("data", [])])
    await c.fechar(); m("fechar")
asyncio.run(main())
