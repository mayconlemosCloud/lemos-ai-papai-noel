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
import graca, roda, teatro
from passeio import ONDE, PERGUNTA, Viagem, quer_passear
FIXAS = json.loads((MOTOR / "fixas.json").read_text(encoding="utf-8"))      # texto -> arquivo já gravado
TETO = 60_000
# os globos de neve da tela: o que a pessoa escolheu -> a frase que ela diria
OPCOES = {"presente": "quero ganhar um presente", "treno": "quero passear de trenó", "renas": "quero conhecer as renas", "musica": "toca uma música de natal",
          "gorro": "quero um gorro", "luvas": "quero luvas mágicas", "foto": "quero tirar uma foto", "neve": "faz nevar"}
# escolheu um globo e o Noel fez uma pergunta: como se reconhece a pergunta, e como ele a repete
COR = re.compile(r"\bcor\b")
ESPERA = {"presente": (re.compile(r"\bpresentes?\b|\bo (segundo|terceiro|quarto)\b|\bno ultimo\b|\blista\b|\bo que mais voce quer\b"), "Que presente você quer?"),
          "gorro": (COR, "Que cor você quer?"), "luvas": (COR, "Que cor você quer?"), "treno": (ONDE, "Onde você mora?"),
          "renas": (re.compile(r"\b(qual|que) nome\b"), "Que nome você daria para ela?")}
VAGO = re.compile(r"^(sim|oba|ta|ok|legal|quero|(eu )?(quero )?(ganhar )?(um |o |meu )?presentes?)$")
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
        self.escolha = e.get("escolha") if e.get("escolha") in ESPERA else ""      # globo escolhido que ainda espera a resposta da pessoa
        self.teatro = teatro.Teatro(e.get("teatro"))
        self.roda, self.chamou_roda = roda.Roda(e.get("roda")), bool(e.get("chamou_roda"))

    def estado(self):
        r = {k: sorted(v) if isinstance(v, set) else v for k, v in vars(self.roteiro).items() if k not in ("sorteio", "adiantar", "tem_foto", "porque")}
        return {"roteiro": r, "sorteio": self.sorteio.restam, "cena": vars(self.cena), "viagem": vars(self.viagem), "ultima": self.ultima, "abriu": self.abriu, "escolha": self.escolha, "roda": self.roda.estado(), "chamou_roda": self.chamou_roda, "teatro": self.teatro.estado()}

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
            # começa do zero: a pergunta de antes não vale mais
            self.escolha, self.ultima, self.viagem = p["qual"] if p["qual"] in ESPERA else "", "", Viagem()
            self.roteiro.assunto, self.roteiro.cor_de = None, ""
            if p["qual"] == "presente":
                self.roteiro.lista, self.roteiro.revelou = [], False
        r = self.rodar(p, tipo, texto)
        if r:
            self.teatro.aqui = False
            return r, False
        que = "" if escolheu else p.get("cena") if p.get("cena") == "outra" else self.teatro.pedido(texto, self.ultima) if tipo == "fala" else "nao" if tipo == "silencio" and self.teatro.aqui else ""
        if que:
            self.escolha, self.viagem, self.roteiro.assunto, self.roteiro.cor_de = "", Viagem(), None, ""
            falas = self.teatro.falas(self.teatro.proxima() if que == "outra" else que, self.sorteio)
            return ([*falas, self.pergunta()] if que == "nao" else falas), False
        self.teatro.aqui = False
        if tipo == "fala" and not escolheu and not self.escolha and self.roteiro.livre() and not self.viagem.espera(self.ultima) and (r := graca.pedido(texto, self.ultima, self.sorteio)):
            return ([("Tudo bem!", "carinhoso", []), self.pergunta()] if r == "nao" else r), False
        if self.escolha and self.roteiro.assunto and tipo == "fala" and (len(texto.split()) > 8 or "?" in texto or re.match(r"(quem|que|o que|como|por ?que|quant[oa]s?|onde|quando|qual|voce)\b", plano(texto))):
            self.escolha = ""                                # quis conversar de verdade: volta para a IA
        if self.escolha and not escolheu and not self.roteiro.assunto:      # vai até o fim do que a pessoa escolheu, sem passar pela IA, que não viu a escolha
            lembra = (ESPERA[self.escolha][1], "curioso", [])
            if tipo == "gesto" or tipo == "fala" and self.escolha == "presente" and VAGO.search(plano(texto)):
                return [lembra], False
            if tipo == "silencio" and not self.roteiro.lista:
                return [("Pode falar, estou ouvindo!", "carinhoso", []), lembra], False
            if self.escolha == "presente":
                if re.search(r"\bqualquer\b", plano(texto)):
                    texto = "surpresa"
                if "o que mais" in plano(self.ultima):        # o roteiro reconhece a lista por esta frase
                    self.ultima = "Que presente você quer?"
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
            escolheu = escolheu or bool(self.escolha) or tipo == "fala" and bool(self.roteiro.cor_de and cb.achar_cor(texto))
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
            elif not tchau and (c := self.teatro.convida(falas, self.roteiro.oferecidos)) is not falas:
                falas = c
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
        if tipo == "mamae_falhou":
            return [(teatro.FALHOU, "riso", []), self.pergunta()], False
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
            m = None if texto in FIXAS or teatro.e_teatro(acoes) else re.search(r"[.!?…]+\s+", texto)      # a primeira frase sai antes, como na festa
            partes = [texto[:m.end()].strip(), texto[m.end():].strip()] if m and m.end() >= 6 else [texto]
            for j, t in enumerate(partes):
                saida.append({"texto": t, "emocao": emocao, "acoes": acoes if j == 0 else [], "som": som(t), **({"quem": "mamae", "texto": t[len(teatro.MARCA):]} if t.startswith(teatro.MARCA) else {}), **({"prepara": True} if ONDE.search(plano(t)) else {})})
                self.ultima = t
        if self.escolha and (self.opcoes or not self.roteiro.assunto and not (ESPERA[self.escolha][0].search(plano(self.ultima)) or self.escolha == "treno" and self.viagem.espera(self.ultima))):
            self.escolha = ""                                 # respondida, ou mudou de assunto
        proxima = self.roda.proxima()                         # a voz de quem vem depois já vai sendo buscada
        return {"falas": saida, "tchau": tchau, "estado": self.estado(), "opcoes": self.opcoes, "adianta": [som(x) for x in re.split(r"(?<=[!?])\s+", proxima, maxsplit=1)] if proxima else []}


def som(t):
    return f"/falas/{FIXAS[t]}" if t in FIXAS else "/api/falar?t=" + quote(t[:220])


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
            r, quem = None, "regras"
            if pedido.get("tipo") in ("fala", "silencio", "gesto"):      # roda, trenó e vitrola são regras daqui, com ou sem IA
                r = Visita(d.get("estado") or {}).responder(pedido, so_regras=True)
            if r is None and pedido.get("tipo") in ("abrir", "fala", "silencio", "gesto"):
                r, quem = consultar_ponte(corpo, self.headers.get("x-aparelho", "")), "ia"
            if r is None:
                quem = "pronta"
                r = Visita(d.get("estado") or {}).responder(pedido)
            codigo = 200
            # para achar defeitos nos registros da Vercel: só o caminho, nunca o que a pessoa disse
            print("[conversa]", json.dumps({"tipo": str(pedido.get("tipo"))[:12], "qual": pedido.get("qual") if pedido.get("qual") in OPCOES else "", "respondeu": quem, "falas": len(r["falas"]), "globos": bool(r.get("opcoes")), "espera": str(r["estado"].get("escolha") or "")[:12]}), flush=True)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            print("[conversa] recusou", repr(e)[:200], flush=True)
            codigo, r = 400, {"erro": "pedido inválido"}
        corpo = json.dumps(r, ensure_ascii=False).encode()
        self.send_response(codigo)
        for k, v in (("content-type", "application/json; charset=utf-8"), ("content-length", str(len(corpo))), ("cache-control", "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)
