"""Roda na Vercel antes de publicar: traz o modelo da voz (baixado do projeto kokoro-onnx, conferido) e o código de voz do motor."""
import hashlib, json, os, shutil, sys, urllib.request
from pathlib import Path
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
FUNCAO, MODELO = AQUI / "funcao", AQUI / "modelo"
ENDERECO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
RECORTE = AQUI / "recorte"
RECORTADOR = ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx", "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a")
CERTO = "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
FUNCAO.mkdir(exist_ok=True); MODELO.mkdir(exist_ok=True)
shutil.copy(RAIZ / "noel3d/motor/voz.py", FUNCAO / "voz.py")
shutil.copy(AQUI / "santa.npz", MODELO / "voices-v1.0.bin")          # só a voz pm_santa, tirada do arquivo original

# ---- regras da conversa: os mesmos arquivos da festa
MOTOR = FUNCAO / "motor"
MOTOR.mkdir(exist_ok=True); (FUNCAO / "web/js").mkdir(parents=True, exist_ok=True)
for f in "cerebro.py acoes.py passeio.py roda.py teatro.py teatro_cenas.py graca.py causos.py codex.py registro.py musica.py imagens.py cidades.json musicas.json".split():
    shutil.copy(RAIZ / "noel3d/motor" / f, MOTOR / f)
shutil.copy(RAIZ / "noel3d/web/js/catalogo.json", FUNCAO / "web/js/catalogo.json")
def som_de(j):                                             # as ceninhas são .flac: mesmo som, metade do tamanho
    f = j.with_suffix(".flac")
    return f if f.exists() else j.with_suffix(".wav")


gravadas = {json.loads(j.read_text(encoding="utf-8"))["texto"]: j for j in sorted((RAIZ / "noel3d/motor/cache").glob("*.json")) if som_de(j).exists()}
(MOTOR / "fixas.json").write_text(json.dumps({t: som_de(j).name for t, j in gravadas.items()}, ensure_ascii=False), encoding="utf-8")

# ---- a página: o mesmo palco da festa, com o motor dentro do navegador
pasta = [x for x in sys.argv[1:] if not x.startswith("--")]
SITE = Path(pasta[0]).resolve() if pasta else AQUI / "public"
if pasta or os.environ.get("VERCEL"):                      # no computador só monta numa pasta que você disser
    if SITE != AQUI / "public":
        shutil.copytree(AQUI / "public", SITE, dirs_exist_ok=True)
    shutil.copytree(RAIZ / "noel3d/web", SITE, dirs_exist_ok=True)
    (SITE / "tv.html").unlink(missing_ok=True)                         # aqui não há código para digitar: a TV é escolhida na lista
    t = (SITE / "tela.html").read_text(encoding="utf-8")
    if t.count("data-servidor") != 1:
        raise SystemExit("tela.html mudou")
    (SITE / "tela.html").write_text(t.replace("data-servidor", "data-servidor data-local"), encoding="utf-8")
    falas = SITE / "falas"; falas.mkdir(exist_ok=True)
    for j in gravadas.values():
        shutil.copy(j, falas); shutil.copy(som_de(j), falas)
    shutil.copy(RAIZ / "voz/riso.wav", falas / "riso.wav"); shutil.copy(AQUI / "riso.json", falas / "riso.json")
    (falas / "espera.json").write_text(json.dumps([[t, gravadas[t].stem] for t in ("Deixa eu pensar...", "Olha, veja só...", "Boa! Um instantinho...") if t in gravadas], ensure_ascii=False), encoding="utf-8")
    h = (SITE / "index.html").read_text(encoding="utf-8")
    for de, para in (("<html ", '<html data-servidor data-local ' + ('data-medir="G-N0EVR128WE" ' if os.environ.get("VERCEL_ENV") == "production" else "")), (" A imagem da câmera não sai deste aparelho.</p>", "</p>"), ('Entrar na oficina</button></div>', 'Entrar na oficina</button><a id="privacidade" href="/privacidade.html">Privacidade</a></div>')):
        if h.count(de) != 1:
            raise SystemExit("index.html mudou: " + de)
        h = h.replace(de, para)
    (SITE / "index.html").write_text(h, encoding="utf-8")
    print("página pronta:", SITE)
if "--sem-voz" in sys.argv:
    raise SystemExit

# ---- recortador das fotos de presente (o mesmo da festa)
RECORTE.mkdir(exist_ok=True)
corte = RECORTE / "isnet-general-use.onnx"
if not corte.exists():
    urllib.request.urlretrieve(RECORTADOR[0], corte)
with open(corte, "rb") as a:
    if hashlib.file_digest(a, "sha256").hexdigest() != RECORTADOR[1]:
        raise SystemExit("recortador diferente do esperado")

# ---- modelo da voz
original = MODELO / "kokoro-v1.0.onnx"
local = RAIZ / "voz/kokoro-v1.0.onnx"
if local.exists():
    shutil.copy(local, original)
else:
    urllib.request.urlretrieve(ENDERECO, original)
with open(original, "rb") as a:
    if hashlib.file_digest(a, "sha256").hexdigest() != CERTO:
        raise SystemExit("modelo da voz diferente do esperado")
sys.path.insert(0, str(FUNCAO))
sys.modules.setdefault("numpy", type(sys)("numpy"))                    # aqui só se usa a parte que copia o arquivo, sem numpy
import voz
voz.VOZ, voz.LIB = MODELO, MODELO
print("modelo pronto:", voz.modelo_com_duracao().name)
original.unlink()                                                      # fica só a cópia que informa o tempo de cada som
