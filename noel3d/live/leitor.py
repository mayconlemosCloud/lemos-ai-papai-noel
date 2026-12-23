"""Lê comentários e presentes de uma live pública do TikTok e escreve um JSON por linha. Roda no Python de .leitor, separado do Noel.

python leitor.py <nome público da conta>      python leitor.py --ensaio   (eventos imitados, sem internet)
Usa a TikTokLive (não oficial), sem senha nem login: só o nome público. Para entrar na live ela pede uma assinatura ao serviço Euler Stream.
"""
import asyncio
import json
import os
import sys
import threading
from collections import deque

from TikTokLive import TikTokLiveClient
from TikTokLive.client.errors import AgeRestrictedError, SignatureRateLimitError, SignAPIError, UserNotFoundError, UserOfflineError
from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, GiftEvent, JoinEvent, LiveEndEvent

vistos = deque(maxlen=4000)                                  # ao reconectar, o TikTok pode repetir mensagens


def sai(**e):
    print(json.dumps(e, ensure_ascii=False), flush=True)


def repetido(e):
    n = getattr(e.common, "msg_id", 0) if e.common else 0
    if n and n in vistos:
        return True
    if n:
        vistos.append(n)
    return False


def quem(u):
    return {"uid": "tt:" + str(u.id or u.display_id), "apelido": u.nickname or u.display_id or ""}


async def comentou(e):
    if e.user and e.content and not repetido(e):
        sai(tipo="comentario", **quem(e.user), texto=e.content)


async def presenteou(e):
    if e.user and e.gift and not repetido(e):
        sai(tipo="presente", **quem(e.user), presente=e.gift.name, moedas=e.gift.diamond_count or None, quantidade=e.repeat_count or 1, fim=not e.streaking)


async def entrou(e):
    if e.user and not repetido(e):
        sai(tipo="entrou", **quem(e.user))


def novo(nome):
    c = TikTokLiveClient(unique_id="@" + nome)
    acabou = []

    async def ligou(_):
        sai(tipo="estado", estado="ligado", texto="Conectado à live")

    async def fim(_):
        acabou.append(1)

    for ev, f in ((CommentEvent, comentou), (GiftEvent, presenteou), (JoinEvent, entrou), (ConnectEvent, ligou), (LiveEndEvent, fim)):
        c.add_listener(ev, f)
    return c, acabou


async def ler(nome):
    falhas = 0
    while True:
        c, acabou = novo(nome)
        sai(tipo="estado", estado="tentando", texto="Procurando a sua live")
        try:
            # Sem o histórico: comentário antigo não deve ser respondido como se fosse de agora.
            await (await c.start(process_connect_events=False))
            falhas, espera, texto = 0, 8, "A live terminou. Continuo de olho" if acabou else "A ligação caiu. Tentando de novo"
        except UserOfflineError:
            espera, texto = 40, "Você ainda não está ao vivo. Tento de novo sozinho"
        except UserNotFoundError:
            espera, texto = 90, "Não achei essa conta. Confira o nome depois do @"
        except AgeRestrictedError:
            espera, texto = 120, "A live está restrita por idade e não consigo ler"
        except SignatureRateLimitError:
            espera, texto = 300, "O serviço gratuito de leitura chegou ao limite. Tento de novo em 5 minutos"
        except SignAPIError as x:
            espera, texto = 90, f"O serviço de leitura falhou ({x.reason.name})"
        except Exception as x:
            falhas += 1
            espera, texto = min(120, 15 * falhas), f"Não consegui ler a live ({type(x).__name__})"
        sai(tipo="estado", estado="esperando", texto=texto)
        try:
            await asyncio.wait_for(c.disconnect(), 5)
        except Exception:
            pass
        await asyncio.sleep(espera)


async def ensaio():
    """Mensagens montadas com as classes da biblioteca, passando pelos mesmos caminhos das de verdade."""
    from TikTokLive.proto import CommonMessageData, Gift, User
    ana, beto = User(id=1, nickname="Ana", display_id="ana.x"), User(id=2, nickname="", display_id="beto")
    n = iter(range(100, 999))
    m = lambda: CommonMessageData(msg_id=next(n))
    rosa = Gift(name="Rose", diamond_count=1, type=1, combo=True)
    sai(tipo="estado", estado="ligado", texto="Ensaio")
    await comentou(CommentEvent(common=m(), user=ana, content="oi Papai Noel"))
    igual = CommentEvent(common=m(), user=beto, content="quero uma bicicleta")
    await comentou(igual)
    await comentou(igual)
    for q, fim in ((1, 0), (3, 0), (5, 1)):
        await presenteou(GiftEvent(common=m(), user=ana, gift=rosa, repeat_count=q, repeat_end=fim))
    await presenteou(GiftEvent(common=m(), user=beto, gift=Gift(name="TikTok Universe", diamond_count=44999, type=2), repeat_count=1))
    await entrou(JoinEvent(common=m(), user=ana))
    await comentou(CommentEvent(common=m(), content="sem dono"))


def vigia():
    """O Noel fechou: fecha junto."""
    try:
        while sys.stdin.buffer.read(1):
            pass
    finally:
        os._exit(0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--ensaio" in sys.argv:
        asyncio.run(ensaio())
    else:
        threading.Thread(target=vigia, daemon=True).start()
        asyncio.run(ler(sys.argv[1]))
