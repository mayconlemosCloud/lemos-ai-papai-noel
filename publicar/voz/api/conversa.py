"""As regras da conversa do Noel na Vercel, com o mesmo código da festa (cerebro.py, acoes.py, passeio.py). A ponte do dono é opcional.
Nada fica guardado aqui: a memória da visita vai e volta com o navegador da pessoa.
POST {"pedido": {"tipo", ...}, "estado"} -> {"falas": [{"texto", "emocao", "acoes", "som"}], "estado", "tchau"}"""
import copy, json, os, re, sys
from http.client import HTTPSConnection, HTTPException
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import quote
MOTOR = Path(__file__).resolve().parent.parent / "funcao/motor"
sys.path.insert(0, str(MOTOR))
import cerebro as cb
from acoes import Cena, LUGARES, mandou_parar, plano
import roda
from passeio import ONDE, PERGUNTA, Viagem, quer_passear
FIXAS = json.loads((MOTOR / "fixas.json").read_text(encoding="utf-8"))      # texto -> arquivo já gravado
TETO = 60_000
# os globos de neve da tela: o que a pessoa escolheu -> a frase que ela diria
OPCOES = {"presente": "quero ganhar um presente", "treno": "quero passear de trenó", "renas": "quero conhecer as renas", "musica": "toca uma música de natal",
          "gorro": "quero um gorro", "luvas": "quero luvas mágicas", "foto": "quero tirar uma foto", "neve": "faz nevar"}
E_AGORA = ["O que você quer fazer agora?", "E agora, o que você quer fazer?"]


class Visita:
    opcoes = False                             # a resposta termina com os globos na tela
    ia = None                                  # só na ponte do dono (noel3d/ponte.py); no site fica sempre sem

    def __init__(self, e):
        self.sorteio, self.cena, self.viagem = cb.Sorteio(), Cena(), Viagem()
        self.roteiro = cb.Roteiro(self.sorteio)
        r = e.get("roteiro") or {}
        for k, padrao in vars(self.roteiro).items():
            if k in ("sorteio", "adiantar", "tem_foto") or k not in r:
                continue
            v = r[k]
            if isinstance(padrao, set):
                setattr(self.roteiro, k, {str(x) for x in v})
            elif k == "assunto":
                self.roteiro.assunto = v and {"tipo": str(v["tipo"]), "faltam": [str(x) for x in v["faltam"]], "trocas": int(v["trocas"]), "duendes": bool(v["duendes"]), "mais": bool(v["mais"])}
            elif isinstance(v, type(padrao)):
                setattr(self.roteiro, k, v)
        self.sorteio.restam = {str(k): [int(x) for x in v] for k, v in (e.get("sorteio") or {}).items()}
        c = e.get("cena") or {}
        self.cena.lugar = c["lugar"] if c.get("lugar") in LUGARES else "poltrona"
        self.cena.espelho, self.cena.neve = bool(c.get("espelho")), bool(c.get("neve"))
        v = e.get("viagem") or {}
        self.viagem.tentou, self.viagem.opcoes, self.viagem.pergunta = int(v.get("tentou", 0)), list(v.get("opcoes", [])), str(v.get("pergunta", ""))
        self.ultima = str(e.get("ultima", ""))[:500]
        self.abriu = bool(e.get("abriu"))
        self.roda, self.chamou_roda = roda.Roda(e.get("roda")), bool(e.get("chamou_roda"))

    def estado(self):
        r = {k: sorted(v) if isinstance(v, set) else v for k, v in vars(self.roteiro).items() if k not in ("sorteio", "adiantar", "tem_foto", "porque")}
        return {"roteiro": r, "sorteio": self.sorteio.restam, "cena": vars(self.cena), "viagem": vars(self.viagem), "ultima": self.ultima, "abriu": self.abriu, "roda": self.roda.estado(), "chamou_roda": self.chamou_roda}

    # ---------------------------------------------------------- o que responder (mesma ordem de servidor.Motor)
    def atender(self, p, so_regras=False):
        """so_regras: devolve None quando a resposta seria da IA."""
        tipo, texto = p.get("tipo"), str(p.get("texto") or "")[:450]
        if tipo == "abrir":
            nova, self.abriu = not self.abriu, True
            if nova:
                t = cb.ABERTURAS[0]                          # a já aprovada pela família
            else:
                t = self.sorteio("voltas", cb.VOLTAS)
            return [(t, "alegre", ["gesto:acenar"])], False
        escolheu = tipo == "opcao"
        if escolheu:                                         # tocou num globo, ou disse o nome dele
            tipo, texto = "fala", texto or OPCOES[p["qual"]]
        r = self.rodar(p, tipo, texto)
        if r:
            return r, False
        if tipo == "fala":
            if p.get("musica") and mandou_parar(texto):
                return [("Pronto, desliguei a vitrola!", "alegre", ["musica:parar"])], False
            if self.viagem.espera(self.ultima) and (r := self.viajar(texto)):
                return r, False
            if quer_passear(texto, self.ultima):
                self.viagem = Viagem()
                return [(PERGUNTA, "curioso", [])], False
        if tipo in ("fala", "silencio", "gesto"):
            if tipo == "fala" and not escolheu and (r := self.apresentou(texto)):
                return r, False
            # a resposta da cor do gorro ou das luvas é regra daqui; o resto é conversa
            escolheu = escolheu or tipo == "fala" and bool(self.roteiro.cor_de and cb.achar_cor(texto))
            if so_regras and not escolheu:
                return None
            if not escolheu and self.ia and (r := self.ia({"evento": tipo, "texto": texto, "gesto": p.get("gesto")})):
                return r
            self.roteiro.tocando = bool(p.get("musica"))
            falas, _, tchau = self.roteiro.responder({"evento": tipo, "texto": texto, "gesto": p.get("gesto")}, self.ultima)
            convites = [c for l in cb.CONVITES.values() for c in l]
            gente = (p.get("pessoas") or 0) >= 2
            if not self.chamou_roda and not tchau and falas and falas[-1] in convites and (gente or len(self.roteiro.oferecidos) >= 3):
                self.chamou_roda = True                  # uma vez por visita, no lugar de um convite comum
                falas = [*falas[:-1], roda.VI_GENTE if gente else roda.CONVITE]
            elif not tchau and falas and falas[-1] in convites:
                falas = [*falas[:-1], self.pergunta()]
            return falas, tchau
        if tipo == "puxar":
            return [self.pergunta()], False
        if tipo == "recolher":
            return [(self.sorteio("recolher", cb.RECOLHER), "carinhoso", ["espelho:off", "ir:poltrona"])], False
        if tipo == "repetir":
            return [(self.sorteio("repetir", cb.REPETIR), "curioso", [])], False
        if tipo == "voo_falhou":
            return [("Ih, as renas ficaram com preguiça! Outra hora a gente voa.", "riso", []), self.pergunta()], False
        if tipo == "voltou":
            return [("Pronto, voltamos para o Polo Norte! O que você achou de voar comigo?", "alegre", [])], False
        if tipo == "sem_musica":
            return [("Essa a minha vitrola não achou! Quer pedir outra?", "surpreso", [])], False
        raise ValueError("pedido desconhecido")

    def pergunta(self, texto=""):
        self.opcoes = True
        return (texto or self.sorteio("agora", E_AGORA), "curioso", [])

    def apresentou(self, texto):
        """Disse o nome: cumprimenta e mostra os globos. Quem já veio pedindo outra coisa junto segue na conversa."""
        if self.roteiro.nome or len(texto.split()) > 6 or not re.search(r"\bcomo (voce )?se chama\b|\bquem (e|vem)\b", plano(self.ultima)):
            return None
        copia = copy.deepcopy(self.roteiro)
        falas, nome, _ = copia.responder({"evento": "fala", "texto": texto}, self.ultima)
        if not nome:
            return None
        self.roteiro.nome = nome
        return [falas[0], self.pergunta("O que você quer fazer?")]

    def rodar(self, p, tipo, texto):
        """A roda da família, quando está acontecendo ou quando pedem para começar."""
        t = plano(texto)
        if tipo == "recolher" or tipo == "fala" and re.search(cb.ROTEIRO[0][0], t):      # foram embora
            self.roda = roda.Roda()
            return None
        if self.roda.fase:
            que = str(p.get("que")) if tipo == "roda" else tipo
            if que == "comecar" or que not in ("fala", "silencio", "puxar", "pular", "sair"):
                return None
            falas, acabou = self.roda.responder(que, texto, bool(p["camera"]) if "camera" in p else p.get("pessoas") is not None)
            if acabou:
                self.roteiro.assunto, self.roteiro.revelou = None, True
                self.roteiro.feitos |= {"presente", "foto"} if self.roda.presentes else set()
                falas = [*falas, self.pergunta()]
            return falas
        ofereceu = tipo == "fala" and "roda da familia" in plano(self.ultima)
        if ofereceu and cb._NAO.search(t) and len(t.split()) <= 4:
            return [cb.AVULSAS[1], self.pergunta()]
        aceitou = ofereceu and cb._SIM.search(t) and not cb._NAO.search(t)
        if tipo == "roda" and p.get("que") == "comecar" or aceitou or tipo == "fala" and roda.QUER.search(t) and not re.search(r"\bnao\b", t):
            self.chamou_roda, self.viagem, self.roteiro.assunto = True, Viagem(), None
            return self.roda.comecar(self.roteiro.nome)
        return [("Tudo bem!", "carinhoso", []), self.pergunta()] if tipo == "roda" else None

    def viajar(self, texto):
        try:
            que, x = self.viagem.ouvir(texto[:200])
        except Exception as e:
            print("[passeio]", repr(e)[:200], flush=True)
            que, x = "desistir", "Ih, uma nuvem tampou o meu mapa! Daqui a pouco a gente tenta de novo."
        if que == "perguntar":
            return [(x, "curioso", [])]
        self.viagem = Viagem()
        if que == "outro":
            return None
        self.roteiro.feitos.add("passeio")
        self.roteiro.assunto = None
        if que == "desistir":
            return [(x, "carinhoso", []), self.pergunta()]
        fim = f"Chegamos! Olha {x['nome']} lá embaixo! É aqui que você mora. Agora eu já sei o caminho!"
        voo = {"nome": "passeio", "lugar": x["nome"], "regiao": x["regiao"], "lat": x["lat"], "lon": x["lon"], "osm": bool(x.get("osm")), "chegada": {"t": fim, "som": som(fim)}}
        return [(f"{x['nome']}! Deixa eu ver aqui na minha agenda... Achei! Dá tempo de um passeio antes da noite de Natal!", "alegre", [voo])]

    def responder(self, p, so_regras=False):
        r = self.atender(p, so_regras)
        if r is None:
            return None
        falas, tchau = r
        saida = []
        for texto, emocao, brutas in falas:
            acoes = self.cena.filtrar(brutas)
            m = None if texto in FIXAS else re.search(r"[.!?…]+\s+", texto)      # a primeira frase sai antes, como na festa
            partes = [texto[:m.end()].strip(), texto[m.end():].strip()] if m and m.end() >= 6 else [texto]
            for j, t in enumerate(partes):
                saida.append({"texto": t, "emocao": emocao, "acoes": acoes if j == 0 else [], "som": som(t), **({"prepara": True} if ONDE.search(plano(t)) else {})})
                self.ultima = t
        proxima = self.roda.proxima()                         # a voz de quem vem depois já vai sendo buscada
        return {"falas": saida, "tchau": tchau, "estado": self.estado(), "opcoes": self.opcoes, "adianta": [som(x) for x in re.split(r"(?<=[!?])\s+", proxima, maxsplit=1)] if proxima else []}


def som(t):
    return f"/falas/{FIXAS[t]}.wav" if t in FIXAS else "/api/falar?t=" + quote(t[:220])


def consultar_ponte(corpo, aparelho):
    host = os.getenv("NOEL_PONTE_URL", "").strip().removeprefix("https://").rstrip("/")
    senha = os.getenv("NOEL_PONTE_SENHA", "").strip()
    if not senha or not re.fullmatch(r"[a-z0-9-]+\.trycloudflare\.com", host):
        return None
    if not re.fullmatch(r"[\w-]{16,64}", aparelho, re.ASCII):
        return None
    # Sem redirecionamentos: a senha só vai para o túnel configurado pelo dono.
    conexao = HTTPSConnection(host, timeout=24)
    try:
        conexao.request("POST", "/", body=corpo, headers={
            "origin": "https://noelaovivo.vercel.app",
            "content-type": "application/json",
            "x-aparelho": aparelho,
            "x-senha": senha,
        })
        resposta = conexao.getresponse()
        if resposta.status == 200:
            r = json.loads(resposta.read(256_000))
            if (isinstance(r, dict) and isinstance(r.get("estado"), dict)
                    and isinstance(r.get("falas"), list) and isinstance(r.get("tchau"), bool)):
                return r
    except (OSError, HTTPException, ValueError):
        pass
    finally:
        conexao.close()
    return None


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            n = int(self.headers.get("content-length") or 0)
            if not 0 < n <= TETO:
                raise ValueError("tamanho")
            corpo = self.rfile.read(n)
            d = json.loads(corpo)
            pedido = d["pedido"]
            r = None
            if pedido.get("tipo") in ("fala", "silencio", "gesto"):      # roda, trenó e vitrola são regras daqui, com ou sem IA
                r = Visita(d.get("estado") or {}).responder(pedido, so_regras=True)
            if r is None and pedido.get("tipo") in ("abrir", "fala", "silencio", "gesto"):
                r = consultar_ponte(corpo, self.headers.get("x-aparelho", ""))
            if r is None:
                r = Visita(d.get("estado") or {}).responder(pedido)
            codigo = 200
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            print("[conversa] recusou", repr(e)[:200], flush=True)
            codigo, r = 400, {"erro": "pedido inválido"}
        corpo = json.dumps(r, ensure_ascii=False).encode()
        self.send_response(codigo)
        for k, v in (("content-type", "application/json; charset=utf-8"), ("content-length", str(len(corpo))), ("cache-control", "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)
