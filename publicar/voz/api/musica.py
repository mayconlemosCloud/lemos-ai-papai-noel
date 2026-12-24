"""Vitrola do Noel na Vercel: /musica?q=pedido devolve vídeos do YouTube que aceitam tocar no palco (mesmo musica.py da festa)."""
import json, sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "funcao/motor"))
import musica


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        p = parse_qs(urlparse(self.path).query)
        q = " ".join(p.get("q", [""])[0].split())[:80]
        try:
            codigo, r = (200, musica.escolher(q, bool(p.get("mais")))) if q else (400, [])
        except Exception as e:
            print("[musica]", q, repr(e)[:300], flush=True)
            codigo, r = 502, []
        corpo = json.dumps(r, ensure_ascii=False).encode()
        self.send_response(codigo)
        for k, v in (("content-type", "application/json; charset=utf-8"), ("content-length", str(len(corpo))), ("cache-control", "public, max-age=0, s-maxage=86400" if r else "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)
