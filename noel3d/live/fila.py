"""Quem o Noel atende agora. Cada pessoa tem um comentário na fila e a própria conversa guardada."""
import re
import time
from collections import OrderedDict, deque

import filtro

VALIDADE = 120.          # comentário mais velho que isso já perdeu a graça
EM_CONVERSA = 90.        # tempo em que a pessoa ainda é "a que está conversando"
SEGUIDAS = 3             # respostas seguidas para a mesma pessoa quando há gente esperando
MAXIMO = 60


class Pessoa:
    def __init__(self, uid, apelido):
        self.uid, self.apelido, self.nome = uid, apelido, filtro.nome_falado(apelido)
        self.historia = deque(maxlen=4)          # [(o que disse, o que o Noel respondeu)]
        self.assunto = None                      # onde a conversa parou (Roteiro sem IA)
        self.respondida = -1e9                   # quando o Noel falou com ela pela última vez
        self.perguntou = False                   # o Noel terminou com uma pergunta: vale esperar a resposta
        self.vezes = 0


class Fila:
    def __init__(self, relogio=time.monotonic):
        self.agora = relogio
        self.pessoas = OrderedDict()
        self.itens = OrderedDict()               # n -> comentário esperando
        self.duvidas = OrderedDict()             # n -> comentário que só o painel libera
        self.bloqueados = set()
        self.n = 0
        self.ultimo = None                       # uid da última pessoa atendida
        self.seguidas = 0
        self.conta = dict(recebidos=0, bloqueados=0, repetidos=0, velhos=0, respondidos=0)

    def pessoa(self, uid, apelido=""):
        p = self.pessoas.get(uid)
        if p is None:
            p = self.pessoas[uid] = Pessoa(uid, apelido or uid)
            while len(self.pessoas) > 800:
                self.pessoas.popitem(last=False)
        self.pessoas.move_to_end(uid)
        return p

    def entrar(self, uid, apelido, texto):
        """-> (situação, motivo)"""
        self.conta["recebidos"] += 1
        texto = " ".join(str(texto).split())
        if uid in self.bloqueados:
            self.conta["bloqueados"] += 1
            return "bloqueado", "pessoa bloqueada"
        sit, motivo = filtro.avaliar(texto)
        if sit in ("bloqueado", "vazio"):
            self.conta["bloqueados"] += sit == "bloqueado"
            return sit, motivo
        self.n += 1
        c = {"n": self.n, "uid": uid, "texto": texto[:220], "quando": self.agora(), "motivo": motivo, "iguais": 0, "ja": False}
        self.pessoa(uid, apelido)
        if sit == "duvida":
            self.duvidas[self.n] = c
            while len(self.duvidas) > 12:
                self.duvidas.popitem(last=False)
            return sit, motivo
        chave = re.sub(r"\W+", "", filtro.plano(texto))
        for x in self.itens.values():
            if re.sub(r"\W+", "", filtro.plano(x["texto"])) == chave:
                x["iguais"] += x["uid"] != uid
                self.conta["repetidos"] += 1
                return "repetido", "igual a outro"
        velho = next((x for x in self.itens.values() if x["uid"] == uid), None)
        if velho:                                # mandou em pedaços: fica o mais novo, no lugar do antigo
            junto = f"{velho['texto']} {texto}"
            velho.update(texto=junto if len(junto) <= 140 and self.agora() - velho["quando"] < 12 else texto[:220], quando=self.agora())
            return "ok", ""
        self.itens[self.n] = c
        while len(self.itens) > MAXIMO:
            self.itens.pop(min(self.itens, key=lambda n: (self.itens[n]["ja"], self.nota(self.itens[n]), n)))
            self.conta["velhos"] += 1
        return "ok", ""

    def limpar(self):
        for grupo in (self.itens, self.duvidas):
            for n in [n for n, c in grupo.items() if self.agora() - c["quando"] > VALIDADE and not c["ja"]]:
                del grupo[n]
                self.conta["velhos"] += 1

    def nota(self, c):
        """Quem já conversa > pergunta > gente nova. Presente não entra na conta."""
        p, t = self.pessoas[c["uid"]], filtro.plano(c["texto"])
        s = 0
        if self.agora() - p.respondida < EM_CONVERSA:
            s += 8 if p.perguntou else 3
        elif not p.vezes:
            s += 2
        if "?" in t or re.match(r"(papai )?(noel )?(cade|quando|quem|como|por ?que|qual|onde|voce|vc)\b", t):
            s += 2
        if re.search(r"\b(ganhei|pedi|queria|veio|reclama|meia|presente|noel)\b", t):
            s += 2
        s += min(2, c["iguais"]) - (3 if len(t.split()) < 2 else 0)
        return s + min(2., (self.agora() - c["quando"]) / 40)     # quem espera sobe devagar

    def proximo(self):
        self.limpar()
        if not self.itens:
            return None
        quem = list(self.itens.values())
        if self.seguidas >= SEGUIDAS and any(c["uid"] != self.ultimo for c in quem):
            quem = [c for c in quem if c["uid"] != self.ultimo or c["ja"]]
        c = max(quem, key=lambda c: (c["ja"], self.nota(c), -c["n"]))
        del self.itens[c["n"]]
        self.seguidas = self.seguidas + 1 if c["uid"] == self.ultimo else 1
        self.ultimo = c["uid"]
        self.conta["respondidos"] += 1
        return c

    def respondeu(self, uid, disse, noel):
        p = self.pessoa(uid)
        p.historia.append((disse, noel))
        p.respondida, p.perguntou = self.agora(), noel.rstrip().endswith("?")
        p.vezes += 1

    # ---------------------------------------------------- painel
    def liberar(self, n):
        c = self.duvidas.pop(n, None) or self.itens.get(n)
        if c:
            c["ja"], c["quando"] = True, self.agora()
            self.itens[n] = c

    def pular(self, n):
        self.itens.pop(n, None) or self.duvidas.pop(n, None)

    def bloquear(self, uid):
        self.bloqueados.add(uid)
        for g in (self.itens, self.duvidas):
            for n in [n for n, c in g.items() if c["uid"] == uid]:
                del g[n]

    def lista(self):
        def v(c):
            p = self.pessoas[c["uid"]]
            return {"n": c["n"], "uid": c["uid"], "apelido": p.apelido, "nome": p.nome, "texto": c["texto"], "motivo": c["motivo"],
                    "iguais": c["iguais"], "ha": round(self.agora() - c["quando"]), "ja": c["ja"]}
        ordem = sorted(self.itens.values(), key=lambda c: (c["ja"], self.nota(c), -c["n"]), reverse=True)
        return [v(c) for c in ordem], [v(c) for c in self.duvidas.values()]
