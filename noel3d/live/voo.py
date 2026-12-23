"""Passeio de trenó da live: acha a cidade no comentário e guarda quem espera para voar.
Só cidade, nunca bairro, e só a lista do IBGE que está no computador: o comentário não vai para nenhum site de mapa."""
import random
import re

import filtro
from acoes import plano
from passeio import APELIDOS, CIDADES, POR_NOME, UFS, _UF

PAUSA = 60.          # s entre um voo e outro
PRAZO = 35.          # s esperando a pessoa dizer a cidade
MAXIMO = 4           # além disso o coração só derrete o Noel: ninguém fica na promessa
_DIZ = re.compile(r"\b(?:sou|moro|moramos|falo|falando|vivo|aqui)\s+(?:(?:aqui|la|em|de|do|da|no|na|e|direto|cidade)\s+)+(.+)")
CAPITAIS = [c for c in CIDADES if c["capital"]]

CHAMA = ["{n}, coração aceito! Sobe no trenó! De que cidade você é? Escreve aí!", "Ai, meu coração! {n}, hoje tem carona de trenó. Qual é a sua cidade?"]
PROXIMO = ["{n}, derreti! As renas tão bebendo água, você vai no próximo voo! Qual é a sua cidade?"]
PARTE = ["Passageiro: {n}. Destino: {c}. Lanche: não tem. Bora!", "{n}, aperta o cinto! {c}, aí vamos nós! Se eu errar o caminho, a culpa é da rena."]
SORTEIA = ["{n}, sem endereço vai no susto! As renas escolheram {c}!", "{n}, as renas jogaram a moeda. Deu {c}! Segura!"]
CHEGA = ["Olha {c} aí embaixo! {n}, põe o café no fogo, que hoje eu vim sem chaminé!", "Chegamos! {c}, sua linda! {n}, pouso perfeito. Só amassei três antenas."]
VOLTA = ["Voltei! O passeio foi ótimo. O meu estômago é que ficou lá em cima.", "De volta ao Polo Norte! Deixei a rena estacionada em fila dupla."]
PREGUICA = ["Ih, as renas fizeram greve! O passeio fica para depois."]
for _l in (CHAMA, PROXIMO, PARTE, SORTEIA, CHEGA, VOLTA, PREGUICA):
    _l[:] = [filtro.soltar(x) for x in _l]


def achar_cidade(texto, perguntou=False):
    """'sou de Niterói RJ' -> cidade. Sem ter perguntado, só vale se a pessoa disser que é de lá."""
    t = plano(re.sub(r"[^\w\s]", " ", texto))
    m = _DIZ.search(t)
    if not m and not perguntou:
        return None
    ps = (m[1] if m else t).split()[:12]
    for n in range(min(6, len(ps)), 0, -1):                  # o nome mais longo ganha: "Bom Jesus da Lapa" antes de "Lapa"
        for i in range(1 if m else len(ps) - n + 1):         # depois de "sou de" a cidade vem logo
            nome = " ".join(ps[i:i + n])
            nome = nome if nome in POR_NOME else APELIDOS.get(nome, nome)
            if nome not in POR_NOME or len(nome) < 3 or nome == "feliz natal" and not m or nome == "natal" and i and ps[i - 1] in ("feliz", "de", "o"):
                continue
            # Feliz, Natal, Vitória, Esperança: cidade que também é palavra comum só vale sozinha, com o estado, ou depois de "em", "de", "pra"
            fim = ps[i + n:]
            if not m and n == 1 and not (i and ps[i - 1] in ("em", "de", "do", "da", "no", "na", "pra", "para") or not i and (not fim or " ".join(fim) in _UF or fim[0].upper() in UFS)):
                continue
            resto, achou = " ".join(ps[i + n:]), POR_NOME[nome]
            ufs = {u for k, u in _UF.items() if re.search(rf"\b{k}\b", resto)} | {p.upper() for p in resto.split() if p.upper() in UFS}
            return next((c for c in achou if c["uf"] in ufs), None) or next((c for c in achou if c["capital"]), achou[0])
    return None


def cidade_do_convite(texto):
    """A tela convida a escrever a cidade: comentário curto ("Recife", "Niterói RJ") já vale como resposta."""
    return achar_cidade(texto, len(texto.split()) <= 5)


class Viajantes:
    def __init__(self):
        self.lista, self.voltou, self.ja_foi = [], -1e9, set()

    def livre(self, agora):
        return agora - self.voltou >= PAUSA

    def entrar(self, uid, nome, lugar, agora):
        """-> 'voa', 'pergunta', 'proximo' (vai no voo seguinte) ou '' (já está na lista, ou lista cheia)"""
        if len(self.lista) >= MAXIMO or any(v["uid"] == uid for v in self.lista):
            return ""
        primeiro = self.livre(agora) and not self.lista
        self.lista.append({"uid": uid, "nome": nome, "lugar": lugar, "prazo": agora + PRAZO})
        return ("voa" if lugar else "pergunta") if primeiro else "proximo"

    def convidar(self, uid, nome, lugar, agora):
        """Quem comentou a cidade, sem presente nenhum: um voo por pessoa, e no máximo dois na espera."""
        if uid in self.ja_foi or len(self.lista) >= 2 or not self.entrar(uid, nome, lugar, agora):
            return False
        self.ja_foi.add(uid)
        return True

    def ouviu(self, uid, texto):
        v = next((v for v in self.lista if v["uid"] == uid and not v["lugar"]), None)
        if v:
            v["lugar"] = achar_cidade(texto, True)
        return bool(v and v["lugar"])

    def proximo(self, agora):
        """Quem embarca agora, ou None. Sem cidade até o prazo: sorteia uma capital."""
        if not self.lista or not self.livre(agora):
            return None
        v = next((v for v in self.lista if v["lugar"]), None) or next((v for v in self.lista if agora > v["prazo"]), None)
        if v:
            self.lista.remove(v)
            v["dela"] = bool(v["lugar"])
            v["lugar"] = v["lugar"] or random.choice(CAPITAIS)
        return v
