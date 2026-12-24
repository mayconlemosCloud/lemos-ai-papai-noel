// Catálogo da mágica dos presentes: palavra em português -> modelo 3D local.
import * as T from 'three';
import { peca } from './palco-cena.js';
import CAT from './catalogo.json' with { type: 'json' }; // o motor lê a mesma lista
import { espera } from './noel.js';
import { CONSOLES, acharConsole, montar } from './palco-consoles.js';

const limpa = s => (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]+/g) || [];
export function acharItem(...textos) {
  const c = acharConsole(...textos); if (c) return c;
  let melhor = null, nota = 0;
  for (const [i, tx] of textos.entries()) {
    const p = limpa(tx); if (CAT[p.join('-')]) return p.join('-');
    for (const [k, v] of Object.entries(CAT)) { const a = v.split(' '); let n = 0; p.forEach((w, j) => { const s = w.replace(/s$/, ''); if (a.some(b => b === w || b.replace(/s$/, '') === s)) n += 1 + .3 / (j + 1); }); n *= i ? .9 : 1; if (n > nota) { nota = n; melhor = k; } }
  } return melhor;
}
const ENFEITES = new Set('um uma uns umas o a os as de do da dos das com para pra e meu minha novo nova novos novas grande enorme gigante pequeno pequena bonito bonita lindo linda legal fofo fofa bem muito mesmo verdade'.split(' '));
// O 3D é mesmo o que pediram? "bola de vôlei" não é uma bola qualquer: aí vale procurar a foto (mesma regra de cerebro.modelo_exato).
export function exato(chave, texto) {
  if (!chave) return false; if (CONSOLES.includes(chave)) return true; const tira = s => s.replace(/s$/, ''), p = limpa(texto).filter(w => !ENFEITES.has(w)).map(tira);
  return p.join('-') === chave || Object.values(CAT).some(v => { const a = v.split(' ').map(tira); return p.every(w => a.includes(w)); });
}
// Foto recortada pelo motor, na hora. Sem foto boa, devolve null e fica o plano B.
const LOCAL = 'local' in document.documentElement.dataset, fotos = new Map(); // no link a primeira foto do dia demora mais: o recortador ainda vai acordar
function pegaFoto(pedido) {
  if (!fotos.has(pedido)) { if (fotos.size > 12) fotos.delete(fotos.keys().next().value); fotos.set(pedido, fetch('/foto-presente?q=' + encodeURIComponent(pedido), { signal: AbortSignal.timeout(LOCAL ? 25000 : 12000) }).then(r => r.ok ? r.blob() : null).catch(() => null)); fotos.get(pedido).then(b => b || setTimeout(() => fotos.delete(pedido), 20000)); }
  return fotos.get(pedido);
}
/** Que 3D mostrar e, se ele não for o que pediram, que foto procurar. */
export function escolhe(item, rotulo) { const k = acharItem(item, rotulo), pede = rotulo || item; return { k, busca: exato(k, pede) || exato(k, item) ? '' : pede }; }
export function adiantaFoto(item, rotulo) { const { busca } = escolhe(item, rotulo); return busca ? pegaFoto(busca) : null; }
async function foto(pedido) {
  try {
    const b = await pegaFoto(pedido); if (!b) return null;
    const bm = await createImageBitmap(b), c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height; c.getContext('2d').drawImage(bm, 0, 0);
    const tx = new T.CanvasTexture(c); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 8; const k = 1 / Math.max(bm.width, bm.height);
    const m = new T.Mesh(new T.PlaneGeometry(bm.width * k, bm.height * k), new T.MeshBasicMaterial({ map: tx, transparent: true, alphaTest: .04, side: T.DoubleSide, color: 0xb4b0aa })); // abaixo do branco puro para não estourar no brilho
    m.renderOrder = 3; const g = new T.Group(); g.add(m); g.foto = m; return g;
  } catch { return null; }
}
export const PALAVRAS = CAT;

export class Magica {
  constructor(cena, faiscas) {
    this.cena = cena; this.f = faiscas; this.g = new T.Group(); cena.add(this.g); this.g.visible = false; this.luz = new T.PointLight(0xffd080, 0, 5, 1.6); this.luz.position.y = 1.1; cena.add(this.luz); // fora do grupo: esconder uma luz muda a contagem e refaz todos os materiais
   
    this.disco = new T.Mesh(new T.PlaneGeometry(2.1, 2.1), new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, a: { value: 0 } }, vertexShader: 'varying vec2 v;void main(){v=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float t,a;varying vec2 v;void main(){float r=length(v),n=atan(v.y,v.x);float k=exp(-pow((r-.62)/.025,2.))+.7*exp(-pow((r-.76)/.012,2.))+.35*exp(-r*r*5.);k+=.5*smoothstep(.93,1.,cos(n*12.+t*1.2))*step(.62,r)*step(r,.76);gl_FragColor=vec4(vec3(1.,.68,.28)*k*a*1.5,1.);}' })); this.disco.rotation.x = -Math.PI / 2; this.disco.position.y = .03; this.g.add(this.disco); this.item = null; this.a = 0; this.quer = 0;
  }
  async mostrar(chave, pos, pedido = '') { // pedido: procurar a foto; chave fica de plano B
    const v = this.vez = (this.vez || 0) + 1; this.limpa(); this.g.position.copy(pos); this.luz.position.set(pos.x, pos.y + 1.1, pos.z); this.g.visible = true; this.quer = 1; this.rodopio = 1;
    const f3d = () => CONSOLES.includes(chave) ? montar(chave) : chave ? peca(`assets/itens/${chave}.glb`, { rico: !/realistic|puppy|cat$|horse$|parrot|rabbit|unicorn|dragon|t-rex/.test(chave) }).catch(() => null) : null;
    const carga = [peca('assets/itens/gift-box.glb', { rico: 1 }), pedido ? foto(pedido).then(x => x || f3d()) : f3d()];
    await espera(.9); const cx = await carga[0]; let it = await Promise.race([carga[1], espera(.1)]); await this.preparar?.(cx, it); if (v !== this.vez) return; this.rodopio = 0;
    cx.scale.setScalar(.01); this.g.add(cx); this.cx = { o: cx, t: 0 }; this.f.solta(pos.x, .5, pos.z, 120, 1.3); if (!it) { it = await carga[1]; if (v !== this.vez) return; if (!it) { this.cx.fica = true; return; } await this.preparar?.(it); if (v !== this.vez) return; } // a foto ainda está sendo recortada: a caixa fica pulando
    await espera(1.25); if (v !== this.vez) return; this.f.solta(pos.x, .75, pos.z, 420, 2.9); this.flash = 1; this.g.remove(cx); this.cx = null; if (!it.foto && CONSOLES.includes(chave)) this.luz.position.set(pos.x - .5, pos.y + 1.7, pos.z + 1.3); // aparelho alto: a luz sai de dentro dele
    if (!it.foto && /^(t-shirt|kite|smartphone|tablet)$/.test(chave)) it.rotation.x = 1.15; // modelos deitados: ficam de pé para dar para ver
    const b = new T.Box3().setFromObject(it, true), s = b.getSize(new T.Vector3()), c = b.getCenter(new T.Vector3()); const e = Math.min(1.15 / Math.max(s.x, s.z, .01), 1.15 / s.y) * (!it.foto && /puppy|cat$|rabbit|parrot|teddy|toy-|ball/.test(chave) ? .68 : 1); it.position.sub(c); const gi = new T.Group(); gi.add(it); gi.scale.setScalar(.01); this.g.add(gi); this.item = { o: gi, foto: it.foto, e, t: 0, h: Math.max(.62, s.y * e / 2 + .28) };
  }
  limpa() { if (this.item) { this.g.remove(this.item.o); const f = this.item.foto; if (f) { f.material.map.dispose(); f.material.dispose(); f.geometry.dispose(); } } if (this.cx) this.g.remove(this.cx.o); this.item = this.cx = null; }
  async guardar() { if (!this.g.visible || !this.quer) return; const v = this.vez = (this.vez || 0) + 1; this.quer = 0; const p = this.g.position; this.f.solta(p.x, .9, p.z, 160, 1.4); this.some = 1; await espera(.8); if (v === this.vez) { this.limpa(); this.g.visible = false; } this.some = 0; }
  update(dt, t) {
    if (!this.g.visible) return; this.a += (this.quer - this.a) * (1 - Math.exp(-4 * dt)); this.disco.material.uniforms.t.value = t; this.disco.material.uniforms.a.value = this.a; this.flash = (this.flash || 0) * Math.exp(-3 * dt); this.luz.intensity = this.a * 5 + this.flash * 40; const p = this.g.position;
    if (this.rodopio) for (let i = 0; i < 3; i++) { const a = t * 7 + i * 2.09, h = (t * .9 + i * .33) % 1; this.f.solta(p.x + Math.cos(a) * .5 * (1 - h * .5), .1 + h * 1.2, p.z + Math.sin(a) * .5 * (1 - h * .5), 2, .12, .02); }
    if (this.cx) { const c = this.cx; c.t += dt; const k = mola(c.t * 1.6), q = c.fica ? 2.6 : 2.1; c.o.scale.setScalar(q * k); c.o.rotation.y = c.fica ? t * .4 : Math.sin(c.t * 22) * .12 * Math.min(1, c.t); c.o.position.y = .12 + Math.abs(Math.sin(c.t * 9)) * (c.fica ? .03 : .10); }
    if (this.item) { const m = this.item; m.t += dt; m.o.scale.setScalar(m.e * mola(m.t * 1.25) * (this.some ? Math.max(.01, 1 - (this.sm = (this.sm || 0) + dt * 1.8)) : (this.sm = 0, 1))); m.o.rotation.y = m.foto ? -.06 + Math.sin(t * .9) * .32 : -.35 + Math.sin(t * .5) * .75; /* a foto é plana: só balança */ m.o.position.y = m.h + Math.sin(t * 1.4) * .035; if (Math.random() < dt * 14) this.f.solta(p.x + (Math.random() - .5), .3 + Math.random() * 1.2, p.z + (Math.random() - .5) * .8, 1, .12); }
  }
}
const mola = x => x >= 2.5 ? 1 : Math.max(.01, 1 - Math.exp(-4.2 * x) * Math.cos(x * 8));
