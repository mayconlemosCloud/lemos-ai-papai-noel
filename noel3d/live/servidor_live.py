"""Motor da live: herda o motor da festa (voz, IA, registro) e troca a escuta por comentários e presentes escritos.

python servidor_live.py [--porta 8801] [--voz cpu|cuda] [--ia-por-minuto 1] [--simular normal]
Palco: http://127.0.0.1:8801/live   Painel: http://127.0.0.1:8801/painel
Só se liga ao TikTok quando você clica em Conectar no painel (tiktok.py e leitor.py). Os eventos entram por receber().
"""
import argparse
import asyncio
import json
import time
import os
import random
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
import tiktok                                                             # noqa: E402
import brinde                                                            # noqa: E402
import cenas                                                             # noqa: E402
import dupla                                                             # noqa: E402
import voo                                                               # noqa: E402
from fila import Fila                                                     # noqa: E402

relogio = sv.relogio
vz.CACHE = AQUI / "cache"                                    # falas da live separadas das da festa
cb.INSTRUCOES, cb.ESPERA, cb.FALHA = sac.INSTRUCOES.replace("\n\nSAÍDA\n", dupla.INSTRUCOES + "\n\nSAÍDA\n"), sac.ESPERA, sac.FALHA
FORA = {"vestir", "espelho", "foto", "musica"}               # não existem na live
RISADA = "Rô, rô, rô!"                                       # na voz do Noel: a gravação da festa não permite uso comercial
RESPIRO = 1.1                                                # s entre uma fala e outra
PAUSA = (3.5, 7.5)                                           # s entre um causo e outro enquanto ele fala sozinho
PEDIDO = 20.                                                 # s no mínimo entre dois pedidos de presente de Natal feitos por comentário
CUMPRIMENTA_DUPLA = 22.                                      # a dois demora mais: sobra tempo para conversa e respostas
CUMPRIMENTA = 12.                                            # s no mínimo entre dois cumprimentos: quem entra junto é recebido junto
ALGUEM = 45.                                                 # idem para quem tem apelido que não dá para ler: a frase não tem nome e cansa
CHEGADA = 40.                                                # quem entrou há mais tempo que isso já ouviu outra coisa ou saiu
REVISITA = 900.                                              # entrou de novo antes disso: não cumprimenta outra vez
SEM_PUBLICO = (8., 15.)                                      # idem sem ninguém há um tempo: mais devagar, para os causos durarem
PASSEIA = 150.                                               # sem ninguém por tanto tempo: pode sair do balcão (renas, bancada, árvore)
DESCANSA = 1800.                                             # sem ninguém por tanto tempo: quase só cuida da oficina
TURNOS_IA = 15                                               # recomeça a conversa da IA para o contexto não crescer
BLOQUEADOS = AQUI / "bloqueados.json"


class CenaLive(acoes.Cena):
    def filtrar(self, brutas):
        saida = []
        for x in [x for x in brutas if isinstance(x, dict)] + [x for x in brutas if not isinstance(x, dict)][:4]:
            if isinstance(x, dict):
                saida.append(x)                              # ação da própria live, já pronta
            elif str(x).lower().startswith("cor:"):
                if c := sac.acao_cor(*(str(x).split(":") + ["", ""])[1:3]):
                    saida.append(c)
            elif str(x).split(":")[0].strip().lower() not in FORA:
                saida += super().filtrar([x])
        return saida


class MotorLive(sv.Motor):
    def __init__(self, onde_voz=None, ia_por_minuto=1.):
        self.fila, self.presentes = Fila(), pr.Presentes()
        super().__init__(simulado=False, microfone=False, onde_voz=onde_voz)
        self.voz = dupla.VozDupla(4, onde_voz)
        self.mamae_ate = -1e9                                # o palco avisa de tempos em tempos que ela está em cena
        self.cenas_pedidas = deque(maxlen=3)                 # (cena, nome de quem pediu, quando)
        self.cenas_feitas = {}                               # cena -> quando
        self.pediu_cena = {}                                 # pessoa -> quando: uma não domina a live
        self.fim_cena, self.intervalo_cena = relogio(), 25.
        self._ela = False                                    # de quem é a fala que está saindo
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
        self.novos = []                                      # quem entrou e ainda não foi recebido: (nome, quando)
        self.presentes_agora = deque(maxlen=12)              # nomes de quem entrou ou comentou por último
        self.recebidos = {}                                  # uid -> quando entrou pela última vez
        self.agradeceu = 0                                   # agradecimentos seguidos
        self.ultimo_publico = self.ultimo_fim = relogio()
        self.ultima_vinda = self.ultimo_alguem = -1e9        # últimos cumprimentos
        self.sozinho_n, self.tipo_antes, self.pausa = 0, "", 2.
        self.contados = {}                                   # causo -> quando foi contado: só repete depois de contar os outros
        self.sortear_min = 1.                                # de quantos em quantos minutos pega um comentário qualquer; 0 = nunca
        self.ultimo_sorteio = relogio()
        self.musica_fundo = {"ligada": True, "volume": 50}   # toca no palco, sempre abaixo da voz
        self.ver_menu = False                                # lista nossa na tela: desligada desde a restrição do TikTok (23/12/2026, "engajamento artificial")
        self.no_balcao = False                               # atendendo: não sai do lugar
        self.mostrou_renas = False
        self.mostrando = {}                                  # efeito -> até quando está na tela
        self.viajantes = voo.Viajantes()                     # quem ganhou passeio de trenó
        self.passeios = 0                                    # saídas do balcão nesta calmaria
        self.leitor = tiktok.Leitor(self.receber)            # comentários e presentes de verdade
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
            fixas = sac.fixas() + dupla.fixas() + cenas.fixas()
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
        """Porta única dos eventos da live, venham do simulador ou do TikTok.
        comentario {uid, apelido, texto} | presente {uid, apelido, presente, moedas?, quantidade, fim} | entrou {uid, apelido}"""
        try:
            t, uid, ap = e["tipo"], str(e["uid"])[:80], str(e.get("apelido") or "")[:60]
            if t == "comentario":
                sit, motivo = self.fila.entrar(uid, ap, str(e.get("texto", ""))[:500])
                reg("publico", "comentario", apelido=ap, texto=str(e.get("texto", ""))[:220], situacao=sit, motivo=motivo)
                if sit in ("ok", "duvida", "repetido"):
                    self.ultimo_publico = relogio()
                if sit in ("ok", "repetido"):
                    p = self.fila.pessoa(uid, ap)
                    p.cidade = voo.achar_cidade(str(e["texto"])[:500]) or p.cidade
                    vai = self.viajantes.ouviu(uid, str(e["texto"])[:500])
                    if not vai and self.modo == "conversa" and (lugar := voo.cidade_do_convite(str(e["texto"])[:500])):
                        p.cidade = lugar
                        if vai := self.viajantes.convidar(uid, p.nome, lugar, relogio()):
                            reg("live", "embarcou", quem=p.nome, situacao="comentou a cidade")
                            asyncio.create_task(self.mandar(tipo="live", preparar=1))
                    vai = vai or self.modo == "conversa" and self.pedir_cena(uid, p, str(e["texto"])[:500])
                    if vai:                                  # era a cidade do passeio ou um pedido de cena: não vira outra conversa
                        self.fila.itens = type(self.fila.itens)((n, c) for n, c in self.fila.itens.items() if c["uid"] != uid)
                        p.guardado = None
                self._evento("comentario", ap, e.get("texto", ""), sit, motivo)
            elif t == "presente":
                q = max(1, min(99999, int(e.get("quantidade") or 1)))
                r = self.presentes.entrar(uid, ap, str(e.get("presente", ""))[:40], e.get("moedas"), q, bool(e.get("fim", True)))
                self.ultimo_publico = relogio()
                self.mostrar_na_hora(r["k"], q)
                if e.get("fim", True) or q == 1:
                    self.fila.presenteou(uid, ap, pr.CATALOGO[r["k"]][0] if r["k"] else "presente")
                if e.get("fim", True):
                    reg("publico", "presente", apelido=ap, presente=e.get("presente"), quantidade=q, moedas=r["moedas"])
                    self._evento("presente", ap, f"{e.get('presente')} x{q}", "ok", "")
            elif t == "entrou":
                agora, n = relogio(), filtro.nome_falado(ap)
                if n != filtro.ANONIMO and n not in self.presentes_agora and uid not in self.fila.bloqueados:
                    self.presentes_agora.append(n)
                visto, self.recebidos[uid] = self.recebidos.pop(uid, -1e9), agora
                if len(self.recebidos) > 2000:
                    self.recebidos.pop(next(iter(self.recebidos)))
                if uid not in self.fila.bloqueados and agora - visto > REVISITA:
                    self.novos = (self.novos + [(n, agora)])[-12:]
                    reg("publico", "entrou", apelido=ap, nome=n)
        except Exception as x:
            falha("evento do público", x, evento=e)

    def mostrar_na_hora(self, k, q):
        """O presente surge na tela assim que chega; o agradecimento falado espera ele terminar a frase."""
        nome = {"rosa": "rosa", "universo": "universo", "galaxia": "galaxia", "confete": "confete"}.get(k, "coracoes")
        agora, dura = relogio(), {"universo": 9., "galaxia": 9., "rosa": 4.}.get(nome, 2.)
        if self.modo != "conversa" or agora < self.mostrando.get(nome, 0.):
            return                                           # rajada: não recomeça o efeito a cada unidade
        self.mostrando[nome] = agora + dura
        asyncio.create_task(self.mandar(tipo="live", acao={"nome": nome, "q": q}))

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
        """Ordem: você (painel) > agradecer presente > responder quem presenteou > sorteado da vez > causos dele."""
        self.no_balcao = False
        if self.a_dizer:
            texto, acoes_ = self.a_dizer.popleft()
            self.atender(None)
            self.dizer([(texto, "alegre", acoes_)] if texto else [])
            if not texto:
                asyncio.create_task(self._so_agir(acoes_))
            return
        if v := self.viajantes.proximo(agora):
            self.voar(v)
            return
        # Depois de dois agradecimentos seguidos, responde alguém: numa chuva de presentes ele não fica só dizendo obrigado.
        vez_do_comentario = self.agradeceu >= 2 and self.fila.espera_presente() and not self.presentes.urgente()
        if not vez_do_comentario and (g := self.presentes.proxima()):
            self.agradeceu += 1
            if g[0]["k"] == "coracao" and self.embarcar(g, agora):
                return
            r = pr.reacao(g, self.sorteio)
            # Já apareceu na chegada: se ainda está na tela, não recomeça. A rosa volta se já estava sumindo, para ele devolver.
            r["falas"] = [(t, em, [x for x in a if not (isinstance(x, dict) and x["nome"] in ("rosa", "universo", "galaxia") and agora + (2. if x["nome"] == "rosa" else 0.) < self.mostrando.get(x["nome"], 0.))]) for t, em, a in r["falas"]]
            self.atender({"tipo": "presente", "quem": r["quem"], "texto": r["cartaz"], "festa": r.get("festa", False)})
            reg("live", "agradeceu", quem=r["quem"], cartaz=r["cartaz"], rajadas=len(g))
            if self.cena.lugar != "centro":
                t, em, a = r["falas"][0]
                r["falas"][0] = (t, em, ["ir:centro", *a])
            self.dizer(r["falas"])
            return
        self.agradeceu = 0
        while self.cenas_pedidas and self.mamae:
            chave, nome, quando = self.cenas_pedidas.popleft()
            if agora - quando < 150 and self.fazer_cena(chave, agora, nome):
                return
        if not self.fila.espera_presente() and self.cumprimentar(agora):
            return
        vendo_renas = self.cena.lugar == "renas" and not self.mostrou_renas       # pediram para vê-las: o sorteio espera
        hora = not vendo_renas and self.sortear_min > 0 and agora - self.ultimo_sorteio >= self.sortear_min * 60
        # A placa diz que ele atende pedidos de Natal: eles não esperam o minuto inteiro.
        if not hora and not vendo_renas and self.sortear_min > 0 and agora - self.ultimo_sorteio >= PEDIDO:
            hora = any(brinde.pediu(c["texto"]) for c in self.fila.itens.values())
        if c := self.fila.proximo(sortear=hora, preferir=brinde.pediu):
            if c.get("sorteado"):
                self.ultimo_sorteio = agora
            self.responder_comentario(c, agora)
            return
        self.sozinho(agora)

    @property
    def mamae(self):
        return relogio() < self.mamae_ate

    @staticmethod
    def partir(texto):
        p = sv.Motor.partir(dupla.limpa(texto))
        return [dupla.MARCA + x for x in p] if dupla.dela(texto) else p

    def no_centro(self, falas):
        """Ela fica no centro: se ele estiver passeando, volta para conversar."""
        return falas if self.cena.lugar == "centro" else [(falas[0][0], falas[0][1], ["ir:centro", *falas[0][2]]), *falas[1:]]

    async def mandar(self, **m):
        if m["tipo"] == "fala" and self._ela:
            m["quem"] = "mamae"
        await super().mandar(**m)

    # ------------------------------------------------------ ceninhas
    def pedir_cena(self, uid, p, texto):
        """Comentário que pede trenó ou uma cena. -> True se vai acontecer; senão ele vira conversa normal."""
        agora = relogio()
        if not self.mamae or agora - self.pediu_cena.get(uid, -1e9) < 240:
            return False
        if cenas.quer_treno(texto):
            if len(self.viajantes.lista) >= 2 or any(v["uid"] == uid for v in self.viajantes.lista):
                return False
            # Sem cidade conhecida, as renas sorteiam: ninguém precisa escrever de novo.
            self.viajantes.lista.append({"uid": uid, "nome": p.nome, "lugar": p.cidade, "prazo": agora})
            asyncio.create_task(self.mandar(tipo="live", preparar=1))
            chave = "treno"
        else:
            chave = cenas.pedida(texto)
            if not chave or len(self.cenas_pedidas) >= 3 or any(c == chave for c, *_ in self.cenas_pedidas) or agora - self.cenas_feitas.get(chave, -1e9) < 180:
                return False
            self.cenas_pedidas.append((chave, p.nome, agora))
        self.pediu_cena[uid] = agora
        if len(self.pediu_cena) > 2000:
            self.pediu_cena.pop(next(iter(self.pediu_cena)))
        reg("live", "pediu_cena", quem=p.nome, cena=chave)
        return True

    def proxima_cena(self):
        """Uma que ainda não fez; se já fez todas, uma das quatro mais antigas."""
        todas = [k for k, _ in cenas.NOMES if k != "treno" or self.viajantes.livre(relogio()) and not self.viajantes.lista]
        novas = [k for k in todas if k not in self.cenas_feitas]
        return random.choice(novas or sorted(todas, key=self.cenas_feitas.get)[:4])

    def fazer_cena(self, chave, agora, nome=None):
        if chave == "treno" and not self.viajantes.livre(agora):
            return False
        self.atender(None)
        self.cenas_feitas[chave] = agora
        reg("live", "cena", cena=chave, pedida=nome)
        self.cancelar()
        self.gerando = True
        self.tarefa = asyncio.create_task(self._voar_dois(self.vez) if chave == "treno" else self._encenar(self.vez, chave, nome))
        return True

    async def _encenar(self, vez, chave, nome):
        itens, falas = cenas.monta(chave)
        if nome:
            falas.insert(0, (filtro.frase(self.sorteio("cena_chama", cenas.CHAMA), nome), "alegre", ["gesto:apontar"]))
        if self.cena.lugar != "centro":
            falas[0] = (falas[0][0], falas[0][1], ["ir:centro", {"nome": "cena", "faz": "pausa", "seg": 3.5}, *falas[0][2]])
        try:
            await self.mandar(tipo="live", acao={"nome": "cena", "faz": "comeca", "itens": itens, "fora": chave == "neve"})
            for i, (t, e, a) in enumerate(falas):
                som = await self.som(t)
                while len(self.pendentes) > 1 and vez == self.vez:
                    await asyncio.sleep(.05)
                if vez != self.vez:
                    return
                if 0 < i < len(falas) - 1 and self.presentes.prontas:       # chegou presente: agradecer vem antes
                    reg("live", "cena_cortada", cena=chave, fala=i)
                    break
                await self.enviar_fala(vez, t, e, self.cena.filtrar(a), som)
                espera = sum(x["seg"] for x in a if isinstance(x, dict) and x["faz"] in ("pausa", "respiro"))
                if espera and (k := next((k for k in self.pendentes if k.startswith(f"f{self.n}-")), None)):
                    self.pendentes[k] += espera
            while self.pendentes and vez == self.vez:
                await asyncio.sleep(.05)
        finally:
            self.cena.neve = False
            asyncio.create_task(self._fim_da_cena(vez))

    async def _fim_da_cena(self, vez):
        self.fim_cena, self.intervalo_cena = relogio(), random.uniform(35., 65.)
        await self.mandar(tipo="live", acao={"nome": "cena", "faz": "fim"})
        await self.mandar(tipo="live", fazer={"nome": "neve", "ligado": False})
        if vez == self.vez:
            self.gerando = False
            await self.talvez_ouvir()

    async def _voar_dois(self, vez):
        """O voo de verdade, com ela no banco do carona: a voz da chegada é a dela."""
        x, chegada = random.choice(voo.CAPITAIS), None
        await self.mandar(tipo="live", preparar=1)
        falas = [(random.choice(t).replace("{c}", x["nome"]), e, a) for t, e, a in cenas.VOO]
        fim = dupla.MARCA + self.sorteio("voo_dois", cenas.VOO_CHEGA).replace("{c}", x["nome"])
        try:
            wav, dur, _ = await self.som(fim)
            self.n += 1
            i = f"p{self.n}-{int(time.time()) % 100000}"
            self.sons[i] = wav
            chegada = {"t": dupla.limpa(fim), "audio": f"/audio/{i}.wav", "dur": dur, "v": []}
        except Exception as e:
            reg("live", "voz_falhou", texto=fim, erro=type(e).__name__)
        if vez != self.vez:
            return
        self.fim_cena, self.intervalo_cena = relogio() + 45, random.uniform(35., 65.)
        falas[-1] = (falas[-1][0], falas[-1][1], [{"nome": "passeio", "lugar": x["nome"], "regiao": x["regiao"], "lat": x["lat"], "lon": x["lon"], "dela": False, "chegada": chegada}])
        self.dizer(self.no_centro(falas))

    def cumprimentar(self, agora):
        """Fala logo com quem acabou de entrar, pelo nome. -> True se falou."""
        self.novos = [x for x in self.novos if agora - x[1] < CHEGADA]
        if not self.novos or agora - self.ultima_vinda < (CUMPRIMENTA_DUPLA if self.mamae else CUMPRIMENTA):
            return False
        ns = list(dict.fromkeys(n for n, _ in self.novos if n != filtro.ANONIMO))[-3:]
        if not ns and agora - self.ultimo_alguem < ALGUEM:
            return False
        if self.mamae:
            falas = dupla.cumprimento(ns, self.sorteio)
            if not ns:
                self.ultimo_alguem = agora
            self.novos, self.ultima_vinda = [], agora
            reg("live", "cumprimentou", nomes=ns, dupla=True)
            self.atender(None)
            self.dizer(self.no_centro(falas))
            return True
        if len(ns) > 1:
            t, emocao, a = self.sorteio("chegaram", sac.CHEGARAM)
            t = t.format(ns=", ".join(ns[:-1]) + " e " + ns[-1])
        elif ns:
            t, emocao, a = self.sorteio("chegou", sac.CHEGOU)
            t = t.format(n=ns[0])
        else:
            t, emocao, a = self.sorteio("chegou_alguem", sac.CHEGOU_ALGUEM)
            self.ultimo_alguem = agora
        self.novos, self.ultima_vinda = [], agora
        reg("live", "cumprimentou", nomes=ns)
        self.atender(None)
        self.dizer([(t, emocao, a if self.cena.lugar == "centro" else ["ir:centro", *a])])
        return True

    def embarcar(self, g, agora):
        """Coração com o dedo: carona de trenó. -> True se já disse alguma coisa; senão vale a reação comum (derrete)."""
        que = [(x, self.viajantes.entrar(x["uid"], x["nome"], self.fila.pessoa(x["uid"]).cidade, agora)) for x in g]
        x, s = next(((x, s) for x, s in que if s), (None, ""))
        if not s:
            return False
        reg("live", "embarcou", quem=x["nome"], situacao=s)
        asyncio.create_task(self.mandar(tipo="live", preparar=1))
        if s == "voa":
            self.voar(self.viajantes.proximo(agora))
            return True
        self.atender({"tipo": "presente", "quem": x["nome"] if x["nome"] != filtro.ANONIMO else "", "texto": "passeio de trenó", "festa": False})
        fala = filtro.frase(self.sorteio("voo_" + s, voo.CHAMA if s == "pergunta" else voo.PROXIMO), x["nome"])
        self.dizer([(fala, "carinhoso", [{"nome": "coracoes"}] + ([{"nome": "corpo", "jeito": "derrete", "seg": 6}] if s == "proximo" else []))])
        return True

    def voar(self, v):
        self.atender({"tipo": "presente", "quem": v["nome"] if v["nome"] != filtro.ANONIMO else "", "texto": f"passeio de trenó até {v['lugar']['nome']}", "festa": False})
        reg("live", "voo", quem=v["nome"], lugar=v["lugar"]["nome"], uf=v["lugar"]["uf"], sorteado=not v["dela"])
        self.cancelar()
        self.gerando = True
        self.tarefa = asyncio.create_task(self._voar(self.vez, v))

    async def _voar(self, vez, v):
        x, chegada = v["lugar"], None
        fim = filtro.frase(self.sorteio("voo_chega", voo.CHEGA), v["nome"], c=x["nome"])
        try:
            if not filtro.fala_ok(fim):
                wav, dur, vis = await self.som(fim)
                self.n += 1
                i = f"p{self.n}-{int(time.time()) % 100000}"
                self.sons[i] = wav
                chegada = {"t": fim, "audio": f"/audio/{i}.wav", "dur": dur, "v": vis}
        except Exception as e:                               # sem voz ele voa do mesmo jeito
            reg("live", "voz_falhou", texto=fim, erro=type(e).__name__)
        if vez != self.vez:
            return
        parte = filtro.frase(self.sorteio("voo_parte" if v["dela"] else "voo_sorteia", voo.PARTE if v["dela"] else voo.SORTEIA), v["nome"], c=x["nome"])
        self.dizer([(parte, "alegre", [{"nome": "passeio", "lugar": x["nome"], "regiao": x["regiao"], "lat": x["lat"], "lon": x["lon"], "dela": v["dela"], "chegada": chegada}])])

    def responder_comentario(self, c, agora):
        p = self.fila.pessoa(c["uid"])
        espera = agora - self.ia_em[-1] if self.ia_em else float("inf")
        # Pergunta de quem mandou presente vai sempre para a IA; o resto respeita o limite por minuto.
        ia = self.usar_ia and self.conectada and (espera >= self.intervalo_ia or bool(c["pres"]) and filtro.pergunta(c["texto"]))
        self.no_balcao, self.mostrou_renas = True, False
        if sac.tema_de(c["texto"]) == "ver_renas":
            self.pausa = 6.                                  # dá tempo de chegar e de mostrar
        voltou = self.cena.lugar != "centro" and not sac.fala_de_rena(c["texto"])
        self.atender({"tipo": "comentario", "quem": p.nome if p.nome != filtro.ANONIMO else "Alguém da live", "texto": "uma pergunta sobre política" if filtro.proibida(c["texto"]) == "política" else c["texto"]})
        self.responder({"evento": "comentario", "uid": c["uid"], "pessoa": p.nome, "texto": c["texto"], "iguais": c["iguais"], "mandou_presente": c["pres"], "_ia": ia, "_voltou": voltou, "_sorteado": bool(c.get("sorteado"))})

    def sozinho(self, agora):
        """O normal da live: ele vai contando causos. Sai do balcão só com a live parada há muito tempo."""
        quieto = agora - self.ultimo_publico
        if agora - self.ultimo_fim < (25. if quieto > DESCANSA else self.pausa):
            return
        self.atender(None)
        self.sozinho_n += 1
        longe = quieto > PASSEIA
        self.pausa = random.uniform(*(SEM_PUBLICO if longe else PAUSA))
        self.passeios = self.passeios + 1 if longe else 0
        if self.mamae and agora - self.fim_cena >= self.intervalo_cena and self.fazer_cena(self.proxima_cena(), agora):
            return
        if self.cena.lugar == "renas" and not longe and not self.mostrou_renas:
            self.mostrou_renas = True                        # alguém pediu para vê-las: um causo ali antes de voltar
            self.dizer([self.sorteio("com_renas", sac.COM_RENAS)])
            return
        fala = self.passeios == 1 or (self.sozinho_n % 4 == 1 if quieto > DESCANSA else self.sozinho_n % 4 != 0)
        if not fala:                                         # nem toda pausa pede fala: às vezes ele só faz um gesto
            self.ultimo_fim = agora
            asyncio.create_task(self._so_agir(self.sorteio("mudo_longe", sac.MUDO_PASSEIO) if longe else self.sorteio("mudo", sac.MUDO)))
            return
        lista = [x for x in sac.SOZINHO if longe or x[0] not in sac.PASSEIO]
        a_dois = self.mamae and self.passeios != 1 and self.tipo_antes != "dupla"      # um papo a dois, um causo dele
        if a_dois:
            lista = dupla.CONVERSAS
        if self.passeios == 1:                               # a primeira saída é sempre para as renas ou o trenó
            lista = [x for x in lista if x[0] == "renas"]
        tipo, falas = self.causo(lista, agora)
        if a_dois and random.random() < .5:                  # conversam andando pela oficina
            onde = random.choice([x for x in ("arvore", "lareira", "bancada", "poltrona", "renas") if x != self.cena.lugar])
            falas = [(falas[0][0], falas[0][1], [f"ir:{onde}", *falas[0][2]]), *falas[1:]]
        elif (a_dois or not longe) and self.cena.lugar != "centro":
            falas = [(falas[0][0], falas[0][1], ["ir:centro", *falas[0][2]]), *falas[1:]]
        # Causo novo da IA só com público e quando ela está sobrando: a vez dela é de quem mandou presente.
        if self.usar_ia and self.conectada and quieto < PASSEIA and (not self.ia_em or agora - self.ia_em[-1] >= self.intervalo_ia * 2):
            self.no_balcao = True
            self.responder({"evento": "conversa" if self.mamae else "sozinho", **({"na_live": self.na_live()} if self.mamae else {}), "assunto": self.tema or (self.sorteio("assunto_dupla", dupla.ASSUNTOS) if self.mamae else self.sorteio("assunto", sac.ASSUNTOS)), "ja_contou": list(self.ditas)[:18 if self.mamae else 6], "_ia": True, "_prontas": falas})
            return
        self.dizer(falas)

    def na_live(self):
        """Até três nomes de quem entrou ou comentou há pouco, para a conversa ter gente de verdade."""
        return random.sample(self.presentes_agora, min(3, len(self.presentes_agora)))

    def causo(self, lista, agora):
        """Um que ainda não contou; se já contou todos, um dos mais antigos. Evita dois seguidos do mesmo estilo."""
        novos = [x for x in lista if x[1][0][0] not in self.contados]
        if not novos:
            novos = sorted(lista, key=lambda x: self.contados[x[1][0][0]])[:max(1, len(lista) // 4)]
        x = random.choice([x for x in novos if x[0] != self.tipo_antes] or novos)
        self.tipo_antes, self.contados[x[1][0][0]] = x[0], agora
        return x

    async def _so_agir(self, brutas):
        for a in self.cena.filtrar(brutas):
            await self.mandar(tipo="live", fazer=a)

    def atender(self, quem):
        self.atual = quem
        asyncio.create_task(self.mandar(tipo="live", atende=quem))

    # ------------------------------------------------------ IA ou frase pronta
    async def _responder(self, vez, evento, med):
        self._disse = []
        self._politica = bool(filtro.POLITICA.search(filtro.plano(evento.get("texto", ""))))
        await super()._responder(vez, evento, med)
        if evento.get("uid") and self._disse and vez == self.vez:
            self.fila.respondeu(evento["uid"], evento["texto"], " ".join(self._disse))

    _disse = ()
    _politica = False

    async def _produzir(self, evento, fila, med):
        if evento.get("_sorteado"):                          # o sorteado sempre vê um presente na tela
            fila = brinde.ComBrinde(fila, brinde.escolher(evento["texto"], evento["pessoa"], self.sorteio))
        limpo = {k: v for k, v in evento.items() if k[0] != "_" and k not in ("uid", "iguais") and v != ""}
        if evento.get("_voltou"):                            # estava passeando: volta para o balcão antes de atender
            t, emocao, a = self.sorteio("volta", sac.VOLTA)
            fila.put_nowait((t, emocao, ["ir:centro", *a]))
        if evento.get("_sorteado"):
            t, emocao, a = self.sorteio("pesca", sac.PESCA)
            fila.put_nowait((t, emocao, a))
        evento = {**evento, "_voltou": False, "_sorteado": False}
        mamae = self.mamae and self.cena.lugar in ("centro", "bancada") or self.mamae and evento["evento"] == "conversa"
        if not evento.get("_ia"):
            try:
                falas, nome, tchau = (evento["_prontas"], "", False) if "_prontas" in evento else self.roteiro.responder(evento, self.ultima_fala)
                for texto, emocao, a in falas:
                    for j, x in enumerate([texto] if vz.chave(texto) in self.cache else self.partir(texto)):
                        fila.put_nowait((x, emocao, a if j == 0 else []))
                if mamae and evento.get("texto") and random.random() < .45 and sac.tema_de(evento["texto"]) not in dupla.SEM_EMENDA:
                    fila.put_nowait(self.sorteio("emenda", dupla.EMENDA))
                fila.put_nowait((nome, tchau))
            except Exception as e:
                falha("frase pronta", e, evento=evento)
            finally:
                fila.put_nowait(None)                        # sem isto a live ficaria muda
            return
        p = self.fila.pessoa(evento["uid"]) if "uid" in evento else None
        if p and p.historia:
            limpo["conversa_com_ela"] = [{"ela": a, "noel": b} for a, b in p.historia]
        if filtro.pergunta(evento.get("texto", "")):
            limpo["hoje"] = time.strftime("%d/%m/%Y")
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
        if mamae:
            limpo["mamae_noel"] = True
        await super()._produzir(limpo, dupla.SeparaVozes(fila, mamae), med)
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
        ela, marcado, texto = dupla.dela(texto), texto, dupla.limpa(texto)
        if m := filtro.fala_ok(texto, self._politica):
            reg("live", "fala_barrada", texto=texto, motivo=m)
            self._evento("barrada", "Noel", texto, "bloqueado", m)
            return True
        if self.no_balcao:                                   # atendendo, só sai do balcão se pediram
            pediu = self.atual["texto"] if self.atual else ""
            acoes_ = [a for a in acoes_ if not (isinstance(a, str) and a.startswith("ir:")) or a == "ir:centro" or a == "ir:renas" and sac.fala_de_rena(pediu)]
        if any(isinstance(a, dict) and a["nome"] == "passeio" for a in acoes_):
            self.pendentes["passeio"] = relogio() + 90          # em voo não puxa assunto; o palco renova e avisa o fim
        try:
            som = som or await self.som(marcado)
        except Exception as e:                               # sem memória para a voz: a graça do presente acontece mesmo assim
            reg("live", "voz_falhou", texto=texto, erro=type(e).__name__)
            self._evento("aviso", "Noel", texto, "sem voz", "faltou memória no computador")
            if vez == self.vez:
                await self._so_agir(acoes_)
                await asyncio.sleep(max(3, len(texto) / 14))  # o tempo que a fala levaria: não queima os causos nem força a voz
            return True
        self._ela = ela
        try:
            ok = await super().enviar_fala(vez, texto, emocao, acoes_, som)
        finally:
            self._ela = False
        if ok:
            self.ditas.appendleft(marcado)
            if isinstance(self._disse, list):
                self._disse.append(marcado)
        return ok

    async def foto_presente(self, req):
        """Na festa, busca foto na internet. Ao vivo não: poderia aparecer imagem imprópria ou de terceiros. O palco usa a caixa."""
        raise web.HTTPNotFound()

    def abrir_conversa(self):
        self.modo, self.ja_abriu = "conversa", True
        self.ultimo_publico = self.ultimo_sorteio = relogio()
        self.dizer([self.sorteio("aberturas_live", sac.ABERTURAS)], riso=True)

    async def do_palco(self, m):
        if m.get("tipo") == "passeio_vivo" and "passeio" in self.pendentes:
            self.pendentes["passeio"] = relogio() + 20
            return
        if m.get("tipo") == "passeio_fim":
            self.viajantes.voltou, self.cena.lugar = relogio(), "centro"
            if self.pendentes.pop("passeio", None) and self.modo == "conversa":
                self.dizer([(self.sorteio("voo_preguica", voo.PREGUICA) if m.get("falhou") else self.sorteio("voo_volta", voo.VOLTA), "riso", [])])
            return
        t = m.get("tipo")
        if t == "mamae":
            self.mamae_ate = relogio() + 15
            return
        if t in ("texto", "presenca", "gesto_convidado", "musica"):
            return                                           # caminhos da festa que não existem aqui
        if t == "iniciar":
            await self.mandar(tipo="live", musica=self.musica_fundo, menu=self.menu())
        if t == "iniciar" and self.modo == "pausado":
            self.retomar = None                              # "calar agora" é para calar: não repete a frase cortada
        await super().do_palco(m)

    def menu(self):
        return [list(x[1:]) for x in pr.MENU] if self.ver_menu else []

    # ------------------------------------------------------ painel
    def resumo(self):
        filas, duvidas = self.fila.lista()
        agora = relogio()
        cota = self.codex._cota[0] if self.codex._cota else None
        return {"modo": self.modo, "pronto": self.pronto, "palco": len(self.clientes), "estado": self.estado_atual, "falando": bool(self.pendentes), "atual": self.atual,
                "fila": filas[:25], "na_fila": len(filas), "duvidas": duvidas, "eventos": list(self.eventos)[:30], "ditas": list(self.ditas)[:12], "conta": self.fila.conta,
                "presentes": self.presentes.total, "tema": self.tema, "musica": self.musica_fundo, "menu": self.ver_menu, "sortear": self.sortear_min, "sorteio_em": max(0, round(self.ultimo_sorteio + self.sortear_min * 60 - agora)) if self.sortear_min else None, "cena_sim": self.simulador.cena, "tiktok": self.leitor.resumo(), "bloqueados": len(self.fila.bloqueados),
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
        elif f == "cena" and m.get("cena") in dict(cenas.NOMES):
            self.cenas_pedidas.appendleft((m["cena"], None, relogio()))
        elif f == "tema":
            self.tema = " ".join(str(m.get("texto", "")).split())[:160]
        elif f == "sortear":
            self.sortear_min = max(0., min(60., float(m.get("minutos") or 0)))
        elif f == "musica":
            if "ligada" in m:
                self.musica_fundo["ligada"] = bool(m["ligada"])
            if "volume" in m:
                self.musica_fundo["volume"] = max(0, min(100, int(m["volume"])))
            await self.mandar(tipo="live", musica={**self.musica_fundo, "proxima": bool(m.get("proxima"))})
        elif f == "menu":
            self.ver_menu = bool(m.get("ver"))
            await self.mandar(tipo="live", menu=self.menu())
        elif f == "ia":
            self.usar_ia = bool(m.get("usar"))
        elif f == "tiktok":
            if m.get("ligar"):
                self.simulador.desligar()                    # público de mentira nunca se mistura com o de verdade
                self.fila.itens.clear()
                self.presentes.abertas.clear()
                self.presentes.prontas.clear()
                await self.mandar(tipo="live", simulacao=False)
                await self.leitor.ligar(m.get("nome"))
            else:
                await self.leitor.desligar()
        elif f in ("simular", "presente_teste", "comentario_teste") and self.leitor.nome:
            return                                           # conectado: os testes ficam travados
        elif f == "simular":
            self.simulador.ligar(m.get("cena"))
            await self.mandar(tipo="live", simulacao=bool(self.simulador.cena))
        elif f == "presente_teste":
            await self.mandar(tipo="live", simulacao=True)
            await self.simulador.rajada(str(m.get("presente")), max(1, min(200, int(m.get("vezes") or 1))), passo=.05)
        elif f == "comentario_teste":
            await self.mandar(tipo="live", simulacao=True)
            self.receber({"tipo": "comentario", "uid": "teste:" + str(m.get("nome")), "apelido": str(m.get("nome") or "Teste"), "texto": str(m.get("texto", ""))})
            if m.get("presente"):
                self.receber({"tipo": "presente", "uid": "teste:" + str(m.get("nome")), "apelido": str(m.get("nome") or "Teste"), "presente": "Rose", "quantidade": 1, "fim": True})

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
            await self.leitor.desligar()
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
