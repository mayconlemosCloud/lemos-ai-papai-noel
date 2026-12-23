"""Cliente persistente do `codex app-server` (stdio, JSON-RPC). Uma conexão para tudo:
turnos em streaming e cota. Usa o login oficial do próprio Codex; este código nunca
abre arquivos de credencial."""
import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path

from registro import reg

MODELO, ESFORCO = "gpt-5.6-luna", "low"
LIMITE = 95
AQUI = Path(__file__).resolve().parent
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# O Papai Noel só conversa: nada de terminal, plugins, navegador, imagens, subagentes.
DESLIGAR = """shell_tool unified_exec plugins remote_plugin apps multi_agent image_generation browser_use
browser_use_external computer_use in_app_browser tool_suggest hooks goals skill_mcp_dependency_install
sleep_tool view_image workspace_dependencies memories code_mode_host""".split()


class ErroCodex(Exception):
    pass


def achar_codex():
    c = AQUI / "codex" / "codex.exe"            # cópia que acompanhar o programa, para quem não tem o Codex
    if c.exists():
        return str(c)
    c = shutil.which("codex.exe")
    if c:
        return c
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "(Get-AppxPackage OpenAI.Codex).InstallLocation"],
                       capture_output=True, text=True, creationflags=SEM_JANELA, timeout=20)
    p = Path(r.stdout.strip()) / "app" / "resources" / "codex.exe"
    if r.stdout.strip() and p.exists():
        return str(p)
    raise ErroCodex("falta o componente de conexão da OpenAI (Codex) neste computador")


class Codex:
    def __init__(self, casa=None):
        self.casa = casa             # pasta de um login próprio; None = o login que o Codex do notebook já tem
        self.login = {}              # andamento do "Entrar com o ChatGPT"
        self.p = None
        self._n = 0
        self._espera = {}
        self._filas = {}
        self._trava = asyncio.Lock()
        self.geracao = 0             # muda quando o processo é reaberto; conversas antigas deixam de valer
        self._cota = None            # (percentual, permitido, quando)
        self._cota_tarefa = None
        self.turnos = 0
        self.uso = None
        self.itens_estranhos = []

    # ---------------------------------------------------------- conexão
    async def iniciar(self):
        async with self._trava:
            if self.p and self.p.returncode is None:
                return
            exe = await asyncio.to_thread(achar_codex)
            args = [exe, "app-server"]
            for f in DESLIGAR:
                args += ["--disable", f]
            ambiente = dict(os.environ)
            if self.casa:
                Path(self.casa).mkdir(parents=True, exist_ok=True)
                ambiente["CODEX_HOME"] = str(self.casa)
                ambiente.pop("OPENAI_API_KEY", None)      # aqui só vale a conta que entrou pela tela
                ambiente.pop("CODEX_API_KEY", None)
            for c in ('web_search="disabled"', "project_doc_max_bytes=0", *([] if self.casa else ["mcp_servers.node_repl.enabled=false"])):
                args += ["-c", c]
            self.p = await asyncio.create_subprocess_exec(
                *args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=ambiente,
                creationflags=SEM_JANELA, limit=1 << 24)
            self.geracao += 1
            self._leitor = asyncio.create_task(self._ler(self.p))
            await self.pedir("initialize", {"clientInfo": {"name": "natal", "version": "2"}})
            self._mandar({"method": "initialized"})

    def _mandar(self, o):
        if not self.p or self.p.returncode is not None:
            raise ErroCodex("conexão com o Codex fechada")
        self.p.stdin.write((json.dumps(o, ensure_ascii=False) + "\n").encode())

    async def pedir(self, metodo, params, prazo=20):
        self._n += 1
        n = self._n
        fut = self._espera[n] = asyncio.get_running_loop().create_future()
        try:
            self._mandar({"id": n, "method": metodo, "params": params})
            return await asyncio.wait_for(fut, prazo)
        finally:
            self._espera.pop(n, None)

    async def _ler(self, p):
        try:
            while linha := await p.stdout.readline():
                try:
                    m = json.loads(linha)
                except ValueError:
                    continue
                if "method" in m and "id" in m:
                    # Pedido de aprovação ou ferramenta: sempre recusado.
                    self._mandar({"id": m["id"], "error": {"code": -32601, "message": "recusado"}})
                elif "method" in m:
                    self._aviso(m["method"], m.get("params") or {})
                elif (f := self._espera.get(m.get("id"))) and not f.done():
                    if "error" in m:
                        f.set_exception(ErroCodex(str(m["error"].get("message"))[:200]))
                    else:
                        f.set_result(m.get("result"))
        except Exception as e:
            print("[codex] leitura:", type(e).__name__, flush=True)
        finally:
            for f in self._espera.values():
                if not f.done():
                    f.set_exception(ErroCodex("Codex encerrou"))
            for q in self._filas.values():
                q.put_nowait(("morto", {}))

    def _aviso(self, metodo, d):
        if metodo == "account/rateLimits/updated":
            # Atualização parcial: só apressa a próxima consulta completa.
            if self._cota:
                self._cota = (*self._cota[:2], self._cota[2] - 45)
            return
        if metodo == "account/login/completed":
            if d.get("loginId") in (None, self.login.get("id")):
                self.login = {"ok": bool(d.get("success")), "erro": None if d.get("success") else str(d.get("error") or "login não concluído")[:160]}
                self._cota = None
            return
        if metodo == "thread/tokenUsage/updated":
            self.uso = d.get("tokenUsage", {}).get("last")
            reg("ia", "consumo", uso=self.uso)
        if metodo == "item/started" and (t := d.get("item", {}).get("type")) not in ("userMessage", "agentMessage", "reasoning"):
            self.itens_estranhos.append(t)
        if q := self._filas.get(d.get("threadId")):
            q.put_nowait((metodo, d))

    async def fechar(self):
        p, self.p = self.p, None
        if p and p.returncode is None:
            p.stdin.close()
            try:
                await asyncio.wait_for(p.wait(), 3)
            except asyncio.TimeoutError:
                p.kill()                  # apenas o processo que este motor abriu

    # ------------------------------------------------------------- conta
    async def conta(self):
        """-> {'plano': ...} se há login do ChatGPT, senão None. Nunca lê o arquivo de credencial."""
        await self.iniciar()
        c = (await self.pedir("account/read", {"refreshToken": False})).get("account") or {}
        return {"plano": c.get("planType")} if c.get("type") == "chatgpt" else None

    @staticmethod
    def _confiavel(endereco):
        u = urllib.parse.urlparse(endereco)
        if u.scheme != "https" or not re.fullmatch(r"([a-z0-9-]+\.)*(openai|chatgpt)\.com", u.hostname or ""):
            raise ErroCodex("endereço de login inesperado")
        return endereco

    async def entrar_por_codigo(self):
        """Login oficial para quando a pessoa está em outra máquina: ela abre a página da OpenAI e digita o código."""
        await self.iniciar()
        await self.desistir()
        r = await self.pedir("account/login/start", {"type": "chatgptDeviceCode"}, 30)
        self.login = {"id": r["loginId"]}
        return self._confiavel(r["verificationUrl"]), r["userCode"]

    async def entrar(self):
        """Pede o login oficial e devolve o endereço da OpenAI que a pessoa deve abrir."""
        await self.iniciar()
        await self.desistir()
        r = await self.pedir("account/login/start", {"type": "chatgpt", "appBrand": "chatgpt", "useHostedLoginSuccessPage": True})
        self.login = {"id": r["loginId"]}
        return self._confiavel(r["authUrl"])

    async def sinal(self):
        """Pergunta mínima numa conversa à parte: prova que a IA responde nesta conta. -> segundos"""
        t = time.monotonic()
        await self.iniciar()
        c = await self.nova_conversa("Isto é um teste de conexão. Responda só com o JSON pedido, com ok igual a true.")
        esquema = {"type": "object", "additionalProperties": False, "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}
        texto = "".join([p async for p in self.turno(c, "Teste de conexão.", esquema, 25)])
        if json.loads(texto).get("ok") is not True:
            raise ErroCodex("a IA respondeu algo inesperado")
        return time.monotonic() - t

    def volta_as(self):
        """Quando a cota esgotada renova, em texto; '' se não souber."""
        fins = [j["resetsAt"] for j in getattr(self, "janelas", {}).values() if j and (j.get("usedPercent") or 0) >= LIMITE and j.get("resetsAt")]
        if not fins:
            return ""
        q = time.localtime(max(fins))
        return time.strftime("às %H:%M" if q[:3] == time.localtime()[:3] else "em %d/%m às %H:%M", q)

    async def desistir(self):
        if i := self.login.get("id"):
            self.login = {}
            try:
                await self.pedir("account/login/cancel", {"loginId": i}, 5)
            except Exception:
                pass

    async def sair(self):
        if not self.casa:
            raise ErroCodex("o login do Codex do notebook não é mexido por aqui")
        await self.pedir("account/logout", {})
        self._cota = None

    # -------------------------------------------------------------- cota
    async def _ler_cota(self):
        r = await self.pedir("account/rateLimits/read", {}, 10)
        lim = r.get("rateLimits") or {}
        usos = [lim[k]["usedPercent"] for k in ("primary", "secondary")
                if isinstance(lim.get(k), dict) and lim[k].get("usedPercent") is not None]
        if not usos:
            raise ErroCodex("cota sem percentual")
        permitido = r.get("ordinaryUsageAllowed") is not False and not lim.get("rateLimitReachedType")
        self._cota = (max(usos), permitido, time.monotonic())
        self.janelas = {k: lim.get(k) for k in ("primary", "secondary")}

    async def cota(self, validade=60):
        """-> ('ok'|'limite'|'desconhecida', percentual real ou None)."""
        if not self._cota or time.monotonic() - self._cota[2] > validade:
            if not self._cota_tarefa or self._cota_tarefa.done():
                self._cota_tarefa = asyncio.create_task(self._ler_cota())
            try:
                await asyncio.shield(self._cota_tarefa)
            except Exception as e:
                print("[cota] consulta falhou:", type(e).__name__, flush=True)
                self._cota = None
                return "desconhecida", None
        usado, permitido, _ = self._cota
        return ("ok" if permitido and usado < LIMITE else "limite"), usado

    # ------------------------------------------------------------ turnos
    async def nova_conversa(self, instrucoes):
        vazio = Path(tempfile.gettempdir()) / "noel3d-vazio"
        vazio.mkdir(exist_ok=True)
        r = await self.pedir("thread/start", {
            # O config.toml do usuário pede "priority" (mais rápido, gasta mais cota). Aqui é sempre o padrão.
            "serviceTier": "default", "model": MODELO, "cwd": str(vazio), "ephemeral": True, "sandbox": "read-only",
            "approvalPolicy": "never", "baseInstructions": instrucoes,
            "config": {"model_reasoning_effort": ESFORCO, "include_environment_context": False,
                       "include_permissions_instructions": False, "include_apps_instructions": False}})
        if r["model"] != MODELO or r.get("serviceTier") not in (None, "default"):
            raise ErroCodex(f"o Codex abriu com {r['model']} / {r.get('serviceTier')}")
        return r["thread"]["id"]

    async def turno(self, conversa, texto, esquema, prazo=30):
        """Gerador assíncrono com os pedaços de texto conforme chegam."""
        q = self._filas[conversa] = asyncio.Queue()
        turno_id, fim = None, False
        limite = time.monotonic() + prazo
        try:
            self.turnos += 1
            r = await self.pedir("turn/start", {
                "threadId": conversa, "input": [{"type": "text", "text": texto}],
                "effort": ESFORCO, "outputSchema": esquema}, prazo)
            turno_id = r["turn"]["id"]
            while True:
                metodo, d = await asyncio.wait_for(q.get(), max(.1, limite - time.monotonic()))
                if metodo == "item/agentMessage/delta":
                    yield d["delta"]
                elif metodo == "model/rerouted":
                    raise ErroCodex("modelo redirecionado")
                elif metodo == "turn/completed":
                    fim = True
                    if d["turn"].get("status") != "completed":
                        raise ErroCodex(str((d["turn"].get("error") or {}).get("message") or d["turn"].get("status"))[:200])
                    return
                elif metodo == "morto":
                    fim = True
                    raise ErroCodex("Codex encerrou")
        finally:
            self._filas.pop(conversa, None)
            if turno_id and not fim:
                try:
                    self._mandar({"id": 0, "method": "turn/interrupt", "params": {"threadId": conversa, "turnId": turno_id}})
                except Exception:
                    pass
