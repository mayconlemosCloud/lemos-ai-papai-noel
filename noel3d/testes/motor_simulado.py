"""Protocolo completo no modo simulado, por texto. Sem cota, sem microfone, sem som."""
import asyncio, time, json
from motor_apoio import *
import servidor as sv
async def main():
    sv.SILENCIO_1, sv.SILENCIO_2, sv.SILENCIO_FIM, sv.SEM_NINGUEM = 3, 3, 3, 3
    m = sv.Motor(simulado=True, microfone=False); r, url = await subir(m, 8791)
    async with Palco(url, .15) as p:
        await p.mandar("iniciar"); await p.ouvindo(prazo=90)
        assert any(x["tipo"] == "fala" and x["emocao"] == "riso" for x in p.msgs)
        for t in ["Meu nome é Pedro", "quero ver as renas", "eu queria uma televisão", "quero um gorro verde", "faz qualquer coisa"]:
            n = len(p.msgs); await p.mandar("texto", texto=t); await p.ouvindo(n)
        assert m.nomes == ["Pedro"]
        ac = [a for x in p.msgs if x["tipo"] == "fala" for a in x["acoes"]]
        for a in ({"nome": "ir", "lugar": "renas"}, {"nome": "vestir", "peca": "gorro", "cor": "verde"}, {"nome": "espelho", "ligado": True}): assert a in ac, a
        assert any(a["nome"] == "presente" and a["item"] == "televisao" for a in ac)
        n = len(p.msgs); await p.mandar("gesto_convidado", qual="maos_para_cima"); await p.ouvindo(n)
        print("-- pausa no meio da fala"); n = len(p.msgs); await p.mandar("texto", texto="quero uma bicicleta"); await p.ate(lambda x: x["tipo"] == "fala", n); await p.mandar("pausar")
        await p.ate(lambda x: x.get("valor") == "pausado", n); n = len(p.msgs); await asyncio.sleep(2); assert not [x for x in p.msgs[n:] if x["tipo"] == "fala"]
        await p.mandar("iniciar"); await p.ouvindo(n)
        print("-- silêncio longo até ocioso"); n = len(p.msgs); await p.ate(lambda x: x.get("valor") == "ocioso", n, 60)
        fs = [x["texto"] for x in p.msgs[n:] if x["tipo"] == "fala"]; assert len(set(fs)) == len(fs)
        n = len(p.msgs); await m.ouviu("passa o arroz"); await asyncio.sleep(1); assert not [x for x in p.msgs[n:] if x["tipo"] in ("ouvido", "fala")]
        print("-- alguém chega"); await p.mandar("presenca", pessoas=0); await asyncio.sleep(4.5); n = len(p.msgs); await p.mandar("presenca", pessoas=2); await p.ouvindo(n)
        print("-- despedida"); n = len(p.msgs); await p.mandar("texto", texto="tchau papai noel"); await p.ate(lambda x: x.get("valor") == "ocioso", n)
        print("-- lixo na rede"); await p.ws.send_str("{ruim"); await p.ws.send_str("[1]"); await p.mandar("presenca", pessoas="x"); await p.mandar("fala_fim", id="nao-existe")
        async with p.s.get(url + "/saude") as x: print(json.dumps((await x.json())["medidas"][-3:]))
        for u, c in (("/audio/xx.wav", 404), ("/../motor/servidor.py", 404), ("/%2e%2e/motor/servidor.py", 404)):
            async with p.s.get(url + u) as x: assert x.status in (c, 403), (u, x.status)
        try: await p.s.ws_connect(url.replace("http", "ws") + "/ws", headers={"Origin": "http://mal.com"}); assert 0
        except aiohttp.WSServerHandshakeError as e: assert e.status == 403
    await r.cleanup(); print("OK")
asyncio.run(main())
