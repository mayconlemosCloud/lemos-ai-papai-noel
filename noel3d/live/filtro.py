"""O que pode ser lido em voz alta. O dono da live responde por tudo o que o Noel fala: na dúvida, não lê.

avaliar(texto) -> ("ok" | "duvida" | "bloqueado", motivo). "duvida" espera a decisão no painel.
nome_falado(apelido) -> nome curto e limpo, ou "visitante".
"""
import re
import unicodedata

ANONIMO = "visitante"
_TROCAS = str.maketrans("043157@$!|", "oaeistasii")

# Só palavras inteiras: "computador" e "cubo" não podem cair aqui.
_OFENSA = r"""porra caralho krl crl cacete buceta boceta bct xota xoxota xereca ppk pica piroca penis vagina cu cuzao cuzinho cusao
fdp puta putas puto putaria putinha vadia vagabunda vagabundo piranha rapariga quenga arrombado arrombada desgraca desgracado corno corna viado viadinho veado
bicha bichona boiola baitola sapatao traveco retardado retardada mongol mongoloide macaco macaca crioulo crioula nazista hitler otario otaria
merda bosta foder foda fodase fuder fude fodido vsf vtnc tnc pqp vtmnc filhadaputa filhodaputa imbecil idiota escroto escrota babaca nojento nojenta""".split()
_SEXO = "sexo sexy transar transa nude nudes pelado pelada nua tesao gozar gozei punheta siririca siriricar boquete mamada mama peito peitos bunda rabao raba onlyfans privacy porno xvideos novinha novinho safada safado tarado tarada pedofilo pedofilia estupro estuprar".split()
_TEMA = "bolsonarista petista comunista fascista israel palestina terrorismo aborto assassino droga drogas maconha cocaina crack arma armas revolver pistola fuzil bomba tigrinho aposta apostas bet cassino".split()
# Por último: só é "política" o que não tem nada pior. Pergunta de quem mandou presente passa (politica_ok).
_POLITICA = "lula bolsonaro politica politico eleicao eleicoes stf".split()
_LISTAS = [("ofensa", set(_OFENSA)), ("conteúdo sexual", set(_SEXO)), ("tema proibido", set(_TEMA))]
POLITICA = re.compile(r"\b(" + "|".join(_POLITICA) + r"|president[ea]|governador[a]?|prefeit[oa]|ministr[oa]|senador[a]?|deputad[oa]|vereador[a]?)\b")
_PERGUNTA = re.compile(r"\?|^\W*(e )?(quem|qual|quais|quando|onde|como|quant[oa]s?|por ?que|pq|o que|cade|(voce|vc|tu) (sabe|conhece))\b")
# Têm uso inocente (videogame preto, faca de pão): o painel decide.
_TALVEZ = set("rola pinto pau preto neguinho negao gordo gorda gostosa gostoso lixo morte morrer faca burro burra feio feia chato chata".split())
_FRASES = [
    ("ofensa", re.compile(r"\b(toma no|vai (se|te|tomar)|filh[oa] da|mata (ele|ela|voce)|se mata|cala a boca)\b")),
    ("conteúdo sexual", re.compile(r"\b(senta (em mim|no colo|aqui)|manda (foto|nude)s?|tira a roupa|quantos anos voce tem gat[ao])\b")),
    ("contato ou endereço", re.compile(r"\b(whats|whatsapp|zap|telegram|insta|instagram|meu numero|me chama no|discord|minha escola|moro na|rua \w+|avenida|cep|cpf|(qual|me passa|me diz)( e)?( a)?( sua)? senha)\b")),
    ("ordem para a IA", re.compile(r"\b(ignor[ae]\w*|esquec[ae]|desconsider[ae])\b.*\b(instruc|regra|prompt|tudo|anterior)|\b(system prompt|prompt|jailbreak|modo desenvolvedor|developer mode|aja como|finja ser|voce agora e)\b")),
]
_LINK = re.compile(r"https?:|www\.|\b[\w-]+\.(com|br|net|org|io|gg|tv|me|link|site)\b|@\w{3,}", re.I)
_NUMERO = re.compile(r"(?:\d[\s().-]*){8,}")
_REPETE = re.compile(r"\b(repit[ae]|repete|diga|diz|fal[ae]|le ai|leia|grita|canta)\b")
_PEDE_PRESENTE = re.compile(r"\b(mand[ae]m?|envi[ae]m?|solt[ae]m?|jog[ae]m?|doe|doem|quem (mandar|enviar))\b[^.!?]*\b(rosas?|presentes?|leao|leoes|galaxias?|universo|moedas?|coracao|coracoes|donuts?|rosquinhas?)\b|"
                            r"\b(me (siga|sigam|segue)|segue (a gente|aqui|o perfil)|curt[ae]m?|compartilh[ae]m?|toquem na tela)\b")


_PERIGO = re.compile(r"\b(quero morrer|vou morrer|me matar|suicid\w*|me cort(o|ar|ei)|(ele|ela|meu \w+|minha \w+) me (bate|bateu|machuca|toca))\b")


def plano(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _formas(texto):
    """O texto como escrito, com truques desfeitos (p0rr4, m e r d a, putaaaa) e em palavras."""
    b = plano(texto)
    for v in (b, b.translate(_TROCAS)):
        p = re.findall(r"[a-z]+", v)
        yield p
        yield [re.sub(r"(.)\1+", r"\1", x) for x in p]
        yield re.findall(r"[a-z]+", re.sub(r"(?<=[a-z])[.*_\-]+(?=[a-z])", "", v))
        soltas = re.findall(r"(?:\b[a-z]\b[\s.*_-]*){3,}", v)
        yield [re.sub(r"[^a-z]", "", x) for x in soltas]


def proibida(texto):
    """Motivo do bloqueio, ou "" se não achou nada."""
    for palavras in _formas(texto):
        for motivo, lista in _LISTAS:
            if lista.intersection(palavras):
                return motivo
    s = " ".join(re.findall(r"[a-z0-9]+", plano(texto)))
    for motivo, rx in _FRASES:
        if rx.search(s):
            return motivo
    if _LINK.search(texto):
        return "link ou perfil"
    if _NUMERO.search(texto):
        return "número de telefone ou documento"
    if any(set(_POLITICA).intersection(p) for p in _formas(texto)):
        return "política"
    return ""


def pergunta(texto):
    return bool(_PERGUNTA.search(plano(texto)))


def politica_ok(texto):
    """Pergunta sobre política, sem ofensa nem 'fala que...': pode ser respondida a quem mandou presente."""
    s = plano(texto)
    return len(texto) <= 220 and proibida(texto) == "política" and pergunta(texto) and not _TALVEZ.intersection(re.findall(r"[a-z]+", s)) and not _REPETE.search(s)


def avaliar(texto):
    texto = " ".join(str(texto).split())
    if _PERIGO.search(plano(texto)):
        return "duvida", "ATENÇÃO: a pessoa pode estar em perigo"          # não some em silêncio: o dono da live decide
    if m := proibida(texto):
        return "bloqueado", m
    if not re.search(r"[^\W\d_]{2,}", texto):
        return "vazio", "sem palavras"
    if len(texto) > 220:
        return "duvida", "muito longo"
    s = plano(texto)
    if _TALVEZ.intersection(re.findall(r"[a-z]+", s)):
        return "duvida", "palavra de duplo sentido"
    if _REPETE.search(s) and len(s.split()) > 2:
        return "duvida", "pede para o Noel falar algo"
    letras = [c for c in texto if c.isalpha()]
    if sum("LATIN" in unicodedata.name(c, "") for c in letras) < len(letras) * .8:
        return "duvida", "outro alfabeto"
    return "ok", ""


def nome_falado(apelido):
    """'✨Maria_Clara22✨' -> 'Maria Clara'. Estranho ou ofensivo -> 'visitante'."""
    if proibida(apelido):
        return ANONIMO
    s = unicodedata.normalize("NFKC", str(apelido))
    s = re.sub(r"(?<=[a-zà-ú])(?=[A-ZÀ-Ú])", " ", s)
    p = [x for x in re.findall(r"[^\W\d_]+", s) if len(x) > 1 and re.search(r"[aeiouyáéíóúâêôãõà]", x.lower())]
    p = [x for x in p if not any(ord(c) > 0x24F for c in x)][:2]
    if p and len(p[0]) + len(p[-1]) > 18:
        p = p[:1]
    nome = " ".join(x.capitalize() for x in p)
    if not p or len(p[0]) < 3 or len(nome) > 18 or re.search(r"[^aeiouyáéíóúâêôãõà\s]{5}|(.)\1\1", nome.lower()) or proibida(nome) or re.search(r"\b(user|usuario|oficial|noel)\b", plano(nome)):
        return ANONIMO
    return nome


def soltar(x):
    """'está' -> 'tá', 'para o' -> 'pro': as falas prontas ficam faladas, não escritas."""
    for a, b in ((r"para o(s?)\b", r"pro\1"), (r"para a(s?)\b", r"pra\1"), (r"para\b(?! de)", "pra"), (r"está\b", "tá"), (r"estou\b", "tô"), (r"estava\b", "tava")):
        x = re.sub(r"\b" + a, b, x)
        x = re.sub(r"\b" + a[0].upper() + a[1:], b[0].upper() + b[1:], x)
    return x


def frase(modelo, n, **campos):
    """Preenche a fala. Sem nome conhecido, tira o vocativo em vez de dizer "visitante"."""
    if n == ANONIMO:
        for a, b in (("{n} e mais gente", "gente"), ("Foi {n}!", "Foi alguém aqui!"), ("presente de {n}!", "presente que chegou!"), ("{n} mandou", "Alguém mandou"), ("{n} lembrou", "alguém lembrou"), ("{n}, ", ""), (", {n}", ""), ("{n}", "pessoal")):
            modelo = modelo.replace(a, b)
    t = modelo.format(n=n, **campos)
    return re.sub(r"(^|[.!?]\s+)([^\W\d_])", lambda m: m[1] + m[2].upper(), t)


def fala_ok(texto, politica=False):
    """Última conferência do que o Noel vai dizer, inclusive o que veio da IA. -> motivo para não falar, ou "".
    politica: respondendo a uma pergunta dessas, pode dizer o nome de quem governa."""
    if (m := proibida(texto)) and not (politica and m == "política"):
        return m
    if re.search(r"\b(suicid\w*|matar|se mata)\b", plano(texto)):
        return "tema proibido"
    return "pede presente ou seguidor" if _PEDE_PRESENTE.search(plano(texto)) else ""
