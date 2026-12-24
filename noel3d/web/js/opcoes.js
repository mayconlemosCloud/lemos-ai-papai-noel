// "O que você quer fazer?": globos de neve flutuando, um para cada brincadeira. Dá para tocar ou falar o nome.
// As imagens são retratos dos próprios objetos 3D da oficina (assets/opcoes).
import { reg } from './registro.js';
const LISTA = [
  ['presente', 'Ganhar presente', '#d64a8b', /\bpresentes?$/], ['treno', 'Passeio de trenó', '#d02a36', /\b(treno|passeio|passear|voar)\b/], ['renas', 'Ver as renas', '#c98742', /\brenas?\b/], ['musica', 'Ouvir música', '#eba32c', /\b(ouvir|escutar|toca|tocar|uma?|a)? ?musicas?$/],
  ['gorro', 'Vestir gorro', '#2aa866', /\b(gorro|chapeu)\b/], ['luvas', 'Luvas mágicas', '#a05be0', /\bluvas?\b/], ['foto', 'Tirar uma foto', '#22b3b8', /\bfotos?$/], ['neve', 'Fazer nevar', '#4a90f0', /\b(neve|nevar)$/]];
const PARADO = matchMedia('(prefers-reduced-motion:reduce)'), dorme = ms => new Promise(f => setTimeout(f, ms));
const CSS = `
#opcoes{--t:min(13.5vw,25vh);position:fixed;z-index:4;inset:74px 3vw max(13vh,calc(3vh + 78px));display:grid;grid-template-columns:repeat(2,var(--t)) 1fr repeat(2,var(--t));grid-template-rows:1fr 1fr;gap:1vh 1.6vw;align-items:center;justify-items:center;pointer-events:none;visibility:hidden}
#opcoes.on{visibility:visible}#opcoes button:nth-child(3),#opcoes button:nth-child(7){grid-column:4}#opcoes button:nth-child(5){grid-column:1}
#opcoes button{all:unset;box-sizing:border-box;position:relative;width:var(--t);cursor:pointer;text-align:center;opacity:0;touch-action:manipulation}#opcoes.on button{pointer-events:auto;opacity:1;animation:op-chega .7s cubic-bezier(.2,1.5,.4,1) backwards;animation-delay:calc(var(--i)*70ms)}
#opcoes button:focus-visible{outline:3px solid #fff;outline-offset:4px;border-radius:14px}#opcoes .b{display:block;transition:scale .25s}#opcoes.on .b{animation:op-boia calc(3.6s + var(--i)*.23s) ease-in-out calc(var(--i)*-.7s) infinite alternate}#opcoes button:hover .b{scale:1.07}
#opcoes .g{position:relative;display:grid;place-items:center;width:80%;aspect-ratio:1;margin:auto;border-radius:50%;overflow:hidden;background:radial-gradient(circle at 50% 60%,color-mix(in srgb,var(--c) 45%,#fff5),color-mix(in srgb,var(--c) 42%,#0b1a30d9) 72%,#dff1ffa0 100%);box-shadow:inset 0 0 0 2px #ffffff80,inset 0 -14px 26px #ffffff33,0 0 26px color-mix(in srgb,var(--c) 70%,transparent)}
#opcoes .g:before{content:'';position:absolute;inset:78% 0 0;background:#f6fbff;border-radius:50% 50% 0 0/40% 40% 0 0}#opcoes .g:after{content:'';position:absolute;inset:0;background:radial-gradient(ellipse 30% 16% at 30% 14%,#fffd,transparent 72%)}
#opcoes img{position:relative;width:88%;margin-top:4%;filter:drop-shadow(0 4px 4px #0007);pointer-events:none}
#opcoes .n{position:absolute;z-index:1;top:0;left:10%;width:80%;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,#fff 1.6px,transparent 2.2px) 0 0/27px 33px,radial-gradient(circle,#fffc 1px,transparent 1.7px) 11px 17px/35px 41px;pointer-events:none}#opcoes.on .n{will-change:transform;animation:op-neva 26s linear infinite}#opcoes.on .b{will-change:transform} /* a neve é um disco girando: só movimento, a placa de vídeo faz sozinha */
#opcoes b{position:relative;z-index:2;display:block;margin:-5% auto 0;width:84%;padding:.55em .3em;border-radius:10px 10px 16px 16px;background:linear-gradient(#7c4a24,#45240f);border-top:4px solid #e9bf6b;box-shadow:0 8px 18px #000a;color:#ffeccb;font:600 clamp(13px,calc(var(--t)*.115),25px)/1.1 Georgia,serif}
@keyframes op-chega{from{opacity:0;transform:translateY(-60px) scale(.3)}}@keyframes op-boia{from{transform:translateY(-5px) rotate(-2deg)}to{transform:translateY(7px) rotate(2deg)}}@keyframes op-neva{to{transform:rotate(1turn)}}@keyframes op-some{to{opacity:0;transform:translateY(12vh) scale(.4) rotate(12deg)}}@keyframes op-pulsa{to{scale:1.12}}
#opcoes.on button.foi{pointer-events:none;animation:op-some .45s ease-in both;animation-delay:calc(var(--i)*25ms)}#opcoes.on button.eu{z-index:5;pointer-events:none;animation:none;transition:transform .7s cubic-bezier(.3,1.4,.5,1)}#opcoes.on .eu .b{animation:op-pulsa .5s ease-in-out .7s 2 alternate}#opcoes.on button.vai{transition:transform .45s ease-in,opacity .4s;opacity:0}
#opcoes-brilho{position:fixed;inset:0;z-index:5;width:100%;height:100%;pointer-events:none;display:none}
body.opcoes #espelho{opacity:0!important}body.opcoes #roda-abre{z-index:5}body.opcoes #legenda,body.opcoes #estado,body.opcoes #ouvido{left:50%!important;max-width:min(40vw,34em)}
@media (max-aspect-ratio:4/5){#opcoes{--t:min(22.5vw,16vh);inset:auto 2vw calc(max(3vh,22px) + env(safe-area-inset-bottom) + var(--sobra,0px) + 158px);grid-template-columns:repeat(4,var(--t));grid-template-rows:auto auto;justify-content:space-between;gap:1.6vh 0}#opcoes button:nth-child(n){grid-column:auto}#opcoes b{width:97%;font-size:clamp(12px,3.3vw,22px)}body.opcoes #legenda,body.opcoes #estado,body.opcoes #ouvido{max-width:88vw}body.opcoes #ouvido{opacity:0}}
@media (max-height:480px) and (min-aspect-ratio:4/5){#opcoes{--t:min(13vw,30vh);inset:8px max(2vw,env(safe-area-inset-right)) calc(max(3vh,14px) + 70px) max(2vw,env(safe-area-inset-left));gap:2px 1vw}#opcoes b{font-size:12px;padding:.4em .2em}#opcoes .g,#opcoes .n{width:68%}#opcoes .n{left:16%}body.opcoes #roda-abre{display:none!important}}
@media (prefers-reduced-motion:reduce){#opcoes.on button,#opcoes.on .b,#opcoes.on .n{animation:none}}`;
export class Opcoes {
  constructor(aoTocar) {
    const s = document.createElement('style'), d = this.d = document.createElement('div'); s.textContent = CSS; document.head.append(s); d.id = 'opcoes'; d.setAttribute('role', 'group'); d.setAttribute('aria-label', 'O que você quer fazer?'); this.aberta = false; this.fim = Promise.resolve();
    for (const [i, [k, nome, cor]] of LISTA.entries()) { const b = document.createElement('button'); b.type = 'button'; b.dataset.qual = k; b.style.cssText = `--c:${cor};--i:${i}`; b.innerHTML = `<span class="b"><span class="g"><img alt="" src="assets/opcoes/${k}.webp"></span><span class="n"></span><b>${nome}</b></span>`; b.onclick = () => { if (!this.aberta) return; b.blur(); aoTocar(k); }; d.append(b); }
    this.tela = document.createElement('canvas'); this.tela.id = 'opcoes-brilho'; document.body.append(d, this.tela);
  }
  mostra() { if (this.aberta) return; clearTimeout(this.t); this.limpa(); this.aberta = true; void this.d.offsetWidth; this.d.classList.add('on'); document.body.classList.add('opcoes'); reg('opcoes_mostrou'); }
  limpa() { this.d.classList.remove('on'); for (const b of this.d.children) { b.className = ''; b.style.transform = ''; } }
  esconde() { if (!this.aberta) return; this.aberta = false; document.body.classList.remove('opcoes'); for (const b of this.d.children) b.className = 'foi'; this.t = setTimeout(() => this.limpa(), 700); }
  /** Falou o nome de um dos globos? Só frase curta e sem dúvida; o resto é conversa. */
  reconhece(t) { if (!this.aberta || t.split(' ').length > 7 || /\bnao\b/.test(t)) return null; const a = LISTA.filter(x => x[3].test(t)); return a.length === 1 ? a[0][0] : null; }
  escolhe(qual, como) { // a escolhida vai ao centro, cresce e brilha; as outras caem como neve
    if (!this.aberta) return; this.aberta = false; reg('opcao_escolhida', { qual, como }); const b = this.d.querySelector(`[data-qual=${qual}]`), q = b.getBoundingClientRect(), k = Math.min(1.9, innerHeight * .46 / q.height, innerWidth * .7 / q.width);
    for (const x of this.d.children) x.className = x === b ? 'eu' : 'foi'; b.style.transform = `translate(${innerWidth / 2 - q.x - q.width / 2}px,${innerHeight * .44 - q.y - q.height / 2}px) scale(${k})`;
    this.fim = (async () => { await dorme(560); if (!PARADO.matches) this.brilha(getComputedStyle(b).getPropertyValue('--c')); await dorme(1000); b.classList.add('vai'); b.style.transform += ' scale(1.5)'; document.body.classList.remove('opcoes'); await dorme(420); if (!this.aberta) this.limpa(); })();
  }
  brilha(cor) {
    const c = this.tela, g = c.getContext('2d'), W = c.width = innerWidth, H = c.height = innerHeight, R = Math.min(W, H); c.style.display = 'block';
    let ps = Array.from({ length: 90 }, () => { const a = Math.random() * 6.283, v = R * (.004 + Math.random() * .016); return { x: W / 2 + Math.cos(a) * R * .12, y: H * .44 + Math.sin(a) * R * .12, u: Math.cos(a) * v, w: Math.sin(a) * v - R * .004, t: 1, r: 2 + Math.random() * 6, c: Math.random() < .45 ? '#ffe3a0' : Math.random() < .5 ? '#fff' : cor }; }), antes = performance.now();
    const anda = t => {
      const d = Math.min(3, (t - antes) / 16.7); antes = t; g.clearRect(0, 0, W, H); ps = ps.filter(p => p.t > 0);
      for (const p of ps) { p.x += p.u * d; p.y += p.w * d; p.u *= .97 ** d; p.w = p.w * .97 ** d + .12 * d; p.t -= .013 * d; g.globalAlpha = Math.max(0, p.t); g.fillStyle = p.c; g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 + p.t * 3, r = i % 2 ? p.r * .35 : p.r * 1.5; g.lineTo(p.x + Math.cos(a) * r, p.y + Math.sin(a) * r); } g.fill(); }
      if (ps.length) requestAnimationFrame(anda); else { c.style.display = 'none'; c.width = c.height = 1; }
    }; requestAnimationFrame(anda);
  }
}
