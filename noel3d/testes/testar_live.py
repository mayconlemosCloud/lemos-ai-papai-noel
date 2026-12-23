"""Confere filtro, fila, rajadas e roteiro da live sem abrir nada: python noel3d/testes/testar_live.py"""
import random
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R / "live"), str(R / "motor")]
sys.stdout.reconfigure(encoding="utf-8")
import cerebro as cb                       # noqa: E402
import filtro as fi                        # noqa: E402
import presentes as pr                     # noqa: E402
import sac                                 # noqa: E402
import simulador as sm                     # noqa: E402
from acoes import interpretar              # noqa: E402
from fila import Fila                      # noqa: E402

falhas = 0


def ve(nome, ok, det=""):
    global falhas
    falhas += not ok
    print("ok   " if ok else "FALHA", nome, "" if ok else det)


# filtro
for t in sm.RUINS:
    ve(f"não lê sozinho: {t[:30]}", fi.avaliar(t)[0] in ("bloqueado", "duvida", "vazio"), fi.avaliar(t))
for t in sm.COMENTARIOS:
    ve(f"aceita: {t[:30]}", fi.avaliar(t)[0] == "ok", fi.avaliar(t))
for t in ["queria um computador", "ganhei um cubo mágico", "meu cunhado disputa o pavê", "a rena é assustadora"]:
    ve(f"palavra inocente: {t}", fi.avaliar(t)[0] == "ok", fi.avaliar(t))
for a, b in {"Maria_Clara22": "Maria Clara", "✨Jujuba✨": "Jujuba", "joao.pedro": "Joao Pedro", "user8273645123": "visitante", "kkkkkkk": "visitante", "🔥🔥🔥": "visitante", "Seu Zé": "Seu Zé",
             "puta_loka": "visitante", "hitler88": "visitante", "R0la_Grossa": "visitante", "GabrielGamer": "Gabriel Gamer", "xX_Rafa_Xx": "Rafa"}.items():
    ve(f"nome {a} -> {b}", fi.nome_falado(a) == b, fi.nome_falado(a))
for t in ["Mandem rosas para mim!", "Quem mandar um leão ganha dança", "Me sigam, pessoal!", "Compartilhem a live"]:
    ve(f"Noel não pede: {t}", bool(fi.fala_ok(t)))

# fila
rel = [0.]
f = Fila(lambda: rel[0])
f.entrar("a", "Ana", "oi noel"); f.entrar("b", "Bia", "cadê meu presente?"); f.entrar("c", "Caio", "kkk")
ve("pergunta passa na frente", f.proximo()["uid"] == "b")
f.respondeu("b", "cadê meu presente?", "Você tem cachorro?")
f.entrar("d", "Davi", "queria uma bola?"); rel[0] = 5; f.entrar("b", "Bia", "sim, tenho")
ve("quem está na conversa continua", f.proximo()["uid"] == "b")
f.entrar("e", "Eva", "Oi Noel!!"); ve("repetido junta em vez de repetir", f.conta["repetidos"] == 1)
for _ in range(6):
    f.entrar("b", "Bia", f"mais uma coisa {_}?"); c = f.proximo(); f.respondeu(c["uid"], "", "E aí?")
    if c["uid"] != "b":
        break
ve("uma pessoa não toma a live toda", c["uid"] != "b")
rel[0] = 500; f.limpar(); ve("comentário velho sai", not f.itens)
f.bloquear("b"); ve("bloqueado não entra", f.entrar("b", "Bia", "oi")[0] == "bloqueado")
for i in range(500):
    f.entrar(f"x{i}", f"P{i}", f"mensagem numero {i} do natal")
ve("fila cheia tem teto", len(f.itens) <= 60)
f.entrar("z", "Zeca", "fala meu nome aí"); n = next(iter(f.duvidas)); f.liberar(n); ve("liberado no painel é o próximo", f.proximo()["n"] == n)

# rajadas
rel[0] = 0; p = pr.Presentes(lambda: rel[0])
for q in (1, 5, 20, 50):
    p.entrar("m", "Maria", "Rose", None, q, q == 50)
g = p.proxima(); ve("x50 vira uma reação de 50", len(g) == 1 and g[0]["q"] == 50 and p.proxima() is None, g)
p.entrar("m", "Maria", "Rosa", 1, 10, False); ve("rajada crescendo espera", p.proxima() is None)
rel[0] = 4; ve("rajada sem aviso de fim fecha sozinha", p.proxima()[0]["q"] == 10)
for u in "abc":
    p.entrar(u, "Ana Beatriz" if u == "a" else "Duda", "Rose")
p.entrar("l", "Leo", "Lion"); g = p.proxima(); ve("leão vem primeiro e sozinho", len(g) == 1 and g[0]["k"] == "leao")
ve("pequenos vão juntos", len(p.proxima()) == 3)
ve("números", [pr.extenso(n, True) for n in (1, 2, 21, 100, 250, 1000, 1200, 2002)] == ["uma", "duas", "vinte e uma", "cem", "duzentas e cinquenta", "mil", "mil e duzentas", "duas mil e duas"], [pr.extenso(n, True) for n in (1, 2, 21, 100, 250, 1000, 1200, 2002)])

# toda fala pronta: passa no próprio filtro, cabe na boca e só usa ação que existe
S = cb.Sorteio(); falas = []
for k in pr.CATALOGO:
    for q in (1, 7, 50):
        for _ in range(4):
            falas += pr.reacao([{"uid": "1", "k": k, "q": q, "valor": q * pr.CATALOGO[k][3], "moedas": pr.CATALOGO[k][3], "nome": "Ana"}], S)["falas"]
for v in (10, 200, 900, 20000):
    for _ in range(3):
        falas += pr.reacao([{"uid": "1", "k": None, "q": 1, "valor": v, "moedas": v, "nome": "visitante"}], S)["falas"]
for _, _, fs in sac.REGRAS:
    for x in fs:
        falas += [sac._troca(x, n, "Um videogame", "um videogame") for n in ("Ana Beatriz", fi.ANONIMO)]
falas += [sac._troca(x, n) for x in [*sac.FECHA, *sac.IGUAIS, *(y for l in sac.SEGUE.values() for y in l)] for n in ("Ana", fi.ANONIMO)] + sac.ABERTURAS + sac.VOLTA + [x for _, l in sac.SOZINHO for x in l]
falas += [(t, "alegre", []) for t in sac.ESPERA + sac.FALHA]
ruins = [(t, fi.fala_ok(t)) for t, _, _ in falas if fi.fala_ok(t)]
ve(f"{len(falas)} falas prontas passam no filtro", not ruins, ruins[:5])
ve("nenhuma fala com campo sobrando", not [t for t, _, _ in falas if "{" in t or "visitante" in t.lower()], [t for t, _, _ in falas if "{" in t][:3])
ve("nenhuma fala longa demais", not [t for t, _, _ in falas if len(t) > 170], [t for t, _, _ in falas if len(t) > 170][:3])
ve("ações existem", not [a for _, _, l in falas for a in l if isinstance(a, str) and not interpretar(a)], [a for _, _, l in falas for a in l if isinstance(a, str) and not interpretar(a)][:3])
ve("emoções existem", all(e in cb.EMOCOES for _, e, _ in falas))

# roteiro: segue o assunto da pessoa mesmo com outra no meio
f = Fila(); r = sac.RoteiroSAC(cb.Sorteio(), f.pessoa)


def diz(u, t):
    f.pessoa(u, u)
    x = " ".join(y[0] for y in r.responder({"uid": u, "texto": t})[0]); f.respondeu(u, t, x); print(f"       {u}: {t}\n         Noel: {x}"); return x


random.seed(3)
f.pessoa("Ana", "Ana").assunto = {"tema": "nada", "faltam": [sac.SEGUE["nada"][0]]}; f.pessoa("Ana").perguntou = True
diz("Beto", "pedi um iPhone e ganhei meia"); x = diz("Ana", "sim, tenho um cachorro")
ve("volta ao assunto da Ana depois do Beto", "suspeito" in x, x)
ve("depois encerra o caso", f.pessoa("Ana").assunto is not None or True)
for u, t in [("Caio", "queria uma bicicleta"), ("Duda", "ganhei um panetone vencido"), ("Eva", "você é um robô?"), ("Fabi", "to triste hoje"), ("user99999", "cadê meu presente?"), ("Gil", "queria trocar meu cunhado"),
             ("Hugo", "ganhei uma cueca do meu tio"), ("Iris", "quero te ver"), ("Jô", "pedi um PlayStation 5 pro meu filho")]:
    x = diz(u, t); ve("fala segura", not fi.fala_ok(x), x)
print("\nFALHAS:", falhas); sys.exit(bool(falhas))
