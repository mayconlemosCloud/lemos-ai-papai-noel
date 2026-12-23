"""Liga o leitor (outro processo, no Python de .leitor) ao motor da live. Se o leitor cair, o Noel continua."""
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PYTHON = AQUI / ".leitor" / "Scripts" / "python.exe"


def limpar(nome):
    """'@fulano', link da live ou nome puro -> nome, ou None se não parece um nome do TikTok."""
    n = str(nome or "").strip()
    if m := re.search(r"tiktok\.com/@([^/?#]+)", n):
        n = m[1]
    n = n.lstrip("@")
    return n if re.fullmatch(r"[A-Za-z0-9_.]{2,24}", n) else None


class Leitor:
    def __init__(self, receber, comando=None):
        self.receber, self.comando = receber, comando or (lambda nome: [str(PYTHON), "-I", "-u", str(AQUI / "leitor.py"), nome])
        self.nome, self.estado, self.texto, self.proc, self.tarefa, self.lidos = None, "desligado", "", None, None, 0

    def resumo(self):
        return {"nome": self.nome, "estado": self.estado, "texto": self.texto, "lidos": self.lidos}

    async def ligar(self, nome):
        await self.desligar()
        n = limpar(nome)
        if not n:
            self.texto = "Esse nome não parece uma conta do TikTok. Escreva como aparece depois do @"
            return False
        if not PYTHON.exists():
            self.texto = "O leitor não está instalado neste computador"
            return False
        self.nome, self.estado, self.texto, self.lidos = n, "tentando", "Procurando a sua live", 0
        self.tarefa = asyncio.create_task(self._cuidar(n))
        return True

    async def _cuidar(self, nome):
        while True:
            self.proc = p = await asyncio.create_subprocess_exec(
                *self.comando(nome), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, limit=1 << 20,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
            async for linha in p.stdout:
                try:
                    e = json.loads(linha)
                except ValueError:
                    continue
                if e.get("tipo") == "estado":
                    self.estado, self.texto = e["estado"], e["texto"]
                else:
                    self.lidos += 1
                    self.receber(e)
            await p.wait()
            self.estado, self.texto = "esperando", "O leitor parou. Ligando de novo"
            await asyncio.sleep(10)

    async def desligar(self):
        t, p, self.tarefa, self.proc = self.tarefa, self.proc, None, None
        if t:
            t.cancel()
        if p and p.returncode is None:
            p.kill()
            await p.wait()
        self.nome, self.estado, self.texto = None, "desligado", ""
