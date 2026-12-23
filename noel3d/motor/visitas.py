"""Modo servidor: cada pessoa que abre o endereço ganha o seu próprio Papai Noel.

A voz e a escuta (modelos pesados) são uma só para todos. Conversa, login do ChatGPT, microfone,
lista de presentes e registros são de cada visita, reconhecida por um cookie que só o servidor lê.
O microfone, a câmera, o som e o vídeo gravado são do navegador da pessoa; nada usa o computador do servidor.
"""
import asyncio
import os
import secrets
import shutil
import tempfile
import time
from pathlib import Path

from aiohttp import web

import registro
from registro import falha, reg

COOKIE = "noel_visita"
COOKIE_TV = "noel_tv"
SITES = {x.strip() for x in os.environ.get("NOEL_SITE", "").split(",") if x.strip()}   # site publicado em outro endereço
VALE_TV = 600                                                      # segundos que o código da TV fica valendo
MAXIMO = int(os.environ.get("NOEL_MAX_VISITAS") or 6)            # pessoas ao mesmo tempo
FICA = int(os.environ.get("NOEL_VISITA_FICA_S") or 300)          # quanto a visita espera a pessoa voltar (recarregou, caiu a internet)


class Visitas:
    def __init__(self, novo_motor, web_, base, enderecos=()):
        self.novo_motor, self.web, self.base = novo_motor, web_, base
        self.enderecos = {"127.0.0.1", "localhost", *enderecos}
        self.pasta = Path(tempfile.mkdtemp(prefix="noel-visitas-"))      # logins das visitas: apagados quando elas saem
        self.fichas = {}                                                 # cookie -> quando usou por último
        self.motores = {}                                                # cookie -> Motor da visita
        self.codigos = {}                                                # código da TV -> (cookie da pessoa, até quando)
        self.tvs = {}                                                    # cookie da TV -> cookie da pessoa
        self.bilhetes = {}                                               # passe de uma vez para a conversa -> (cookie, valor, até quando)
        self.erros_tv = []                                               # tentativas erradas: ninguém adivinha o código de outro

    # ------------------------------------------------------ quem é
    @staticmethod
    def quem(req, qual):
        return req.get(qual) or req.cookies.get(qual, "")                # o passe vale como o cookie que o pediu

    def ficha(self, req):
        c = self.quem(req, COOKIE)
        if c not in self.fichas:
            return None
        self.fichas[c] = time.monotonic()
        return c

    @staticmethod
    def daqui(req):
        """Aberto neste mesmo computador, sem passar pelo link: usa o login já guardado. Quem vem de fora traz sempre um destes cabeçalhos."""
        return req.host.split(":")[0] == "127.0.0.1" and req.remote == "127.0.0.1" and not any(h in req.headers for h in ("CF-Connecting-IP", "CF-Ray", "X-Forwarded-For", "X-Forwarded-Host", "Forwarded"))

    def motor(self, req):
        c = self.ficha(req)
        if c is None:
            raise web.HTTPUnauthorized(text="visita vencida")
        m = self.motores.get(c)
        if m is None:
            if len(self.motores) >= MAXIMO:
                reg("rede", "casa_cheia", visitas=len(self.motores))
                raise web.HTTPServiceUnavailable(text="casa cheia")
            m = self.motores[c] = self.novo_motor(self.pasta / secrets.token_hex(8) if not self.daqui(req) else None)
            registro.usar(m.caixa)
            m.comecar_visita()
            reg("motor", "visita_chegou", visitas=len(self.motores))
        registro.usar(m.caixa)                                           # o que for registrado daqui em diante é desta visita
        return m

    # ------------------------------------------------------ páginas
    async def raiz(self, req):
        html = (self.web / "index.html").read_text(encoding="utf-8").replace("<html ", "<html data-servidor ", 1)
        r = web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store"})
        self.recebe(req, r)
        return r

    def recebe(self, req, r):
        """Primeira vez da pessoa: ganha um cookie só dela."""
        c = self.ficha(req)
        if c is None:
            c = secrets.token_urlsafe(24)
            self.fichas[c] = time.monotonic()
            r.set_cookie(COOKIE, c, httponly=True, samesite="Lax", path="/",
                         secure=req.secure or req.headers.get("X-Forwarded-Proto") == "https")
        return c

    async def bilhete(self, req):
        """Site em outro endereço: o cookie não chega na conversa, então ela entra com um passe curto que vale uma vez."""
        if not self.base.mesma_origem(req):
            raise web.HTTPForbidden()
        b, agora, r = secrets.token_urlsafe(24), time.monotonic(), web.json_response({})
        if req.query.get("tv"):
            qual, c = COOKIE_TV, self.quem(req, COOKIE_TV)
            if c not in self.tvs:
                raise web.HTTPUnauthorized()
        else:
            qual, c = COOKIE, self.recebe(req, r)
        self.bilhetes = {k: v for k, v in self.bilhetes.items() if v[2] > agora}
        self.bilhetes[b] = (qual, c, agora + 30)
        r.text = '{"bilhete": "%s"}' % b
        return r

    # ------------------------------------------------------ TV: outra tela da mesma visita
    async def tv_codigo(self, req):
        """O celular pede um código; a TV digita e vira a tela e o som. O microfone continua no celular."""
        m = self.motor(req)
        if not m.mesma_origem(req):
            raise web.HTTPForbidden()
        c, agora = req.cookies[COOKIE], time.monotonic()
        self.codigos = {k: v for k, v in self.codigos.items() if v[1] > agora and v[0] != c}
        while (cod := f"{secrets.randbelow(10**6):06}") in self.codigos:
            pass
        self.codigos[cod] = (c, agora + VALE_TV)
        reg("motor", "tv_codigo")
        return web.json_response({"codigo": cod})

    async def tv(self, req):
        """Página da TV. Sem código, pede; com código certo, abre a oficina ligada àquela visita."""
        cod, agora = "".join(x for x in req.query.get("c", "") if x.isdigit()), time.monotonic()
        dono = self.tvs.get(req.cookies.get(COOKIE_TV, ""))
        if cod:
            self.erros_tv = [x for x in self.erros_tv if agora - x < 60]
            dono, vale = self.codigos.get(cod, (None, 0)) if len(self.erros_tv) < 20 else (None, 0)
            if vale < agora or dono not in self.motores:
                self.erros_tv.append(agora)
                dono = None
            else:
                del self.codigos[cod]                                    # vale uma vez só
                k = secrets.token_urlsafe(24)
                self.tvs[k] = dono
                r = web.HTTPFound("/tv")
                r.set_cookie(COOKIE_TV, k, httponly=True, samesite="Lax", path="/", secure=req.secure or req.headers.get("X-Forwarded-Proto") == "https")
                raise r
        if dono in self.motores:
            html = (self.web / "tela.html").read_text(encoding="utf-8")            # só o tocador: quem desenha é o aparelho da pessoa
        else:
            html = (self.web / "tv.html").read_text(encoding="utf-8").replace("{erro}", "Código errado ou vencido. Peça outro no celular." if cod else "")
        if req.headers.get("X-Forwarded-Host", "") in SITES:
            html = html.replace("<html ", f'<html data-motor="{req.host}" ', 1)
        return web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store"})

    def da_tv(self, req):
        """A TV só lê o que é da visita dela: som, foto do presente e música."""
        m = self.motores.get(self.tvs.get(self.quem(req, COOKIE_TV), ""))
        if m:
            registro.usar(m.caixa)
        return m

    async def ws(self, req):
        qual, c, vale = self.bilhetes.pop(req.query.get("b", ""), ("", "", 0))
        if vale > time.monotonic():
            req[qual] = c
        if req.query.get("tv"):
            m = self.da_tv(req)
            if m:
                return await m.ws(req, tv=True)
            s = web.WebSocketResponse()
            await s.prepare(req)
            await s.close(code=4401)
            return s
        try:
            m = self.motor(req)
        except (web.HTTPUnauthorized, web.HTTPServiceUnavailable) as e:
            s = web.WebSocketResponse()
            await s.prepare(req)
            await s.close(code=4401 if e.status == 401 else 4503)
            return s
        for velha in list(m.clientes):                                   # mesma pessoa em outra aba: vale a mais nova
            await velha.close(code=4409)
        return await m.ws(req)

    def da(self, nome):
        async def rota(req):
            m = self.da_tv(req) if req.method == "GET" and nome != "conta_http" and req.headers.get("Referer", "").split("?")[0].endswith("/tv") else None
            return await getattr(m or self.motor(req), nome)(req)
        return rota

    async def saude(self, req):
        return web.json_response({"pronto": self.base.pronto, "visitas": len(self.motores), "maximo": MAXIMO})

    # ------------------------------------------------------ saída
    async def despedir(self, c):
        m = self.motores.pop(c, None)
        self.fichas.pop(c, None)
        self.tvs = {k: v for k, v in self.tvs.items() if v != c}
        if m:
            registro.usar(m.caixa)
            await m.encerrar_visita()
            reg("motor", "visita_saiu", visitas=len(self.motores))

    async def zelador(self):
        while True:
            await asyncio.sleep(5)
            agora = time.monotonic()
            for c, usou in list(self.fichas.items()):
                m = self.motores.get(c)
                if m and m.clientes:
                    self.fichas[c] = agora
                elif agora - usou > (FICA if m else 3600):
                    try:
                        await self.despedir(c)
                    except Exception as e:
                        falha("despedir visita", e)

    async def fechar(self):
        for c in list(self.motores):
            try:
                await self.despedir(c)
            except Exception as e:
                falha("despedir visita", e)
        shutil.rmtree(self.pasta, ignore_errors=True)

    def rotas(self, a):
        a.router.add_get("/", self.raiz)
        a.router.add_get("/ws", self.ws)
        a.router.add_post("/bilhete", self.bilhete)
        a.router.add_get("/tv", self.tv)
        a.router.add_post("/tv/codigo", self.tv_codigo)
        a.router.add_get("/saude", self.saude)
        a.router.add_get("/conta", self.da("conta_http"))
        a.router.add_post("/conta/{fazer:entrar|desistir|sair|testar}", self.da("conta_http"))
        a.router.add_get("/musica", self.da("procurar_musica"))
        a.router.add_get("/foto-presente", self.da("foto_presente"))
        a.router.add_get("/audio/{id}.wav", self.da("audio"))
