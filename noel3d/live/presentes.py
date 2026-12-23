"""Presentes do TikTok: soma a rajada, agrupa quem mandou junto e escolhe a reação.

Os valores em moedas vêm de sites de terceiros (dez/2026). Na live de verdade vale o valor que chegar no evento.
O Noel só agradece: nunca pede presente nem promete nada em troca (regra de monetização da LIVE).
"""
import re
import time
from collections import OrderedDict

import filtro

FIM_DA_RAJADA = 3.0      # segundos sem aumentar = acabou, se o aviso de fim não chegar
GRANDE = 500             # a partir daqui a pessoa tem um agradecimento só dela

# chave: (como fala no singular, no plural, feminino, moedas, outros nomes)
CATALOGO = {
    "rosa": ("rosa", "rosas", 1, 1, "rose rosa"),
    "tiktok": ("presente do TikTok", "presentes do TikTok", 0, 1, "tiktok"),
    "gg": ("GG", "GGs", 0, 1, "gg"),
    "heartme": ("coraçãozinho", "coraçõezinhos", 0, 1, "heart me|heartme"),
    "coracao": ("coração com o dedo", "corações com o dedo", 0, 5, "finger heart|coracao com dedos|coracao com o dedo"),
    "perfume": ("perfume", "perfumes", 0, 20, "perfume"),
    "rosquinha": ("rosquinha", "rosquinhas", 1, 30, "doughnut|donut|rosquinha"),
    "bone": ("boné", "bonés", 0, 99, "cap|bone"),
    "bigode": ("chapéu com bigode", "chapéus com bigode", 0, 99, "hat and mustache|chapeu e bigode"),
    "confete": ("confete", "confetes", 0, 100, "confetti|confete|confetes"),
    "maos": ("coração com as mãos", "corações com as mãos", 0, 100, "hand heart|hand hearts|maos coracao|coracao nas maos"),
    "oculos": ("par de óculos", "pares de óculos", 0, 199, "sunglasses|oculos de sol|oculos"),
    "corgi": ("cachorrinho", "cachorrinhos", 0, 299, "corgi"),
    "galaxia": ("galáxia", "galáxias", 1, 1000, "galaxy|galaxia"),
    "carro": ("carro esportivo", "carros esportivos", 0, 7000, "sports car|carro esportivo"),
    "leao": ("leão", "leões", 0, 29999, "lion|leao"),
    "universo": ("universo", "universos", 0, 44999, "tiktok universe|universe|universo|universo tiktok"),
}
_NOMES = {n: k for k, v in CATALOGO.items() for n in v[4].split("|" if "|" in v[4] or k in ("tiktok",) else " ")}


def achar(nome):
    return _NOMES.get(" ".join(re.findall(r"[a-z]+", filtro.plano(nome))))


_UNI = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split()
_DEZ = "_ _ vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()
_CEM = "_ cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split()


def extenso(n, fem=False):
    """Número em palavras, até 999.999: a voz lê melhor."""
    if n >= 1000:
        m, r = divmod(n, 1000)
        return ("mil" if m == 1 else extenso(m, fem) + " mil") + ("" if not r else (" e " if r < 100 or r % 100 == 0 else " ") + extenso(r, fem))
    if n == 100:
        return "cem"
    if n > 100:
        c = _CEM[n // 100]
        return (c[:-2] + "as" if fem and n >= 200 else c) + (" e " + extenso(n % 100, fem) if n % 100 else "")
    if n >= 20:
        return _DEZ[n // 10] + (" e " + extenso(n % 10, fem) if n % 10 else "")
    return {1: "uma", 2: "duas"}.get(n, _UNI[n]) if fem else _UNI[n]


def contado(k, q):
    um, varios, fem, *_ = CATALOGO[k]
    return f"{extenso(q, bool(fem))} {um if q == 1 else varios}"


class Presentes:
    def __init__(self, relogio=time.monotonic):
        self.agora = relogio
        self.abertas = OrderedDict()             # (uid, presente) -> rajada ainda crescendo
        self.prontas = []
        self.total = dict(moedas=0, presentes=0)

    def entrar(self, uid, apelido, presente, moedas=None, quantidade=1, fim=True):
        """quantidade é o total acumulado da rajada, como o TikTok manda. fim=False: ainda está crescendo."""
        k = achar(presente)
        if moedas is None:
            moedas = CATALOGO[k][3] if k else 1
        r = self.abertas.setdefault((uid, k or presente), {"uid": uid, "apelido": apelido, "nome": filtro.nome_falado(apelido), "k": k, "moedas": moedas, "q": 0})
        r["q"], r["quando"] = max(r["q"], int(quantidade)), self.agora()
        if fim:
            self._fecha((uid, k or presente))
        return r

    def _fecha(self, chave):
        r = self.abertas.pop(chave)
        r["valor"] = r["q"] * r["moedas"]
        self.total["moedas"] += r["valor"]
        self.total["presentes"] += r["q"]
        # Mesma pessoa, mesmo presente, ainda não agradecido: soma em vez de repetir.
        for x in self.prontas:
            if (x["uid"], x["k"]) == (r["uid"], r["k"]) and r["k"]:
                x["q"] += r["q"]
                x["valor"] += r["valor"]
                return
        self.prontas.append(r)

    def urgente(self):
        """Há presente grande esperando? Os pequenos podem dar a vez a um comentário."""
        return any(r["valor"] >= GRANDE for r in self.prontas)

    def proxima(self):
        """-> lista de rajadas para uma reação só, ou None. Grande vem primeiro e sozinha; pequenas do momento vão juntas."""
        for c in [c for c, r in self.abertas.items() if self.agora() - r["quando"] > FIM_DA_RAJADA]:
            self._fecha(c)
        if not self.prontas:
            return None
        maior = max(self.prontas, key=lambda r: r["valor"])
        if maior["valor"] >= GRANDE or len(self.prontas) == 1:
            self.prontas.remove(maior)
            return [maior]
        juntas, self.prontas = self.prontas, [r for r in self.prontas if r["valor"] >= GRANDE]
        return [r for r in juntas if r["valor"] < GRANDE]


FALAS = {
    "rosa1": ["{n}, uma rosa! A Mamãe Noel vai querer saber quem mandou. Toma uma de volta!",
              "Uma rosa, {n}! Vou pôr no gorro e fingir que é promoção. Esta aqui é sua!",
              "{n}, que gentileza! Uma rosa por outra, assim ninguém briga.",
              "Rosa para mim, {n}? A última pessoa que me deu flor foi uma rena, e ela comeu depois."],
    "rosas": ["{n} mandou {x}! Isso já é uma floricultura. Leva esta de volta!",
              "{x}, {n}? A Mamãe Noel já está de braços cruzados ali atrás. Esta é sua!",
              "{n}, {x}! As renas acharam que era o jantar. Salvei uma para você!"],
    "coracao": ["{n}, recebi {x}! Meu coração derreteu, e olha que eu moro no gelo.",
                "{x}, {n}! Vou guardar no freezer, para durar até o outro Natal."],
    "perfume": ["Perfume, {n}? Isso foi carinho ou foi indireta? Passei o dia com nove renas!",
                "{n} mandou perfume! Finalmente alguém pensou em quem divide o trenó comigo."],
    "rosquinha": ["Rosquinha! {n}, o médico disse que não pode. Por sorte ele não está assistindo.",
                  "{n}, a dieta de janeiro acabou de ser adiada para fevereiro."],
    "chapeu": ["{n}, {x}! Combina com a barba, mas o gorro ficou com ciúme.",
               "Olha o presente de {n}! Disfarce perfeito para eu sair de férias."],
    "danca": ["{n}, {x}! Segura a minha coluna, que eu vou dançar!",
              "É festa, {n}! Se eu travar no meio do passinho, chama um duende!"],
    "oculos": ["Óculos escuros, {n}! Agora sim: Papai Noel, modo praia."],
    "corgi": ["Um cachorrinho, {n}! As renas já perguntaram se ele puxa trenó."],
    "galaxia": ["{n} mandou uma galáxia! E eu reclamando de entregar presente num planeta só!"],
    "carro": ["Um carro esportivo, {n}! Vou estacionar o trenó e nunca mais olhar para trás!"],
    "leao": ["Quem soltou um leão perto das minhas renas? Foi {n}! Todo mundo para cima da árvore!"],
    "universo": ["{n} mandou o universo inteiro! Não cabe no saco, não cabe no trenó, e eu nem sei embrulhar isso!"],
    "pequeno": ["Obrigado, {n}! Anotei na lista dos bonzinhos.", "{n}, valeu! Isso conta ponto para dezembro.",
                "Olha, {n} lembrou do velhinho! Obrigado!"],
    "medio": ["{n}, que capricho! Os duendes pararam a pausa do café para aplaudir.", "Obrigado, {n}! Até a rena mais mal-humorada sorriu."],
    "grande": ["{n}, isso é presente de respeito! Vou até levantar da poltrona, e olha que eu estou de férias!"],
    "enorme": ["{n}, eu entrego presente há séculos e nunca vi um desse tamanho! Duendes, parem tudo!"],
    "grupo": ["{ns}, obrigado! Chegou presente de todo lado, e hoje nem é Natal!", "Quanta gente boa! {ns}, vocês estão na lista dos bonzinhos!",
              "{ns}, os duendes estão anotando tudo. Obrigado!"],
}

FALAS = {k: [filtro.soltar(x) for x in v] for k, v in FALAS.items()}


def reacao(rajadas, sorteio):
    """-> {"falas": [(texto, emoção, ações)], "cartaz": texto para a tela}. As ações novas vão como dicionário."""
    A = lambda nome, **k: {"nome": nome, **k}                                                    # noqa: E731
    if len(rajadas) > 1:
        nomes = list(OrderedDict.fromkeys(r["nome"] for r in rajadas))
        conhecidos = [n for n in nomes if n != filtro.ANONIMO]
        ns = conhecidos[:3] or ["Pessoal"]
        texto = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " e " + ns[-1]
        if len(nomes) > len(ns) and conhecidos:
            texto += " e companhia"
        acoes = ["gesto:comemorar"] + ([A("rosa", q=1)] if any(r["k"] == "rosa" for r in rajadas) else [A("coracoes")])
        cartaz = " + ".join(f"{CATALOGO[r['k']][0] if r['k'] else 'presente'} x{r['q']}" for r in rajadas[:3])
        return {"falas": [(sorteio("p_grupo", FALAS["grupo"]).format(ns=texto), "alegre", acoes)], "cartaz": cartaz, "quem": texto}
    r = rajadas[0]
    k, q, v, nome = r["k"], r["q"], r["valor"], r["nome"]
    grupo, emocao, acoes = {
        "rosa": ("rosa1" if q == 1 else "rosas", "carinhoso", [A("rosa", q=min(q, 12))]),
        "coracao": ("coracao", "carinhoso", [A("coracoes")]), "heartme": ("coracao", "carinhoso", [A("coracoes")]),
        "perfume": ("perfume", "surpreso", ["presente:perfume:Perfume"]), "rosquinha": ("rosquinha", "riso", ["gesto:rir"]),
        "bone": ("chapeu", "alegre", ["gesto:comemorar"]), "bigode": ("chapeu", "alegre", ["gesto:comemorar"]),
        "confete": ("danca", "alegre", ["gesto:dancar", A("confete")]), "maos": ("danca", "carinhoso", ["gesto:dancar", A("coracoes")]),
        "oculos": ("oculos", "alegre", ["presente:oculos sol:Modo praia"]), "corgi": ("corgi", "surpreso", ["presente:cachorrinho:Novo ajudante"]),
        "galaxia": ("galaxia", "surpreso", [A("galaxia"), "neve:on", A("confete")]),
        "carro": ("carro", "surpreso", ["presente:carro esportivo:Trenó novo", A("confete")]),
        "leao": ("leao", "surpreso", ["gesto:comemorar", "neve:on", A("confete")]),
        "universo": ("universo", "surpreso", [A("universo"), "neve:on", A("confete")]),
    }.get(k) or (("pequeno", "alegre", ["gesto:acenar"]) if v < 99 else ("medio", "alegre", ["gesto:comemorar"]) if v < GRANDE else
                 ("grande", "alegre", ["gesto:dancar", A("confete")]) if v < 5000 else ("enorme", "surpreso", ["neve:on", "gesto:dancar", A("confete")]))
    # Muitos presentes baratos somando bastante também ganham festa.
    if v >= GRANDE and k in ("rosa", "coracao", "heartme", "perfume", "rosquinha", "tiktok", "gg"):
        acoes = [*acoes[:1], "gesto:dancar", A("confete")]
    x = contado(k, q) if k else ""
    falas = [(filtro.frase(sorteio("p_" + grupo, FALAS[grupo]), nome, x=x), emocao, acoes)]
    if v >= 5000:
        falas.append((filtro.frase("Muito obrigado, {n}! Hoje você tá no topo da lista dos bonzinhos.", nome), "carinhoso", ["gesto:dancar"]))
    return {"falas": falas, "cartaz": f"{CATALOGO[k][0] if k else 'presente'} x{q}", "quem": "" if nome == filtro.ANONIMO else nome, "festa": v >= GRANDE}
