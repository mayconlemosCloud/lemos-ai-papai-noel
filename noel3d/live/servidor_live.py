"""Motor da live: herda o motor da festa (voz, IA, registro) e troca a escuta por comentários e presentes escritos.

python servidor_live.py [--porta 8801] [--voz cpu|cuda] [--ia-por-minuto 1] [--simular normal]
Palco: http://127.0.0.1:8801/live   Painel: http://127.0.0.1:8801/painel
Nada aqui se conecta ao TikTok: por enquanto só o simulador e o painel mandam eventos (veja receber()).
"""
import argparse
import asyncio
import json
import os
import re
import sys
from collections import deque
from pathlib import Path

AQUI = Path(__file__).resolve().parent
os.environ.setdefault("NOEL_LOG_DIAS", "7")                  # comentários de desconhecidos: guarda pouco tempo
sys.path[:0] = [str(AQUI), str(AQUI.parent / "motor")]
from aiohttp import WSMsgType, web                                        # noqa: E402
import acoes                                                              # noqa: E402
import cerebro as cb                                                      # noqa: E402
import codex as cx                                                        # noqa: E402
import servidor as sv                                                     # noqa: E402
import voz as vz                                                          # noqa: E402
from registro import abrir as abrir_registro, conversa, falha, reg, vigiar_computador      # noqa: E402
import filtro                                                             # noqa: E402
import presentes as pr                                                    # noqa: E402
import sac                                                                # noqa: E402
import simulador as sim                                                   # noqa: E402
from fila import Fila                                                     # noqa: E402

relogio = sv.relogio
vz.CACHE = AQUI / "cache"                                    # falas da live separadas das da festa
cb.INSTRUCOES, cb.ESPERA, cb.FALHA = sac.INSTRUCOES, sac.ESPERA, sac.FALHA
FORA = {"vestir", "espelho", "foto", "musica"}               # não existem na live
RISADA = "Rô, rô, rô!"                                       # na voz do Noel: a gravação da festa não permite uso comercial
RESPIRO = 1.1                                                # s entre uma fala e outra
OCIOSO = (12., 20., 32.)                                     # s sem comentário até ele puxar conversa, cada vez mais espaçado
DESCANSA = 300.                                              # sem ninguém por tanto tempo: quase só cuida da oficina
TURNOS_IA = 15                                               # recomeça a conversa da IA para o contexto não crescer
BLOQUEADOS = AQUI / "bloqueados.json"


class CenaLive(acoes.Cena):
    def filtrar(self, brutas):
        saida = []
        for x in list(brutas)[:4]:
            if isinstance(x, dict):
                saida.append(x)                              # ação da própria live, já pronta
            elif str(x).split(":")[0].strip().lower() not in FORA:
                saida += super().filtrar([x])
        return saida


class MotorLive(sv.Motor):
    def __init__(self, onde_voz=None, ia_por_minuto=1.):
        self.fila, self.presentes = Fila(), pr.Presentes()
        super().__init__(simulado=False, microfone=False, onde_voz=onde_voz)
        self.roteiro = sac.RoteiroSAC(self.sorteio, self.fila.pessoa)
        self.intervalo_ia = 60. / ia_por_minuto if ia_por_minuto > 0 else float("inf")
        self.ia_em = deque(maxlen=400)                       # quando cada resposta da IA aconteceu
        self.tokens = {"entrada": 0, "guardada": 0, "saida": 0, "respostas": 0}
        self.usar_ia = True
        self.tema = ""
        self.ditas = deque(maxlen=30)
        self.eventos = deque(maxlen=60)
        self.a_dizer = deque()                               # escrito no painel
        self.paineis = set()
        self.atual = None                                    # quem está sendo atendido
        self.novos = []
        self.agradeceu = 0                                   # agradecimentos seguidos
        self.ultimo_publico = self.ultimo_fim = self.ultima_vinda = relogio()
        self.sozinho_n, self.tipo_antes = 0, ""
        self.fonte_viva = None                               # "simulação" ou, no futuro, "tiktok"
        self.simulador = sim.Simulador(self.receber)
        if BLOQUEADOS.exists():
            self.fila.bloqueados.update(json.loads(BLOQUEADOS.read_text(encoding="utf-8")))

    def reiniciar_memoria(self):
        super().reiniciar_memoria()
        self.cena = CenaLive()
        self.cena.lugar = "centro"

    # ------------------------------------------------------ preparação
    async def aquecer(self):
        laco = asyncio.get_running_loop()
        await self.estado("carregando", "Abrindo o SAC do Polo Norte")
        ligar = asyncio.create_task(self._ligar_codex())
        try:
            fixas = sac.fixas()
            await laco.run_in_executor(self._ex_voz, self._cache_do_disco, [*fixas, RISADA])
            await laco.run_in_executor(self._ex_voz, self.voz.carregar)
            self.riso = await self.som(RISADA, guardar=True)
            for t in [f[0] for f in sac.ABERTURAS] + sac.ESPERA + sac.FALHA:
                await self.som(t, guardar=True)
        except Exception as e:
            falha("carregar a voz", e)
            await self.estado("erro", "Não consegui carregar a voz")
            return
        await ligar
        self.pronto = True
        print(f"[live] pronta; voz em {self.voz.onde}", flush=True)
        if self.modo == "conversa":
            self.abrir_conversa()
        else:
            await self.estado("ocioso", "Pronto")
        self._fundo = asyncio.create_task(self._completar(fixas))

    async def _completar(self, textos):
        """Grava as falas fixas que faltam nos intervalos, para sair sem espera."""
        for t in textos:
            while self.gerando or self.presentes.prontas or self.fila.itens:
                await asyncio.sleep(.5)
            if vz.chave(t) not in self.cache:
                await self.som(t, guardar=True)
                await asyncio.sleep(.2)

    # ------------------------------------------------------ o que chega do público
    def receber(self, e):
        """Porta única dos eventos da live, venham do simulador ou, depois, do TikTok.
        comentario {uid, apelido, texto} | presente {uid, apelido, presente, moedas?, quantidade, fim} | entrou {uid, apelido}"""
        try:
            t, uid, ap = e["tipo"], str(e["uid"])[:80], str(e.get("apelido") or "")[:60]
            if t == "comentario":
                sit, motivo = self.fila.entrar(uid, ap, str(e.get("texto", ""))[:500])
                reg("publico", "comentario", apelido=ap, texto=str(e.get("texto", ""))[:220], situacao=sit, motivo=motivo)
                if sit in ("ok", "duvida", "repetido"):
                    self.ultimo_publico, self.sozinho_n = relogio(), 0
                self._evento("comentario", ap, e.get("texto", ""), sit, motivo)
            elif t == "presente":
                q = max(1, min(99999, int(e.get("quantidade") or 1)))
                r = self.presentes.entrar(uid, ap, str(e.get("presente", ""))[:40], e.get("moedas"), q, bool(e.get("fim", True)))
                self.ultimo_publico, self.sozinho_n = relogio(), 0
                if e.get("fim", True):
                    reg("publico", "presente", apelido=ap, presente=e.get("presente"), quantidade=q, moedas=r["moedas"])
                    self._evento("presente", ap, f"{e.get('presente')} x{q}", "ok", "")
            elif t == "entrou":
                n = filtro.nome_falado(ap)
                if n != filtro.ANONIMO and n not in self.novos:
                    self.novos = (self.novos + [n])[-6:]
        except Exception as x:
            falha("evento do público", x, evento=e)

    def _evento(self, tipo, quem, texto, sit, motivo):
        self.eventos.appendleft({"tipo": tipo, "quem": quem, "texto": str(texto)[:160], "sit": sit, "motivo": motivo})

    # ------------------------------------------------------ quem fala agora
    async def ritmo(self):
        while True:
            await asyncio.sleep(.2)
            try:
                agora = relogio()
                for i in [i for i, p in self.pendentes.items() if agora > p]:
                    self.pendentes.pop(i, None)
                if self.gerando or self.pendentes:
                    self.ultimo_fim = agora
                    continue
                if self.modo != "conversa" or not self.pronto or not self.clientes or agora - self.ultimo_fim < RESPIRO:
                    continue
                self.proxima_fala(agora)
            except Exception as e:
                falha("ritmo da live", e)

    def proxima_fala(self, agora):
        """Ordem: você (painel) > presente > comentário > boas-vindas > ele sozinho."""
        if self.a_dizer:
            texto, acoes_ = self.a_dizer.popleft()
            self.atender(None)
            self.dizer([(texto, "alegre", acoes_)] if texto else [])
            if not texto:
                asyncio.create_task(self._so_agir(acoes_))
            return
        # Depois de dois agradecimentos seguidos, um comentário passa na frente: quem não manda presente também é atendido.
        vez_do_comentario = self.agradeceu >= 2 and self.fila.itens and not self.presentes.urgente()
        if not vez_do_comentario and (g := self.presentes.proxima()):
            self.agradeceu += 1
            r = pr.reacao(g, self.sorteio)
            self.atender({"tipo": "presente", "quem": r["quem"], "texto": r["cartaz"], "festa": r.get("festa", False)})
            reg("live", "agradeceu", quem=r["quem"], cartaz=r["cartaz"], rajadas=len(g))
            self.dizer(r["falas"])
            return
        self.agradeceu = 0
        if c := self.fila.proximo():
            self.responder_comentario(c, agora)
            return
        if self.novos and agora - self.ultima_vinda > 60:
            ns, self.novos, self.ultima_vinda = self.novos[:3], [], agora
            nomes = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " e " + ns[-1]
            f = self.sorteio("chegou", sac.CHEGOU)
            self.atender(None)
            self.dizer([(f[0].format(ns=nomes), f[1], f[2])])
            return
        self.sozinho(agora)

    def responder_comentario(self, c, agora):
        p = self.fila.pessoa(c["uid"])
        ia = self.usar_ia and self.conectada and (not self.ia_em or agora - self.ia_em[-1] >= self.intervalo_ia)
        self.atender({"tipo": "comentario", "quem": p.nome if p.nome != filtro.ANONIMO else "Alguém da live", "texto": c["texto"]})
        self.responder({"evento": "comentario", "uid": c["uid"], "pessoa": p.nome, "texto": c["texto"], "iguais": c["iguais"], "_ia": ia})

    def sozinho(self, agora):
        parado = agora - max(self.ultimo_publico, self.ultimo_fim)
        if parado < OCIOSO[min(self.sozinho_n, 2)]:
            return
        self.atender(None)
        self.sozinho_n += 1
        # Nem toda pausa pede fala: às vezes ele só faz alguma coisa. Sem público há muito tempo, fala uma vez a cada quatro.
        fala = self.sozinho_n % 4 == 1 if agora - self.ultimo_publico > DESCANSA else self.sozinho_n % 3 != 0
        if not fala:
            self.ultimo_fim = agora
            asyncio.create_task(self._so_agir(self.sorteio("mudo", sac.MUDO)))
            return
        tipo, falas = self.sorteio("sozinho", sac.SOZINHO)
        if tipo == self.tipo_antes and self.sorteio.restam.get("sozinho"):
            outro = self.sorteio("sozinho", sac.SOZINHO)
            self.sorteio.restam["sozinho"].append(next(i for i, x in enumerate(sac.SOZINHO) if x[1] is falas))
            tipo, falas = outro
        self.tipo_antes = tipo
        self.dizer(falas)

    async def _so_agir(self, brutas):
        for a in self.cena.filtrar(brutas):
            await self.mandar(tipo="live", fazer=a)

    def atender(self, quem):
        self.atual = quem
        asyncio.create_task(self.mandar(tipo="live", atende=quem))

    # ------------------------------------------------------ IA ou frase pronta
    async def _responder(self, vez, evento, med):
        self._disse = []
        await super()._responder(vez, evento, med)
        if evento.get("uid") and self._disse and vez == self.vez:
            self.fila.respondeu(evento["uid"], evento["texto"], " ".join(self._disse))

    _disse = ()

    async def _produzir(self, evento, fila, med):
        limpo = {k: v for k, v in evento.items() if k not in ("_ia", "uid", "iguais")}
        if not evento.get("_ia"):
            try:
                falas, nome, tchau = self.roteiro.responder(evento, self.ultima_fala)
                for texto, emocao, a in falas:
                    for j, x in enumerate([texto] if vz.chave(texto) in self.cache else self.partir(texto)):
                        fila.put_nowait((x, emocao, a if j == 0 else []))
                fila.put_nowait((nome, tchau))
            except Exception as e:
                falha("frase pronta", e, evento=evento)
            finally:
                fila.put_nowait(None)                        # sem isto a live ficaria muda
            return
        p = self.fila.pessoa(evento["uid"])
        if p.historia:
            limpo["conversa_com_ela"] = [{"ela": a, "noel": b} for a, b in p.historia]
        if self.tema:
            limpo["tema_da_live"] = self.tema
        sit, usado = await self.codex_cota()
        if sit != "ok":
            reg("ia", "sem_ia", motivo=f"cota {sit} {usado}")
            await self._produzir({**evento, "_ia": False}, fila, med)
            return
        self.ia_em.append(relogio())
        if self.luna.turnos_conversa >= TURNOS_IA:
            self.luna.esquecer()
        uso = self.codex.uso
        # O motor da festa só entende o evento limpo; a consulta de cota acima fica em cache e não repete.
        await super()._produzir(limpo, fila, med)
        await asyncio.sleep(0)
        if (u := self.codex.uso) and u is not uso:
            self.tokens["entrada"] += u.get("inputTokens") or 0
            self.tokens["guardada"] += u.get("cachedInputTokens") or 0
            self.tokens["saida"] += u.get("outputTokens") or 0
            self.tokens["respostas"] += 1
            reg("live", "gasto_ia", cota_pct=usado, **self.tokens)

    def contexto(self):
        return {"noel_esta": self.cena.lugar}

    def memoria(self):
        return []

    async def enviar_fala(self, vez, texto, emocao, acoes_, som=None):
        """Última porta antes da voz: nada passa sem conferir, nem o que a IA escreveu."""
        if m := filtro.fala_ok(texto):
            reg("live", "fala_barrada", texto=texto, motivo=m)
            self._evento("barrada", "Noel", texto, "bloqueado", m)
            return True
        ok = await super().enviar_fala(vez, texto, emocao, acoes_, som)
        if ok:
            self.ditas.appendleft(texto)
            if isinstance(self._disse, list):
                self._disse.append(texto)
        return ok

    def abrir_conversa(self):
        self.modo, self.ja_abriu = "conversa", True
        self.ultimo_publico = relogio()
        self.dizer([self.sorteio("aberturas_live", sac.ABERTURAS)], riso=True)

    async def do_palco(self, m):
        t = m.get("tipo")
        if t in ("texto", "presenca", "gesto_convidado", "musica"):
            return                                           # caminhos da festa que não existem aqui
        if t == "iniciar" and self.modo == "pausado":
            self.retomar = None                              # "calar agora" é para calar: não repete a frase cortada
        await super().do_palco(m)

    # ------------------------------------------------------ painel
    def resumo(self):
        filas, duvidas = self.fila.lista()
        agora = relogio()
        cota = self.codex._cota[0] if self.codex._cota else None
        return {"modo": self.modo, "pronto": self.pronto, "palco": len(self.clientes), "estado": self.estado_atual, "falando": bool(self.pendentes), "atual": self.atual,
                "fila": filas[:25], "na_fila": len(filas), "duvidas": duvidas, "eventos": list(self.eventos)[:30], "ditas": list(self.ditas)[:12], "conta": self.fila.conta,
                "presentes": self.presentes.total, "tema": self.tema, "cena_sim": self.simulador.cena, "bloqueados": len(self.fila.bloqueados),
                "ia": {"conectada": self.conectada, "usar": self.usar_ia, "cota": cota, "limite": cx.LIMITE, "ultima_hora": sum(agora - x < 3600 for x in self.ia_em),
                       "por_minuto": round(60 / self.intervalo_ia, 2), "tokens": self.tokens}}

    async def espalhar(self):
        while True:
            await asyncio.sleep(.5)
            if self.paineis:
                x = json.dumps(self.resumo(), ensure_ascii=False)
                for ws in list(self.paineis):
                    try:
                        await ws.send_str(x)
                    except Exception:
                        self.paineis.discard(ws)

    async def do_painel(self, m):
        f = m.get("fazer")
        reg("painel", str(f)[:30], dados={k: v for k, v in m.items() if k != "fazer"})
        n = int(m.get("n") or 0)
        if f == "comecar":
            await self.mandar(tipo="live", comecar=True)
        elif f in ("calar", "continuar"):
            if f == "calar":
                self.a_dizer.clear()
                self.cancelar()
                self.modo = "pausado" if self.modo in ("conversa", "pausado") else self.modo
            await self.mandar(tipo="live", pausar=f == "calar")
        elif f == "pular_fala":
            self.cancelar()
            await self.mandar(tipo="live", cortar=True)
        elif f == "responder":
            self.fila.liberar(n)
        elif f == "pular":
            self.fila.pular(n)
        elif f == "bloquear":
            self.fila.bloquear(str(m.get("uid")))
            if not self.simulador.cena:                      # bloqueio de teste não fica gravado
                BLOQUEADOS.write_text(json.dumps(sorted(self.fila.bloqueados), ensure_ascii=False), encoding="utf-8")
        elif f == "limpar_fila":
            self.fila.itens.clear()
        elif f == "dizer":
            t = " ".join(str(m.get("texto", "")).split())[:220]
            if t and (motivo := filtro.fala_ok(t)):
                self._evento("barrada", "você", t, "bloqueado", motivo)
            elif t:
                self.a_dizer.append((t, []))
        elif f == "acao":
            self.a_dizer.append(("", [str(m.get("acao"))]))
        elif f == "tema":
            self.tema = " ".join(str(m.get("texto", "")).split())[:160]
        elif f == "ia":
            self.usar_ia = bool(m.get("usar"))
        elif f == "simular":
            self.simulador.ligar(m.get("cena"))
            await self.mandar(tipo="live", simulacao=bool(self.simulador.cena))
        elif f == "presente_teste":
            await self.mandar(tipo="live", simulacao=True)
            await self.simulador.rajada(str(m.get("presente")), max(1, min(200, int(m.get("vezes") or 1))), passo=.05)
        elif f == "comentario_teste":
            await self.mandar(tipo="live", simulacao=True)
            self.receber({"tipo": "comentario", "uid": "teste:" + str(m.get("nome")), "apelido": str(m.get("nome") or "Teste"), "texto": str(m.get("texto", ""))})

    async def ws_painel(self, req):
        if not re.fullmatch(r"http://(127\.0\.0\.1|localhost)(:\d+)?", req.headers.get("Origin", "")):
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=20, max_msg_size=1 << 16)
        await ws.prepare(req)
        self.paineis.add(ws)
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        m = json.loads(msg.data)
                        # Em tarefa: uma rajada de teste não pode segurar o "calar agora".
                        asyncio.create_task(self._painel_seguro(m))
                    except ValueError:
                        pass
        finally:
            self.paineis.discard(ws)
        return ws

    async def _painel_seguro(self, m):
        try:
            await self.do_painel(m)
        except Exception as e:
            falha("painel", e, mensagem=str(m)[:300])

    def app(self):
        a = super().app()

        async def palco(req):
            # A mesma página da festa, com o estilo e o código da live por cima: assim ela recebe as melhorias da branch principal.
            h = (sv.WEB / "index.html").read_text(encoding="utf-8")
            h = h.replace("</head>", '<link rel="stylesheet" href="/css/live.css"></head>').replace("</body>", '<script type="module" src="/js/live.js"></script></body>')
            h = re.sub(r"<title>.*?</title>", "<title>Papai Noel LIVE</title>", h)
            return web.Response(text=h, content_type="text/html")

        async def painel(req):
            return web.FileResponse(sv.WEB / "painel.html")

        async def ligar(app):
            self._tarefas.append(asyncio.create_task(self.espalhar()))

        async def fechar(app):
            self.simulador.desligar()
            for ws in list(self.paineis):
                await ws.close()

        a.router.add_get("/live", palco)
        a.router.add_get("/painel", painel)
        a.router.add_get("/painel/ws", self.ws_painel)
        a.on_startup.append(ligar)
        a.on_shutdown.append(fechar)
        return a


def principal():
    p = argparse.ArgumentParser()
    p.add_argument("--porta", type=int, default=8801)
    p.add_argument("--voz", choices=["cpu", "cuda"])
    p.add_argument("--ia-por-minuto", type=float, default=1., help="máximo de respostas da IA por minuto; 0 = só frases prontas")
    p.add_argument("--simular", choices=list(sim.CENAS))
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr):
        if s:
            s.reconfigure(encoding="utf-8", errors="replace")
    abrir_registro(live=True, opcoes=vars(a), python=sys.version.split()[0])
    vigiar_computador()
    m = MotorLive(a.voz, a.ia_por_minuto)
    ap = m.app()
    if a.simular:
        async def comeca(app):
            m.simulador.ligar(a.simular)
        ap.on_startup.append(comeca)
    try:
        web.run_app(ap, host="127.0.0.1", port=a.porta, print=None, shutdown_timeout=2)
    except OSError as e:
        print("Não consegui abrir a porta", a.porta, "-", e, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    principal()
