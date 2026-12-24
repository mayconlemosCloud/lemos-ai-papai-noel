// Música de fundo do link: as mesmas cinco faixas da live, em ordem sorteada e sempre abaixo da voz.
// Some quando a vitrola toca um vídeo do YouTube e volta quando ele acaba.
import { reg } from './registro.js';
const FAIXAS = [['jingle-bells', 'Jingle Bells'], ['we-wish-you', 'We Wish You a Merry Christmas'], ['deck-the-halls', 'Deck the Halls'], ['up-on-a-housetop', 'Up on a Housetop'], ['oh-christmas-tree', 'Oh, Christmas Tree']];
const SOLTA = .21, OUVINDO = .12, FALANDO = .07; // ouvindo: mais baixo, para não atrapalhar o microfone
export class Trilha {
  constructor(ctx, destino, situacao) { // situacao() -> { ativa, falando, ouvindo, calada }
    this.situacao = situacao; this.som = new Audio(); this.som.preload = 'none'; this.g = ctx.createGain(); this.g.gain.value = 0; ctx.createMediaElementSource(this.som).connect(this.g).connect(destino); this.ctx = ctx; this.restam = []; this.nivel = 0;
    this.credito = document.createElement('div'); this.credito.id = 'credito'; document.body.append(this.credito);
    this.som.onended = () => setTimeout(() => this.proxima(), 1500); this.som.onerror = () => { if (this.faixa) reg('trilha_falhou', this.faixa[0]); setTimeout(() => this.proxima(), 15000); };
  }
  ligar() { if (!this.faixa) this.proxima(); setInterval(() => this.passo(), 100); this.ligar = () => { }; } // chamada no toque de entrada: o iPhone só libera o som assim
  proxima() {
    if (!this.restam.length) { this.restam = FAIXAS.map(f => [Math.random(), f]).sort((a, b) => a[0] - b[0]).map(x => x[1]); if (this.restam.at(-1) === this.faixa) this.restam.reverse(); } // nunca a mesma duas vezes seguidas
    const f = this.faixa = this.restam.pop(); this.som.src = `/assets/musica/${f[0]}.mp3`; this.som.play().catch(() => { });
    this.credito.textContent = `♪ ${f[1]} · Kevin MacLeod (CC BY 4.0)`; this.credito.classList.add('on'); clearTimeout(this.t); this.t = setTimeout(() => this.credito.classList.remove('on'), 9000);
  }
  passo() {
    const s = this.situacao(), agora = performance.now(); if (s.falando) this.ate = agora + 900;
    const quer = !s.ativa || s.calada ? 0 : agora < this.ate ? FALANDO : s.ouvindo ? OUVINDO : SOLTA; this.nivel += (quer - this.nivel) * (quer < this.nivel ? .3 : .05); this.g.gain.setTargetAtTime(this.nivel, this.ctx.currentTime, .05);
    if (!quer && this.nivel < .004) { if (!this.som.paused) this.som.pause(); } else if (quer && this.som.paused && !this.som.ended) this.som.play().catch(() => { });
  }
}
