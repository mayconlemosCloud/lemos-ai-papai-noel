"""Abre o palco da live num navegador invisível, manda eventos pelo painel e tira fotos.
python live_navegador.py <pasta das fotos> <passos.json> [endereço]   passos: [[segundos, comando do painel ou null, "nome da foto" ou null], ...]"""
import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import aiohttp

pasta, passos = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
BASE = "http://127.0.0.1:8801"
URL = sys.argv[3] if len(sys.argv) > 3 else BASE + "/live?live&janela&semcamera&direto&auto"
CHROME = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if Path(p).exists())


async def principal():
    pasta.mkdir(parents=True, exist_ok=True)
    perfil = tempfile.mkdtemp(prefix="live-teste-")
    ch = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9345", f"--user-data-dir={perfil}", "--no-first-run", "--mute-audio", "--window-size=540,960", "--autoplay-policy=no-user-gesture-required",
                           "--force_high_performance_gpu", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with aiohttp.ClientSession() as s:
            for _ in range(60):
                try:
                    alvo = next(x for x in await (await s.get("http://127.0.0.1:9345/json")).json() if x["type"] == "page")
                    break
                except (aiohttp.ClientError, StopIteration):
                    await asyncio.sleep(.25)
            cdp = await s.ws_connect(alvo["webSocketDebuggerUrl"], max_msg_size=0)
            n, espera, erros = 0, {}, []

            async def ler():
                async for m in cdp:
                    d = json.loads(m.data)
                    if d.get("id") in espera:
                        espera.pop(d["id"]).set_result(d.get("result"))
                    elif d.get("method") == "Runtime.exceptionThrown":
                        erros.append(d["params"]["exceptionDetails"].get("exception", {}).get("description", "")[:300])
                    elif d.get("method") == "Runtime.consoleAPICalled" and d["params"]["type"] == "error":
                        erros.append(" ".join(str(a.get("value") or a.get("description")) for a in d["params"]["args"])[:300])

            async def cmd(metodo, **p):
                nonlocal n
                n += 1
                f = espera[n] = asyncio.get_running_loop().create_future()
                await cdp.send_json({"id": n, "method": metodo, "params": p})
                return await asyncio.wait_for(f, 40)
            leitor = asyncio.create_task(ler())
            await cmd("Runtime.enable"); await cmd("Page.enable")
            await cmd("Emulation.setDeviceMetricsOverride", width=540 if "painel" not in URL else 1000, height=960, deviceScaleFactor=1, mobile=False)
            t0 = time.time()
            await cmd("Page.navigate", url=URL)
            if "painel" not in URL:
                for _ in range(120):
                    r = await cmd("Runtime.evaluate", expression="document.body?.classList.contains('ativo') && !!window.live")
                    if r["result"].get("value"):
                        break
                    await asyncio.sleep(.4)
                print(f"palco aberto em {time.time() - t0:.1f}s")
            painel = await s.ws_connect(BASE + "/painel/ws", headers={"Origin": BASE})

            async def escoar():                              # sem ler, o servidor derruba a ligação por falta de resposta
                async for _ in painel:
                    pass
            escoa = asyncio.create_task(escoar())
            for seg, comando, foto in passos:
                if isinstance(comando, str):
                    await cmd("Runtime.evaluate", expression=comando)      # texto: roda direto na página
                elif comando:
                    await painel.send_json(comando)
                await asyncio.sleep(seg)
                if foto:
                    r = await cmd("Page.captureScreenshot", format="jpeg", quality=80)
                    (pasta / f"{foto}.jpg").write_bytes(base64.b64decode(r["data"]))
            if "painel" not in URL:
                print("fluidez", (await cmd("Runtime.evaluate", expression="JSON.stringify(palco.medidas)"))["result"].get("value"))
            print("erros na página:", erros or "nenhum")
            leitor.cancel(); escoa.cancel(); await painel.close(); await cdp.close()
    finally:
        subprocess.run(["taskkill", "/PID", str(ch.pid), "/T", "/F"], capture_output=True)      # só o navegador que este teste abriu
        await asyncio.sleep(.5)
        shutil.rmtree(perfil, ignore_errors=True)

# Prazo próprio: assim o navegador sempre é fechado, mesmo se a página travar.
asyncio.run(asyncio.wait_for(principal(), 45 + sum(p[0] for p in passos)))
