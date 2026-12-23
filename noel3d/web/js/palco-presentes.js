// Catálogo da mágica dos presentes: palavra em português -> modelo 3D local.
import * as T from 'three';
import { peca } from './palco-cena.js';
import { espera } from './noel.js';

const CAT = {
  television: 'televisao tv televisor smart tcl', bicycle: 'bicicleta bike', 'teddy-bear': 'urso ursinho pelucia', 'toy-car': 'carrinho', 'doll-house': 'casinha boneca bonecas barbie', 'game-console': 'videogame playstation xbox nintendo console jogo ps5 switch',
  'acoustic-guitar': 'violao', 'electric-guitar': 'guitarra baixo', 'soccer-ball': 'futebol bola', basketball: 'bola basquete', skateboard: 'skate', smartphone: 'celular telefone iphone smartphone', laptop: 'notebook computador laptop pc', headphones: 'fone fones headset', smartwatch: 'smartwatch', wristwatch: 'relogio',
  camera: 'camera fotografica', 'camera-drone': 'drone', puppy: 'cachorro cachorrinho filhote cao', cat: 'gato gatinho', 'toy-robot': 'robo', 'book-stack': 'livro livros', 'sports-car': 'carro automovel ferrari', motorcycle: 'moto motocicleta', helicopter: 'helicoptero', 'wooden-toy-train': 'trem trenzinho', 'roller-skates': 'patins patim', 'grand-piano': 'piano teclado',
  unicorn: 'unicornio', 'baby-dragon': 'dragao', sneaker: 'tenis sapato chuteira', horse: 'cavalo', parrot: 'papagaio passaro', rabbit: 'coelho', 'modern-house': 'casa apartamento mansao', trampoline: 'pula cama elastica trampolim', 't-rex': 'dinossauro', tablet: 'tablet ipad', 'vr-headset': 'oculos virtual vr', 'washing-machine': 'maquina lavar', 'air-fryer': 'airfryer fritadeira air fryer',
  'birthday-cake': 'bolo torta', 'chocolate-truffle-box': 'chocolate bombom doce doces', 'espresso-machine': 'cafeteira cafe', refrigerator: 'geladeira', bed: 'cama', sofa: 'sofa', 'drum-kit': 'bateria', violin: 'violino', backpack: 'mochila', handbag: 'bolsa', 'jewelry-box': 'joia joias', lipstick: 'batom maquiagem', 'money-bag-stack': 'dinheiro pix grana', necklace: 'colar', 'perfume-bottle': 'perfume', ring: 'anel alianca', suitcase: 'mala viagem',
  sunglasses: 'oculos sol escuro', 't-shirt': 'camisa camiseta roupa roupas', 'treasure-chest': 'tesouro bau', surfboard: 'prancha surf', 'chess-board-set': 'xadrez', kite: 'pipa', 'rocking-horse': 'cavalinho', 'swing-set': 'balanco', 'toy-blocks': 'blocos lego', 'toy-rocket': 'foguete', 'kick-scooter': 'patinete', scooter: 'lambreta scooter', yacht: 'barco iate lancha', speaker: 'caixa som', microphone: 'microfone karaoke', 'snow-globe': 'globo', 'realistic-snowman': 'boneco neve', nutcracker: 'soldadinho',
};
const limpa = s => (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]+/g) || [];
export function acharItem(...textos) {
  let melhor = null, nota = 0;
  for (const [i, tx] of textos.entries()) {
    const p = limpa(tx); if (CAT[p.join('-')]) return p.join('-');
    for (const [k, v] of Object.entries(CAT)) { const a = v.split(' '); let n = 0; p.forEach((w, j) => { const s = w.replace(/s$/, ''); if (a.some(b => b === w || b.replace(/s$/, '') === s)) n += 1 + .3 / (j + 1); }); n *= i ? .9 : 1; if (n > nota) { nota = n; melhor = k; } }
  } return melhor;
}
export const PALAVRAS = CAT;

export class Magica {
  constructor(cena, faiscas) {
    this.cena = cena; this.f = faiscas; this.g = new T.Group(); cena.add(this.g); this.g.visible = false; this.luz = new T.PointLight(0xffd080, 0, 5, 1.6); this.luz.position.y = 1.1; cena.add(this.luz); // fora do grupo: esconder uma luz muda a contagem e refaz todos os materiais
   
    this.disco = new T.Mesh(new T.PlaneGeometry(2.1, 2.1), new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, a: { value: 0 } }, vertexShader: 'varying vec2 v;void main(){v=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float t,a;varying vec2 v;void main(){float r=length(v),n=atan(v.y,v.x);float k=exp(-pow((r-.62)/.025,2.))+.7*exp(-pow((r-.76)/.012,2.))+.35*exp(-r*r*5.);k+=.5*smoothstep(.93,1.,cos(n*12.+t*1.2))*step(.62,r)*step(r,.76);gl_FragColor=vec4(vec3(1.,.68,.28)*k*a*1.5,1.);}' })); this.disco.rotation.x = -Math.PI / 2; this.disco.position.y = .03; this.g.add(this.disco); this.item = null; this.a = 0; this.quer = 0;
  }
  async mostrar(chave, pos) {
    const v = this.vez = (this.vez || 0) + 1; this.limpa(); this.g.position.copy(pos); this.luz.position.set(pos.x, pos.y + 1.1, pos.z); this.g.visible = true; this.quer = 1; this.rodopio = 1;
    const carga = [peca('assets/itens/gift-box.glb', { rico: 1 }), chave ? peca(`assets/itens/${chave}.glb`, { rico: !/realistic|puppy|cat$|horse$|parrot|rabbit|unicorn|dragon|t-rex/.test(chave) }).catch(() => null) : null];
    await espera(.9); const [cx, it] = await Promise.all(carga); await this.preparar?.(cx, it); if (v !== this.vez) return; this.rodopio = 0;
    cx.scale.setScalar(.01); this.g.add(cx); this.cx = { o: cx, t: 0 }; this.f.solta(pos.x, .5, pos.z, 120, 1.3); if (!it) { this.cx.fica = true; return; }
    await espera(1.25); if (v !== this.vez) return; this.f.solta(pos.x, .75, pos.z, 420, 2.9); this.flash = 1; this.g.remove(cx); this.cx = null;
    const b = new T.Box3().setFromObject(it, true), s = b.getSize(new T.Vector3()), c = b.getCenter(new T.Vector3()); const e = Math.min(1.15 / Math.max(s.x, s.z, .01), 1.15 / s.y) * (/puppy|cat$|rabbit|parrot|teddy|toy-|ball/.test(chave) ? .68 : 1); it.position.sub(c); const gi = new T.Group(); gi.add(it); gi.scale.setScalar(.01); this.g.add(gi); this.item = { o: gi, e, t: 0, h: Math.max(.62, s.y * e / 2 + .28) };
  }
  limpa() { if (this.item) this.g.remove(this.item.o); if (this.cx) this.g.remove(this.cx.o); this.item = this.cx = null; }
  async guardar() { if (!this.g.visible || !this.quer) return; const v = this.vez = (this.vez || 0) + 1; this.quer = 0; const p = this.g.position; this.f.solta(p.x, .9, p.z, 160, 1.4); this.some = 1; await espera(.8); if (v === this.vez) { this.limpa(); this.g.visible = false; } this.some = 0; }
  update(dt, t) {
    if (!this.g.visible) return; this.a += (this.quer - this.a) * (1 - Math.exp(-4 * dt)); this.disco.material.uniforms.t.value = t; this.disco.material.uniforms.a.value = this.a; this.flash = (this.flash || 0) * Math.exp(-3 * dt); this.luz.intensity = this.a * 5 + this.flash * 40; const p = this.g.position;
    if (this.rodopio) for (let i = 0; i < 3; i++) { const a = t * 7 + i * 2.09, h = (t * .9 + i * .33) % 1; this.f.solta(p.x + Math.cos(a) * .5 * (1 - h * .5), .1 + h * 1.2, p.z + Math.sin(a) * .5 * (1 - h * .5), 2, .12, .02); }
    if (this.cx) { const c = this.cx; c.t += dt; const k = mola(c.t * 1.6), q = c.fica ? 2.6 : 2.1; c.o.scale.setScalar(q * k); c.o.rotation.y = c.fica ? t * .4 : Math.sin(c.t * 22) * .12 * Math.min(1, c.t); c.o.position.y = .12 + Math.abs(Math.sin(c.t * 9)) * (c.fica ? .03 : .10); }
    if (this.item) { const m = this.item; m.t += dt; m.o.scale.setScalar(m.e * mola(m.t * 1.25) * (this.some ? Math.max(.01, 1 - (this.sm = (this.sm || 0) + dt * 1.8)) : (this.sm = 0, 1))); m.o.rotation.y = -.35 + Math.sin(t * .5) * .75; m.o.position.y = m.h + Math.sin(t * 1.4) * .035; if (Math.random() < dt * 14) this.f.solta(p.x + (Math.random() - .5), .3 + Math.random() * 1.2, p.z + (Math.random() - .5) * .8, 1, .12); }
  }
}
const mola = x => x >= 2.5 ? 1 : Math.max(.01, 1 - Math.exp(-4.2 * x) * Math.cos(x * 8));
