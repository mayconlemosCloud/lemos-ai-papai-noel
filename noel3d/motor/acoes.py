"""Validação das ações do contrato. A IA escreve ações compactas em texto
("ir:renas", "presente:televisao:Uma TV enorme") e só o que está no contrato passa."""
import difflib
import re
import unicodedata

LUGARES = "poltrona centro renas arvore bancada lareira".split()
GESTOS = "acenar apontar comemorar pensar rir dancar chamar concordar".split()
PECAS = "gorro luvas chifres nariz barba nenhuma".split()
PALHACADAS = "cambalhota duende gigante engorda derrete flutua tonto pula espirra treme acelera discoteca".split()
EMOCOES = "neutro alegre riso surpreso curioso carinhoso".split()
# Cores que a pessoa pode pedir para o gorro e as luvas. A IA também pode mandar #rrggbb.
CORES = {
    "vermelho": "#d01c22", "verde": "#1f7a3a", "azul": "#1f5fd0", "amarelo": "#f2c21a", "rosa": "#f07fb0", "rosa choque": "#ec1f86", "pink": "#ec1f86", "roxo": "#6f2bb0", "lilas": "#b58be0", "violeta": "#7a35c4",
    "laranja": "#f07a1a", "branco": "#f2f2f2", "preto": "#1b1b1f", "cinza": "#85888f", "prata": "#c3c8d0", "prateado": "#c3c8d0", "dourado": "#d9a62e", "ouro": "#d9a62e", "marrom": "#6d4326", "bege": "#d9c3a0", "creme": "#efe3c4",
    "vinho": "#6e1026", "bordo": "#6e1026", "azul marinho": "#16264f", "azul bebe": "#a5cff2", "azul celeste": "#6db8f0", "turquesa": "#1fb8b0", "ciano": "#1fc4dc", "verde agua": "#7ed6bd", "verde limao": "#9bdc1c", "salmao": "#f58f78", "coral": "#f5694f",
}
_FEM = {"vermelha": "vermelho", "amarela": "amarelo", "roxa": "roxo", "branca": "branco", "preta": "preto", "prateada": "prateado", "dourada": "dourado", "negro": "preto", "negra": "preto", "limao": "verde limao", "marinho": "azul marinho"}
_LIGA = {"on": True, "ligado": True, "sim": True, "true": True, "off": False, "desligado": False, "nao": False, "false": False}
_IMPROPRIO = re.compile(r"\b(arma|armas|revolver|pistola|fuzil|metralhadora|faca|facas|bomba|granada|municao|cerveja|vinho|"
                        r"vodka|whisky|cachaca|bebida alcoolica|cigarro|cigarros|vape|maconha|cocaina|droga|drogas)\b")


def plano(s):
    s = unicodedata.normalize("NFD", str(s).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_PARE = r"(para|pare|parar|pausa|pausar|chega|desliga|desligar|acaba|acabar|acabou|encerra|encerrar|tira|tirar|corta|cortar|stop|basta|silencio)"
_PARE_TUDO = re.compile(rf"^((papai )?noel |ta bom |ta |ja |pode |ai |ok |agora |entao |por favor |vai |eu quero |quero |ja deu )*({_PARE}|deu|ja deu)( (ja|ai|agora|chega|por favor|isso|noel|papai|com|a|essa|o|esse|de|da|musica|som|tocar|cantar|vitrola))*$|"
                        rf"\b{_PARE}\b.*\b(musica|som|vitrola|tocar)\b|\bpode (ja )?{_PARE}\b|\bsem musica\b|\bnao quero (mais )?(ouvir|musica|essa musica)\b")


def mandou_parar(texto):
    """Com música tocando: 'ok, pode acabar', 'chega', 'desliga o som'. 'Não para a música!' é o contrário."""
    s = plano(texto)
    return len(s.split()) <= 9 and bool(_PARE_TUDO.search(s)) and not re.search(rf"\bnao (pode |deixa )?{_PARE}\b", s)


def achar_cor(texto):
    """'quero azul-claro' -> ('azul claro', '#a5cff2'). A combinação mais longa vence. None se não houver cor."""
    if m := re.search(r"#[0-9a-fA-F]{6}\b", str(texto)):
        return m[0], m[0].lower()
    s = " " + " ".join(_FEM.get(x, x) for x in re.sub(r"s\b", "", plano(texto)).split()) + " "
    s = s.replace(" lila ", " lilas ").replace(" cinza ", " cinza ")
    nome = max((c for c in CORES if f" {c} " in s), key=len, default=None)
    if not nome:
        return None
    h, tom = CORES[nome], re.search(rf" {nome} (claro|clara|escuro|escura) ", s)
    if tom:
        claro = tom[1].startswith("clar")
        h = "#" + "".join(f"{round(int(h[i:i + 2], 16) * (.5 if claro else .5) + (127 if claro else 0)):02x}" for i in (1, 3, 5))
        nome += " claro" if claro else " escuro"
    return nome, h


_SOM = [(r"ch|sh", "x"), (r"ss|c(?=[ei])|z", "s"), (r"[aeiou]*s?$", "")]
_NAO_COR = set("quero queria pode podia poder ser seria uma umas luva luvas gorro gorros chapeu para bota botar coloca colocar voce minha meu olha acho escolho cor cores qualquer isso essa esse igual ver sim nao claro escuro mesmo favor noel papai".split())


def _som(w):
    for a, b in _SOM:
        w = re.sub(a, b, w)
    return w


def cor_ouvida(texto):
    """O microfone troca sons parecidos: 'voxi' e 'rocha' são roxo, 'amagá-los' é amarelo. Só usar quando se espera uma cor."""
    ps = [w for w in plano(str(texto).replace("-", "")).split() if len(w) >= 4 and w not in _NAO_COR]
    nomes = {**{c: c for c in CORES if " " not in c and len(c) >= 4}, **{k: v for k, v in _FEM.items() if len(k) >= 5}}

    def nota(w, n):
        igual = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()  # noqa: E731
        som = igual(_som(w), _som(n))
        if som < .7 and len(_som(n)) > 3 and w[0] != n[0]:                  # parecido só pela metade e nem começa igual
            som = 0
        return max(som, igual(w, n) if igual(w, n) >= .8 else 0)
    melhor, cor = max(((nota(w, n), c) for w in ps for n, c in nomes.items()), default=(0, None))
    return cor if melhor >= .66 else None


def improprio(s):
    return bool(_IMPROPRIO.search(plano(s)))


def interpretar(txt):
    """Uma ação compacta -> dict do contrato, ou None."""
    p = [x.strip() for x in str(txt).split(":", 2)]
    nome, a, b = plano(p[0]), plano(p[1]) if len(p) > 1 else "", p[2] if len(p) > 2 else ""
    if nome == "ir" and a in LUGARES:
        return {"nome": "ir", "lugar": a}
    if nome == "gesto" and a in GESTOS:
        return {"nome": "gesto", "qual": a}
    if nome == "presente" and a and not _IMPROPRIO.search(a + " " + plano(b)):
        rotulo = re.sub(r"[<>{}\[\]\\\"]", "", b).strip()[:40] or p[1][:40]
        return {"nome": "presente", "item": a[:24].strip(), "rotulo": rotulo}
    if nome == "vestir" and a in PECAS:
        r = {"nome": "vestir", "peca": a}
        if a in ("gorro", "luvas") and (c := achar_cor(b)):
            r["cor"], r["tom"] = c
        return r
    if nome in ("espelho", "neve") and a in _LIGA:
        return {"nome": nome, "ligado": _LIGA[a]}
    if nome == "musica" and a:
        if a in ("parar", "para", "pare", "off", "desligar"):
            return {"nome": "musica", "parar": True}
        busca = re.sub(r"[<>{}\[\]\\\"]", "", " ".join(p[1:])).strip()[:80]
        return None if _IMPROPRIO.search(plano(busca)) else {"nome": "musica", "busca": busca}
    if nome == "corpo" and a in PALHACADAS:
        return {"nome": "corpo", "jeito": a, "seg": 6}
    if nome == "efeito" and a in ("confete", "coracoes", "rosa"):
        return {"nome": "efeito", "qual": a}
    if nome == "foto":
        return {"nome": "foto"}
    return None


class Cena:
    """Lembra onde o Noel está e o que está ligado, para não repetir nem esquecer passos."""

    def __init__(self):
        self.lugar, self.espelho, self.neve = "poltrona", False, False

    def filtrar(self, brutas):
        saida = []
        prontas = [x for x in brutas if isinstance(x, dict)]
        for x in brutas if len(prontas) > 4 else list(brutas)[:4]:      # o limite é para a IA; as ceninhas são roteiro nosso
            a = x if isinstance(x, dict) else interpretar(x)      # dict: o próprio motor montou
            if not a:
                print("[acoes] descartada:", str(x)[:40], flush=True)
                continue
            n = a["nome"]
            if n == "mamae" and a.get("vem"):
                self.lugar, self.espelho = "centro", False      # ela fica ao lado dele, e o espelho sai da frente dos dois
            if n == "cena" and a["faz"] == "fim" and self.neve:
                self.neve = False
                saida.append({"nome": "neve", "ligado": False})
            if n == "passeio":
                self.lugar = "renas"              # é onde o trenó pousa na volta
            if n == "ir":
                if a["lugar"] == self.lugar:
                    continue
                self.lugar = a["lugar"]
            elif n == "musica" and "busca" in a and self.lugar == "poltrona":
                self.lugar = "centro"                # levanta para dançar
                saida.append({"nome": "ir", "lugar": "centro"})
            elif n in ("espelho", "neve"):
                if getattr(self, n) == a["ligado"]:
                    continue
                setattr(self, n, a["ligado"])
            elif (n == "vestir" and a["peca"] != "nenhuma" or n == "foto") and not self.espelho:
                self.espelho = True              # sem espelho a pessoa não se veria
                saida.append({"nome": "espelho", "ligado": True})
            saida.append(a)
        return saida
