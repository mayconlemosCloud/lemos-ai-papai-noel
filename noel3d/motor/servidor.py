"""Motor do Papai Noel 3D: HTTP + WebSocket em 127.0.0.1:8790, escuta, conversa e voz.

python servidor.py [--simulado] [--sem-microfone] [--porta 8790] [--whisper cpu|cuda] [--voz cpu|cuda]
"""
import argparse
import asyncio
import contextvars
import json
import mimetypes
import os
import re
import shutil
import sys
import time
import urllib.parse
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from aiohttp import WSMsgType, web

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cerebro as cb                                                      # noqa: E402
import codex as cx                                                        # noqa: E402
import escuta as es                                                       # noqa: E402
import voz as vz                                                          # noqa: E402
from registro import abrir as abrir_registro, conversa, falha, reg, vigiar_computador      # noqa: E402
import conversas                                                       # noqa: E402
import imagens                                                         # noqa: E402
import musica                                                          # noqa: E402
import registro                                                        # noqa: E402
import graca                                                           # noqa: E402
import teatro                                                          # noqa: E402
import visitas                                                         # noqa: E402
from acoes import Cena, mandou_parar, plano                                             # noqa: E402
from passeio import ONDE, PERGUNTA, Viagem, quer_passear

WEB = AQUI.parent / "web"
CONTA_DAQUI = AQUI.parent / ".conta"                             # login do dono deste computador, feito pela tela
for ext, tipo in {".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm",
                  ".glb": "model/gltf-binary", ".gltf": "model/gltf+json", ".task": "application/octet-stream",
                  ".tflite": "application/octet-stream", ".hdr": "application/octet-stream", ".ktx2": "image/ktx2",
                  ".json": "application/json", ".css": "text/css", ".html": "text/html", ".webp": "image/webp",
                  ".mp3": "audio/mpeg", ".wav": "audio/wav", ".svg": "image/svg+xml", ".woff2": "font/woff2",
                  ".bin": "application/octet-stream"}.items():
    mimetypes.add_type(tipo, ext)            # o registro do Windows às vezes traz .js como text/plain

CAUDA = .35                 # s de microfone fechado depois da voz do Noel
SILENCIO_1, SILENCIO_2, SILENCIO_FIM = 13., 22., 32.
SEM_NINGUEM = 25.
relogio = time.perf_counter


PARA_ELE = re.compile(r"\bnoel\b|\b(toca|toque|tocar|quero ouvir)\b \w+|\b(para|pare|parar|desliga|desligar|chega|troca|trocar|muda|outra|proxima|abaixa)\b.*\b(musica|som|essa|outra)\b|^(ta bom |ta |ja |pode |ai |ok |agora )*(para|pare|parar|chega|desliga|deu|outra|proxima)( ja| ai| agora| chega| por favor)*$")


SITES = {x.strip() for x in os.environ.get("NOEL_SITE", "").split(",") if x.strip()}   # site publicado em outro endereço (ex.: papai-noel.vercel.app)


class Motor:
    def __init__(self, simulado=False, microfone=True, whisper=None, fonte=None, onde_voz=None, base=None, casa=None, leve=False):
        self.simulado, self.microfone, self.fonte = simulado, microfone, fonte
        self.clientes = set()
        self.tvs = {}                             # TVs ligadas (conexão -> nome): só recebem o vídeo pronto do aparelho da pessoa
        self.base = base                          # modo servidor: a visita usa a voz e a escuta que já estão carregadas
        self.caixa = {"c": None}                  # código da conversa nos registros
        self.som_do_navegador = None              # modo servidor: por aqui entra a voz da pessoa
        if leve:                                  # servidor simples, sem placa de vídeo
            whisper, onde_voz = whisper or "cpu", onde_voz or "cpu"
            imagens.DESCANSA = 120
        elif not base:
            vz.preparar_gpu()
        self.voz = base.voz if base else vz.Voz(2 if leve else 4, onde_voz)
        self.transcritor = base.transcritor if base else es.Transcritor(whisper, threads=2 if leve else 4)
        self.codex = cx.Codex(casa or CONTA_DAQUI)      # login feito pela tela, separado do Codex do computador
        self.conectada = False
        self.luna = cb.Luna(self.codex)
        self.plano = None                         # plano da conta que entrou pela tela
        self.evento_atual = self.retomar = None
        self.sorteio = cb.Sorteio()
        self.roteiro = cb.Roteiro(self.sorteio, imagens.adiantar, imagens.pronta)
        self.sons = OrderedDict()                 # id -> wav
        self.cache = base.cache if base else {}   # chave -> (wav, dur, visemas)
        self._ex_voz = base._ex_voz if base else ThreadPoolExecutor(1, "voz")
        self.escuta = None
        self.pronto = False
        self.modo = "parado"                      # parado | ocioso | conversa | pausado
        self.estado_atual = ("carregando", "Acendendo as luzes do Polo Norte")
        self.n = 0
        self.tarefa = None
        self.vez = 0                              # muda quando uma resposta é cancelada
        self.pendentes = OrderedDict()            # falas enviadas e ainda não terminadas: id -> prazo
        self.gerando = False
        self.pessoas = None                       # None = câmera não informou
        self.vazio_desde = None
        self.medidas = deque(maxlen=200)
        self.reiniciar_memoria()

    def reiniciar_memoria(self):
        self.cena = Cena()
        self.roteiro.zerar()
        self.musica = None                        # título do que está tocando
        self.nomes = []
        self.historia = deque(maxlen=8)
        self.silencios = 0
        self.calado_desde = relogio()
        self.riso_ha = 9
        self.falhas_ouvir = 0
        self.ultima_fala = ""
        self.viagem = Viagem()
        self.teatro = teatro.Teatro()             # ceninhas com a Mamãe Noel
        self.voou = ""                            # até onde já foi o passeio de trenó
        self.turnos, self.convidou = 0, None     # respostas da IA e em qual delas sugeriu o passeio
        self.ultimo_gesto = {}
        self.ja_abriu = False
        self.luna.esquecer()

    # ------------------------------------------------------ mensagens
    async def mandar(self, **m):
        if m["tipo"] != "nivel":
            reg("motor", "enviou_" + m["tipo"], telas=len(self.clientes), **{k: v for k, v in m.items() if k not in ("tipo", "visemas", "audio")})
        txt = json.dumps(m, ensure_ascii=False)
        for ws in list(self.clientes):
            try:
                await ws.send_str(txt)
            except Exception:
                self.clientes.discard(ws)

    async def estado(self, valor, texto=None):
        if self.simulado:
            texto = "MODO SIMULADO (respostas de teste, sem IA)" + (f": {texto}" if texto else "")
        if (valor, texto) == self.estado_atual:
            return
        self.estado_atual = (valor, texto)
        await self.mandar(tipo="estado", valor=valor, **({"texto": texto} if texto else {}))

    # ------------------------------------------------------ preparação
    async def aquecer(self):
        """Carrega um modelo por vez para não lotar a memória."""
        t = relogio()
        laco = asyncio.get_running_loop()
        await self.estado("carregando", "Acendendo as luzes do Polo Norte")
        ligar = None if self.simulado or self.so_escuta else asyncio.create_task(self._ligar_codex())
        try:
            fixas = cb.ABERTURAS + cb.ESPERA + cb.FALHA + cb.REPETIR + cb.VOLTAS + cb.RECOLHER + [cb.TCHAU]
            fixas += [s[0] for s in cb.SILENCIO] + [f[0] for _, fs, _ in cb.ROTEIRO for f in fs] + [f[0] for f in cb.SOLTAS]
            await laco.run_in_executor(self._ex_voz, self._cache_do_disco, fixas)
            await laco.run_in_executor(self._ex_voz, self.voz.carregar)
            await laco.run_in_executor(self._ex_voz, self.voz.sintetizar, "Que alegria, vamos ver as renas?")
            print(f"[motor] voz pronta em {relogio()-t:.1f}s ({self.voz.onde})", flush=True)
        except Exception as e:
            await self.estado("erro", "Não consegui carregar a voz")
            print("[motor] voz:", repr(e), flush=True)
            return
        if self.so_escuta:                                    # modo servidor: carrega a escuta, mas não toca no microfone daqui
            try:
                await laco.run_in_executor(None, self.transcritor.carregar)
                print(f"[motor] escuta pronta em {relogio()-t:.1f}s ({self.transcritor.onde})", flush=True)
            except Exception as e:
                print("[motor] escuta:", repr(e), flush=True)
                await self.estado("erro", "Não consegui carregar a escuta")
                return
        elif self.microfone or self.fonte:
            try:
                await laco.run_in_executor(None, self.transcritor.carregar)
                print(f"[motor] escuta pronta em {relogio()-t:.1f}s ({self.transcritor.onde})", flush=True)
                self.escuta = es.Escuta(self.transcritor, lambda a, b: laco.call_soon_threadsafe(self._da_escuta, a, b), self.fonte)
                self.escuta.dica = self.dica
                self.escuta.start()
            except Exception as e:
                print("[motor] escuta:", repr(e), flush=True)
                await self.estado("erro", "Não consegui carregar a escuta")
                return
        if ligar:
            await ligar
        self.pronto = True
        if self.modo == "parado":
            await self.estado("ocioso", "Pronto")
        elif self.modo == "conversa":
            self.abrir_conversa()
        self._fundo = asyncio.create_task(self._completar_cache(fixas))

    # ------------------------------------------------------ modo servidor: uma visita
    def comecar_visita(self):
        self._tarefas = [asyncio.create_task(self._preparar_visita()), asyncio.create_task(self.ritmo())]

    async def _preparar_visita(self):
        while not self.base.pronto:
            if self.base.estado_atual[0] == "erro":
                return await self.estado("erro", "O Papai Noel não conseguiu acordar")
            await asyncio.sleep(.3)
        self.riso = self.base.riso
        laco, ctx = asyncio.get_running_loop(), contextvars.copy_context()
        self.escuta = es.Escuta(self.transcritor, lambda a, b: laco.call_soon_threadsafe(self._da_escuta, a, b, context=ctx),
                                lambda por: setattr(self, "som_do_navegador", por))
        self.escuta.dica = self.dica
        self.escuta.start()
        self.pronto = True
        if self.modo == "parado":
            await self.estado("ocioso")
        elif self.modo == "conversa":
            self.abrir_conversa()

    async def encerrar_visita(self):
        """A pessoa foi embora: desliga tudo o que era dela e apaga o login."""
        self.cancelar()
        conversa(False)
        if self.escuta:
            self.escuta.parar.set()
        for x in self._tarefas:
            x.cancel()
        try:
            if self.codex.p and Path(self.codex.casa) != CONTA_DAQUI:    # a conta guardada neste computador continua conectada
                await self.codex.sair()
        except Exception as e:
            falha("sair da conta da visita", e)
        await self.codex.fechar()
        if Path(self.codex.casa) != CONTA_DAQUI:                 # o login guardado neste computador nunca é apagado
            await asyncio.to_thread(shutil.rmtree, self.codex.casa, True)

    @staticmethod
    def mesma_origem(req, exigir=True):
        """Outra página da internet não pode comandar o motor em nome da pessoa."""
        o = req.headers.get("Origin")
        return (not exigir) if not o else urllib.parse.urlparse(o).netloc in {req.host, *SITES}

    async def _ligar_codex(self):
        try:
            await self.usar_conta(await self.codex.conta())
            if not self.conectada:
                print("[motor] ninguém entrou com o ChatGPT ainda", flush=True)
                return
            await self.luna.preparar()
            print("[motor] Codex pronto; cota:", await self.codex.cota(), flush=True)
        except Exception as e:
            print("[motor] Codex indisponível agora:", repr(e)[:200], flush=True)
            falha("ligar a IA", e)

    async def usar_conta(self, conta):
        """Só vale a conta que entrou pela tela. O login do Codex que já existir no computador nunca é usado."""
        novo = (conta or {}).get("plano") if conta else None
        if bool(conta) != self.conectada or novo != self.plano:
            self.cancelar()
            self.luna.esquecer()
            self.historia.clear()
            reg("motor", "conta_mudou", conectada=bool(conta), plano=novo)
        self.conectada, self.plano = bool(conta), novo

    async def checkup(self):
        """Confere cada peça de verdade. O sinal para a IA gasta uma pergunta mínima, e só se houver cota."""
        r = {}
        for _ in range(60):                                  # voz e microfone ainda podem estar carregando
            if self.pronto or self.estado_atual[0] == "erro":
                break
            await asyncio.sleep(.5)
        r["voz"] = {"ok": bool(self.voz.onde), "texto": "Pronta" if self.voz.onde else "Não carregou"}
        r["mic"] = {"ok": self.mic_ok, "texto": "Pronto para ouvir" if self.mic_ok else "Não encontrei um microfone funcionando"}
        if self.simulado:
            r["ia"] = {"ok": False, "texto": "Modo de teste, sem IA"}
            return r
        try:
            await self.usar_conta(await self.codex.conta())  # pergunta de novo: não confia no que lembrava
            if not self.conectada:
                raise cx.ErroCodex("a conta não está mais conectada")
            sit, usado = await self.codex_cota()
            if sit == "limite":
                volta = self.codex.volta_as()
                r["ia"] = {"ok": False, "limite": True, "texto": f"Cota do plano em {round(usado)}%" + (f", renova {volta}" if volta else "") + ". Até lá ele usa frases prontas."}
            else:
                s = await self.codex.sinal()
                r["ia"] = {"ok": True, "texto": f"Respondeu em {s:.1f} s".replace(".", ",")}
                await self.luna.preparar()                   # conversa principal já aberta
        except Exception as e:
            falha("check-up da IA", e)
            r["ia"] = {"ok": False, "texto": "A IA não respondeu: " + (str(e)[:140] or "demorou demais")}
        reg("motor", "checkup", **r)
        return r

    async def conta_http(self, req):
        """Tela inicial: ver, entrar, desistir ou sair da conta do ChatGPT."""
        fazer, tela = req.match_info.get("fazer"), self.codex
        if req.method == "POST" and not self.mesma_origem(req):
            raise web.HTTPForbidden()
        erro = None
        try:
            if fazer == "entrar" and self.base:                  # login de um clique: a OpenAI só devolve para este mesmo computador
                if req.host.split(":")[0] != "127.0.0.1":
                    return web.json_response({"conectada": False, "plano": None, "esperando": False, "erro": "Pelo link o login ainda não funciona. Dá para entrar sem a IA."})
                url = await tela.entrar()
                reg("motor", "login_abriu", modo="um_clique")
                return web.json_response({"esperando": True, "url": url})
            if fazer == "entrar":
                url = await tela.entrar()
                if req.query.get("abrir") != "nao":
                    await asyncio.to_thread(os.startfile, url)       # navegador do usuário, onde ele já usa o ChatGPT
                reg("motor", "login_abriu")
                return web.json_response({"esperando": True, "site": url.split("/")[2]})
            if fazer == "testar":
                return web.json_response(await self.checkup())
            if fazer == "desistir":
                await tela.desistir()
            if fazer == "sair":
                await tela.sair()
                await self.usar_conta(None)
            if tela.login.get("ok"):
                tela.login = {}
                if c := await tela.conta():
                    await self.usar_conta(c)
                    self._preparo = asyncio.create_task(self._ligar_codex())
            if fazer is None and not tela.login:
                await tela.iniciar()                         # sem o componente da OpenAI, avisa já na abertura
                if not self.conectada and self.base and Path(tela.casa) == CONTA_DAQUI and (c := await tela.conta()):
                    await self.usar_conta(c)                 # neste computador o login já estava guardado
                    self._preparo = asyncio.create_task(self._ligar_codex())
            erro = tela.login.get("erro")
            if erro:
                tela.login = {}
        except Exception as e:
            erro = str(e)[:160] or type(e).__name__
        if erro:
            reg("motor", "login_falhou", erro=erro)
        return web.json_response({"conectada": self.conectada, "plano": self.plano, "esperando": bool(tela.login.get("id")), "erro": erro})

    def _cache_do_disco(self, textos):
        for t in textos:
            k = vz.chave(t)
            w, j = vz.CACHE / f"{k}.wav", vz.CACHE / f"{k}.json"
            if w.exists() and j.exists():
                d = json.loads(j.read_text(encoding="utf-8"))
                self.cache[k] = (w.read_bytes(), d["dur"], d["visemas"])
        riso, sr = vz.ler_wav(vz.VOZ / "riso.wav")
        self.riso = ((vz.VOZ / "riso.wav").read_bytes(), round(len(riso) / sr, 3), vz.visemas_por_energia(riso, sr))

    async def _completar_cache(self, textos):
        """Sintetiza as falas fixas que faltam, só nos momentos em que ninguém espera."""
        for t in textos:
            while vz.chave(t) not in self.cache and (self.gerando or self.pendentes or self.modo == "conversa"):
                await asyncio.sleep(1)
            await self.som(t, guardar=True)
            await asyncio.sleep(.3)

    def _sintetizar(self, texto, guardar):
        a, sr, vis = self.voz.sintetizar(texto)
        r = (vz.para_wav(a, sr), round(len(a) / sr, 3), vis)
        if guardar:
            vz.CACHE.mkdir(exist_ok=True)
            k = vz.chave(texto)
            (vz.CACHE / f"{k}.wav").write_bytes(r[0])
            (vz.CACHE / f"{k}.json").write_text(json.dumps(dict(texto=texto, dur=r[1], visemas=vis), ensure_ascii=False), encoding="utf-8")
            self.cache[k] = r
        return r

    async def som(self, texto, guardar=False):
        k = vz.chave(texto)
        if k in self.cache:
            return self.cache[k]
        if r := vz.gravada(k):                               # ceninhas: ficam no disco até alguém pedir
            return r
        t = relogio()
        r = await asyncio.get_running_loop().run_in_executor(self._ex_voz, self._sintetizar, texto, guardar)
        reg("voz", "criou", texto=texto, segundos=round(relogio() - t, 3), dur=r[1] if r else None)
        return r

    # ------------------------------------------------------ falar
    @staticmethod
    def partir(texto):
        """Primeira frase separada: chega antes ao palco."""
        m = re.search(r"[.!?…]+\s+", texto)
        return [texto[:m.end()].strip(), texto[m.end():].strip()] if m and m.end() >= 6 else [texto]

    async def enviar_fala(self, vez, texto, emocao, acoes, som=None):
        if som is None:
            som = await self.som(texto)
        if vez != self.vez or not self.clientes:
            return False
        wav, dur, vis = som
        self.n += 1
        i = f"f{self.n}-{int(time.time()) % 100000}"
        self.sons[i] = wav
        while len(self.sons) > 40:
            self.sons.popitem(last=False)
        antes = max(self.pendentes.values(), default=0)
        # Rede de segurança: se o palco nunca avisar o fim, a conversa não trava.
        self.pendentes[i] = max(relogio(), antes) + dur + 7 + teatro.espera(acoes)
        if self.escuta:
            self.escuta.abrir(False)
        extra = {"simulado": True} if self.simulado else {}
        if any(a["nome"] == "passeio" for a in acoes):       # durante o voo ele não ouve nem puxa assunto
            self.pendentes["passeio"] = relogio() + 120
        elif ONDE.search(plano(texto)):
            await self.mandar(tipo="passeio_prepara")        # enquanto a pessoa responde, o palco deixa o trenó pronto
        if vz.dela(texto):
            extra["quem"] = "mamae"
        await self.mandar(tipo="fala", id=i, texto=("[SIMULADO] " if self.simulado else "") + vz.sem_marca(texto), audio=f"/audio/{i}.wav",
                          dur=dur, visemas=vis, emocao=emocao, acoes=acoes, **extra)
        self.ultima_fala = texto
        return True

    def dizer(self, frases, depois=None, riso=False):
        """Fala fixa local: [(texto, emocao, acoes_compactas)]."""
        self.cancelar()
        self.tarefa = asyncio.create_task(self._dizer(self.vez, frases, depois, riso))

    async def _dizer(self, vez, frases, depois, riso):
        self.gerando = True
        try:
            if riso:
                await self.enviar_fala(vez, "Ho ho ho!", "riso", [], self.riso)
                self.riso_ha = 0
            for texto, emocao, acoes in frases:
                acoes = self.cena.filtrar(acoes)
                partes = [texto] if vz.chave(texto) in self.cache or teatro.e_teatro(acoes) else self.partir(texto)
                for j, p in enumerate(partes):
                    await self.enviar_fala(vez, p, emocao, acoes if j == 0 else [])
            self.historia.append(("[noel]", " ".join(f[0] for f in frases)))
        finally:
            if vez == self.vez:
                self.gerando = False
                if depois:
                    depois()
                await self.talvez_ouvir()

    def cancelar(self):
        if self.gerando or self.pendentes:
            reg("motor", "cancelou", pendentes=list(self.pendentes), gerando=self.gerando)
        self.vez += 1
        self.gerando = False
        self.pendentes.clear()
        if self.tarefa and not self.tarefa.done():
            self.tarefa.cancel()

    # ------------------------------------------------------ responder
    def responder(self, evento, med=None):
        reg("motor", "vai_responder", evento=evento, contexto=self.contexto())
        self.evento_atual = evento
        self.cancelar()
        self.tarefa = asyncio.create_task(self._responder(self.vez, evento, med or {"t0": relogio()}))

    async def _responder(self, vez, evento, med):
        self.gerando = True
        if self.escuta:
            self.escuta.abrir(False)
        aviso = None
        dito = []
        tchau = False
        await self.estado("pensando")
        fila = asyncio.Queue()
        produtor = asyncio.create_task(self._produzir(evento, fila, med))
        try:
            espera = 2.6 if evento["evento"] == "fala" and not self.simulado else None
            while True:
                try:
                    item = await asyncio.wait_for(fila.get(), espera)
                except asyncio.TimeoutError:
                    espera = None                          # um único "deixa eu pensar" por resposta
                    t = self.sorteio("espera", cb.ESPERA)
                    if vz.chave(t) in self.cache:
                        self.so_enrolou = True
                        await self.enviar_fala(vez, t, "curioso", [{"nome": "gesto", "qual": "pensar"}])
                    continue
                espera = None
                if item is None:
                    break
                if isinstance(item, str):
                    aviso = item
                    continue
                if len(item) == 2:
                    nome, tchau = item
                    reg("ia", "fim", nome=nome, despedida=tchau)
                    if nome and nome not in self.nomes:
                        self.nomes = (self.nomes + [nome])[-12:]
                    continue
                texto, emocao, brutas = item
                texto = vz.limpar(texto)
                if not texto:
                    continue
                acoes = self.cena.filtrar(brutas)
                reg("ia", "frase", texto=texto, emocao=emocao, acoes_pedidas=brutas, acoes_aceitas=acoes)
                if emocao == "riso" and self.riso_ha >= 3:
                    self.riso_ha = 0
                    if await self.enviar_fala(vez, "Ho ho ho!", "riso", [], self.riso):
                        med.setdefault("t_primeiro_som", relogio())
                t = relogio()
                som = await self.som(texto)
                med.setdefault("sintese_1a", round(relogio() - t, 3))
                if not await self.enviar_fala(vez, texto, emocao, acoes, som):
                    return
                self.so_enrolou = False
                med.setdefault("t_primeira_fala", relogio())
                med.setdefault("t_primeiro_som", med["t_primeira_fala"])
                dito.append(texto)
            self.riso_ha += 1
            self.turnos += 1
            if any("passeio" in x.lower() for x in dito):
                self.convidou = self.turnos
            self.historia.append((evento.get("texto") or f"[{evento['evento']}]", " ".join(dito)))
        finally:
            produtor.cancel()
            if vez == self.vez:
                self.gerando = False
                self._medir(evento, med)
                if tchau:
                    self.modo = "ocioso"
                    self.vazio_desde = None
                    self.despediu = relogio()
                if aviso:
                    self.aviso = aviso
                else:
                    self.aviso = None
                await self.talvez_ouvir()

    aviso = None
    so_escuta = False
    mic_ok = False
    so_enrolou = False
    despediu = -99.

    async def _produzir(self, evento, fila, med):
        """Coloca na fila frases, (nome, despedida), um aviso (str) e None no fim."""
        try:
            motivo = None
            if self.simulado:
                await asyncio.sleep(.5)
                motivo = "simulado"
            elif not self.conectada:
                motivo = "Falas fixas, sem IA: ninguém entrou com o ChatGPT"
            else:
                t = relogio()
                sit, usado = await self.codex_cota()
                med["cota"] = round(relogio() - t, 3)
                med["cota_pct"] = usado
                if sit == "limite":
                    motivo = f"Falas fixas, sem IA: a cota do ChatGPT está em {usado}% (limite de segurança {cx.LIMITE}%)"
                elif sit == "desconhecida":
                    motivo = "Falas fixas, sem IA: não consegui consultar a cota do ChatGPT"
            if motivo:
                reg("ia", "sem_ia", motivo=motivo)
            if motivo is None:
                med["t_ia"] = relogio()
                saiu = False
                try:
                    async for item in self.luna.falar({**evento, **self.contexto()}, self.memoria()):
                        if len(item) == 3 and not saiu:
                            saiu = True
                            med["ia_1a_frase"] = round(relogio() - med["t_ia"], 3)
                        fila.put_nowait(item)
                    med["ia_total"] = round(relogio() - med["t_ia"], 3)
                    if saiu:
                        return
                except Exception as e:
                    print("[luna] falhou:", type(e).__name__, str(e)[:160], flush=True)
                    falha("a IA não respondeu", e, evento=evento, ja_tinha_falado=saiu)
                if not saiu:
                    fila.put_nowait("A IA não respondeu. Confira a internet")
                    fila.put_nowait((self.sorteio("falha", cb.FALHA), "surpreso", []))
                return
            self.roteiro.tocando = bool(self.musica)
            falas, nome, tchau = self.roteiro.responder(evento, self.ultima_fala)
            falas = falas if tchau else self.teatro.convida(falas, self.roteiro.oferecidos)
            # O motivo (cota ou conexão) fica só no registro: na tela, quebraria a magia da festa.
            for f in falas:
                partes = [f[0]] if vz.chave(f[0]) in self.cache else self.partir(f[0])
                for j, p in enumerate(partes):
                    fila.put_nowait((p, f[1], f[2] if j == 0 else []))
            fila.put_nowait((nome, tchau))
        finally:
            fila.put_nowait(None)

    async def codex_cota(self):
        try:
            await self.codex.iniciar()
            return await self.codex.cota()
        except Exception as e:
            print("[codex]", type(e).__name__, str(e)[:120], flush=True)
            return "desconhecida", None

    def contexto(self):
        c = {"noel_esta": self.cena.lugar}
        if self.pessoas is not None:
            c["pessoas_na_camera"] = self.pessoas
        if self.nomes:
            c["nomes_conhecidos"] = self.nomes
        if self.musica:
            c["musica_tocando"] = self.musica
        if self.turnos >= 6 and not self.teatro.chamou:
            c["mamae_noel"] = f'ainda não apareceu; se couber, ofereça uma vez, com estas palavras: "{teatro.CONVITE[0]}"'
        if self.voou:
            c["passeio_de_treno"] = f"já aconteceu, até {self.voou}"
        elif "passeio" not in self.roteiro.feitos and not self.musica and (self.cena.lugar == "renas" or self.turnos >= 3) and (self.convidou is None or self.turnos - self.convidou >= 7):
            c["passeio_de_treno"] = "ainda não aconteceu; bom momento para você sugerir"
        return c

    def memoria(self):
        """Só vai quando a conversa do Codex é nova (reabertura, falha ou 40 turnos)."""
        return [{"convidado": a, "noel": b} for a, b in self.historia]

    def _medir(self, ev, m):
        if "t_primeira_fala" not in m:
            return
        t0 = m.get("t_fim_voz", m.get("t0"))
        linha = {"evento": ev["evento"], "total_ate_1o_som": round(m["t_primeiro_som"] - t0, 2),
                 "total_ate_1a_frase": round(m["t_primeira_fala"] - t0, 2)}
        linha.update({k: m[k] for k in ("espera_fim", "transcricao", "cota", "cota_pct", "ia_1a_frase", "ia_total", "sintese_1a") if k in m})
        self.medidas.append(linha)
        reg("motor", "tempos", **linha)
        print("[tempo]", json.dumps(linha), flush=True)

    # ------------------------------------------------------ ouvir
    async def talvez_ouvir(self):
        """Fim de tudo o que havia para falar: reabre o microfone após uma pequena cauda."""
        if self.gerando or self.pendentes or self.modo in ("parado", "pausado"):
            return
        vez = self.vez
        self.calado_desde = relogio()
        await asyncio.sleep(CAUDA)
        if vez != self.vez or self.gerando or self.pendentes or self.modo in ("parado", "pausado"):
            return
        self.calado_desde = relogio()
        if self.escuta:
            self.escuta.abrir(True)
        await self.estado("ouvindo" if self.modo == "conversa" else "ocioso", self.aviso)

    def dica(self):
        """Quando ele acabou de perguntar a cor, a escuta espera ouvir uma cor."""
        if self.viagem.espera(self.ultima_fala):
            return es.DICA_ONDE
        return es.DICA_COR if re.search(r"\bcor\b", plano(self.ultima_fala)) and not self.musica else None

    def _da_escuta(self, tipo, d):
        if tipo != "nivel":
            reg("escuta", tipo, dados=d)
        if tipo == "ambiente":
            return
        if tipo == "nivel":
            asyncio.create_task(self.mandar(tipo="nivel", valor=d))
        elif tipo == "inicio":
            if self.musica:
                asyncio.create_task(self.mandar(tipo="atencao"))     # alguém falou: a música abaixa
            if self.conectada and self.modo == "conversa":
                asyncio.create_task(self.codex_cota())       # adianta a cota enquanto a pessoa fala
        elif tipo == "fala":
            asyncio.create_task(self.ouviu(d["texto"], {
                "t0": d["t_pronto"], "t_fim_voz": d["t_fim_voz"], "espera_fim": round(d["t_pronto"] - d["t_fim_voz"], 3),
                "transcricao": d["transcricao"]}))
        elif tipo == "nada" and d == "nao_entendi" and self.modo == "conversa" and not self.gerando and not self.pendentes:
            self.falhas_ouvir += 1
            if self.falhas_ouvir == 2 and not self.musica:                       # música cantada também cai aqui: não insiste
                self.dizer([(self.sorteio("repetir", cb.REPETIR), "curioso", [])])
        elif tipo == "microfone":
            self.aviso = None if d else "Não consegui abrir o microfone"
            self.mic_ok = bool(d)
            if not d:
                asyncio.create_task(self.estado("erro", self.aviso))
        elif tipo == "erro":
            asyncio.create_task(self.estado("erro", "A escuta parou"))
            print("[escuta] erro", d, flush=True)

    async def ouviu(self, texto, med=None):
        if self.modo in ("parado", "pausado") or self.gerando or self.pendentes:
            reg("motor", "ignorou_fala", texto=texto, porque=f"modo {self.modo}, gerando {self.gerando}, falando {bool(self.pendentes)}")
            return
        s = plano(texto)
        if self.modo == "ocioso" and not re.search(r"\b(noel|oi|ola|ei|bom dia|boa tarde|boa noite)\b", s):
            reg("motor", "ignorou_fala", texto=texto, porque="Noel em descanso e ninguém o chamou")
            return                                           # conversa da família ao fundo: não gasta cota
        if self.musica and mandou_parar(texto):              # na hora e sem gastar a IA
            reg("motor", "parou_musica", texto=texto)
            await self.mandar(tipo="ouvido", texto=texto)
            self.dizer([("Pronto, desliguei a vitrola!", "alegre", ["musica:parar"])])
            return
        if self.musica and med and "t_fim_voz" in med and not PARA_ELE.search(s):
            reg("motor", "ignorou_fala", texto=texto, porque="música tocando e ninguém chamou o Noel")
            return                                           # letra da música ou conversa da festa: não gasta cota
        self.modo = "conversa"
        self.silencios = self.falhas_ouvir = 0
        self.ja_abriu = True
        await self.mandar(tipo="ouvido", texto=texto)
        if que := self.teatro.pedido(texto, self.ultima_fala):      # roteiro pronto, sem gastar a IA
            self.encenar(que)
            return
        self.teatro.aqui = False
        if self.roteiro.livre() and not self.viagem.espera(self.ultima_fala) and (r := graca.pedido(texto, self.ultima_fala, self.sorteio)):
            self.dizer([("Tudo bem!", "carinhoso", []), self.roteiro.convite()] if r == "nao" else r)
            return
        if self.viagem.espera(self.ultima_fala) and await self.viajar(texto[:200]):
            return
        if quer_passear(texto, self.ultima_fala):             # na hora e sem gastar a IA; o passeio é de verdade, então ela não improvisa
            self.viagem = Viagem()
            self.dizer([(PERGUNTA, "curioso", [])])
            return
        self.responder({"evento": "fala", "texto": texto[:450]}, med)

    def encenar(self, que):
        """Uma ceninha com a Mamãe Noel, ou a despedida dela ("nao")."""
        self.viagem = Viagem()
        self.roteiro.assunto = None
        reg("motor", "teatro", cena=que)
        self.dizer(self.teatro.falas(que, self.sorteio) + ([self.roteiro.convite()] if que == "nao" else []))

    async def viajar(self, texto):
        """A pessoa respondeu onde mora. -> False se ela mudou de assunto. Não usa a IA."""
        self.cancelar()
        vez, self.gerando = self.vez, True
        if self.escuta:
            self.escuta.abrir(False)
        await self.estado("pensando")
        try:
            que, x = await asyncio.wait_for(asyncio.to_thread(self.viagem.ouvir, texto), 14)
        except Exception as e:
            falha("não achou o lugar do passeio", e)
            que, x = "desistir", "Ih, uma nuvem tampou o meu mapa! Daqui a pouco a gente tenta de novo."
        if vez != self.vez:
            return True
        self.gerando = False
        reg("motor", "passeio", ouviu=texto, decidiu=que, lugar=x if isinstance(x, str) else {k: x[k] for k in ("nome", "regiao")})
        if que == "outro":
            self.viagem = Viagem()
            return False
        if que == "perguntar":
            self.dizer([(x, "curioso", [])])
            return True
        self.viagem = Viagem()
        self.roteiro.feitos.add("passeio")
        self.roteiro.assunto = None
        if que == "desistir":
            self.dizer([(x, "carinhoso", []), self.roteiro.convite()])
            return True
        fim = f"Chegamos! Olha {x['nome']} lá embaixo! É aqui que você mora. Agora eu já sei o caminho!"
        self.gerando = True
        try:
            wav, dur, vis = await self.som(fim)
        finally:
            if vez == self.vez:
                self.gerando = False
        if vez != self.vez:
            return True
        self.voou = x["nome"]
        i = f"p{int(time.time() * 10) % 1000000}"
        self.sons[i] = wav
        voo = {"nome": "passeio", "lugar": x["nome"], "regiao": x["regiao"], "lat": x["lat"], "lon": x["lon"], "osm": bool(x.get("osm")), "chegada": {"t": fim, "audio": f"/audio/{i}.wav", "dur": dur, "v": vis}}
        self.dizer([(f"{x['nome']}! Deixa eu ver aqui na minha agenda... Achei! Dá tempo de um passeio antes da noite de Natal!", "alegre", [voo])])
        return True

    # ------------------------------------------------------ iniciativa
    def abrir_conversa(self):
        self.modo = "conversa"
        self.silencios = 0
        nova = not self.ja_abriu
        self.ja_abriu = True
        texto = self.sorteio("aberturas", cb.ABERTURAS) if nova and not self.nomes else self.sorteio("voltas", cb.VOLTAS)
        if nova and "ABRIU" not in self.sorteio.restam:
            texto = cb.ABERTURAS[0]                          # a primeira é a já aprovada pela família
            self.sorteio.restam["ABRIU"] = [0]
        self.dizer([(texto, "alegre", ["gesto:acenar"])], riso=True)

    async def ritmo(self):
        """Bate uma vez por segundo: silêncio, presença e falas sem retorno do palco."""
        while True:
            await asyncio.sleep(1)
            try:
                agora = relogio()
                vencidas = [i for i, p in self.pendentes.items() if agora > p]
                for i in vencidas:
                    self.pendentes.pop(i, None)
                if vencidas:
                    print("[motor] palco não confirmou o fim de", len(vencidas), "fala(s)", flush=True)
                    await self.talvez_ouvir()
                if self.modo != "conversa" or self.gerando or self.pendentes or not self.pronto:
                    continue
                if self.musica:                              # deixa a família curtir a música
                    self.calado_desde = agora
                    continue
                if self.escuta and self.escuta.ocupada:
                    self.calado_desde = max(self.calado_desde, agora - 6)
                    continue
                calado = agora - self.calado_desde
                if self.vazio_desde and agora - self.vazio_desde > SEM_NINGUEM and calado > 10:
                    self.modo = "ocioso"
                    self.cena.filtrar(["espelho:off", "neve:off"])
                    await self.estado("ocioso", self.aviso)
                elif self.silencios == 0 and calado > SILENCIO_1:
                    self.silencios = 1
                    if self.teatro.aqui:                     # perguntaram se quer outra e ninguém respondeu
                        self.encenar("nao")
                        continue
                    self.responder({"evento": "silencio", "segundos": round(calado)})
                elif self.silencios == 1 and calado > SILENCIO_2:
                    self.silencios = 2
                    self.dizer([self.sorteio("silencio", cb.SILENCIO)])
                elif self.silencios == 2 and calado > SILENCIO_FIM:
                    self.silencios = 3

                    def recolher():
                        self.modo = "ocioso"
                    self.dizer([(self.sorteio("recolher", cb.RECOLHER), "carinhoso", ["espelho:off", "ir:poltrona"])], recolher)
            except Exception as e:
                print("[ritmo]", repr(e), flush=True)
                falha("ritmo", e)

    def presenca(self, n):
        antes, self.pessoas = self.pessoas, n
        agora = relogio()
        if n == 0:
            self.vazio_desde = self.vazio_desde or agora
            return
        fora = agora - self.vazio_desde if self.vazio_desde else 0
        self.vazio_desde = None
        # Só cumprimenta quem CHEGA: alguém parado vendo TV não é chamado de novo.
        if self.modo == "ocioso" and self.pronto and not self.pendentes and agora - self.despediu > 20 and (antes == 0 and fora > 4):
            self.abrir_conversa()

    def gesto(self, qual):
        agora = relogio()
        if qual not in ("maos_para_cima", "acenou", "joinha") or not self.pronto:
            return
        if agora - self.ultimo_gesto.get(qual, -99) < (6 if qual != "acenou" else 20):
            return
        if self.modo == "ocioso" and qual == "acenou" and agora - self.despediu > 8:
            self.ultimo_gesto[qual] = agora
            self.abrir_conversa()
            return
        if self.modo != "conversa" or self.gerando or self.pendentes or (self.escuta and self.escuta.ocupada):
            return
        pediu = re.search(r"\b(maos?|bracos?)\b", plano(self.ultima_fala))
        if qual == "maos_para_cima" and not pediu and agora - self.ultimo_gesto.get(qual, -99) < 60:
            return
        if qual == "maos_para_cima" and not pediu and self.roteiro.assunto:
            return                                           # não corta o assunto com neve que ninguém pediu
        if qual == "acenou" or qual == "joinha" and "?" not in self.ultima_fala:
            return
        if qual == "joinha" and re.match(r"(e )?(quem|qual|que (jogo|nome)|o que|como|onde|por ?que|para onde)\b", plano(re.split(r"(?<=[.!?])\s+", self.ultima_fala.strip())[-1])):
            return                                           # joinha é "sim": não responde "que jogo você vai jogar?"
        self.ultimo_gesto[qual] = agora
        self.silencios = 0
        self.responder({"evento": "gesto", "gesto": qual, **({"texto": "sim (fez joinha)"} if qual == "joinha" else {})})

    # ------------------------------------------------------ palco
    async def do_palco(self, m):
        t = m.get("tipo")
        if t == "log":
            for x in (m.get("itens") or [])[:300]:
                if isinstance(x, dict) and isinstance(x.get("e"), str):
                    reg("palco", x["e"][:60], x.get("t") if isinstance(x.get("t"), (int, float)) else None, dados=x.get("d"))
            return
        reg("palco", "recebeu_" + str(t)[:40], dados={k: v for k, v in m.items() if k != "tipo"}, modo=self.modo)
        if t == "iniciar":
            if self.modo in ("parado", "ocioso"):
                if self.modo == "parado":
                    conversa(True)
                self.modo = "conversa"
                if self.pronto and not self.pendentes:
                    self.abrir_conversa()
                else:
                    await self.mandar(tipo="estado", valor=self.estado_atual[0], texto=self.estado_atual[1] or "")
            elif self.modo == "pausado":
                self.modo = "conversa"
                self.silencios = 0
                volta, self.retomar = self.retomar, None
                if isinstance(volta, dict):
                    self.responder(volta)                    # estava pensando: responde agora
                elif volta:
                    self.dizer([(volta, "alegre", [])])      # foi cortado no meio: repete a frase
                else:
                    await self.talvez_ouvir()
        elif t == "pausar":
            self.retomar = (self.ultima_fala if self.pendentes else self.evento_atual) if self.gerando or self.pendentes else None
            if self.teatro.aqui and self.retomar:            # no meio da ceninha: na volta ele pergunta, em vez de repetir uma fala solta
                self.retomar, self.teatro.aqui = teatro.OUTRA[0], False
            self.cancelar()
            self.modo = "pausado"
            if self.escuta:
                self.escuta.abrir(False)
            await self.estado("pausado")
        elif t == "sair":                                    # voltou ao menu: a próxima entrada começa do zero
            self.cancelar()
            self.reiniciar_memoria()
            self.modo = "parado"
            self.aviso = self.retomar = None
            reg("motor", "conversa_nova")
            conversa(False)
            if not self.simulado:                            # já deixa aberta outra conversa, vazia, na IA
                self._preparo = asyncio.create_task(self._ligar_codex())
            if self.escuta:
                self.escuta.com_musica(False)
                self.escuta.abrir(False)
            await self.estado("ocioso")
        elif t == "reiniciar":
            self.cancelar()
            self.reiniciar_memoria()
            if self.pronto:
                self.abrir_conversa()
        elif t == "fala_inicio" and m.get("id") in self.pendentes:
            await self.estado("falando", self.aviso)
        elif t == "fala_fim" and self.pendentes.pop(m.get("id"), None):
            if self.gerando and not self.pendentes and self.so_enrolou:
                await self.estado("pensando")
            await self.talvez_ouvir()
        elif t == "cena_viva":                               # ela está chegando ou a ceninha está andando
            for k in self.pendentes:
                self.pendentes[k] = max(self.pendentes[k], relogio() + 30)
        elif t == "mamae_falhou" and self.teatro.aqui:
            self.teatro.aqui = False
            self.dizer([(teatro.FALHOU, "riso", []), self.roteiro.convite()])
        elif t == "passeio_vivo" and "passeio" in self.pendentes:
            self.pendentes["passeio"] = relogio() + 20
        elif t == "passeio_fim" and self.pendentes.pop("passeio", None):
            if self.modo != "conversa":
                return
            if m.get("falhou"):
                self.dizer([("Ih, as renas ficaram com preguiça! Outra hora a gente voa.", "riso", []), self.roteiro.convite()])
            else:
                self.dizer([("Pronto, voltamos para o Polo Norte! O que você achou de voar comigo?", "alegre", [])])
        elif t == "musica":
            self.musica = str(m.get("titulo") or "música")[:90] if m.get("tocando") else None
            self.calado_desde = relogio()
            if self.escuta:
                self.escuta.com_musica(bool(self.musica))
            if m.get("falhou") and self.modo == "conversa" and not self.gerando:
                self.dizer([("Essa a minha vitrola não achou! Quer pedir outra?", "surpreso", [])])
        elif t == "microfone" and self.base:
            self.mic_ok = bool(m.get("ok"))
        elif t == "presenca":
            self.presenca(max(0, min(20, int(m.get("pessoas") or 0))))
        elif t == "gesto_convidado":
            self.gesto(m.get("qual"))
        elif t == "texto" and str(m.get("texto", "")).strip():
            if self.modo in ("parado", "pausado"):
                return
            if self.pendentes or self.gerando:               # digitado no meio da fala: interrompe
                self.cancelar()
            self.modo = "conversa"
            await self.ouviu(str(m["texto"])[:450], {"t0": relogio()})

    # ------------------------------------------------------ rede
    async def apresentar(self, para, **m):
        """Recados para o aparelho e a TV se acharem; o vídeo vai direto de um ao outro, sem passar aqui."""
        for x in list(para):
            try:
                await x.send_str(json.dumps({**m, "tipo": "rtc"}, ensure_ascii=False))
            except Exception as e:
                falha("recado da TV", e)

    async def ws(self, req, tv=False):
        if not self.mesma_origem(req, exigir=False):
            raise web.HTTPForbidden()                        # outra página do navegador não conversa com o motor
        ws = web.WebSocketResponse(heartbeat=20, max_msg_size=1 << 19)
        await ws.prepare(req)
        if not tv:
            self.clientes.add(ws)
        reg("motor", "tela_conectou", telas=len(self.clientes), tv=tv)
        if not tv:
            await self.apresentar(self.tvs, chama=True)      # a pessoa voltou: a TV pede a imagem de novo
        v, texto = self.estado_atual
        await ws.send_str(json.dumps({"tipo": "estado", "valor": v, **({"texto": texto} if texto else {})}, ensure_ascii=False))
        try:
            async for msg in ws:
                if msg.type == WSMsgType.BINARY:                  # 32 ms da voz da pessoa
                    if self.som_do_navegador and len(msg.data) == 2 * es.QUADRO:
                        self.som_do_navegador(np.frombuffer(msg.data, "<i2").astype("f4") / 32768)
                elif msg.type == WSMsgType.TEXT:
                    try:
                        m = json.loads(msg.data)
                        if isinstance(m, dict) and tv and m.get("tipo") == "tv_pronta":      # a pessoa já ligou o som na TV
                            self.tvs[ws] = str(m.get("tv"))[:40]
                        elif isinstance(m, dict) and m.get("tipo") == "rtc":
                            await self.apresentar(self.clientes if tv else self.tvs, **m)
                        elif isinstance(m, dict) and (not tv or m.get("tipo") == "log"):
                            await self.do_palco(m)
                    except (ValueError, TypeError) as e:
                        print("[ws] mensagem ignorada:", repr(e), flush=True)
                        falha("mensagem do palco", e, mensagem=str(msg.data)[:500])
        finally:
            self.clientes.discard(ws)
            if ws in self.tvs:                                   # a TV desligou: imagem e voz voltam para o aparelho
                await self.apresentar(self.clientes, tv=self.tvs.pop(ws), saiu=True)
            reg("motor", "tela_saiu", telas=len(self.clientes), codigo=ws.close_code)
            if not tv and not self.clientes and self.modo in ("conversa", "ocioso"):
                self.cancelar()                              # sem palco, ninguém ouve: para e não gasta cota
                conversa(False)
                self.modo = "parado"
                self.ja_abriu = bool(self.historia)
                if self.escuta:
                    self.escuta.abrir(False)
                if self.pronto:
                    await self.estado("ocioso", "Pronto")
        return ws

    async def audio(self, req):
        som = self.sons.get(req.match_info["id"])
        if som is None:
            raise web.HTTPNotFound()
        return web.Response(body=som, content_type="audio/wav", headers={"Cache-Control": "no-store"})

    async def procurar_musica(self, req):
        q = " ".join(req.query.get("q", "").split())[:80]
        if not q:
            raise web.HTTPBadRequest()
        t0 = relogio()
        try:
            v = await asyncio.wait_for(asyncio.to_thread(musica.escolher, q, bool(req.query.get("mais"))), 20)
        except Exception as e:
            reg("motor", "musica_erro", busca=q, erro=repr(e)[:200])
            raise web.HTTPBadGateway()
        reg("motor", "musica_achou", busca=q, s=round(relogio() - t0, 2), opcoes=[x["titulo"] for x in v])
        return web.json_response(v)

    async def foto_presente(self, req):
        """Foto recortada do presente que não existe em 3D. 404 = não achou uma boa: o palco usa o plano B."""
        q = " ".join(req.query.get("q", "").split())[:60]
        t0, png, d = relogio(), None, {"motivo": "demorou"}
        try:
            png, d = await asyncio.wait_for(asyncio.to_thread(imagens.achar, q), 11)
        except Exception as e:
            d = {"motivo": repr(e)[:160]}
        reg("motor", "foto_presente", pedido=q, achou=bool(png), s=round(relogio() - t0, 2), **d)
        if not png:
            raise web.HTTPNotFound()
        return web.Response(body=png, content_type="image/png", headers={"Cache-Control": "no-store"})

    async def gravacao(self, req):
        """Junta os pedaços do vídeo que o palco grava. Só o próprio palco pode enviar."""
        nome = req.match_info["nome"]
        if not self.mesma_origem(req):
            raise web.HTTPForbidden()
        pasta = Path.home() / "Videos" / "Papai Noel"
        arq = pasta / f"Papai Noel {nome}"
        parte = int(req.query.get("parte", "0"))
        if parte == 0:
            pasta.mkdir(parents=True, exist_ok=True)
        if (parte == 0) == arq.exists():
            raise web.HTTPConflict()                         # nunca escreve por cima de outro vídeo
        with open(arq, "ab") as f:
            async for bloco in req.content.iter_chunked(1 << 20):
                f.write(bloco)
        if req.query.get("fim"):
            reg("motor", "video_salvo", arquivo=str(arq), mb=round(arq.stat().st_size / 1e6, 1))
        return web.json_response({"arquivo": str(arq), "mb": round(arq.stat().st_size / 1e6, 1)})

    async def saude(self, req):
        return web.json_response({"pronto": self.pronto, "modo": self.modo, "estado": self.estado_atual, "simulado": self.simulado,
                                  "whisper": self.transcritor.onde, "voz": self.voz.onde, "turnos_ia": self.codex.turnos,
                                  "cota": self.codex._cota[0] if self.codex._cota else None, "medidas": list(self.medidas)[-20:]})

    def app(self, casa=None):
        """casa = visitas.Visitas no modo servidor; None = festa, uma tela neste computador."""
        aceitos = casa.enderecos if casa else {"127.0.0.1", "localhost"}

        @web.middleware
        async def local(req, handler):
            if req.host.split(":")[0] not in aceitos:
                raise web.HTTPForbidden()
            t = relogio()
            try:
                r = await handler(req)
            except web.HTTPException as e:
                if e.status >= 400 and req.path != "/favicon.ico":
                    reg("rede", "recusou", metodo=req.method, caminho=req.path, codigo=e.status)
                raise
            except (asyncio.CancelledError, ConnectionResetError):
                raise
            except Exception as e:
                falha(f"pedido {req.method} {req.path}", e)
                raise
            if req.path != "/ws" and relogio() - t > 1:
                reg("rede", "demorou", metodo=req.method, caminho=req.path, segundos=round(relogio() - t, 2))
            if isinstance(r, web.FileResponse) and (tipo := mimetypes.guess_type(req.path if req.path != "/" else "index.html")[0]):
                r.content_type = tipo                        # o aiohttp usa uma tabela própria, sem .glb e .task
            if not r.prepared:
                r.headers.setdefault("Cache-Control", "no-cache")
                r.headers.setdefault("X-Content-Type-Options", "nosniff")
            return r

        async def raiz(req):
            p = WEB / "index.html"
            if not p.exists():
                return web.Response(text="O palco (web/index.html) ainda não existe.", status=404)
            return web.FileResponse(p)

        async def ver_conversas(req):
            return web.Response(text=await asyncio.to_thread(conversas.pagina), content_type="text/html")

        async def ligar(app):
            def solto(laco, c):                              # erro em tarefa que ninguém esperava
                if e := c.get("exception"):
                    falha("tarefa solta: " + str(c.get("message")), e)
                laco.default_exception_handler(c)
            asyncio.get_running_loop().set_exception_handler(solto)
            reg("ia", "instrucoes", texto=cb.INSTRUCOES)     # qual prompt valia nesta sessão
            self._tarefas = [asyncio.create_task(self.aquecer()), asyncio.create_task(casa.zelador() if casa else self.ritmo())]

        async def desligar(app):
            self.cancelar()
            if self.escuta:
                self.escuta.parar.set()
            for x in self._tarefas:
                x.cancel()
            if casa:
                await casa.fechar()
            await self.codex.fechar()

        a = web.Application(middlewares=[local], client_max_size=1 << 28)
        if casa:
            casa.rotas(a)
            a.router.add_static("/", WEB)
            a.on_startup.append(ligar)
            a.on_shutdown.append(self._fechar_ws)
            a.on_cleanup.append(desligar)
            self._visitas = casa
            return a
        a.router.add_get("/", raiz)
        a.router.add_get("/ws", self.ws)
        a.router.add_get("/saude", self.saude)
        a.router.add_get("/conversas", ver_conversas)
        a.router.add_post(r"/gravacao/{nome:[0-9_-]+\.(?:mp4|webm)}", self.gravacao)
        a.router.add_get("/conta", self.conta_http)
        a.router.add_post("/conta/{fazer:entrar|desistir|sair|testar}", self.conta_http)
        a.router.add_get("/musica", self.procurar_musica)
        a.router.add_get("/foto-presente", self.foto_presente)
        a.router.add_get("/audio/{id}.wav", self.audio)
        a.router.add_static("/", WEB)
        a.on_startup.append(ligar)
        a.on_shutdown.append(self._fechar_ws)
        a.on_cleanup.append(desligar)
        return a

    async def _fechar_ws(self, app):
        casa = getattr(self, "_visitas", None)
        for m in [self, *(casa.motores.values() if casa else ())]:
            for ws in list(m.clientes):
                await ws.close()


def principal():
    p = argparse.ArgumentParser()
    p.add_argument("--simulado", action="store_true", help="respostas roteirizadas de teste, sem IA e sem cota")
    p.add_argument("--sem-microfone", action="store_true")
    p.add_argument("--porta", type=int, default=8790)
    p.add_argument("--whisper", choices=["cpu", "cuda"])
    p.add_argument("--voz", choices=["cpu", "cuda"])
    p.add_argument("--servidor", action="store_true", help="cada pessoa que abrir o endereço tem o seu Papai Noel, com o microfone e o login dela")
    p.add_argument("--leve", action="store_true", help="sem placa de vídeo e com menos memória: mesma escuta e mesma voz, recorte carregado só quando precisa")
    p.add_argument("--endereco", action="append", default=[], help="nome pelo qual as pessoas acessam (ex.: noel.exemplo.com.br)")
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr):
        if s:
            s.reconfigure(encoding="utf-8", errors="replace")
    abrir_registro(opcoes=vars(a), python=sys.version.split()[0])
    vigiar_computador()
    if a.servidor:
        m = Motor(a.simulado, False, a.whisper, onde_voz=a.voz, leve=a.leve)
        m.so_escuta = True
        casa = visitas.Visitas(lambda pasta: Motor(a.simulado, base=m, casa=pasta), WEB, m, a.endereco)
    else:
        m, casa = Motor(a.simulado, not a.sem_microfone, a.whisper, onde_voz=a.voz, leve=a.leve), None
    try:
        web.run_app(m.app(casa), host="127.0.0.1", port=a.porta, print=None, shutdown_timeout=2)
    except OSError as e:
        print("Não consegui abrir a porta", a.porta, "-", e, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    principal()
