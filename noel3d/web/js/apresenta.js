// Site sem servidor de conversa: o PeerJS (serviço público e grátis) só apresenta a TV ao aparelho da pessoa.
// O vídeo e a voz vão direto de um ao outro, pelo mesmo tv.js e tela.js da festa.
import { reg } from './registro.js';
const PREFIXO = 'noelaovivo-tv-', VALE = 5 * 60000;
let peca; const carregar = () => peca ||= new Promise((ok, erro) => { const s = document.createElement('script'); s.src = '/vendor/peerjs/peerjs.min.js'; s.onload = () => ok(window.peerjs.Peer); s.onerror = () => { peca = null; erro(new Error('peerjs não carregou')); }; document.head.append(s); });
const abrir = id => carregar().then(Peer => new Promise((ok, erro) => { const p = id ? new Peer(id) : new Peer(), t = setTimeout(() => { p.destroy(); erro(new Error('sem resposta')); }, 10000); p.on('open', () => { clearTimeout(t); ok(p); }); p.on('error', e => { clearTimeout(t); erro(e); }); }));
const sorteia = () => [...crypto.getRandomValues(new Uint8Array(16))].map(x => x.toString(16).padStart(2, '0')).join(''); // comprido: ninguém vê nem digita, e não dá para adivinhar

// No aparelho da pessoa. Cada código vale 5 minutos e serve para uma TV só.
export class Recepcao {
  constructor(receber) { this.receber = receber; this.tvs = new Map(); this.livres = new Set(); }
  manda(m) { const c = this.tvs.get(m.tv); if (c?.open) c.send(JSON.stringify(m)); }
  async codigo() {
    for (const p of this.livres) p.destroy(); this.livres.clear(); const codigo = sorteia(), p = await abrir(PREFIXO + codigo); this.livres.add(p); let dona = '';
    setTimeout(() => { if (!dona) { this.livres.delete(p); p.destroy(); } }, VALE); p.on('disconnected', () => { if (dona && !p.destroyed) setTimeout(() => p.destroyed || p.reconnect(), 3000); });
    p.on('connection', c => {
      const tv = String(c.metadata?.tv || '').slice(0, 40); if (!tv || dona && dona !== tv) return void c.on('open', () => c.close()); dona = tv; this.livres.delete(p); this.tvs.set(tv, c); reg('tv_apresentada');
      c.on('data', x => { try { this.receber({ ...JSON.parse(x), tv }); } catch (e) { reg('tv_falhou', e); } }); c.on('close', () => { if (this.tvs.get(tv) !== c) return; this.tvs.delete(tv); this.receber({ tv, saiu: true }); });
    });
    return { codigo, url: `/tela.html?c=${codigo}` };
  }
}

// Na TV: mesma forma de um WebSocket, para o tela.js não precisar saber a diferença.
export class LigacaoTV {
  constructor(tv) { this.readyState = 0; this.entrar(tv).catch(e => { reg('tv_falhou', e); this.fecha(e.type === 'peer-unavailable' ? 4404 : 1006); }); }
  async entrar(tv) {
    const c = new URLSearchParams(location.search).get('c')?.replace(/[^0-9a-f]/gi, ''); if (!c) return this.fecha(4404); const p = this.p = await abrir(); p.on('error', e => { if (e.type === 'peer-unavailable') this.fecha(4404); });
    const l = this.l = p.connect(PREFIXO + c, { metadata: { tv }, reliable: true }), t = setTimeout(() => this.fecha(1006), 15000);
    l.on('open', () => { clearTimeout(t); this.readyState = 1; this.onopen?.(); }); l.on('data', x => this.onmessage?.({ data: JSON.stringify({ ...JSON.parse(x), tipo: 'rtc' }) })); l.on('close', () => this.fecha(1006));
  }
  send(x) { const m = JSON.parse(x); if (m.tipo === 'rtc') this.l.send(x); }
  fecha(code) { if (this.readyState === 3) return; this.readyState = 3; this.p?.destroy(); setTimeout(() => this.onclose?.({ code })); }
}
