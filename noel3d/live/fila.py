"""Quem o Noel atende. Responde quem mandou presente; dos outros comentários, só um sorteado de tempos em tempos.
Cada pessoa tem um comentário na fila e a própria conversa guardada."""
import random
import re
import time
from collections import OrderedDict, deque

import filtro

VALIDADE = 120.          # comentário mais velho que isso já perdeu a graça
DIREITO = 240.           # depois do presente, por quanto tempo os comentários da pessoa são respondidos
RESPOSTAS = 3            # e quantos deles, no máximo
MAXIMO = 60


class Pessoa:
    def __init__(self, uid, apelido):
        self.uid, self.apelido, self.nome = uid, apelido, filtro.nome_falado(apelido)
        self.historia = deque(maxlen=4)          # [(o que disse, o que o Noel respondeu)]
        self.assunto = None                      # onde a conversa parou (Roteiro sem IA)
        self.respondida = -1e9                   # quando o Noel falou com ela pela última vez
        self.perguntou = False                   # o Noel terminou com uma pergunta: vale esperar a resposta
        self.vezes = 0
        self.guardado = None                     # último comentário aceito: o presente pode chegar depois dele
        self.cidade = None                       # se disse de onde é: para o passeio de trenó
        self.presente, self.direito_ate, self.direitos = "", -1e9, 0


class Fila:
    def __init__(self, relogio=time.monotonic):
        self.agora = relogio
        self.pessoas = OrderedDict()
        self.itens = OrderedDict()               # n -> comentário esperando
        self.duvidas = OrderedDict()             # n -> comentário que só o painel libera
        self.bloqueados = set()
        self.n = 0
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
        politica = sit == "bloqueado" and filtro.politica_ok(texto)
        if sit in ("bloqueado", "vazio") and not politica:
            self.conta["bloqueados"] += sit == "bloqueado"
            return sit, motivo
        self.n += 1
        c = {"n": self.n, "uid": uid, "texto": texto[:220], "quando": self.agora(), "motivo": motivo, "iguais": 0, "ja": False, "pres": ""}
        p = self.pessoa(uid, apelido)
        if self.tem_direito(p):
            c["pres"] = p.presente
        if politica and not c["pres"]:           # espera o presente, que costuma chegar logo depois da pergunta
            p.guardado = c
            self.conta["bloqueados"] += 1
            return "bloqueado", "política: só responde com presente"
        if sit == "duvida":
            self.duvidas[self.n] = c
            while len(self.duvidas) > 12:
                self.duvidas.popitem(last=False)
            return sit, motivo
        p.guardado = c
        chave = re.sub(r"\W+", "", filtro.plano(texto))
        for x in self.itens.values():
            if re.sub(r"\W+", "", filtro.plano(x["texto"])) == chave and x["uid"] != uid and not c["pres"]:
                x["iguais"] += 1
                self.conta["repetidos"] += 1
                return "repetido", "igual a outro"
        velho = next((x for x in self.itens.values() if x["uid"] == uid), None)
        if velho:                                # mandou em pedaços: fica o mais novo, no lugar do antigo
            junto = f"{velho['texto']} {texto}"
            velho.update(texto=junto if len(junto) <= 140 and self.agora() - velho["quando"] < 12 else texto[:220], quando=self.agora(), pres=c["pres"] or velho["pres"])
            p.guardado = velho
            return "ok", ""
        self.itens[self.n] = c
        while len(self.itens) > MAXIMO:
            self.itens.pop(min(self.itens, key=lambda n: (self.itens[n]["ja"], bool(self.itens[n]["pres"]), n)))
            self.conta["velhos"] += 1
        return "ok", ""

    def limpar(self):
        for grupo in (self.itens, self.duvidas):
            for n in [n for n, c in grupo.items() if self.agora() - c["quando"] > (DIREITO if c["pres"] else VALIDADE) and not c["ja"]]:
                del grupo[n]
                self.conta["velhos"] += 1

    def tem_direito(self, p):
        return p.direitos > 0 and self.agora() < p.direito_ate

    def presenteou(self, uid, apelido, presente):
        """Mandou qualquer presente: o comentário que já tinha escrito e os próximos passam a ser respondidos."""
        p = self.pessoa(uid, apelido)
        p.presente, p.direito_ate, p.direitos = presente, self.agora() + DIREITO, RESPOSTAS
        c = p.guardado
        if c and self.agora() - c["quando"] < DIREITO and uid not in self.bloqueados:
            c["pres"] = presente
            self.itens[c["n"]] = c

    def espera_presente(self):
        return any(c["pres"] or c["ja"] for c in self.itens.values())

    def proximo(self, sortear=False, preferir=None):
        """Liberado no painel > quem mandou presente, por ordem de chegada > um qualquer, se for hora de sortear."""
        self.limpar()
        quem = [c for c in self.itens.values() if c["ja"]] or [c for c in self.itens.values() if c["pres"]]
        if quem:
            c = min(quem, key=lambda c: c["n"])
        elif sortear and self.itens:
            quem = list(self.itens.values())
            quem = [c for c in quem if preferir and preferir(c["texto"])] or quem
            # Sorteio de verdade; só evita "oi" solto e quem já foi atendido há pouco, quando há outros.
            for bom in (lambda c: len(c["texto"].split()) > 1, lambda c: self.agora() - self.pessoas[c["uid"]].respondida > 600):
                quem = [c for c in quem if bom(c)] or quem
            c = {**random.choice(quem), "sorteado": True}
        else:
            return None
        self.itens.pop(c["n"], None)
        p = self.pessoa(c["uid"])
        p.guardado = None
        if c["pres"]:
            p.direitos -= 1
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
                    "iguais": c["iguais"], "pres": c["pres"], "ha": round(self.agora() - c["quando"]), "ja": c["ja"]}
        ordem = sorted(self.itens.values(), key=lambda c: (not c["ja"], not c["pres"], c["n"]))
        return [v(c) for c in ordem], [v(c) for c in self.duvidas.values()]
