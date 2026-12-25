"""O teatrinho do Noel com a Mamãe Noel: reconhece o pedido e devolve as falas prontas dos dois. Regra daqui, sem IA.
Usado igual pela festa (servidor.py) e pelo link (publicar/voz/api/conversa.py).

Fala dela é um texto que começa com MARCA: escolhe a voz e a boca dela, e a marca sai antes de ir para a tela.
Toda fala do teatrinho leva a ação "mamae"; na primeira que não levar, o palco entende que o assunto mudou e ela vai embora."""
import random
import re

import teatro_cenas as tc
from acoes import plano
from teatro_cenas import MARCA

CONVITE = ("A Mamãe Noel tá aprontando na cozinha. Quer que eu chame ela?", "alegre", [{"nome": "mamae", "prepara": True}])
OUTRA = ["Quer ver outra da gente?", "E aí, quer ver mais uma da gente?"]
CHAMA = ["Velha! Vem cá, que tem visita!", "Mamãe Noel! Larga esse bolo e vem ver quem tá aqui!"]
CHEGA = ["Cheguei! Olá, meu bem! Ele já aprontou alguma?", "Olá, meu bem! Que alegria ter você aqui!"]
VAI = ["Vou ver o bolo no forno. Tchau, meu bem!", "Deixa eu ir, que os duendes tão quietos demais. Tchau, meu bem!"]
FALHOU = "Ih, ela não me ouviu! Deve tá com a batedeira ligada."

_NAO = re.compile(r"\b(nao|nem|depois|nada|chega|para|pare|tchau)\b")
_SIM = re.compile(r"\b(sim|quero|queremos|claro|vamos|bora|pode|ok|ta|esta bem|beleza|aceito|uhum|aham|certeza|gostaria|isso|manda|eba|oba|legal|chama|chame|outra|mais|de novo|faz)\b")
_ELA = r"\b(mamae noel|mae noel|senhora noel|(sua|tua) (esposa|mulher|velha)|vovo noel)\b"
_OUTRO = re.compile(r"\b(treno|passe\w+|renas?|presentes?|foto|musica|piada|gorro|luvas?|nevar|neve|roda)\b")      # disse outra coisa que ele sabe fazer
_SOBRE = re.compile(r"\b(como|qual|quais|quem|quant[oa]s?|por ?que|quando|ganhar|presente|presentes)\b")
_VEM = re.compile(r"\b(cham\w+|cade|onde|ver|traz\w*|traga|vem|venha|vir|mostr\w+|conhecer|conversar|falar|aparec\w+|quero|queria|entra|busca)\b")
_NOVE = re.compile(r"\bnao (quer\w*|gost\w*|faz|faca|precisa|cham\w+)\b")
# Sem falar da Mamãe Noel, só vale o que não se confunde com presente, foto, música ou neve.
_DIRETO = {"duelo": r"\b(duelo|batalha) de danca\b", "danca": r"\bdanca de oculos\b", "neve": r"\bguerra de (bolas?|bolinhas?|neve)\b", "ceia": r"\bceia de natal\b", "show": r"\bkaraoke\b", "magica": r"\b(show|truque) de magica\b|\b(faz|faca) (uma )?magica\b",
           "academia": r"\baula de ginastica\b"}
_FAZ = re.compile(r"\b(faz|faca|facam|fazer|fazem|quero ver|mostra\w*|bora|vamos|podem?|prepara\w*|encena\w*|brinca\w*)\b|^(um |uma |o |a )?(duelo|batalha|guerra|ceia|karaoke|show|truque|aula)\b")


def _convites():
    import cerebro
    return [c for lista in cerebro.CONVITES.values() for c in lista]


class Teatro:
    """Lembra o que já foi apresentado nesta visita."""

    def __init__(self, e=None):
        e = e or {}
        self.feitas = [str(x) for x in e.get("feitas") or []][-60:]
        self.chamou, self.aqui = bool(e.get("chamou")), bool(e.get("aqui"))

    def estado(self):
        return vars(self)

    # ---------------------------------------------------------- o que a pessoa pediu
    def pedido(self, texto, ultima):
        """-> "" se não é com o teatrinho; "nao"; ou a chave da cena."""
        t, u = plano(texto), plano(ultima)
        curta, ela = len(t.split()), re.search(_ELA, t)
        if curta > 16 or _NOVE.search(t):
            return "nao" if self.perguntou(u) and curta <= 6 else ""
        if self.perguntou(u) and not ela:
            if curta <= 6 and _NAO.search(t):
                return "nao"
            if curta <= 6 and _SIM.search(t) and not _OUTRO.search(t):
                return self.proxima()
        if re.search(r"\b(quer(o|ia)|ganhar|me da) (um|uma)\b|\bde presente\b", t) and not (ela or re.search(r"\bquero (um|uma) (duelo|batalha|guerra|show|aula)\b", t)):
            return ""                                        # "quero um karaokê" é presente
        if (ela or self.aqui and re.search(r"\b(voces|casal)\b", t)) and re.search(r"\b(convers(em|a|ar|ando|inha)|papo|brig(a|uem|ar)|discut\w+|fofoca\w*)\b", t) and not re.search(r"\bconversar? com\b", t):
            return self.papo()
        for k, r in _DIRETO.items():
            if k in tc.PRONTAS and re.search(r, t) and (_FAZ.search(t) or ela):
                return k
        if not ela and not (self.aqui and re.search(r"\b(voces|casal)\b", t)):
            return ""
        for c in sorted(tc.CENAS, key=lambda c: c[0] != "neve"):
            if c[0] in tc.PRONTAS and re.search(c[3], t) and not _SOBRE.search(t):
                return c[0]
        chamou = _VEM.search(t) and not re.search(r"\bcomo\b.*\bchama\b|\bnome\b", t) and not _SOBRE.search(t)
        return self.proxima() if chamou or curta <= 3 and ela else ""

    @staticmethod
    def perguntou(u):
        return any(plano(x) in u for x in OUTRA) or bool(re.search(r"\bcham(e|ar|o)\b.*\b(ela|mamae noel)\b", u))

    def convida(self, falas, oferecidos):
        """Uma vez por visita, no lugar de um convite comum, ele oferece chamá-la."""
        if self.chamou or len(oferecidos) < 2 or not falas or falas[-1] not in _convites():
            return falas
        self.chamou = True
        return [*falas[:-1], CONVITE]

    def proxima(self):
        """A primeira é a do bolo; depois, uma que ainda não fez. De vez em quando, só uma conversinha dos dois."""
        if not self.feitas:
            return "bolo"
        if len(self.feitas) > 1 and not any(k.startswith("papo") for k in self.feitas[-2:]) and random.random() < .5:
            return self.papo()
        todas = sorted(tc.PRONTAS)
        novas = [k for k in todas if k not in self.feitas]
        return random.choice(novas or [k for k in todas if k != self.feitas[-1]] or todas)

    def papo(self):
        todos = [f"papo{i}" for i in range(len(tc.PAPOS))]
        return random.choice([k for k in todos if k not in self.feitas] or todos)

    # ---------------------------------------------------------- as falas
    def falas(self, que, sorteio):
        """-> [(texto, emoção, ações)]"""
        aqui = {"nome": "mamae", "vem": True}
        if que == "nao":
            self.aqui = False
            return [(MARCA + sorteio("mamae_vai", VAI), "carinhoso", [{"nome": "mamae", "vem": True, "sai": True}])]
        itens, falas = tc.monta(que)
        saida = []
        if not self.aqui:
            saida = [(sorteio("mamae_chama", CHAMA), "alegre", [aqui, "gesto:chamar"]), (MARCA + sorteio("mamae_chega", CHEGA), "alegre", [aqui, "gesto:acenar"])]
        self.chamou = self.aqui = True
        self.feitas = (self.feitas + [que])[-60:]
        for i, (t, e, a) in enumerate(falas):
            comeca = [{"nome": "cena", "faz": "comeca", "itens": itens, "fora": que == "neve"}] if i == 0 and itens is not None else []
            saida.append((t, e, [aqui, *comeca, *a]))
        return [*saida, (sorteio("mamae_outra", OUTRA), "curioso", [aqui, {"nome": "cena", "faz": "fim"}])]


def e_teatro(acoes):
    return any(isinstance(a, dict) and a["nome"] == "mamae" and a.get("vem") for a in acoes)


def espera(acoes):
    """Segundos de silêncio pedidos pelo roteiro, antes e depois da fala."""
    return sum(a.get("seg", 0) for a in acoes if a["nome"] == "cena" and a["faz"] in ("pausa", "respiro"))


def fixas():
    """Tudo o que já vai gravado."""
    return [*CHAMA, *OUTRA, CONVITE[0], FALHOU] + [MARCA + x for x in CHEGA + VAI] + tc.fixas()
