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


def escolher(pedido):
    """As comprovadas que combinam com o pedido, depois a busca, e por fim outra de Natal: nunca fica mudo."""
    p = _palavras(pedido)
    nota = {k: len(p & _palavras(k)) / max(1, len(_palavras(k.split(",")[0]))) for k in CERTAS}
    melhor = max(nota, key=nota.get)
    if not p or nota[melhor] >= .6:
        nome = melhor if p else random.choice(list(CERTAS))
        lista = CERTAS[nome][:]
    else:
        try:
            lista = buscar(pedido)
        except Exception:
            lista = []
    outras = [v[0] for k, v in CERTAS.items() if v and v[0] not in lista]
    return lista + random.sample(outras, 2)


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
