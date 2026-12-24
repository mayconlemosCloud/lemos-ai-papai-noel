"""Roda na Vercel antes de publicar: traz o modelo da voz (baixado do projeto kokoro-onnx, conferido) e o código de voz do motor."""
import hashlib, shutil, sys, urllib.request
from pathlib import Path
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
FUNCAO, MODELO = AQUI / "funcao", AQUI / "modelo"
ENDERECO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
CERTO = "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
FUNCAO.mkdir(exist_ok=True); MODELO.mkdir(exist_ok=True)
shutil.copy(RAIZ / "noel3d/motor/voz.py", FUNCAO / "voz.py")
shutil.copy(AQUI / "santa.npz", MODELO / "voices-v1.0.bin")          # só a voz pm_santa, tirada do arquivo original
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
