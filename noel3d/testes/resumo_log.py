"""Resumo do diário da última sessão: conversa, demoras, fluidez e problemas.

python testes/resumo_log.py [arquivo.jsonl]
"""
import json
import statistics as st
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
P = Path(__file__).resolve().parent.parent / "logs"
arq = Path(sys.argv[1]) if len(sys.argv) > 1 else max(P.glob("sessao-*.jsonl"), key=lambda p: p.stat().st_mtime, default=None)
if not arq:
    sys.exit("Nenhuma sessão registrada ainda.")
L = []
for x in arq.read_text(encoding="utf-8").splitlines():
    try:
        L.append(json.loads(x))
    except ValueError:
        pass
L.sort(key=lambda x: x["s"])
de = lambda q, *e: [x for x in L if x["de"] == q and x["e"] in e]
D = lambda x: x.get("dados") if isinstance(x.get("dados"), dict) else {}
print(f"{arq.name}: {len(L)} registros, {L[-1]['s'] / 60:.1f} minutos\n\nCONVERSA")
for x in L:
    if x["e"] == "enviou_ouvido":
        print(f"  {x['h'][:8]}  Você: {x['texto']}")
    elif x["e"] == "enviou_fala":
        print(f"  {x['h'][:8]}  Noel: {x['texto']}", *[json.dumps(a, ensure_ascii=False) for a in x["acoes"]])
    elif x["e"] == "ignorou_fala":
        print(f"  {x['h'][:8]}  (ignorado: {x['texto']} | {x['porque']})")
    elif x["e"] == "descartou":
        print(f"  {x['h'][:8]}  (não entendeu: {D(x).get('texto')!r})")


def faixa(nome, v, u=""):
    v = [float(a) for a in v if a is not None]
    if v:
        print(f"  {nome}: típico {st.median(v):.1f}{u}, de {min(v):.1f} a {max(v):.1f}{u} ({len(v)} medidas)")


print("\nDEMORAS")
T = de("motor", "tempos")
faixa("até a voz sair", [x.get("total_ate_1o_som") for x in T], " s")
faixa("só a IA", [x.get("ia_1a_frase") for x in T], " s")
print("\nFLUIDEZ")
F = [D(x) for x in de("palco", "fluidez")]
faixa("quadros por segundo", [x["qps"] for x in F])
faixa("nitidez", [x["nitidez_pct"] for x in F], "%")
faixa("pior quadro", [x["pior_ms"] for x in F], " ms")
C = de("computador", "uso")
faixa("placa de vídeo", [x.get("gpu_pct") for x in C], "%")
faixa("memória de vídeo", [x.get("vram_mb") for x in C], " MB")
faixa("processador", [x.get("cpu_pct") for x in C], "%")
faixa("memória livre", [x.get("ram_livre_mb") for x in C], " MB")
if C:
    print(f"  placa freada por calor em {sum(bool(x.get('freio_calor')) for x in C)} e por energia em {sum(bool(x.get('freio_energia')) for x in C)} de {len(C)} medidas")
print("\nPROBLEMAS")
ruins = {"PROBLEMA", "erro_javascript", "erro_promessa", "console_error", "acao_falhou", "camera_falhou", "camera_aviso", "fala_sem_audio", "motor_desconectou", "erro_python", "erro", "engasgo", "sem_ia"}
R = [x for x in L if x["e"] in ruins or x["e"] == "microfone" and not x.get("dados")]
iniciou, tocou = {D(x).get("id") for x in de("palco", "fala_tocando")}, {D(x).get("id"): D(x) for x in de("palco", "fala_tocou")}
for x in de("motor", "enviou_fala"):
    if x["id"] not in iniciou:
        R.append({**x, "e": "fala_nunca_tocou", "dados": x["texto"]})
for x in R[:60]:
    print(f"  {x['h'][:8]}  {x['e']}: {str(x.get('dados', x.get('texto', x.get('motivo'))))[:220]}")
print("  nenhum" if not R else f"  total: {len(R)}")
print(f"\nSOM: {len(tocou)} falas tocadas, {sum(d.get('volume_max', 0) >= .01 for d in tocou.values())} com volume confirmado")
