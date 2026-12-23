"""Turnos REAIS do Luna pelo motor (gasta cota!). Texto no lugar da fala; palco falso em tempo real.
   python motor_luna.py "fala 1" "fala 2" ...   (@silencio e @maos também valem)"""
import asyncio
from motor_apoio import *
import servidor as sv
async def main():
    m = sv.Motor(microfone=False); r, url = await subir(m, 8791)
    async with Palco(url, 1.) as p:
        await p.mandar("iniciar"); await p.ouvindo(prazo=90)
        for t in sys.argv[1:]:
            n = len(p.msgs)
            if t == "@silencio": m.silencios = 1; m.responder({"evento": "silencio", "segundos": 14})
            elif t == "@maos": await p.mandar("gesto_convidado", qual="maos_para_cima")
            else: await p.mandar("texto", texto=t)
            await p.ate(lambda x: x["tipo"] == "estado" and x["valor"] in ("ouvindo", "ocioso"), n)
            print("   tokens:", {k: m.codex.uso.get(k) for k in ("inputTokens", "cachedInputTokens", "outputTokens", "reasoningOutputTokens")} if m.codex.uso else None, "itens:", m.codex.itens_estranhos)
        print("turnos reais:", m.codex.turnos, "| cota agora:", await m.codex.cota(-1), "| nomes:", m.nomes)
    await r.cleanup()
asyncio.run(main())
