"""A IA do link, só para o dono: este computador responde com o ChatGPT dele, por um link temporário do Cloudflare.
O 3D e a voz continuam na Vercel. Aqui rodam as mesmas regras do link (publicar/voz/api/conversa.py), com a Luna no lugar das falas prontas.
Só entra quem abrir o link pessoal (senha nova a cada vez), em até APARELHOS aparelhos: a conta é de uma pessoa e não pode atender o público.
Fechou a janela, desligou a IA; o site continua com as falas prontas. Nenhuma conversa é gravada.
python ponte.py [--sem-link]   (--sem-link: só neste computador, para testar)"""
import asyncio, hmac, json, re, secrets, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VOZ = AQUI.parent / "publicar/voz"
PORTA, APARELHOS, POR_MINUTO = 8960, 3, 20
SITE = "https://noelaovivo.vercel.app"
SEM_LINK = "--sem-link" in sys.argv
ORIGENS = {SITE} | ({"http://127.0.0.1:8955", "http://localhost:8955"} if SEM_LINK else set())
subprocess.run([sys.executable, str(VOZ / "preparar.py"), "--sem-voz"], check=True)      # regras sempre iguais às da festa
sys.path.insert(0, str(VOZ / "api"))
import conversa as site
import cerebro as cb
import codex as cx

SENHA = secrets.token_urlsafe(24)
laco = asyncio.new_event_loop()
threading.Thread(target=laco.run_forever, daemon=True).start()
esperar = lambda c, prazo=40: asyncio.run_coroutine_threadsafe(c, laco).result(prazo)
codex = cx.Codex(AQUI / ".conta")                      # o mesmo login da festa; quem abre é o próprio Codex
trava = threading.Lock()


class Aparelho:
    def __init__(self, n):
        self.n, self.luna, self.historia, self.usos, self.turnos, self.convidou, self.trava = n, cb.Luna(codex), [], [], 0, None, threading.Lock()

    def zerar(self):
        self.luna.esquecer()
        self.historia, self.turnos, self.convidou = [], 0, None

    async def _falar(self, evento):
        sit, pct = await codex.cota()
        if sit != "ok":
            raise cx.ErroCodex(f"cota do ChatGPT em {pct}%" if sit == "limite" else "não consegui ver a cota")
        falas, fim = [], ("", False)
        async for x in self.luna.falar(evento, [{"convidado": a, "noel": b} for a, b in self.historia]):
            if len(x) == 3:
                falas.append(x)
            else:
                fim = x
        return falas, fim

    def ia(self, evento, v, p):
        """-> (falas, tchau), ou None para cair nas falas prontas."""
        c = {k: x for k, x in evento.items() if x} | {"noel_esta": v.cena.lugar}
        if p.get("pessoas") is not None:
            c["pessoas_na_camera"] = p["pessoas"]
        if v.roteiro.nome:
            c["nomes_conhecidos"] = [v.roteiro.nome]
        if p.get("musica"):
            c["musica_tocando"] = True
        if "passeio" in v.roteiro.feitos:
            c["passeio_de_treno"] = "já aconteceu"
        elif not p.get("musica") and (v.cena.lugar == "renas" or self.turnos >= 3) and (self.convidou is None or self.turnos - self.convidou >= 7):
            c["passeio_de_treno"] = "ainda não aconteceu; bom momento para você sugerir"
        t = time.monotonic()
        try:
            falas, (nome, tchau) = esperar(self._falar(c), 22)
        except Exception as e:
            self.luna.esquecer()
            print(f"  aparelho {self.n}: a IA não respondeu ({type(e).__name__}: {str(e)[:120]}); usei a fala pronta", flush=True)
            return None
        if not falas:
            return None
        self.turnos += 1
        dito = " ".join(f[0] for f in falas)
        if "passeio" in dito.lower():
            self.convidou = self.turnos
        self.historia = [*self.historia, (evento.get("texto") or f"[{evento['evento']}]", dito)][-20:]
        v.roteiro.nome = nome or v.roteiro.nome
        print(f"  aparelho {self.n}: resposta {self.turnos} em {time.monotonic() - t:.1f}s", flush=True)
        return falas, tchau


aparelhos = {}


class Porta(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, *a):
        pass

    def responder(self, codigo, r=None):
        corpo = json.dumps(r, ensure_ascii=False).encode() if r is not None else b""
        self.send_response(codigo)
        if (o := self.headers.get("origin")) in ORIGENS:
            self.send_header("access-control-allow-origin", o)
            self.send_header("access-control-allow-headers", "content-type,x-senha,x-aparelho")
            self.send_header("access-control-max-age", "600")
        for k, v in (("vary", "origin"), ("cache-control", "no-store"), ("content-type", "application/json; charset=utf-8"), ("content-length", str(len(corpo)))):
            self.send_header(k, v)
        if codigo >= 400:
            self.close_connection = True
        self.end_headers()
        self.wfile.write(corpo)

    def do_OPTIONS(self):
        self.responder(204)

    def do_POST(self):
        quem = self.headers.get("x-aparelho") or ""
        if self.headers.get("origin") not in ORIGENS or not hmac.compare_digest((self.headers.get("x-senha") or "").encode(), SENHA.encode()) or not re.fullmatch(r"[\w-]{16,64}", quem):
            return self.responder(403, {"erro": "não autorizado"})
        with trava:
            a = aparelhos.get(quem)
            if not a:
                if len(aparelhos) >= APARELHOS:
                    print("  mais um aparelho tentou entrar e foi recusado", flush=True)
                    return self.responder(403, {"erro": "limite de aparelhos"})
                a = aparelhos[quem] = Aparelho(len(aparelhos) + 1)
                print(f"  aparelho {a.n} de {APARELHOS} entrou", flush=True)
            agora = time.monotonic()
            a.usos = [x for x in a.usos if agora - x < 60]
            if len(a.usos) >= POR_MINUTO:
                return self.responder(429, {"erro": "calma"})
            a.usos.append(agora)
        try:
            n = int(self.headers.get("content-length") or 0)
            if not 0 < n <= site.TETO:
                raise ValueError("tamanho")
            d = json.loads(self.rfile.read(n))
            with a.trava:
                v, p = site.Visita(d.get("estado") or {}), d["pedido"]
                if p.get("tipo") == "abrir" and not v.abriu:
                    a.zerar()                              # visita nova: conversa nova
                v.ia = lambda evento: a.ia(evento, v, p)
                r = v.responder(p)
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.responder(400, {"erro": "pedido inválido"})
        self.responder(200, r)


def link():
    exe = AQUI / "ferramentas/cloudflared.exe"
    p = subprocess.Popen([str(exe), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{PORTA}"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    achou, pronto = [], threading.Event()

    def ler():                                             # precisa ler sempre, senão o programa trava com a saída cheia
        for x in p.stderr:
            if not achou and (m := re.search(r"https://([a-z0-9-]+\.trycloudflare\.com)", x)):
                achou.append(m[1])
            if achou and "Registered tunnel connection" in x:
                pronto.set()
        pronto.set()
    threading.Thread(target=ler, daemon=True).start()
    if not pronto.wait(45) or p.poll() is not None or not achou:
        p.terminate()
        raise SystemExit("O link do Cloudflare não abriu. Confira a internet e tente de novo.")
    return p, achou[0]


def main():
    print("Conferindo o seu ChatGPT...", flush=True)
    if not esperar(codex.conta()):
        raise SystemExit("O seu ChatGPT não está conectado. Abra a versão da festa neste computador, entre com a conta e tente de novo.")
    esperar(codex.cota())
    porta = ThreadingHTTPServer(("127.0.0.1", PORTA), Porta)
    porta.daemon_threads = True
    threading.Thread(target=porta.serve_forever, daemon=True).start()
    tunel = None
    try:
        if SEM_LINK:
            print(f"TESTE 127.0.0.1:{PORTA}~{SENHA}", flush=True)
        else:
            tunel, nome = link()
            print(f"\nIA LIGADA. O seu link pessoal:\n\n{SITE}/#ia={nome}~{SENHA}\n\nÉ só seu: quem abrir usa o seu ChatGPT. Vale para {APARELHOS} aparelhos e muda a cada vez.\nPara o público, mande só {SITE}\nPara desligar a IA, feche esta janela.\n", flush=True)
        while not tunel or tunel.poll() is None:
            time.sleep(1)
        print("O link do Cloudflare caiu. Abra de novo.")
    except KeyboardInterrupt:
        pass
    finally:
        if tunel and tunel.poll() is None:
            tunel.terminate()
        porta.shutdown()
        try:
            esperar(codex.fechar(), 6)
        except Exception:
            pass


if __name__ == "__main__":
    main()
