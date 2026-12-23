"""Liga o motor da live, abre o palco em pé e o painel, e desliga tudo quando o palco fecha."""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PORTA = 8801
URL = f"http://127.0.0.1:{PORTA}"


def no_ar():
    try:
        return urllib.request.urlopen(URL + "/painel", timeout=1).status == 200
    except OSError:
        return False


def navegador():
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""), os.environ.get("LocalAppData", "")):
        for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
            if base and (Path(base) / p).exists():
                return str(Path(base) / p)
    raise SystemExit("Chrome ou Edge não encontrado.")


motor = None
if not no_ar():
    log = open(AQUI.parent / "live.log", "w", encoding="utf-8")
    motor = subprocess.Popen([sys.executable.replace("pythonw", "python"), "-u", str(AQUI / "servidor_live.py"), "--porta", str(PORTA), *sys.argv[1:]],
                             stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
try:
    fim = time.time() + 40
    while not no_ar():
        if time.time() > fim or motor and motor.poll() is not None:
            raise SystemExit("O motor não abriu. Veja noel3d/live.log.")
        time.sleep(.2)
    # A voz e o 3D carregando juntos estouram a memória e a tela fica branca: o palco só abre com a voz pronta.
    fim = time.time() + 60
    while motor and motor.poll() is None and time.time() < fim and "[live] pronta" not in (AQUI.parent / "live.log").read_text(encoding="utf-8", errors="ignore"):
        time.sleep(.3)
    altura = 960
    try:
        import ctypes
        altura = min(1280, ctypes.windll.user32.GetSystemMetrics(1) - 80)
    except (OSError, AttributeError):
        pass
    # Perfil só da live: não mexe no Chrome do usuário nem no da festa.
    base = [navegador(), f"--user-data-dir={AQUI.parent / '.perfil-live'}", "--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", "--test-type",
            "--force_high_performance_gpu", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-features=CalculateNativeWinOcclusion"]
    palco = subprocess.Popen([*base, f"--app={URL}/live?live&janela&semcamera&direto", f"--window-size={altura * 9 // 16},{altura}", "--window-position=20,10"])
    time.sleep(2)
    subprocess.Popen([*base, f"--app={URL}/painel", "--window-size=1000,900", f"--window-position={altura * 9 // 16 + 50},10"])
    palco.wait()                                             # termina quando as duas janelas fecham
finally:
    if motor and motor.poll() is None:
        subprocess.run(["taskkill", "/PID", str(motor.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
