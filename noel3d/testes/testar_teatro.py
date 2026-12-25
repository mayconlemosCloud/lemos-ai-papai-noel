"""O teatrinho com a Mamãe Noel e as palhaçadas: o que chama, o que não chama e se toda fala está gravada. Sem IA e sem som."""
import json
import re
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "noel3d/motor"))
import cerebro as cb                                                   # noqa: E402
import graca                                                           # noqa: E402
import teatro                                                          # noqa: E402
import teatro_cenas as tc                                              # noqa: E402
import voz as vz                                                       # noqa: E402
from acoes import Cena                                                 # noqa: E402

erros = 0


def confere(nome, certo, mais=""):
    global erros
    erros += not certo
    if not certo:
        print("ERRO", nome, mais)


Q = teatro.OUTRA[0]
for texto, ultima, quer in [
        ("chama a Mamãe Noel", "", True), ("cadê a Mamãe Noel?", "", True), ("Mamãe Noel!", "", True), ("quero ver a Mamãe Noel", "", True), ("chama sua esposa", "", True), ("sim", teatro.CONVITE[0], True),
        ("quero", Q, True), ("mais uma", Q, True), ("faz o bolo com a Mamãe Noel", "", "bolo"), ("não", Q, "nao"), ("dança com a Mamãe Noel", "", "danca"), ("duelo de dança", "", "duelo"), ("não quero", Q, "nao"), ("chega", Q, "nao"),
        ("como se chama a Mamãe Noel?", "", ""), ("quantos anos tem a Mamãe Noel?", "", ""), ("quero um bolo", "", ""), ("quero um karaokê", "", ""), ("faz nevar", "", ""), ("quero tirar uma foto", "", ""),
        ("quero ver as renas", "", ""), ("sim", "Que tal um passeio de trenó?", ""), ("minha mãe chama Maria", "", ""), ("quero dançar", "", ""), ("quero um presente da Mamãe Noel", "", ""), ("toca uma música", "", ""),
        ("quero passear de trenó", Q, ""), ("me conta uma piada", Q, "")]:
    r = teatro.Teatro().pedido(texto, ultima)
    confere(f"{texto!r} depois de {ultima!r}", bool(r) and r != "nao" if quer is True else r == quer, repr(r))

for t in teatro.fixas() + graca.fixas():
    confere("sem gravação: " + t, vz.gravada(vz.chave(t)))
for c in tc.CENAS:
    itens, falas = tc.monta(c[0])
    for i in itens:
        confere(f"objeto {i} de {c[0]}", i in ("mesa", "neve") or any((RAIZ / "noel3d/web/assets" / p / f"{i}.glb").exists() for p in ("itens", "moveis")))
    for t, _, a in falas:
        n = len(Cena().filtrar(a))
        confere(f"ação perdida em {c[0]}: {t}", n >= len([x for x in a if x != "neve:off"]), n)
        confere("texto longo para a voz do link: " + t, len(t) <= 200)

O = graca.OUTRA
for texto, ultima, quer in [
        ("dá uma cambalhota", "", "cambalhota"), ("vira um duende", "", "duende"), ("Papai Noel, fica gigante!", "", "gigante"), ("faz uma palhaçada", "", "*"), ("me dá uma rosa", "", "rosa"), ("manda um beijo", "", "coracoes"),
        ("joga confete", "", "confete"), ("mostra um planeta", "", "universo"), ("quero ver a galáxia", "", "galaxia"), ("você consegue pular?", "", "pula"), ("sim", O, "*"), ("não", O, "nao"), ("chega", O, "nao"),
        ("muda a cor do seu gorro para azul", "", "cor"), ("deixa as suas luvas verdes", "", "cor"), ("troca a cor da sua roupa", "", "cor"),
        ("quero um gorro azul", "", None), ("quero luvas rosa", "", None), ("rosa", "Que cor você quer?", None), ("quem é o duende chefe?", "", None), ("você tem duendes?", "", None), ("eu sei pular corda", "", None), ("quero uma flor de presente", "", None),
        ("meu irmão é gigante", "", None), ("quero ver as renas", O, None), ("quero um igual ao seu gorro", "", None), ("oi", "", None), ("gosto de correr", "", None), ("quero ganhar um dinossauro gigante", "", None)]:
    r = graca.pedido(texto, ultima, cb.Sorteio())
    a = r[0][2][0] if isinstance(r, list) else {}
    confere(f"palhaçada {texto!r}", bool(a) if quer == "*" else (a.get("jeito") or a.get("qual") or a.get("nome") if a else r) == quer, repr(r))
for f in cb.CAUSOS + cb.ADIVINHAS:
    confere("causo longo para a voz do link: " + f[0][0], all(len(t) <= 210 for t, _, _ in f))
r = cb.Roteiro(cb.Sorteio())
confere("conta um causo", list(r.responder({"evento": "fala", "texto": "me conta uma história"}, "")[0]) in [list(c) for c in cb.CAUSOS])

t = teatro.Teatro()
confere("conversa dos dois", t.pedido("quero ver você e a Mamãe Noel conversando", "").startswith("papo"))
for i in range(len(tc.PAPOS)):
    f = teatro.Teatro().falas(f"papo{i}", cb.Sorteio())
    confere(f"papo {i}", all(teatro.e_teatro(a) for _, _, a in f) and not any(isinstance(a, dict) and a.get("faz") == "comeca" for _, _, ac in f for a in ac))
vistas, t = [], teatro.Teatro()
for _ in range(40):
    vistas.append(t.proxima())
    t.falas(vistas[-1], cb.Sorteio())
confere("não repete em seguida", all(a != b for a, b in zip(vistas, vistas[1:])), vistas)

# a visita inteira: chama, vê, quer outra, dispensa
s, t = cb.Sorteio(), teatro.Teatro()
f = t.falas(t.pedido("chama a Mamãe Noel", ""), s)
confere("a primeira é a do bolo", t.feitas == ["bolo"])
confere("ele chama, ela responde", not vz.dela(f[0][0]) and vz.dela(f[1][0]))
confere("termina perguntando", f[-1][0] in teatro.OUTRA and f[-1][2][-1]["faz"] == "fim")
t = teatro.Teatro(json.loads(json.dumps(t.estado())))                  # vai e volta com o navegador
f = t.falas(t.pedido("quero", f[-1][0]), s)
confere("na segunda ela já está lá", f[0][0] not in teatro.CHAMA)
f = t.falas(t.pedido("não", f[-1][0]), s)
confere("ela se despede", f[0][2][0].get("sai") and not t.aqui)
confere("convite uma vez só", teatro.Teatro().convida([cb.CONVITES["renas"][0]], ["a", "b"]) == [teatro.CONVITE] and t.convida([cb.CONVITES["renas"][0]], ["a", "b"]) != [teatro.CONVITE])
print("Tudo certo." if not erros else f"{erros} erro(s)")
sys.exit(bool(erros))
