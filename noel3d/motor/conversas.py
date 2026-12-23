"""Tela para ler as conversas, feita a partir de noel3d/logs. Não muda nem envia nada.

Conversas.cmd abre (python motor/conversas.py). Com o Papai Noel ligado, também em http://127.0.0.1:8790/conversas
"""
import json
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUINS = {"PROBLEMA", "erro_javascript", "erro_promessa", "acao_falhou", "camera_falhou", "fala_sem_audio", "erro_python", "erro", "conta_falhou", "musica_erro"}
EVENTOS = {"silencio": "ficou em silêncio", "gesto": "fez um gesto"}


def ler(arq):
    """Uma sessão do diário -> lista de conversas."""
    linhas, saida, c, teste, dia = [], [], None, False, arq.stem[7:17]
    for x in arq.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            linhas.append(json.loads(x))
        except ValueError:
            pass                                             # linha cortada por desligamento
    for x in linhas:
        e, d, hora = x.get("e"), x.get("dados"), x.get("h", "")[:8]
        if e == "sessao_abriu":
            o = x.get("opcoes") or {}
            teste = bool(o.get("simulado") or o.get("porta", 8790) != 8790)
        elif e == "recebeu_iniciar" and x.get("modo") == "parado":
            c = {"id": x.get("c") or f"{arq.stem}-{len(saida)}", "dia": dia, "hora": hora, "ini": x["s"], "fim": x["s"], "teste": teste, "nomes": [], "presentes": [],
                 "falas": 0, "ia": 0, "prontas": 0, "erros": 0, "itens": [], "arquivo": arq.name}
            saida.append(c)
            nota = {}
        if not c:
            continue
        por = lambda quem, texto, **k: c["itens"].append({"h": hora, "q": quem, "t": texto, **k})
        if e == "enviou_ouvido":
            c["falas"] += 1
            por("pessoa", x["texto"])
        elif e == "vai_responder":
            ev = x.get("evento") or {}
            nota = {}
            if ev.get("evento") in EVENTOS:
                por("nota", "A pessoa " + EVENTOS[ev["evento"]] + (f" ({str(ev.get('gesto')).replace('_', ' ')})" if ev.get("gesto") else ""))
        elif e == "sem_ia":
            c["prontas"] += 1
            nota["origem"] = "Frase pronta (" + x.get("motivo", "").removeprefix("Falas fixas, sem IA: ") + ")"
        elif e == "pediu" and x.get("de") == "ia":
            c["ia"] += 1
            nota["origem"] = "IA"
        elif e == "decidiu":
            nota["porque"] = x.get("porque")
        elif e == "fim" and x.get("nome") and x["nome"] not in c["nomes"]:
            c["nomes"].append(x["nome"])
        elif e == "enviou_fala":
            acoes = x.get("acoes") or []
            c["presentes"] += [a.get("rotulo") or a.get("nome_exibido") or a.get("objeto") or "presente" for a in acoes if a.get("nome") == "presente"]
            u = c["itens"][-1] if c["itens"] else {}
            if u.get("q") == "noel" and not nota:
                u["t"] += " " + x["texto"]
                u["a"] += [a.get("nome") for a in acoes]
            else:
                por("noel", x["texto"], a=[a.get("nome") for a in acoes], **nota)
                nota = {}
        elif e == "tempos":
            u = next((i for i in reversed(c["itens"]) if i["q"] == "noel"), None)
            if u and x.get("ia_1a_frase") is not None and not u.get("origem"):      # diários antigos
                u["origem"] = "IA"
                c["ia"] += 1
            if u and x.get("evento") == "fala":
                u["seg"] = x.get("total_ate_1o_som")
        elif e == "ignorou_fala":
            por("nota", f"Ouviu \"{x['texto']}\" e não respondeu: {x['porque']}")
        elif e == "descartou":
            t = (d or {}).get("texto") if isinstance(d, dict) else ""
            por("nota", f"Não entendeu o som{': ' + t if t else ''}")
        elif e in ("recebeu_pausar", "musica_tocando"):
            por("nota", "Pausou" if e == "recebeu_pausar" else "Tocou música")
        elif e in RUINS:
            c["erros"] += 1
            por("erro", f"{e}: {str(d if d is not None else x.get('texto'))[:400]}")
        elif e in ("conversa_nova", "tela_saiu"):
            c = None
            continue
        c["fim"] = x["s"]
    return [c for c in saida if c["itens"]]


def pagina(pasta=RAIZ / "logs"):
    tudo = [c for a in sorted(pasta.glob("sessao-*.jsonl"), reverse=True) for c in reversed(ler(a))]
    dados = json.dumps(tudo, ensure_ascii=False).replace("<", "\\u003c")
    return HTML.replace("/*DADOS*/[]", dados).replace("AGORA", f"{datetime.now():%d/%m/%Y às %H:%M}")


HTML = r"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Conversas do Papai Noel</title>
<style>:root{color-scheme:light;--t:#1d2733;--s:#5a6675;--l:#d9dee5;--v:#a3231f}*{box-sizing:border-box}body{margin:0;font:16px/1.5 "Segoe UI",sans-serif;color:var(--t);background:#fff;height:100vh;display:grid;grid-template-rows:auto 1fr}
header{padding:16px 22px;border-bottom:1px solid var(--l);display:flex;flex-wrap:wrap;gap:10px 26px;align-items:center}h1{font-size:21px;margin:0}header p{margin:0;color:var(--s)}header input[type=search]{font:inherit;padding:8px 11px;border:1px solid #98a3b0;border-radius:6px;width:min(100%,19em);margin-left:auto}label{color:var(--s);cursor:pointer}
main{display:grid;grid-template-columns:minmax(250px,330px) 1fr;min-height:0}#lista{overflow:auto;border-right:1px solid var(--l)}#lista button{display:block;width:100%;text-align:left;font:inherit;color:inherit;background:none;border:0;border-bottom:1px solid var(--l);padding:12px 22px;cursor:pointer}#lista button:hover{background:#f3f5f8}#lista [aria-current=true]{background:#fbeceb}#lista b,#lista span{display:block}#lista span{color:var(--s);font-size:14px}
#c{overflow:auto;padding:20px 26px 60px}#c>*{max-width:760px}h2{font-size:19px;margin:0}#c .sub{color:var(--s);margin:2px 0 20px}.i{display:grid;grid-template-columns:5.2em 1fr;gap:0 10px;margin:0 0 14px}.i time{color:var(--s);font-size:13.5px;padding-top:2px;font-variant-numeric:tabular-nums}.i p{margin:0;overflow-wrap:anywhere}.noel b{color:var(--v)}.i small{display:block;color:var(--s);font-size:14px}.nota p{color:var(--s)}.erro p{color:#8a4b00}
@media(max-width:700px){body{height:auto}main{grid-template-columns:1fr}#lista{max-height:38vh;border-right:0;border-bottom:1px solid var(--l)}header input[type=search]{margin:0}}</style>
<header><h1>Conversas do Papai Noel</h1><p id="r"></p><label><input type="checkbox" id="testes"> Mostrar testes</label><input type="search" id="b" placeholder="Buscar nas conversas" aria-label="Buscar nas conversas"></header><main><nav id="lista" aria-label="Conversas"></nav><section id="c" aria-live="polite"></section></main>
<script>const D=/*DADOS*/[],$=s=>document.querySelector(s),el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e},dia=d=>d.split('-').reverse().join('/'),dur=s=>s<60?Math.round(s)+' s':Math.round(s/60)+' min',n=(q,a,b)=>q+' '+(q===1?a:b);let atual;
const nome=c=>c.nomes.join(', ')||'Sem nome';
function abre(c){atual=c.id;const s=$('#c');s.replaceChildren(el('h2',nome(c)),el('p',[`${dia(c.dia)} às ${c.hora}`,dur(c.fim-c.ini),c.presentes.length?'Presentes: '+c.presentes.join(', '):'',`${n(c.ia,'resposta','respostas')} da IA e ${n(c.prontas,'pronta','prontas')}`,c.arquivo].filter(Boolean).join(' · '),'sub'));for(const i of c.itens){const l=el('div',null,'i '+i.q),x=el('div'),p=el('p');if(i.q==='pessoa'||i.q==='noel')p.append(el('b',(i.q==='noel'?'Papai Noel':'Pessoa')+': '));p.append(i.t);x.append(p);const m=[i.porque&&'Por quê: '+i.porque,i.origem,i.seg!=null&&`Respondeu em ${String(i.seg).replace('.',',')} s`,i.a?.filter(Boolean).length&&'Fez: '+i.a.filter(Boolean).join(', ')].filter(Boolean).join(' · ');if(m)x.append(el('small',m));l.append(el('time',i.h),x);s.append(l)}s.scrollTop=0;marca()}
const marca=()=>document.querySelectorAll('#lista button').forEach(b=>b.setAttribute('aria-current',b.dataset.id===atual));
function lista(){const q=$('#b').value.trim().toLowerCase(),v=D.filter(c=>($('#testes').checked||!c.teste)&&(!q||(nome(c)+' '+c.presentes.join(' ')+' '+c.itens.map(i=>i.t).join(' ')).toLowerCase().includes(q)));$('#lista').replaceChildren(...v.map(c=>{const b=el('button');b.dataset.id=c.id;b.append(el('b',nome(c)+(c.teste?' (teste)':'')),el('span',`${dia(c.dia)} às ${c.hora.slice(0,5)}, ${dur(c.fim-c.ini)}`),el('span',n(c.falas,'fala','falas')+' da pessoa'+(c.erros?', '+n(c.erros,'erro','erros'):'')));b.onclick=()=>abre(c);return b}));
const t={};v.forEach(c=>c.presentes.forEach(p=>t[p]=(t[p]||0)+1));const top=Object.entries(t).sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>`${x[0]} (${x[1]})`).join(', ');$('#r').textContent=n(v.length,'conversa','conversas')+(v.length?`, em média ${dur(v.reduce((s,c)=>s+c.fim-c.ini,0)/v.length)}`:'')+(top?`. Mais pedidos: ${top}`:'')+'. Atualizado em AGORA';
if(v.length){if(!v.some(c=>c.id===atual))abre(v[0]);else marca()}else $('#c').replaceChildren(el('p',q?'Nenhuma conversa com essa busca.':'Nenhuma conversa ainda. Entre na oficina e converse com o Papai Noel.'))}
$('#b').oninput=$('#testes').onchange=lista;lista()</script></html>"""


if __name__ == "__main__":
    import webbrowser
    saida = RAIZ / "logs" / "conversas.html"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(pagina(), encoding="utf-8")
    webbrowser.open(saida.as_uri())
