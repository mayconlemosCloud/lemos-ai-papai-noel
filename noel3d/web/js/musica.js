// Vitrola do Noel: toca o vídeo do YouTube num quadro do palco e abaixa o volume quando alguém fala.
import { reg } from './registro.js';
const ALTO = 55, BAIXO = 14, $ = s => document.querySelector(s);
let api; const carregarApi = () => api ||= new Promise((ok, ruim) => { if (window.YT?.Player) return ok(); window.onYouTubeIframeAPIReady = ok; const s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; s.onerror = () => { api = null; s.remove(); ruim(new Error('sem internet')); }; document.head.append(s); setTimeout(() => ruim(new Error('YouTube não respondeu')), 12000); });
export class Vitrola {
  constructor(avisar) { this.avisar = avisar; this.vez = 0; this.vol = ALTO; this.atencaoAte = 0; }
  get ativa() { return !!this.p || !!this.fora; } // fora: está tocando na TV; longe: manda o pedido para ela
  async tocar(busca) {
    this.parar(true); if (this.longe) { this.fora = true; document.body.classList.add('musica-tv'); return this.longe({ musica: busca }); } const vez = ++this.vez;
    try {
      const pede = mais => fetch('/musica?q=' + encodeURIComponent(busca) + mais).then(x => x.ok ? x.json() : Promise.reject(new Error('busca ' + x.status))), vistos = new Set(), barrou = {}; const outras = pede('&mais=1').catch(() => []); // já procura outras versões enquanto tenta as primeiras
      const [lista] = await Promise.all([pede(''), carregarApi()]);
      for (const l of [lista, outras]) for (const v of await l) { if (vez !== this.vez) return; if (vistos.has(v.id) || barrou[v.canal] > 1) continue; vistos.add(v.id); if (await this.tenta(v, vez)) return; barrou[v.canal] = (barrou[v.canal] || 0) + 1; } // bloqueada pela gravadora: tenta outra versão do mesmo pedido
      if (vez === this.vez) throw new Error('nenhum vídeo tocou');
    } catch (e) { if (vez !== this.vez) return; reg('musica_falhou', { busca, erro: e }); this.parar(true); this.avisar({ tipo: 'musica', tocando: false, falhou: true }); }
  }
  tenta(v, vez) {
    return new Promise(ok => {
      this.limpa(); $('#musica div').innerHTML = '<i></i>'; $('#musica p').textContent = v.titulo; document.body.classList.add('musica'); let feito = false; const fim = x => { if (feito) return; feito = true; clearTimeout(limite); ok(x); };
      const limite = setTimeout(() => { reg('musica_pulou', { ...v, porque: 'demorou' }); fim(false); }, 9000);
      const p = this.p = new YT.Player($('#musica i'), { width: '100%', height: '100%', videoId: v.id, playerVars: { autoplay: 1, playsinline: 1, rel: 0, hl: 'pt', origin: location.origin }, events: {
        onReady: () => { p.setVolume(this.vol = ALTO); p.playVideo(); },
        onError: e => { reg('musica_pulou', { ...v, porque: e.data }); fim(false); },
        onStateChange: e => { if (vez !== this.vez) return; if (e.data === 1 && !feito) { reg('musica_tocando', v); this.avisar({ tipo: 'musica', tocando: true, titulo: v.titulo }); clearInterval(this.relogio); this.relogio = setInterval(() => this.volume(), 80); fim(true); } if (e.data === 0) this.parar(); } } });
    });
  }
  pausar(sim) { if (this.fora) return this.longe?.({ pausar: sim }); try { this.p?.[sim ? 'pauseVideo' : 'playVideo'](); } catch { /* player saindo */ } }
  atencao() { this.atencaoAte = performance.now() + 3500; if (this.fora) this.longe?.({ atencao: true }); }
  volume() { const e = document.body.dataset.estado, alvo = e === 'falando' || e === 'pensando' || performance.now() < this.atencaoAte ? BAIXO : ALTO, d = alvo - this.vol; if (Math.abs(d) < .5) return; this.vol += Math.sign(d) * Math.min(Math.abs(d), d < 0 ? 7 : 2); try { this.p?.setVolume(Math.round(this.vol)); } catch { /* player saindo */ } }
  daTV(m) { if (!this.fora) return; if (!m.tocando) { this.fora = false; document.body.classList.remove('musica-tv'); } this.avisar(m); }
  limpa() { clearInterval(this.relogio); try { this.p?.destroy(); } catch { /* já saiu */ } this.p = null; }
  parar(quieto) { const tinha = this.ativa; if (this.fora) { this.fora = false; document.body.classList.remove('musica-tv'); this.longe?.({ parar: true, quieto: true }); } this.vez++; this.limpa(); document.body.classList.remove('musica'); if (tinha && !quieto) { reg('musica_parou'); this.avisar({ tipo: 'musica', tocando: false }); } }
}
