"""Procura músicas no YouTube (sem conta nem chave). Só devolve vídeos que aceitam tocar dentro do palco."""
import json
import random
import re
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_cache = {}
# Testadas uma a uma tocando fora do site do YouTube (23/12/2026). Muitas gravadoras bloqueiam isso (erro 150).
CERTAS = json.loads((Path(__file__).parent / "musicas.json").read_text(encoding="utf-8"))


def _palavras(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return set(re.findall(r"[a-z]{3,}", s)) - {"natal", "musica", "musicas", "uma", "the", "you", "meu", "das"}


def escolher(pedido, mais=False):
    """O que a pessoa pediu: as comprovadas que combinam, senão a busca. mais=True traz outras versões.
    Só troca por outra de Natal quando o pedido era de Natal (ou não disse qual)."""
    p = _palavras(pedido)
    natal = not p or bool(re.search(r"natal|christmas|noel", pedido, re.I))
    if not mais:
        nota = {k: len(p & _palavras(k)) / max(1, len(_palavras(k.split(",")[0]))) for k in CERTAS}
        melhor = max(nota, key=nota.get)
        if not p:
            return CERTAS[random.choice(list(CERTAS))][:]
        if nota[melhor] >= .6 and len(p & _palavras(melhor)) >= len(p) * .6:
            return CERTAS[melhor][:]
        return buscar(pedido)
    lista = []
    if p:
        with ThreadPoolExecutor(3) as ex:
            grupos = list(ex.map(lambda q: buscar(f"{pedido} {q}"), ("letra", "ao vivo", "cover")))
        lista = [v for i in range(4) for g in grupos for v in g[i:i + 1]]
        lista.sort(key=lambda v: -len(p & _palavras(v["titulo"] + " " + v["canal"])))      # primeiro as que têm tudo o que pediram
    return lista + (random.sample([v[0] for v in CERTAS.values() if v], 2) if natal else [])


def _aceita(v):
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote("https://www.youtube.com/watch?v=" + v["id"])
    try:
        return "title" in json.load(urllib.request.urlopen(u, timeout=4))
    except Exception:
        return False                                         # dono do vídeo não deixa incorporar


def buscar(pedido):
    if pedido in _cache:
        return _cache[pedido]
    import yt_dlp
    op = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True, "socket_timeout": 6, "age_limit": 12}
    with yt_dlp.YoutubeDL(op) as y:
        achados = y.extract_info("ytsearch8:" + pedido + " música", download=False).get("entries") or []
    bons = [{"id": v["id"], "titulo": v.get("title") or "", "canal": v.get("channel") or "", "dur": v.get("duration")}
            for v in achados if 60 <= (v.get("duration") or 0) <= 600]
    with ThreadPoolExecutor(6) as ex:
        bons = [v for v, ok in zip(bons, ex.map(_aceita, bons)) if ok][:4]
    if bons:
        _cache[pedido] = bons
    return bons
