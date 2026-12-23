"""Validação das ações do contrato. A IA escreve ações compactas em texto
("ir:renas", "presente:televisao:Uma TV enorme") e só o que está no contrato passa."""
import re
import unicodedata

LUGARES = "poltrona centro renas arvore bancada lareira".split()
GESTOS = "acenar apontar comemorar pensar rir dancar chamar concordar".split()
PECAS = "gorro luvas chifres nariz barba nenhuma".split()
EMOCOES = "neutro alegre riso surpreso curioso carinhoso".split()
_LIGA = {"on": True, "ligado": True, "sim": True, "true": True, "off": False, "desligado": False, "nao": False, "false": False}
_IMPROPRIO = re.compile(r"\b(arma|armas|revolver|pistola|fuzil|metralhadora|faca|facas|bomba|granada|municao|cerveja|vinho|"
                        r"vodka|whisky|cachaca|bebida alcoolica|cigarro|cigarros|vape|maconha|cocaina|droga|drogas)\b")


def plano(s):
    s = unicodedata.normalize("NFD", str(s).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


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
        if a != "nenhuma" and plano(b) in ("vermelho", "verde"):
            r["cor"] = plano(b)
        return r
    if nome in ("espelho", "neve") and a in _LIGA:
        return {"nome": nome, "ligado": _LIGA[a]}
    if nome == "musica" and a:
        if a in ("parar", "para", "pare", "off", "desligar"):
            return {"nome": "musica", "parar": True}
        busca = re.sub(r"[<>{}\[\]\\\"]", "", " ".join(p[1:])).strip()[:80]
        return None if _IMPROPRIO.search(plano(busca)) else {"nome": "musica", "busca": busca}
    if nome == "foto":
        return {"nome": "foto"}
    return None


class Cena:
    """Lembra onde o Noel está e o que está ligado, para não repetir nem esquecer passos."""

    def __init__(self):
        self.lugar, self.espelho, self.neve = "poltrona", False, False

    def filtrar(self, brutas):
        saida = []
        for x in list(brutas)[:4]:
            a = interpretar(x)
            if not a:
                print("[acoes] descartada:", str(x)[:40], flush=True)
                continue
            n = a["nome"]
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
