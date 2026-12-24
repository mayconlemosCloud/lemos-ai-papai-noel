"""Roda da família: ele junta os nomes, chama um por um, cada um ganha o seu presente e no fim sai a foto de todos.
Ele não reconhece vozes: por isso chama pelo nome e trata a próxima fala como sendo daquela pessoa. Sem IA; por enquanto só no link."""
import random
import re

import cerebro as cb
from acoes import improprio, plano

MAXIMO = 10
QUER = re.compile(r"\broda (da|de|em) familia\b|\b(brinca|brincar|brincadeira|jogar|jogo)\b.*\b(todo mundo|todos|familia|juntos|grupo)\b|"
                  r"\b(somos|estamos em|estamos entre)\b.*\b(dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|[2-9]|10)\b|\b(tem|estou com)\b.*\b(muita gente|mais gente|varias pessoas|a familia toda)\b")
CONVITE = ("Vamos fazer a roda da família?", "alegre", [])
VI_GENTE = ("Estou vendo mais gente aí! Vamos fazer a roda da família?", "alegre", ["gesto:apontar"])
SAIR = re.compile(r"\b(sair|sai|cancela|cancelar|parar|para|chega) (da|de|a|com a|com essa|dessa|desta)? ?(roda|brincadeira|brincar)\b|\bnao quero (mais )?brincar\b")
FIM_NOMES = re.compile(r"\b(so isso|e isso|isso ai|so (nos|a gente|eu|ele|ela|eles|esses|essas)|mais ninguem|ninguem|acabou|pronto|todo mundo|comeca|comecar|chega|nao)\b")
PULA = re.compile(r"\b(pula|pular|passa|passar|depois|proximo|proxima)\b")
SURPRESA = re.compile(r"\b(nao sei|sei la|qualquer coisa|surpresa|tanto faz|voce escolhe)\b")
_FORA = set("""a o as os e eh de da do das dos um uma eu tu ele ela eles elas nos voce voces aqui ali la tem temos esta estao estou ta to com mais tambem so somente
meu minha meus minhas seu sua nome nomes chamo chama chamam me se sou somos e sao foi era ai ah oi ola bom entao agora depois e tipo noel papai-noel sim nao isso gente pessoal familia todo toda
mundo ninguem alguem outro outra outros falta faltou faltam faltando pode comecar comeca vamos pronto acabou chega que quem mas por para pra favor primeiro segundo terceiro ultimo
amigo amiga filho filha irmao irma primo prima marido esposa mulher sogra sogro cunhado cunhada namorado namorada cachorro gato bebe calma espera hum hein uhum aham ok certo beleza claro acho verdade""".split())
_PARENTE = {"mae": "Mamãe", "mamae": "Mamãe", "pai": "Papai", "papai": "Papai", "vo": "", "vovo": "", "avo": "", "tia": "Tia", "tio": "Tio"}
_COMPOSTO = {"ana", "maria", "joao", "jose", "luiz", "luis", "pedro", "carlos", "paulo", "antonio", "marco", "marcos", "vitor", "victor", "francisco", "davi", "enzo"}
_CHAMA = ["{n}, é a sua vez! Que presente você quer ganhar?", "Agora é com você, {n}! O que eu ponho no trenó?", "{n}, chega mais perto! Qual vai ser o seu presente?"]
_MAIS = ["{n}! Que nome bonito! Quem mais está aí?", "Oi, {n}! Tem mais alguém?", "Anotei, {n}! Quem mais vai brincar?"]


def junta(l):
    return l[0] if len(l) == 1 else ", ".join(l[:-1]) + " e " + l[-1]


def nomes_em(texto):
    """'a Maria, o João Pedro e a vovó Lúcia' -> ['Maria', 'João Pedro', 'Vovó Lúcia']. O navegador nem sempre põe vírgulas."""
    achados = []
    texto = re.sub(r"\bpapai noel\b", " ", texto, flags=re.I)
    pedacos = [p for p in re.split(r"[,.;!?]+|\s+e\s+", texto, flags=re.I) if p.strip()]
    tudo = [w for w in re.findall(r"[^\W\d_]+", texto) if plano(w) not in _FORA]
    maiusculas = [w for w in tudo if w[0].isupper()]
    if len(tudo) > 3 and len(maiusculas) <= 1:               # conversa solta, não uma lista de nomes
        return []
    for p in pedacos:
        ws = [w for w in re.findall(r"[^\W\d_]+", p) if plano(w) not in _FORA and (len(tudo) <= 3 or w[0].isupper() or plano(w) in _PARENTE)]
        i = 0
        while i < len(ws):
            w, t = ws[i], plano(ws[i])
            prox = ws[i + 1] if i + 1 < len(ws) else ""
            if t in _PARENTE:
                titulo = _PARENTE[t] or ("Vovô" if w.lower().endswith("ô") else "Vovó")
                junto = prox and plano(prox) not in _PARENTE and t not in ("mae", "mamae", "pai", "papai")
                achados.append(f"{titulo} {prox.capitalize()}" if junto else titulo)
                i += 2 if junto else 1
            elif prox and len(ws) == 2 and t in _COMPOSTO and plano(prox) not in _PARENTE:   # só dois juntos: um nome composto
                achados.append(f"{w.capitalize()} {prox.capitalize()}")
                i += 2
            else:
                if 2 <= len(w) <= 15:
                    achados.append(w.capitalize())
                i += 1
    return [n for n in achados if not improprio(n)]


class Roda:
    def __init__(self, e=None):
        e = e if isinstance(e, dict) else {}
        self.fase = e.get("fase") if e.get("fase") in ("nomes", "vez", "foto") else ""
        self.nomes = [str(x)[:32] for x in list(e.get("nomes") or [])[:MAXIMO]]
        self.presentes = [str(x)[:40] for x in list(e.get("presentes") or [])[:MAXIMO]]
        self.errou = int(e.get("errou") or 0)
        if self.fase in ("vez", "foto") and not self.nomes or self.fase == "vez" and len(self.presentes) >= len(self.nomes):
            self.fase = ""

    def estado(self):
        return vars(self) if self.fase else None

    def comecar(self, nome=""):
        self.fase, self.presentes, self.errou = "nomes", [], 0
        self.nomes = [nome] if nome else []
        if nome:
            return [("Oba, roda da família!", "alegre", ["musica:parar", "gesto:comemorar"]), (f"{nome} já está na roda! Quem mais está aí?", "curioso", [])]
        return [("Oba, roda da família!", "alegre", ["musica:parar", "gesto:comemorar"]), ("Me digam os nomes de quem vai brincar!", "curioso", [])]

    def chamada(self, i):
        return _CHAMA[i % len(_CHAMA)].format(n=self.nomes[i])

    def proxima(self):
        """A frase que chama quem vem depois, para o navegador já ir buscando a voz."""
        i = len(self.presentes) + (self.fase == "vez")
        return self.chamada(i) if self.fase in ("nomes", "vez") and i < len(self.nomes) else ""

    def responder(self, tipo, texto, camera):
        """-> (falas, acabou)"""
        t = plano(texto)
        if tipo == "sair" or SAIR.search(t):
            volta = [{"nome": "grupo", "pessoas": 0}] if self.fase == "foto" else []
            self.fase = ""
            return [("Tudo bem, a roda fica para outra hora!", "carinhoso", volta)], True
        return {"nomes": self._nomes, "vez": self._vez, "foto": self._foto}[self.fase](tipo, texto, t, camera)

    def _nomes(self, tipo, texto, t, camera):
        if tipo != "fala":                                   # silêncio ou o botão "Começar"
            return (self._gira(), False) if self.nomes else ([("Quem está aí com você? Me diz um nome!", "curioso", [])], False)
        novos = nomes_em(texto)
        if re.match(r"nao\b", t) and novos and self.nomes:   # "não, é Mariana": corrige o último
            self.nomes.pop()
        antes = len(self.nomes)
        self.nomes += [n for n in dict.fromkeys(novos) if n not in self.nomes]
        del self.nomes[MAXIMO:]
        entrou = self.nomes[antes:]
        if self.nomes and (len(self.nomes) >= MAXIMO or FIM_NOMES.search(t) and not (re.match(r"nao\b", t) and novos)):
            return self._gira(), False
        if not entrou:
            return [("Não peguei o nome! Fala de novo, bem pertinho?" if not cb._SIM.search(t) else "Então me diz o nome!", "curioso", [])], False
        return [(_MAIS[len(self.nomes) % len(_MAIS)].format(n=entrou[0]) if len(entrou) == 1 else f"Anotei: {junta(entrou)}! Tem mais alguém?", "alegre", [])], False

    def _gira(self):
        self.fase = "vez"
        return [("Vamos começar! Cada um ganha um presente!", "alegre", ["ir:arvore"]), (self.chamada(0), "curioso", [])]

    def _vez(self, tipo, texto, t, camera):
        i = len(self.presentes)
        nome = self.nomes[i]
        if tipo == "silencio":
            return [(f"{nome}, pode falar! Que presente você quer?", "carinhoso", [])], False
        if tipo == "pular" or tipo == "fala" and PULA.search(t) and len(t.split()) <= 5:
            return self._segue([("Sem problema!", "carinhoso", [])], "", camera)
        if tipo == "fala" and cb._HESITOU.search(t):
            return [cb.PENSE], False
        o = re.split(r"\s+e\s+(?=uma?s?\b)", cb.objeto(cb.limpar(texto)), flags=re.I)[0].strip()
        p = plano(o)
        if improprio(texto):
            return [(f"Isso não cabe no meu trenó! Escolhe outra coisa, {nome}!", "riso", [])], False
        surpresa = tipo != "fala" or SURPRESA.search(t)
        if not surpresa and (len(p) < 2 or p in ("sim", "nao", "isso", "presente", "um presente", "eu") or cb._CONVERSA_SOLTA.search(p) and not cb.tem_modelo(o)):
            self.errou += 1
            if self.errou < 2:
                return [(f"Não peguei! {nome}, que presente você quer?", "riso", [])], False
            surpresa = True
        if surpresa:
            o = random.choice([x for x in ("Um trenzinho", "Um urso de pelúcia", "Um baú do tesouro", "Uma bola", "Uma bicicleta") if x not in self.presentes])
            return self._segue([("Então é surpresa! Olha a mágica!", "surpreso", [f"presente:{plano(o)}:{o}"])], o, camera)
        o = o[0].upper() + o[1:]
        fala = f"{o}? Olha a mágica!" if cb.tem_modelo(o) else f"{o}? Os duendes já vão preparar!"
        return self._segue([(fala, "surpreso", [f"presente:{plano(o)}:{o}"])], o, camera)

    def _segue(self, falas, presente, camera):
        self.presentes.append(presente)
        self.errou = 0
        if len(self.presentes) < len(self.nomes):
            return [*falas, (self.chamada(len(self.presentes)), "curioso", [])], False
        if not camera:                                       # sem câmera não há foto
            self.fase = ""
            return [*falas, *self._fim()], True
        self.fase = "foto"                                   # o espelho já abre grande, com zoom em todo mundo, para eles se ajeitarem
        return [*falas, ("Todo mundo já pediu! Agora fiquem bem juntinhos para a foto e me digam: pronto!", "alegre", [{"nome": "grupo", "pessoas": len(self.nomes)}])], False

    def _fim(self, acoes=()):
        return [("Essa roda foi linda!", "alegre", list(acoes)), (f"Feliz Natal, {junta(self.nomes)}!", "carinhoso", ["gesto:acenar"])]

    def _foto(self, tipo, texto, t, camera):
        self.fase = ""
        if not camera or tipo == "pular" or re.match(r"nao\b", t):
            return self._fim([{"nome": "grupo", "pessoas": 0}]), True
        return [("Preparem o sorriso! Olhando para mim!", "alegre", [{"nome": "foto", "grupo": len(self.nomes)}]), self._fim()[1]], True      # a mesma foto do aplicativo
