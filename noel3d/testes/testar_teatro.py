"""O teatrinho com a Mamãe Noel e as palhaçadas: o que chama, o que não chama e se toda fala está gravada. Sem IA e sem som."""
import json
import re
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "noel3d/motor"))
import cerebro as cb                                                   # noqa: E402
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
        ("quero", Q, True), ("mais uma", Q, True), ("faz o bolo com a Mamãe Noel", "", "bolo"), ("não", Q, "nao"), ("não quero", Q, "nao"), ("chega", Q, "nao"),
        ("como se chama a Mamãe Noel?", "", ""), ("quantos anos tem a Mamãe Noel?", "", ""), ("quero um bolo", "", ""), ("quero um karaokê", "", ""), ("faz nevar", "", ""), ("quero tirar uma foto", "", ""),
        ("quero ver as renas", "", ""), ("sim", "Que tal um passeio de trenó?", ""), ("minha mãe chama Maria", "", ""), ("quero dançar", "", ""), ("quero um presente da Mamãe Noel", "", ""), ("toca uma música", "", ""),
        ("quero passear de trenó", Q, ""), ("me conta uma piada", Q, "")]:
    r = teatro.Teatro().pedido(texto, ultima)
    confere(f"{texto!r} depois de {ultima!r}", bool(r) and r != "nao" if quer is True else r == quer, repr(r))

for t in teatro.fixas():
    confere("sem gravação: " + t, vz.gravada(vz.chave(t)))
for c in tc.CENAS:
    itens, falas = tc.monta(c[0])
    for i in itens:
        confere(f"objeto {i} de {c[0]}", i in ("mesa", "neve") or any((RAIZ / "noel3d/web/assets" / p / f"{i}.glb").exists() for p in ("itens", "moveis")))
    for t, _, a in falas:
        n = len(Cena().filtrar(a))
        confere(f"ação perdida em {c[0]}: {t}", n >= len([x for x in a if x != "neve:off"]), n)
        confere("texto longo para a voz do link: " + t, len(t) <= 200)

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
