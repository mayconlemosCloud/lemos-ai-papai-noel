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
MAXIMO = int(os.environ.get("NOEL_MAX_VISITAS") or 6)            # pessoas ao mesmo tempo
FICA = int(os.environ.get("NOEL_VISITA_FICA_S") or 300)          # quanto a visita espera a pessoa voltar (recarregou, caiu a internet)


class Visitas:
    def __init__(self, novo_motor, web_, base, enderecos=()):
        self.novo_motor, self.web, self.base = novo_motor, web_, base
        self.enderecos = {"127.0.0.1", "localhost", *enderecos}
        self.pasta = Path(tempfile.mkdtemp(prefix="noel-visitas-"))      # logins das visitas: apagados quando elas saem
        self.fichas = {}                                                 # cookie -> quando usou por último
        self.motores = {}                                                # cookie -> Motor da visita

    # ------------------------------------------------------ quem é
    def ficha(self, req):
        c = req.cookies.get(COOKIE, "")
        if c not in self.fichas:
            return None
        self.fichas[c] = time.monotonic()
        return c

    def motor(self, req):
        c = self.ficha(req)
        if c is None:
            raise web.HTTPUnauthorized(text="visita vencida")
        m = self.motores.get(c)
        if m is None:
            if len(self.motores) >= MAXIMO:
                reg("rede", "casa_cheia", visitas=len(self.motores))
                raise web.HTTPServiceUnavailable(text="casa cheia")
            m = self.motores[c] = self.novo_motor(self.pasta / secrets.token_hex(8))
            registro.usar(m.caixa)
            m.comecar_visita()
            reg("motor", "visita_chegou", visitas=len(self.motores))
        registro.usar(m.caixa)                                           # o que for registrado daqui em diante é desta visita
        return m

    # ------------------------------------------------------ páginas
    async def raiz(self, req):
        html = (self.web / "index.html").read_text(encoding="utf-8").replace("<html ", "<html data-servidor ", 1)
        r = web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store"})
        if self.ficha(req) is None:
            c = secrets.token_urlsafe(24)
            self.fichas[c] = time.monotonic()
            r.set_cookie(COOKIE, c, httponly=True, samesite="Lax", path="/",
                         secure=req.secure or req.headers.get("X-Forwarded-Proto") == "https")
        return r

    async def ws(self, req):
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
            return await getattr(self.motor(req), nome)(req)
        return rota

    async def saude(self, req):
        return web.json_response({"pronto": self.base.pronto, "visitas": len(self.motores), "maximo": MAXIMO})

    # ------------------------------------------------------ saída
    async def despedir(self, c):
        m = self.motores.pop(c, None)
        self.fichas.pop(c, None)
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
        a.router.add_get("/saude", self.saude)
        a.router.add_get("/conta", self.da("conta_http"))
        a.router.add_post("/conta/{fazer:entrar|desistir|sair|testar}", self.da("conta_http"))
        a.router.add_get("/musica", self.da("procurar_musica"))
        a.router.add_get("/foto-presente", self.da("foto_presente"))
        a.router.add_get("/audio/{id}.wav", self.da("audio"))
