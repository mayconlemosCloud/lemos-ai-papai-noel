"""Passeio de trenó: entende, pela voz, onde a pessoa mora. Sem IA: lista de cidades do IBGE e, para bairro, o Photon (OpenStreetMap).
Só o nome do lugar sai daqui, pedido pelo servidor; nada sobre a pessoa ou o aparelho dela vai junto."""
import difflib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from acoes import plano

ONDE = re.compile(r"\bonde (voce|ce) mora\b")
PERGUNTA = "Então me conta: onde você mora?"
_PEDE = re.compile(r"\b(quero|queria|vamos|bora|partiu|pode|podemos|leva|da|dar|fazer|faz|cade|comeca|comecar|topo|aceito)\b.*\b(passear|passeio|treno|voar)\b|^(o |um )?(passeio|passear|voar)( (de|no) \w+)?( papai noel| noel)?$")
_NAO_PEDE = re.compile(r"\b(nao|ganhar|presente|musica|foto)\b")
_SIM = re.compile(r"\b(sim|quero|claro|vamos|bora|partiu|aceito|topo|pode|com certeza|isso|demorou|ok|simbora|legal|eba|oba)\b")


def quer_passear(texto, ultima=""):
    """Pediu o passeio, ou disse sim ao convite que o Noel acabou de fazer."""
    t, u = plano(texto), plano(ultima)
    if _NAO_PEDE.search(t):
        return False
    return bool(_PEDE.search(t) or re.search(r"\bpasseio\b", u) and "?" in ultima and "bicicleta" not in u and _SIM.search(t))


UFS = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
       "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima",
       "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins"}
_UF = {plano(v): k for k, v in UFS.items()}
APELIDOS = {"rio": "rio de janeiro", "sampa": "sao paulo", "minas": "minas gerais", "bh": "belo horizonte", "beaga": "belo horizonte", "floripa": "florianopolis", "bsb": "brasilia", "poa": "porto alegre"}
CIDADES = [{"nome": c[0], "uf": c[1], "regiao": UFS[c[1]], "lat": c[2], "lon": c[3], "capital": len(c) > 4, "n": plano(c[0])} for c in json.loads((Path(__file__).parent / "cidades.json").read_text(encoding="utf-8"))]
POR_NOME = {}
for _c in CIDADES:
    POR_NOME.setdefault(_c["n"], []).append(_c)
_INICIO = re.compile(r"^(papai noel|noel|eu|a gente|nos|agora|moro|mora|moramos|morando|vivo|sou|estou|to|fica|la|aqui|ali|e|ah|oh|ola|olha|bom|entao|na verdade|minha casa|perto|pertinho|(no |na |do |da )?(bairro|cidade|comunidade)|em|no|na|nos|nas|do|da|dos|das|de|o|a|sim|nao) ")
_FIM = re.compile(r" (ne|ta|papai|noel|por favor|mesmo|viu|ok|la|aqui|brasil|estado|cidade|em|no|na|do|da|de|que fica|e|o|a)$")
_LIGA = re.compile(r" (em|no|na|do|da|de|la|que fica|cidade|estado|bairro)$")
_OUTRO = re.compile(r"\b(musica|foto|gorro|luvas?|presentes?|tchau|toca|toque|piada|renas?)\b")
_RECUSA = re.compile(r"^(nao|nao sei|nada|sei la|segredo|esquece|deixa|cancela|depois|para|parar)( nao| sei| quero| vou| posso| isso| pra la| falar| dizer| contar| obrigad[oa]| agora| ir| te| voce| papai| noel)*$|\bnao (quero|vou|posso|gosto de) (te )?(falar|dizer|contar|ir|passear|voar)\b|\be segredo\b")


def miolo(texto):
    """'eu moro lá em Niterói, tá?' -> 'niteroi'. Para assim que sobra um nome de cidade: 'Bom Jesus' não perde o 'Bom'."""
    t = plano(texto)
    for _ in range(12):
        if t in POR_NOME or t in APELIDOS:
            break
        n = _INICIO.sub("", t, count=1)
        if n == t:
            n = _FIM.sub("", t, count=1)
        if n == t:
            break
        t = n
    return APELIDOS.get(t, t)


def separa(t):
    """'campo grande no rio' -> ('campo grande', 'rio de janeiro')"""
    if t in POR_NOME:
        return t, ""
    p = t.split()
    for i in range(1, len(p)):                              # o final mais longo que for estado ou cidade
        fim = " ".join(p[i:])
        fim = APELIDOS.get(fim, fim)
        if fim in _UF or fim.upper() in UFS or fim in POR_NOME and (len(fim) > 4 and (p[i - 1] in ("em", "no", "na", "do", "da", "de") or any(c["capital"] for c in POR_NOME[fim]))):
            nome = " ".join(p[:i])
            while _LIGA.search(nome):
                nome = _LIGA.sub("", nome)
            if nome and not _LIGA.search(" " + nome):
                return nome, plano(UFS[fim.upper()]) if fim.upper() in UFS else fim
    return t, ""


def no_mapa(busca, brasil=True):
    q = {"q": busca[:80], "limit": 10, **({"bbox": "-74.1,-33.9,-28.6,5.4"} if brasil else {})}
    r = urllib.request.Request("https://photon.komoot.io/api/?" + urllib.parse.urlencode(q), headers={"User-Agent": "noel3d/1.0"})
    with urllib.request.urlopen(r, timeout=5) as f:
        saida = []
        for x in json.load(f).get("features", []):
            p, (lon, lat) = x["properties"], x["geometry"]["coordinates"]
            if p.get("osm_key") not in ("place", "boundary") or not p.get("name"):
                continue
            br = p.get("countrycode") == "BR"
            cidade = p.get("city") or p.get("county") or ""
            saida.append({"nome": p["name"], "regiao": (cidade if plano(cidade) != plano(p["name"]) else "") or (p.get("state") or "" if br else p.get("country") or ""), "cidade": plano(cidade), "estado": plano(p.get("state") or ""),
                          "lat": lat, "lon": lon, "br": br, "n": plano(p["name"]), "osm": True})
        return saida


def _capital(c):
    return any(x["capital"] for x in POR_NOME.get(c, []))


def procurar(texto, mapa=no_mapa):
    """-> lista de lugares possíveis: [] não achou, 1 certo, 2 ou mais precisa perguntar."""
    nome, onde = separa(miolo(texto))
    if len(nome) < 2 or len(nome.split()) > 6:
        return []
    aqui = POR_NOME.get(nome, [])
    if onde:
        ufs = {_UF[onde]} if onde in _UF else set()
        ufs |= {c["uf"] for c in POR_NOME.get(onde, [])}
        if onde in _UF and (a := [c for c in aqui if c["uf"] in ufs]):
            return a[:1]
    elif c := [c for c in aqui if c["capital"]]:
        return c[:1]
    parecido = lambda x: x["n"] == nome or difflib.SequenceMatcher(None, x["n"], nome).ratio() >= .82  # noqa: E731
    falhou = False
    try:
        m = [x for x in mapa(f"{nome} {onde}".strip()) if x["br"] and parecido(x)]
        if onde:
            m = [x for x in m if onde in (x["cidade"], x["estado"]) or x["estado"] in {plano(UFS[u]) for u in ufs}]
            m.sort(key=lambda x: x["cidade"] != onde)
        if not aqui and not onde and len(nome) >= 4 and not any(_capital(x["cidade"]) for x in m):
            m = [x for x in mapa(nome, False)[:1] if x["n"] == nome and not x["br"]] or m      # lugar conhecido fora do Brasil
    except Exception:
        m, falhou = [], True
    if any(x["n"] == nome for x in m):
        m = [x for x in m if x["n"] == nome]
    if onde:
        return (m or [c for c in aqui if c["uf"] in ufs])[:1]
    if aqui:                                                # nome de cidade que também é bairro de capital: pergunta qual
        m = [x for x in m if _capital(x["cidade"])]
    elif sum(_capital(x["cidade"]) for x in m) == 1:
        m = [x for x in m if _capital(x["cidade"])]
    todos = []
    for x in [*m, *aqui]:
        if not any(abs(x["lat"] - y["lat"]) + abs(x["lon"] - y["lon"]) < .3 for y in todos):
            todos.append(x)
    if not todos and len(nome) >= 5:                        # o microfone trocou uma letra
        todos = [POR_NOME[n][0] for n in difflib.get_close_matches(nome, POR_NOME, 1, .84)]
    if not todos and falhou:
        raise OSError("mapa fora do ar")
    return todos


class Viagem:
    """Conversa curta sobre o destino. ouvir() -> ('ir', lugar) | ('perguntar', frase) | ('desistir', frase) | ('outro', '')"""

    def __init__(self):
        self.tentou, self.opcoes, self.pergunta = 0, [], ""

    def espera(self, ultima):
        """A última coisa que o Noel falou foi uma pergunta sobre o destino?"""
        return bool(ONDE.search(plano(ultima)) or self.pergunta and ultima and self.pergunta.endswith(ultima))

    def _pergunta(self, frase):
        self.pergunta = frase
        return "perguntar", frase

    def ouvir(self, texto, mapa=no_mapa):
        t = plano(texto)
        if _RECUSA.search(t):
            return "desistir", "Tudo bem, fica sendo nosso segredo!"
        if _OUTRO.search(t) and not re.search(r"\bmor[oa]\b", t) and miolo(texto) not in POR_NOME:
            return "outro", ""
        if self.opcoes:
            ordem = next((i for i, r in enumerate((r"\bprimeir[oa]\b", r"\bsegund[oa]\b", r"\bterceir[oa]\b|\bultim[oa]\b")) if re.search(r, t)), None)
            if ordem is not None and len(self.opcoes) <= 3:
                return "ir", self.opcoes[min(ordem, len(self.opcoes) - 1)]
            r = miolo(texto)
            v = [x for x in self.opcoes if r and (r == plano(x["regiao"]) or r in (x.get("cidade"), x.get("estado")) or r.upper() == x.get("uf") or plano(x["regiao"]) in t or difflib.SequenceMatcher(None, r, plano(x["regiao"])).ratio() > .8)]
            if v:
                return "ir", v[0]
            texto = f"{self.opcoes[0]['n']} em {r}" if r and r != self.opcoes[0]["n"] else texto
        achou = procurar(texto, mapa)
        if len(achou) == 1:
            return "ir", achou[0]
        self.tentou += 1
        if achou:
            if self.tentou > 2:
                return "ir", achou[0]
            self.opcoes = achou
            nomes = list(dict.fromkeys(x["regiao"] for x in achou))
            return self._pergunta(f"Conheço mais de um lugar chamado {achou[0]['nome']}! " + (f"É o de {', '.join(nomes[:-1])} ou {nomes[-1]}?" if 2 <= len(nomes) <= 3 else "Em que estado fica o seu?"))
        if self.opcoes and self.tentou > 1:
            return "ir", self.opcoes[0]
        if self.tentou >= 3:
            return "desistir", "Esse cantinho ainda não está no meu mapa! Vou pedir para os duendes procurarem."
        return self._pergunta("O vento soprou bem na hora! Fala de novo o nome da sua cidade?" if self.tentou == 1 else "Quase peguei! Que cidade grande fica perto de você?")
