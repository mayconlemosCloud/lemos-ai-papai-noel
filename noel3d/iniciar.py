"""Liga o motor, abre o palco em tela cheia e desliga tudo ao fechar a janela.
Opções extras (ex.: --simulado, --sem-microfone) são repassadas ao motor; --janela abre sem tela cheia."""
import os, subprocess, sys, time, urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:8790/'
os.chdir(AQUI)

def no_ar():
    try:
        return urllib.request.urlopen(URL, timeout=1).status == 200
    except Exception:
        return False

def navegador():
    for base in (os.environ.get('ProgramFiles', ''), os.environ.get('ProgramFiles(x86)', ''), os.environ.get('LocalAppData', '')):
        for p in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe'):
            c = Path(base) / p
            if base and c.exists():
                return str(c)
    raise SystemExit('Chrome ou Edge não encontrado.')

extras = [a for a in sys.argv[1:] if a != '--janela']
motor = None
if not no_ar():
    log = open(AQUI / 'motor.log', 'w', encoding='utf-8')
    motor = subprocess.Popen([sys.executable.replace('pythonw', 'python'), '-u', 'motor/servidor.py', *extras],
                             stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
try:
    fim = time.time() + 40
    while not no_ar():
        if time.time() > fim or (motor and motor.poll() is not None):
            raise SystemExit('O motor não abriu. Veja motor.log.')
        time.sleep(.2)
    # Perfil próprio: não mexe no navegador do usuário. A câmera só é liberada para esta página local.
    subprocess.run([navegador(), f'--app={URL}' + ('?janela' if '--janela' in sys.argv else ''), f'--user-data-dir={AQUI / ".perfil"}', '--no-first-run', '--no-default-browser-check',
                    '--autoplay-policy=no-user-gesture-required', '--use-fake-ui-for-media-stream=display-media-type=browser', '--auto-accept-this-tab-capture', '--test-type', '--force_high_performance_gpu',
                    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-features=CalculateNativeWinOcclusion',
                    *([] if '--janela' in sys.argv else ['--start-fullscreen'])])
finally:
    if motor and motor.poll() is None:
        subprocess.run(['taskkill', '/PID', str(motor.pid), '/T', '/F'], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
