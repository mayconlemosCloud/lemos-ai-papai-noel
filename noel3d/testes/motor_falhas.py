"""Cota no limite, cota sem resposta, IA fora do ar e Codex encerrado. Sem gastar turno."""
import asyncio
from motor_apoio import *
import servidor as sv, codex as cx
async def main():
    m = sv.Motor(microfone=False); r, url = await subir(m, 8791); real = m.codex.cota
    chamou = []
    async def ia_quebrada(*a):
        chamou.append(1); raise cx.ErroCodex("sem rede (teste)"); yield
    async with Palco(url, .1) as p:
        await p.mandar("iniciar"); await p.ouvindo(prazo=90)
        m.codex.turno = ia_quebrada
        async def caso(nome, cota, trecho, ia):
            print("--", nome); chamou.clear(); n = len(p.msgs)
            async def f(*a): return cota
            m.codex.cota = f; await p.mandar("texto", texto="quero ver as renas"); e = await p.ouvindo(n)
            assert trecho in e.get("texto", ""), e; assert bool(chamou) == ia; assert any(x["tipo"] == "fala" for x in p.msgs[n:])
        await caso("cota em 95%", ("limite", 95), "95%", False)
        await caso("cota desconhecida", ("desconhecida", None), "não consegui consultar", False)
        await caso("IA fora do ar", ("ok", 10), "não respondeu", True)
        print("-- processo do Codex encerrado"); m.codex.cota = real; g = m.codex.geracao; m.codex.p.kill(); await asyncio.sleep(1)
        print(await m.codex_cota()); await m.luna.preparar(); assert m.codex.geracao == g + 1 and m.luna.conversa
        async def erro(*a, **k): raise cx.ErroCodex("teste")
        m.codex.pedir = erro; assert await m.codex.cota(-1) == ("desconhecida", None)
    await r.cleanup(); print("OK; turnos reais:", m.codex.turnos)
asyncio.run(main())
