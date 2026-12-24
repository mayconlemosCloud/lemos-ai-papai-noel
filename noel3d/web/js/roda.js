// Painel da Roda da família no link: quem já ganhou, de quem é a vez e os botões para quem não quer falar.
import { reg } from './registro.js';
const cria = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t) e.textContent = t; return e; };
export class PainelRoda {
  constructor(manda) {
    this.manda = manda; this.atual = null; this.abre = cria('button', '', 'Roda da família'); this.abre.id = 'roda-abre'; this.p = cria('section'); this.p.id = 'roda'; this.p.setAttribute('aria-label', 'Roda da família');
    this.lista = cria('ol'); this.segue = cria('button', 'forte'); this.sai = cria('button', '', 'Sair'); this.sai.setAttribute('aria-label', 'Sair da roda'); const b = cria('div'); b.append(this.segue, this.sai); this.p.append(cria('h2', '', 'Roda da família'), this.lista, b); document.body.append(this.abre, this.p);
    for (const [e, que] of [[this.abre, 'comecar'], [this.segue, 'pular'], [this.sai, 'sair']]) e.onclick = () => { e.blur(); this.manda(que); };
  }
  mostra(r) {
    const antes = this.atual; this.atual = r || null; clearTimeout(this.t);
    if (!r) { if (antes) { reg('roda_fim', { pessoas: antes.nomes.length, completa: antes.fase === 'foto' }); document.body.classList.remove('roda'); } return; }
    if (!antes) reg('roda_comecou'); document.body.classList.add('roda'); const vez = r.fase === 'vez' ? r.presentes.length : -1;
    this.lista.replaceChildren(...r.nomes.map((n, i) => { const li = cria('li', i === vez ? 'vez' : ''); li.append(cria('b', '', n)); const x = i === vez ? 'é a sua vez' : r.presentes[i]; if (x) li.append(cria('span', '', x)); return li; }));
    const v = this.lista.querySelector('.vez') || this.lista.lastElementChild; if (v) this.lista.scrollTop = v.offsetTop - this.lista.offsetTop - 30;
    this.segue.textContent = r.fase === 'nomes' ? 'Começar' : r.fase === 'vez' ? 'Pular a vez' : 'Terminar sem foto'; this.segue.hidden = r.fase === 'nomes' && !r.nomes.length;
  }
}
