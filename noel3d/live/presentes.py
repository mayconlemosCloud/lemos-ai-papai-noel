"""Presentes do TikTok: soma a rajada, agrupa quem mandou junto e escolhe a reação.

Os valores em moedas vêm de sites de terceiros (dez/2026). Na live de verdade vale o valor que chegar no evento.
O Noel nunca pede presente. A lista da tela (MENU) só conta o que cada um causa, sem "mande"; dá para desligar no painel,
porque o TikTok não gosta de presente em troca de ação (regra de monetização da LIVE).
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
        """-> lista de rajadas para uma reação só, ou None. Grande vem primeiro e sozinha; pequenas iguais vão juntas."""
        for c in [c for c, r in self.abertas.items() if self.agora() - r["quando"] > FIM_DA_RAJADA]:
            self._fecha(c)
        if not self.prontas:
            return None
        maior = max(self.prontas, key=lambda r: r["valor"])
        if maior["valor"] >= GRANDE or len(self.prontas) == 1:
            self.prontas.remove(maior)
            return [maior]
        k = self.prontas[0]["k"]
        juntas = [r for r in self.prontas if r["k"] == k]
        self.prontas = [r for r in self.prontas if r["k"] != k]
        return juntas


FALAS = {
    "rosa1": ["Uma rosa! Snif... Atchim! Desculpa, {n}, é alergia a romantismo. Toma uma de volta!",
              "Uma rosa, {n}! Vou pôr no gorro e fingir que é promoção. Esta aqui é sua!",
              "{n}, que gentileza! Uma rosa por outra, assim ninguém briga.",
              "Rosa para mim, {n}? A última pessoa que me deu flor foi uma rena, e ela comeu depois."],
    "rosas": ["{x}! Snif... Atchim! {n}, isso já é uma floricultura. Leva esta de volta!",
              "{x}, {n}? A Mamãe Noel já está de braços cruzados ali atrás. Esta é sua!",
              "{n}, {x}! As renas acharam que era o jantar. Salvei uma para você!"],
    "coracao": ["Ai, {n}, derreti! Derreti todinho! Alguém traz um balde e um rodo!",
                "Derreti, {n}! {x} de uma vez, e eu sou feito para o frio!"],
    "perfume": ["Perfume, {n}! Snif, snif... Ficou tudo rodando! Isso é perfume ou combustível de trenó?",
                "Snif, snif... {n}, fiquei tonto! Passei o ano cheirando rena, perdi o costume!"],
    "rosquinha": ["Nhac, nhac, nhac! {n}, comi tudo! Ué, quem encolheu a minha roupa?",
                  "Nhac, nhac! Ai, {n}, desceu direto para a barriga. A chaminé que me perdoe!"],
    "chapeu": ["Plim! Virei duende, {n}! Agora sou eu que peço aumento!",
               "Plim! {n}, me transformou em duende! Cadê a escada? Não alcanço nada!"],
    "danca": ["Solta o confete, {n}! Olha o passinho! Ai, a coluna! Olha o passinho!",
              "É festa, {n}! Quem travar primeiro sou eu. Olha o passinho!"],
    "maos": ["Ui, {n}, tô flutuando de amor! Segura meu pé, que o teto é baixo!",
             "{n}, fiquei tão leve que levantei voo sem trenó! Alguém me puxa!"],
    "tiktok": ["Agora eu sou influenciador, {n}! Olha a dancinha!", "Dancinha para {n}! As renas estão filmando para rir depois."],
    "oculos": ["Modo praia, {n}! Cadê minha água de coco? Alguém passa protetor na barba!"],
    "corgi": ["Au, au! {n}, ele me ensinou a pular! Senta, Noel! Dá a patinha, Noel!"],
    "galaxia": ["Acabou a gravidade, {n}! Socorro, tô virando cambalhota no espaço!"],
    "carro": ["Vrum, vrum! Sai da frente, {n}! Vrum! Eu nunca tirei carteira de carro!"],
    "leao": ["Um le, le, leão, {n}! Eu não tô com medo! É a barba que treme sozinha!"],
    "universo": ["{n} me deu o universo! Tô crescendo! Tô gigante! Agora não passo nem na porta!"],
    "pequeno": ["Obrigado, {n}! Anotei na lista dos bonzinhos.", "{n}, valeu! Isso conta ponto para dezembro.",
                "Olha, {n} lembrou do velhinho! Obrigado!"],
    "medio": ["{n}, que capricho! Os duendes pararam a pausa do café para aplaudir.", "Obrigado, {n}! Até a rena mais mal-humorada sorriu."],
    "grande": ["{n}, isso é presente de respeito! Vou até levantar da poltrona, e olha que eu estou de férias!"],
    "enorme": ["{n}, eu entrego presente há séculos e nunca vi um desse tamanho! Duendes, parem tudo!"],
    "grupo": ["{ns}, obrigado! Chegou presente de todo lado, e hoje nem é Natal!", "Quanta gente boa! {ns}, vocês estão na lista dos bonzinhos!",
              "{ns}, os duendes estão anotando tudo. Obrigado!"],
}

FALAS = {k: [filtro.soltar(x) for x in v] for k, v in FALAS.items()}


def _corpo(jeito, seg=8):
    return {"nome": "corpo", "jeito": jeito, "seg": seg}


# presente -> (falas, emoção, ações). O que está em MENU aparece na tela: só entra ali o que ele faz mesmo.
_FAZ = {
    "rosa": ("rosa", "carinhoso", [{"nome": "rosa", "q": 1}, _corpo("espirra", 4)]),
    "tiktok": ("tiktok", "alegre", ["gesto:dancar"]),
    "coracao": ("coracao", "carinhoso", [{"nome": "coracoes"}, _corpo("derrete")]), "heartme": ("coracao", "carinhoso", [{"nome": "coracoes"}, _corpo("derrete")]),
    "perfume": ("perfume", "surpreso", [_corpo("tonto")]),
    "rosquinha": ("rosquinha", "riso", [_corpo("engorda", 10)]),
    "bone": ("chapeu", "alegre", [_corpo("duende", 10)]), "bigode": ("chapeu", "alegre", [_corpo("duende", 10)]),
    "confete": ("danca", "alegre", ["gesto:dancar", {"nome": "confete"}, _corpo("discoteca", 9)]),
    "maos": ("maos", "carinhoso", [{"nome": "coracoes"}, _corpo("flutua")]),
    "oculos": ("oculos", "alegre", ["presente:oculos sol:Modo praia", "gesto:dancar"]),
    "corgi": ("corgi", "riso", ["presente:cachorrinho:Novo ajudante", _corpo("pula")]),
    "galaxia": ("galaxia", "surpreso", [{"nome": "galaxia"}, _corpo("cambalhota", 9), {"nome": "confete"}]),
    "carro": ("carro", "surpreso", [_corpo("acelera"), {"nome": "confete"}]),
    "leao": ("leao", "surpreso", [_corpo("treme", 9), {"nome": "confete"}]),
    "universo": ("universo", "surpreso", [{"nome": "universo"}, _corpo("gigante", 12), {"nome": "confete"}]),
}
MENU = [("rosa", "🌹", "Rosa", "espirra e devolve"), ("coracao", "🫰", "Coração", "passeio de trenó"), ("perfume", "🧴", "Perfume", "fica tonto"),
        ("rosquinha", "🍩", "Rosquinha", "engorda na hora"), ("bone", "🧢", "Boné", "vira duende"), ("confete", "🎉", "Confete", "cai na dança"),
        ("maos", "🫶", "Mãos de coração", "sai voando"), ("oculos", "🕶️", "Óculos", "modo praia"), ("corgi", "🐶", "Corgi", "pula igual cachorro"),
        ("galaxia", "🌌", "Galáxia", "perde a gravidade"), ("leao", "🦁", "Leão", "treme de medo"), ("universo", "🪐", "Universo", "vira gigante")]


def reacao(rajadas, sorteio):
    """-> {"falas": [(texto, emoção, ações)], "cartaz": texto para a tela}. As ações novas vão como dicionário."""
    if len(rajadas) > 1:
        nomes = list(OrderedDict.fromkeys(r["nome"] for r in rajadas))
        conhecidos = [n for n in nomes if n != filtro.ANONIMO]
        ns = conhecidos[:3] or ["Pessoal"]
        texto = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " e " + ns[-1]
        if len(nomes) > len(ns) and conhecidos:
            texto += " e companhia"
        k = rajadas[0]["k"]
        acoes = list(_FAZ[k][2]) if k in _FAZ else ["gesto:comemorar", {"nome": "coracoes"}]
        cartaz = f"{CATALOGO[k][0] if k else 'presente'} x{sum(r['q'] for r in rajadas)}"
        return {"falas": [(sorteio("p_grupo", FALAS["grupo"]).format(ns=texto), "alegre", acoes)], "cartaz": cartaz, "quem": texto}
    r = rajadas[0]
    k, q, v, nome = r["k"], r["q"], r["valor"], r["nome"]
    grupo, emocao, acoes = _FAZ.get(k) or (("pequeno", "alegre", ["gesto:acenar"]) if v < 99 else ("medio", "alegre", ["gesto:comemorar"]) if v < GRANDE else
                                           ("grande", "alegre", ["gesto:dancar", {"nome": "confete"}]) if v < 5000 else ("enorme", "surpreso", [_corpo("gigante", 10), {"nome": "confete"}]))
    acoes = [dict(a) if isinstance(a, dict) else a for a in acoes]
    if k == "rosa":
        grupo, acoes[0]["q"] = "rosa1" if q == 1 else "rosas", min(q, 12)
    # Muitos presentes baratos somando bastante também ganham festa.
    if v >= GRANDE and k in ("rosa", "coracao", "heartme", "perfume", "rosquinha", "tiktok", "gg"):
        acoes = [*acoes, "gesto:dancar", {"nome": "confete"}]
    x = contado(k, q) if k else ""
    falas = [(filtro.frase(sorteio("p_" + grupo, FALAS[grupo]), nome, x=x), emocao, acoes)]
    if v >= 5000:
        falas.append((filtro.frase("Muito obrigado, {n}! Hoje você tá no topo da lista dos bonzinhos.", nome), "carinhoso", ["gesto:dancar"]))
    return {"falas": falas, "cartaz": f"{CATALOGO[k][0] if k else 'presente'} x{q}", "quem": "" if nome == filtro.ANONIMO else nome, "festa": v >= GRANDE}
