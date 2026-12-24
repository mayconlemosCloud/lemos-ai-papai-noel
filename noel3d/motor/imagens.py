"""Presente que não existe em 3D: procura uma foto pronta na internet e recorta o fundo aqui no computador, na hora.
Não usa a IA e nunca gera imagem. Só aceita foto cujo título tenha todas as palavras do pedido."""
import html
import io
import json
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

MODELO = Path.home() / ".rembg/models/isnet-general-use/isnet-general-use.onnx"
UA = {"User-Agent": "Mozilla/5.0 (compatible; brinquedo-educativo/0.1)", "Accept-Language": "pt-BR"}
VAZIAS = set("um uma uns umas o a os as de do da dos das com para pra pro em no na e que meu minha novo nova grande pequeno pequena".split())
PROIBIDAS = re.compile(r"\b(arma|armas|revolver|pistola|fuzil|espingarda|metralhadora|municao|faca|punhal|bomba|granada|droga|drogas|maconha|cocaina|cigarro\w*|vape|cerveja\w*|vodka|whisky|cachaca|sex\w*|porn\w*|nu|nua|nude\w*|pelad\w*|erotic\w*|lingerie|calcinha|vibrador|preservativo|camisinha|sangue|cadaver|morto|morta|suicid\w*|nazi\w*)\b")
_sessao, _trava, _cache, _erros = None, threading.Lock(), {}, []
DESCANSA, _usado, _vigia = 0, 0., None       # modo leve: segundos sem uso até o recortador sair da memória (0 = fica)
_fila, _pedidos = ThreadPoolExecutor(1), {}


def _plano(s):
    return unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()


def _palavras(s):
    return {re.sub(r"s$", "", p) for p in re.findall(r"[a-z0-9]+", _plano(s)) if p not in VAZIAS}


def permitido(pedido):
    return bool(_palavras(pedido)) and len(pedido) <= 60 and not PROIBIDAS.search(_plano(pedido))


def _pega(url):
    for vez in (0, 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=3.5) as r:
                return r.read(6_000_000)
        except urllib.error.HTTPError as e:                    # o acervo pediu calma: espera o que ele mandar, se for pouco
            pausa = e.headers.get("Retry-After", "1")
            if e.code != 429 or vez or not pausa.isdigit() or int(pausa) > 2:
                raise
            time.sleep(max(1, int(pausa)))


def _api(site, **q):
    q = {"action": "query", "format": "json", "formatversion": 2, **q}
    return json.loads(_pega(f"https://{site}/w/api.php?" + urllib.parse.urlencode(q))).get("query", {}).get("pages", [])


_DESENHO = re.compile(r"\.(svg|gif|tiff?|pdf|djvu|webm|ogv)\b|diagram|scheme|esquema|logo|map\b|chart|drawing|patent|range", re.I)


def _wiki(p):
    """Artigo do próprio objeto (aceita apelidos: cubo mágico = Cubo de Rubik) e as fotos que o acervo marca como sendo dele."""
    campos = {"prop": "pageimages|pageprops", "piprop": "thumbnail", "pithumbsize": 600, "pilicense": "free", "ppprop": "wikibase_item|disambiguation"}
    g = [x for x in _api("pt.wikipedia.org", titles=p[:1].upper() + p[1:], redirects=1, **campos) if not x.get("missing")]
    if not g:
        g = [x for x in _api("pt.wikipedia.org", generator="search", gsrsearch=p, gsrlimit=4, **campos) if _palavras(x["title"]) == _palavras(p)]
    if not g or "disambiguation" in g[0].get("pageprops", {}):
        return []
    x, r = g[0], []
    if "thumbnail" in x and not _DESENHO.search(x["thumbnail"]["source"]):
        r.append((x["title"], x["thumbnail"]["source"], .35))
    q = x.get("pageprops", {}).get("wikibase_item")
    if q:
        fotos = _seguro(_api, "commons.wikimedia.org", generator="search", gsrnamespace=6, gsrlimit=12, prop="imageinfo", iiprop="url", iiurlwidth=500,
                        gsrsearch=f"haswbstatement:P180={q} filetype:bitmap")
        r += [(f["title"][5:], f["imageinfo"][0]["thumburl"], .1) for f in sorted(fotos, key=lambda f: f["index"]) if not _DESENHO.search(f["title"])][:5]
    return r


def _web(p):
    pagina = _pega("https://www.bing.com/images/search?adlt=strict&setlang=pt-br&cc=BR&q=" + urllib.parse.quote(p)).decode("utf-8", "replace")
    r = []
    for m in re.findall(r'class="iusc"[^>]*? m="([^"]+)"', pagina):
        try:
            d = json.loads(html.unescape(m))
            r.append((d.get("t", ""), d["turl"] + "&w=600&h=600&c=0&rs=1", .2))
        except (ValueError, KeyError):
            pass
    return r


def _seguro(f, *a, **k):
    try:
        return f(*a, **k)
    except Exception as e:
        _erros.append(f"{f.__name__}: {e!r}"[:120])
        return []


def _baixa(c):
    try:
        im = Image.open(io.BytesIO(_pega(c[1])))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            fundo = Image.new("RGBA", im.size, "white")
            im = Image.alpha_composite(fundo, im)
        im = im.convert("RGB")
        im.thumbnail((640, 640))
        a = np.asarray(im.resize((96, 96))).astype("f4")
        b = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
        branco = float((b.min(1) > 232).mean())           # quanto da borda é branca: recorta melhor
        antiga = float(np.ptp(a, axis=2).mean()) < 9 and branco < .8      # foto antiga em preto e branco: só se não houver outra
        return c, im, branco - 2 * antiga
    except Exception:
        return None


def _descansar():
    global _sessao, _vigia
    while True:
        time.sleep(min(10, DESCANSA))
        with _trava:
            if time.monotonic() - _usado > DESCANSA:
                _sessao = _vigia = None
                return


def carregar():
    global _sessao, _usado, _vigia
    with _trava:
        _usado = time.monotonic()
        if _sessao is None and MODELO.exists():
            import onnxruntime as ort
            o = ort.SessionOptions()
            o.intra_op_num_threads = 4
            o.enable_cpu_mem_arena = False
            _sessao = ort.InferenceSession(str(MODELO), o, providers=["CPUExecutionProvider"])
            if DESCANSA and not _vigia:
                _vigia = threading.Thread(target=_descansar, daemon=True)
                _vigia.start()
    return _sessao is not None


def _recorta(im):
    x = np.asarray(im.resize((1024, 1024), Image.BILINEAR)).astype("f4")
    x = (x / max(x.max(), 1e-6) - .5).transpose(2, 0, 1)[None]
    carregar()                                                 # pode ter saído da memória
    with _trava:
        m = _sessao.run(None, {_sessao.get_inputs()[0].name: x})[0][0, 0]
    m = np.clip(((m - m.min()) / (np.ptp(m) + 1e-6) - .12) / .76, 0, 1)
    area = float((m > .5).mean())
    if not .06 < area < .93:
        return None
    duvida = float(((m > .08) & (m < .92)).mean()) / area      # pedaços meio transparentes: recorte incerto
    im = im.convert("RGBA")
    im.putalpha(Image.fromarray((m * 255).astype("u1")).resize(im.size, Image.BILINEAR))
    return duvida, im.crop(im.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox())


def _achar(pedido):
    """(png, dados) ou (None, dados com o motivo)."""
    chave = " ".join(sorted(_palavras(pedido)))
    if chave in _cache:
        return _cache[chave]
    if not permitido(pedido):
        return None, {"motivo": "pedido não permitido"}
    if not carregar():
        return None, {"motivo": "sem o recortador instalado"}
    pedido = re.sub(r"^((um|uma|uns|umas|o|a|os|as|meu|minha|novo|nova)\s+)+", "", pedido.strip().lower())      # "Um cubo mágico" -> "cubo mágico"
    t = time.time()
    _erros.clear()
    with ThreadPoolExecutor(8) as ex:
        a, b = ex.submit(_seguro, _wiki, pedido), ex.submit(_seguro, _web, pedido)
        quer = _palavras(pedido)
        serve = lambda l: [x for x in l[:30] if quer <= _palavras(x[0]) and not PROIBIDAS.search(_plano(x[0]))]
        web = serve(b.result()) or serve(_seguro(_web, pedido + " de brinquedo"))      # às vezes a busca devolve coisas sem relação: tenta de outro jeito
        vistos = [x for x in ex.map(_baixa, a.result() + web[:5]) if x]
    d = {"busca_s": round(time.time() - t, 1), "candidatas": len(vistos), **({"erros": _erros[:3]} if _erros else {})}
    if not vistos:
        return None, {**d, "motivo": "nenhuma foto com o nome certo"}
    vistos.sort(key=lambda x: -(x[2] + x[0][2]))
    t = time.time()
    melhor = None
    for c, im, branco in vistos[:3]:
        r = _recorta(im)
        if r and (melhor is None or r[0] < melhor[0]):
            melhor = (*r, c[0], branco)
        gasto = time.time() - t
        if melhor and (melhor[0] < .12 or melhor[0] < .2 and gasto > 3) or gasto > 6:      # recorte furado: insiste em outra foto
            break
    if melhor:
        s = io.BytesIO()
        melhor[1].save(s, "PNG")
        _cache[chave] = s.getvalue(), {**d, "corte_s": round(time.time() - t, 1), "titulo": melhor[2][:80], "branco": round(melhor[3], 2), "duvida": round(melhor[0], 2)}
        return _cache[chave]
    return None, {**d, "motivo": "recorte ruim"}


def achar(pedido):
    """Um pedido por vez; se a mesma foto já está sendo preparada, espera por ela."""
    chave = " ".join(sorted(_palavras(pedido)))
    f = _pedidos.get(chave)
    if f is None or f.done() and f.exception() is None and f.result()[0] is None:      # não achou antes: tenta de novo
        f = _pedidos[chave] = _fila.submit(_achar, pedido)
        while len(_pedidos) > 60:
            velha = next(iter(_pedidos))
            _pedidos.pop(velha)
            _cache.pop(velha, None)
    return f.result()


def adiantar(pedido):
    """Começa a preparar a foto enquanto a conversa segue."""
    chave = " ".join(sorted(_palavras(pedido)))
    if chave and chave not in _pedidos and permitido(pedido):
        _pedidos[chave] = _fila.submit(_achar, pedido)


def pronta(pedido):
    return " ".join(sorted(_palavras(pedido))) in _cache
