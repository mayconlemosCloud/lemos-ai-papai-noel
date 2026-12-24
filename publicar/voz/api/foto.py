"""Presente sem modelo 3D na Vercel: /foto-presente?q=pedido devolve uma foto pronta, com o fundo recortado (mesmo imagens.py da festa).
404 = não achou uma foto boa. Nunca gera imagem."""
import sys, time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "funcao/motor"))
import imagens
imagens.MODELO = RAIZ / "recorte/isnet-general-use.onnx"


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = " ".join(parse_qs(urlparse(self.path).query).get("q", [""])[0].split())[:60]
        t = time.perf_counter()
        try:
            png, d = imagens.achar(q)
        except Exception as e:
            png, d = None, {"motivo": repr(e)[:160]}
        print("[foto]", "achou" if png else "não achou", f"{time.perf_counter() - t:.1f}s", {k: d[k] for k in ("motivo", "erros", "busca_s", "corte_s", "candidatas") if k in d}, flush=True)
        corpo = png or b""
        self.send_response(200 if png else 404)
        # o mesmo presente não é procurado de novo: a Vercel guarda a foto por um mês
        for k, v in (("content-type", "image/png" if png else "text/plain"), ("content-length", str(len(corpo))), ("cache-control", "public, max-age=0, s-maxage=2592000" if png else "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)
