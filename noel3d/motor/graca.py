"""Palhaçadas do Noel, por pedido: dá cambalhota, vira duende, derrete, troca a cor da roupa dele, manda rosa, coração e confete.
Regra daqui, sem IA. O desenho está em web/js/graca.js."""
import re

from acoes import achar_cor, plano

OUTRA = "Quer ver outra palhaçada?"


def _c(jeito, seg):
    return {"nome": "corpo", "jeito": jeito, "seg": seg}


def _e(qual, **k):
    return {"nome": "efeito", "qual": qual, **k}


# chave: (o que a pessoa diz, falas que servem, ação)
FAZ = {
    "cambalhota": (r"\b(cambalhota|cambalhotas|pirueta|estrelinha)\b", ["Segura o meu gorro! Lá vai o vovô!", "Faz trezentos anos que eu não tento. Sai da frente!"], _c("cambalhota", 6)),
    "duende": (r"\bduende\b", ["Opa! Quem foi que me encolheu?", "Olha só, agora eu alcanço o pote de biscoito de baixo!"], _c("duende", 8)),
    "gigante": (r"\b(gigante|grandao|enorme|cresce|crescer)\b", ["Comi fermento! Cuidado com o lustre!", "Ih, agora é que eu não passo na chaminé!"], _c("gigante", 7)),
    "engorda": (r"\b(gordo|gordao|engorda|engordar|barrigao|incha|inchar|balao)\b", ["Foi só uma rabanada! Bom, foram doze.", "Afasta, que o botão vai voar!"], _c("engorda", 7)),
    "derrete": (r"\b(derrete|derreter|derretido)\b", ["Ai, cheguei perto demais da lareira!", "Quem ligou o verão aqui dentro?"], _c("derrete", 7)),
    "flutua": (r"\b(flutua|flutuar|levita|levitar)\b", ["Olha, sem as mãos! E sem o chão!", "Acho que eu engoli pó de estrela!"], _c("flutua", 8)),
    "tonto": (r"\b(gira|girar|rodopia|rodopiar|rodopio|tonto|pia[oã]o)\b", ["Eita! Quem foi que ligou o chão?", "Para o mundo, que eu quero descer!"], _c("tonto", 6)),
    "pula": (r"\b(pula|pular|pulo|pulinho|canguru|saltar|salta)\b", ["Um, dois, e lá vai a barriga atrás!", "O chão tá tremendo? Sou eu!"], _c("pula", 6)),
    "espirra": (r"\b(espirra|espirrar|espirro|atchim)\b", ["Ai, essa barba faz cócega no meu nariz!", "Pó de presente! Sempre me pega!"], _c("espirra", 5)),
    "treme": (r"\b(treme|tremer|tremedeira|congela|congelar)\b", ["Brrr! Quem deixou a geladeira do Polo aberta?", "Meu joelho tá tocando maraca!"], _c("treme", 6)),
    "acelera": (r"\b(corre|correr|patina|patinar|acelera|surfa|surfar)\b", ["Sai da frente, que eu tô sem freio!", "Pista escorregadia! Olha a curva!"], _c("acelera", 7)),
    "discoteca": (r"\b(discoteca|balada|robozinho|pisca pisca)\b", ["Solta o som, que hoje o vovô tá elétrico!", "Virei pisca-pisca! Alguém me tira da tomada?"], _c("discoteca", 8)),
    "rosa": (r"\b(da|manda|joga|entrega|me de)\b.*\b(rosas?|flor|flores)\b", ["Colhi agora no jardim da Mamãe Noel. Não conta pra ela!", "Uma rosa pra alegrar o seu dia!"], _e("rosa")),
    "coracoes": (r"\b(manda|joga|faz|da|solta)\b.*\b(coracao|coracoes|coracaozinho|beijo|beijos|beijinho)\b", ["Segura esse carinho todo!", "Um montão de amor lá do Polo Norte!"], _e("coracoes")),
    "confete": (r"\b(confete|confetes|chuva de papel)\b", ["É festa! E quem varre é o duende!", "Viva! Olha a chuva colorida!"], _e("confete")),
    "universo": (r"\b(mostra|quero ver|faz|cade)\b.*\b(planeta|saturno|universo)\b", ["Peguei emprestado ali em cima. Depois eu devolvo!", "Esse planeta eu visito toda noite de Natal!"], _e("universo")),
    "galaxia": (r"\b(mostra|quero ver|faz|cade)\b.*\bgalaxia\b", ["Passei por ela ontem, de trenó. Olha que beleza!", "Cabe na mão, mas não assopra!"], _e("galaxia")),
}
TROCA = ["Olha a mágica! Que tal?", "Pronto! A Mamãe Noel vai achar que eu fui no salão.", "Gostei! Fiquei até mais novo!"]
SOLTAS = [k for k in FAZ if FAZ[k][2]["nome"] == "corpo"]              # para "faz uma palhaçada"
_PALHACO = re.compile(r"\b(palhacadas?|gracinhas?|faz (uma )?graca|faz (algo|alguma coisa|uma coisa) (engracad[oa]|legal|divertid[oa])|me faz rir|macaquice)\b")
# "gira!", "vira um duende", "dá uma cambalhota", "você consegue pular?": é com ele; "eu pulo", "meu cachorro gira" não
_MANDA = re.compile(r"^(papai noel |noel |agora |vai |ei |oi |entao )*(faz|faca|da|de|vira|vire|fica|fique|quero (ver|que)|voce|pode|consegue|tenta|bora|mostra|se )\b|\b(voce|noel)\b")
_NAO = re.compile(r"\b(nao|eu|meu|minha|ganhar|presente|trenó|treno|musica|foto|gorro|luvas?|chifres?|nariz|barba|cancao|cantar)\b")
_PERGUNTA = re.compile(r"\b(quem|qual|quais|onde|quando|quant[oa]s?|por ?que|gosta|gostam|tem|conhece|viu|mora|trabalha|ajuda|chama|e um|e uma)\b")
_SIM = re.compile(r"\b(sim|quero|claro|vamos|bora|pode|ok|beleza|aham|uhum|isso|manda|eba|oba|legal|outra|mais|de novo|faz)\b")
_OUTRO = re.compile(r"\b(ver|treno|passe\w+|renas?|presentes?|foto|musica|piada|gorro|luvas?|nevar|neve|roda|historia)\b")
_DELE = re.compile(r"\b(seu|sua|suas|teu|tua|tuas)\b( \w+)? (gorro|chapeu|luvas?|touca|roupa)\b")


def pedido(texto, ultima, sorteio):
    """-> falas [(texto, emoção, ações)], "nao" (cansou das palhaçadas) ou None."""
    t = plano(texto)
    n = len(t.split())
    if plano(OUTRA) in plano(ultima) and n <= 5:
        if re.search(r"\b(nao|chega|para|depois|nem)\b", t):
            return "nao"
        if _SIM.search(t) and not _OUTRO.search(t):
            return _monta(SOLTAS[sorteio("palhacada", list(range(len(SOLTAS))))], sorteio)
    if n > 12:
        return None
    if m := _DELE.search(t):                                 # "muda a cor do seu gorro", "deixa as suas luvas azuis"
        cor = achar_cor(texto)
        if not cor and not re.search(r"\bcor\b", t) or re.search(r"\b(igual|nao)\b", t):
            return None
        nome, tom = cor or sorteio("cor_dele", [("azul", "#1f5fd0"), ("verde", "#1f7a3a"), ("roxo", "#6f2bb0"), ("dourado", "#d9a62e"), ("rosa choque", "#ec1f86")])
        pecas = ["luvas"] if m[3].startswith("luva") else ["gorro", "luvas"] if m[3] == "roupa" else ["gorro"]
        return [(sorteio("troca_cor", TROCA), "alegre", [{"nome": "cor", "peca": p, "tom": tom, "cor": nome} for p in pecas])]
    if _PALHACO.search(t) and not re.search(r"\bnao\b", t):
        return _monta(SOLTAS[sorteio("palhacada", list(range(len(SOLTAS))))], sorteio)
    if n > 8 or _NAO.search(t) or _PERGUNTA.search(t):
        return None
    k = next((k for k, (r, *_) in FAZ.items() if re.search(r, t)), None)
    if not k or FAZ[k][2]["nome"] == "corpo" and n > 1 and not _MANDA.search(t):
        return None
    return _monta(k, sorteio)


def _monta(k, sorteio):
    return [(sorteio("graca_" + k, FAZ[k][1]), "alegre", [FAZ[k][2]]), (OUTRA, "curioso", [])]


def fixas():
    return [t for _, fs, _ in FAZ.values() for t in fs] + TROCA + [OUTRA]
