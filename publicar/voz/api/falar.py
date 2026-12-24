"""Voz do Noel na Vercel: /api/falar?t=texto devolve o som (WAV) e, no cabeçalho x-boca, os movimentos da boca. Mesma voz e mesmo código do motor (noel3d/motor/voz.py)."""
import json, sys, time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "funcao"))
import voz
voz.VOZ = voz.LIB = RAIZ / "modelo"
voz.modelo_com_duracao = lambda: voz.LIB / "kokoro-duracao.onnx"
NOEL, MAXIMO = voz.Voz(threads=2, onde="cpu"), 220


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        texto = parse_qs(urlparse(self.path).query).get("t", [""])[0].strip()
        if not texto or len(texto) > MAXIMO:
            return self.responder(400, "text/plain; charset=utf-8", f"Escreva de 1 a {MAXIMO} letras.".encode())
        acordou = NOEL._k is None
        a = time.perf_counter(); NOEL.carregar()
        b = time.perf_counter(); som, sr, boca = NOEL.sintetizar(texto)
        c = time.perf_counter()
        # frase igual não gasta processamento de novo: a Vercel guarda a resposta
        self.responder(200, "audio/wav", voz.para_wav(som, sr), {
            "cache-control": "public, max-age=0, s-maxage=2592000",
            "x-boca": json.dumps(boca, separators=(",", ":")), "x-ligar": f"{b - a:.2f}" if acordou else "0", "x-falar": f"{c - b:.2f}", "x-duracao": f"{len(som) / sr:.2f}"})

    def responder(self, codigo, tipo, corpo, mais={}):
        self.send_response(codigo)
        for k, v in {"content-type": tipo, "content-length": str(len(corpo)), **mais}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)
