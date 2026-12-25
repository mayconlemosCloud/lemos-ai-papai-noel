// Diretor do espetáculo: renderização, câmera de cinema, ações, fala, espelho e ligação com o motor.
import * as T from 'three';
import { reg, ligarRegistro } from './registro.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { FXAAPass } from 'three/addons/postprocessing/FXAAPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { Microfone } from './microfone.js';
import { ParaTV, botaoTv } from './tv.js';
import { ligacao } from './motor.js';
import { MotorLocal, Escuta } from './motor-local.js';
import { Recepcao } from './apresenta.js';
import { Trilha } from './trilha.js';
import './medir.js';
import { Entrada } from './entrada.js';
import { Vitrola } from './musica.js';
import { Gravador } from './gravador.js';
import { Noel, ruido, espera } from './noel.js';
import { montarCena, modelo, LUGARES, Faiscas } from './palco-cena.js';
import { Magica, escolhe } from './palco-presentes.js';

const $ = s => document.querySelector(s), par = new URLSearchParams(location.search), V = (...a) => new T.Vector3(...a);
const r = new T.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: par.has('teste') });
r.shadowMap.enabled = true; r.shadowMap.type = T.PCFShadowMap; r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.2; $('#cena').append(r.domElement);
const cena = new T.Scene(), cam = new T.PerspectiveCamera(30, 16 / 9, .1, 160);
// nitidez cheia = um ponto por ponto da tela, até Full HD (considera a escala de 125% ou 150% do Windows)
let naTv = false; // a imagem e a voz estão indo para a TV: o desenho passa a ter o formato dela
const tela = () => naTv ? [1280, 720] : [innerWidth, innerHeight], cheia = () => naTv ? 1.5 : Math.min(devicePixelRatio, 1920 / innerWidth), PISO = .85;
let escala = par.has('escala') ? +par.get('escala') * cheia() : cheia();
const comp = new EffectComposer(r, new T.WebGLRenderTarget(8, 8, { type: T.HalfFloatType, samples: 2 }));
const bloom = new UnrealBloomPass(new T.Vector2(8, 8), .20, .6, 1.15), fim = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, t: { value: 0 }, preto: { value: 1 }, branco: { value: 0 }, cam2: { value: null }, corte: { value: new T.Vector4(0, 0, 1, 1) }, area: { value: new T.Vector4() }, borda: { value: new T.Vector2() }, mostra: { value: 0 } }, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader: `uniform sampler2D tDiffuse,cam2;uniform vec4 area,corte;uniform vec2 borda;uniform float t,preto,branco,mostra;varying vec2 v;void main(){vec3 c=texture2D(tDiffuse,v).rgb;float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,1.07);c=mix(c*vec3(.93,.98,1.08),c*vec3(1.05,1.,.93),smoothstep(.05,.6,l));vec2 d=v-.5;c*=1.-dot(d,d)*.95;c+=(fract(sin(dot(v+fract(t),vec2(12.9898,78.233)))*43758.5)-.5)*.016;c*=1.-preto;c=mix(c,vec3(.874,.905,.984),branco);if(mostra>0.){vec2 q=(v-area.xy)/area.zw;if(all(greaterThan(q,-borda/area.zw))&&all(lessThan(q,1.+borda/area.zw)))c=mix(c,all(greaterThan(q,vec2(0.)))&&all(lessThan(q,vec2(1.)))?texture2D(cam2,corte.xy+q*corte.zw).rgb:mix(vec3(.50,.31,.09),vec3(1.,.90,.66),.5+.5*sin(q.x*5.+q.y*7.)),mostra);}gl_FragColor=vec4(c,1.);}`,
});
comp.addPass(new RenderPass(cena, cam)); comp.addPass(bloom); comp.addPass(new OutputPass()); const suave = new FXAAPass(); comp.addPass(suave); comp.addPass(fim);
// aparelho fraco: tira primeiro o que menos aparece. [nitidez, brilho, suavização, amostras, sombra a cada N quadros]
const NIVEIS = [[1, 1, 1, 2, 2], [.75, 0, 1, 0, 4], [.65, 0, 0, 0, 10], [.48, 0, 0, 0, 30]]; let nivel = 0;
// indo para a TV são 30 quadros por segundo em vez de 60: a folga vira nitidez, que é o que aparece na tela grande
const NITIDEZ_TV = [1, 1, .85, .7], nitidez = () => naTv ? NITIDEZ_TV[nivel] : NIVEIS[nivel][0];
// chip gráfico embutido e celular já começam leves, para abrir rápido; se faltar fôlego, descem mais
const PLACA = (g => { const x = g.getExtension('WEBGL_debug_renderer_info'); return x ? '' + g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; })(r.getContext()), FRACO = /Intel(?!.*Arc)|Radeon\(TM\) (R\d )?Graphics|Radeon Vega|SwiftShader|Basic Render|Mali|Adreno|PowerVR/i.test(PLACA) || /Android|iPhone|iPad/.test(navigator.userAgent), TOPO = FRACO ? 1 : 0;
function mudaNivel(n) { nivel = Math.max(0, Math.min(NIVEIS.length - 1, n)); const [, b, s, a] = NIVEIS[nivel]; bloom.enabled = !!b; suave.enabled = !!s; for (const x of [comp.renderTarget1, comp.renderTarget2]) if (x.samples !== a) { x.samples = a; x.dispose(); } escala = cheia() * nitidez(); tamanho();
  cena.traverse(o => { if (o.isPointLight && !o.userData.fica) o.visible = !nivel; }); cena.environmentIntensity = nivel ? .42 : .30; } // as luzinhas são o que mais pesa; o ambiente um pouco mais claro compensa
let voo = null; // passeio de trenó, carregado só quando alguém vai voar
let largura = 0; // fração da tela ocupada pelo espelho
function tamanho() { const [w, h] = tela(); r.setPixelRatio(escala); r.setSize(w, h); comp.setPixelRatio(escala); comp.setSize(w, h); voo?.tamanho(); cam.aspect = w / h; cam.updateProjectionMatrix(); }
addEventListener('resize', () => { escala = cheia() * nitidez(); tamanho(); });

const carga = v => { $('#carga i').style.width = (v * 100) + '%'; };
const [gn, an, amb] = await Promise.all([modelo('assets/noel.glb'), fetch('assets/anima.json').then(x => x.json()), montarCena(cena, r, carga)]);
const noel = new Noel(gn, an); cena.add(noel.grupo); noel.grupo.position.set(LUGARES.centro.p[0], 0, LUGARES.centro.p[1]);
const fa = new Faiscas(); cena.add(fa.m); amb.pontos.push(fa.m); const magia = new Magica(cena, fa);
// compila para o mesmo destino em que o palco desenha; senão tudo é compilado de novo no primeiro quadro
const compila = o => { r.setRenderTarget(comp.renderTarget1); const p = r.compileAsync(o, cam, cena); r.setRenderTarget(null); return p; };
const vistas = new WeakSet(), sobeTexturas = o => o.traverse(x => { for (const m of [x.material].flat()) if (m) for (const k of Object.values(m)) if (k?.isTexture && k.image && !vistas.has(k)) { vistas.add(k); r.initTexture(k); } });
magia.preparar = async (...os) => { for (const o of os) if (o) { await compila(o); sobeTexturas(o); } };
tamanho();

// ---------- câmera ----------
const camera = { plano: 'aberto', ate: 0, pos: V(.3, 1.5, 7), olho: V(0, 1.1, 0), vp: V(), vo: V(), fov: 30, vf: 0, corte: true };
function plano(n, seg = 5, corte = false) { camera.plano = n; camera.ate = t + seg; if (corte) camera.corte = true; }
function alvoCamera() {
  const p = noel.grupo.position, s = noel.sentado ? -.36 : 0, fora = p.x > 5; let n = camera.plano; const globos = document.body.classList.contains('opcoes');
  if (camera.fixa && !globos) { // ceninha: enquadrada para tela em pé (9:16). Deitada chega mais perto; celular mais fino abre o ângulo
    const { p: de, o, f } = camera.fixa, k = cam.aspect / .5625, abre = Math.max(1, 1 / k); return { p: k > 1 ? o.clone().lerp(de, Math.max(.56, 1 / k)) : de, o, f: 2 * Math.atan(Math.tan(f * Math.PI / 360) * abre) * 180 / Math.PI };
  }
  if (noel.andando) n = 'seguir'; else if (globos) n = 'americano'; /* o Noel inteiro no meio, com os globos em volta */ else if (magia.g.visible && magia.quer) n = 'presente'; else if (t > camera.ate) { // troca de enquadramento conforme o momento
    const e = noel.estado; n = camera.plano = e === 'pensando' ? 'close' : e === 'ouvindo' ? (Math.random() < .6 ? 'medio' : 'close') : e === 'falando' ? ['medio', 'medio', 'close', 'americano'][Math.random() * 4 | 0] : ['aberto', 'medio', 'americano', 'aberto'][Math.random() * 4 | 0]; camera.ate = t + 5 + Math.random() * 6;
  }
  const ela = dupla?.aqui && dupla.m.grupo.position, dx = ela ? ela.x - p.x : 0, dz = ela ? ela.z - p.z : 0; if (ela && Math.abs(dx) < 2) { if (/^(aberto|americano|medio)$/.test(n) && !globos) n = 'dupla'; } else if (n === 'dupla' || n === 'mamae') n = 'medio'; // cabe a Mamãe Noel junto
  if (n === 'dupla' || n === 'mamae') { const pe = cam.aspect < .8, E = n === 'mamae' ? [V(dx + .23, -.02, pe ? 4.6 + dz : 3.3 + dz), V(dx + .02, pe ? -.36 : -.18, dz), 29] : [V(dx * .45, .12, pe ? 6.9 : 4.6), V(dx * .45, pe ? -.52 : -.34, 0), 31], b = V(p.x, 1.38 + s, p.z), a = pe ? Math.max(1, .5625 / cam.aspect) : 1; return { p: b.clone().add(E[0]), o: b.clone().add(E[1]), f: 2 * Math.atan(Math.tan(E[2] * Math.PI / 360) * a) * 180 / Math.PI }; }
  const L = { aberto: [V(.5, .25, 6.1), V(.15, -.42, 0), 31], americano: [V(.7, .05, 4.4), V(.1, -.25, 0), 29], medio: [V(-.35, .08, 3.15), V(0, .02, 0), 27], close: [V(.42, .10, 2.15), V(0, .17, 0), 25], seguir: [V(noel.rota.length && noel.rota.at(-1).p.x > p.x ? 1.3 : -1.1, .15, 5.0), V(0, -.35, 0), 32], presente: [V(.75, .1, 4.5), V(.62, -.42, .1), 30], renas: [V(1.0, .1, 5.2), V(.75, -.25, -.4), 32] }[n === 'aberto' && fora ? 'renas' : n];
  const b = V(p.x, 1.38 + s, p.z), largo = { presente: 1.1, renas: 1.1, seguir: .95, aberto: .9, americano: .75, medio: .66, close: .56 }[n] || .7, pe = Math.max(1, largo / cam.aspect); // celular em pé: abre o ângulo para caber na largura
  return { p: b.clone().add(L[0]), o: b.clone().add(L[1]), f: pe > 1 ? 2 * Math.atan(Math.tan(L[2] * Math.PI / 360) * pe) * 180 / Math.PI : L[2] };
}
function moveCamera(dt) {
  const a = alvoCamera(), c = camera; if (c.corte) { c.corte = false; c.pos.copy(a.p); c.olho.copy(a.o); c.fov = a.f; c.vp.set(0, 0, 0); c.vo.set(0, 0, 0); }
  const k = noel.andando ? 9 : 3.4, z = 2 * Math.sqrt(k); for (const [x, v, al] of [[c.pos, c.vp, a.p], [c.olho, c.vo, a.o]]) { const f = al.clone().sub(x).multiplyScalar(k).addScaledVector(v, -z); v.addScaledVector(f, dt); x.addScaledVector(v, dt); } c.vf += ((a.f - c.fov) * k - c.vf * z) * dt; c.fov += c.vf * dt;
  cam.position.copy(c.pos).add(V(ruido(t * .22, 20) * .05, ruido(t * .2, 21) * .03, 0)); cam.lookAt(c.olho.x + ruido(t * .25, 22) * .015, c.olho.y + ruido(t * .23, 23) * .012, c.olho.z);
  cam.fov = c.fov; const [W, H] = tela(), globos = document.body.classList.contains('opcoes'); largura += ((globos ? W < H * .8 ? -.42 : 0 : document.body.dataset.espelho === 'grande' ? .40 : 0) - largura) * (1 - Math.exp(-3 * dt)); /* celular em pé: o Noel sobe e os globos ficam embaixo */ if (Math.abs(largura) > .002) W < H * .8 ? cam.setViewOffset(W, H, 0, -H * largura * .4, W, H) : cam.setViewOffset(W, H, W * largura * .5, 0, W, H); else cam.clearViewOffset(); cam.updateProjectionMatrix();
  noel.alvo.copy(cam.position); if (document.body.dataset.espelho === 'grande') noel.alvo.x += 1.2;
}
function luzes(dt) { const p = noel.grupo.position, { foco, contra, ench } = amb.luzes; const f = 1 - Math.exp(-4 * dt); foco.target.position.lerp(V(p.x + .2, .9, p.z), f); foco.position.lerp(V(p.x - 2.6, 3.9 - (p.x < 5 ? .75 : 0), p.z + 4.3), f); contra.target.position.lerp(V(p.x, 1.3, p.z), f); contra.position.lerp(V(p.x + 2.1, 2.9, p.z - 1.7), f); ench.position.lerp(V(p.x + 1.9, 1.5, p.z + 2.6), f); }

// ---------- ações ----------
let lugar = 'centro'; const vitrola = new Vitrola(m => enviar(m)); $('#musica-parar').onclick = e => { e.currentTarget.blur(); reg('musica_botao_parar'); vitrola.parar(); };
setInterval(() => { if (vitrola.ativa && !voo?.ligado && document.body.dataset.estado === 'ouvindo' && !noel.andando && !noel.sentado) noel.gesticula('dancar', 4); }, 7000);
async function ir(d) {
  const L = LUGARES[d]; if (!L || (d === lugar && !noel.andando)) return; magia.guardar(); lugar = d; const p = noel.grupo.position, pts = [], faixa = 1.0;
  if (noel.sentado || Math.abs(p.z - faixa) > .5 && Math.abs(p.x - L.p[0]) > .9) pts.push([p.x + Math.sign(L.p[0] - p.x) * .25, faixa]); if (Math.abs(L.p[1] - faixa) > .5 && Math.abs(p.x - L.p[0]) > .9) pts.push([L.p[0] - Math.sign(L.p[0] - p.x) * .3, faixa]); pts.push(L.p);
  await noel.irPara(pts, L.g); if (lugar !== d) return;
  if (L.senta) await noel.sentar(); if (d === 'renas') { plano('aberto', 7); const c = V(8.0, 1.3, .2); noel.olhe(c, 3.2); noel.gesto = { qual: 'afagar', ini: noel.t, fim: noel.t + 5 }; }
  if (d === 'arvore') { noel.olhe(V(2.7, 1.8, -1.6), 2.5); noel.gesto = { qual: 'apontar', alvo: V(2.7, 1.6, -1.4), ini: noel.t, fim: noel.t + 2.6 }; }
}
async function presente(a) {
  while (noel.andando) await espera(.2); const p = noel.grupo.position, pos = p.x > 5 ? V(p.x + 1.15, 0, p.z + 1.0) : V(p.x + 1.2, 0, p.z + .3); const { k, busca } = escolhe(a.item, a.rotulo); reg('presente', { foto: busca, pedido: a.item, rotulo: a.rotulo, modelo: typeof k === 'string' ? k : k?.id || k?.arq || !!k });
  noel.gesto = { qual: 'magia', ini: noel.t, fim: noel.t + 2.3 }; noel.olhe(V(pos.x, .8, pos.z), 3.6); const o = noel.o.RightHand.getWorldPosition(V()); fa.solta(o.x, o.y, o.z, 40, .6);
  const l = $('#rotulo'); l.classList.remove('on'); const vez = presente.vez = (presente.vez || 0) + 1; magia.mostrar(k, pos, busca).then(() => { if (vez !== presente.vez || !magia.quer) return; clearTimeout(presente.f); presente.f = setTimeout(() => { magia.guardar(); l.classList.remove('on'); }, 14000); if (a.rotulo) { l.textContent = a.rotulo; l.classList.add('on'); } noel.gesto = { qual: 'apontar', alvo: V(pos.x, 1, pos.z), ini: noel.t, fim: noel.t + 2.4 }; }); clearTimeout(presente.f); presente.f = setTimeout(() => { magia.guardar(); l.classList.remove('on'); }, 28000);
}
// Passeio de trenó: durante o voo a oficina não é desenhada; o voo usa a mesma lente dela (suavização, grão, webcam na TV)
let preparo = null; const FALAS_VOO = 'assets/passeio/', som = u => fetch(u).then(x => { if (!x.ok) throw new Error('áudio ' + x.status); return x.arrayBuffer(); }).then(b => ctx.decodeAudioData(b));
function prepararVoo() {
  return preparo ||= (async () => {
    const i = performance.now(), m = await import('./passeio.js'), alvo = new T.WebGLRenderTarget(8, 8, { samples: 2 }), meio = new T.WebGLRenderTarget(8, 8, { depthBuffer: false }); alvo.texture.internalFormat = 'RGBA8'; alvo.isXRRenderTarget = true; alvo.texture.colorSpace = T.SRGBColorSpace; // sai já com a cor da tela
    const p = new m.Passeio(r, noel), falas = await fetch(FALAS_VOO + 'falas.json').then(x => x.json()), sons = {}; await Promise.all([p.carregar(), ...Object.keys(falas).map(async k => { sons[k] = await som(`${FALAS_VOO}${k}.wav`).catch(() => null); })]); p._rota(-22.9, -43.2);
    const v = { p, falas, sons, alvo, meio, placar: new m.Placar(), ligado: false, solta: false, tamanho() { const w = r.domElement.width, h = r.domElement.height; alvo.samples = NIVEIS[nivel][3]; alvo.setSize(w, h); meio.setSize(w, h); },
      desenha(dt) { r.setRenderTarget(alvo); const ac = r.autoClear; p.quadro(dt); r.autoClear = ac; if (!p.ativo) { r.setRenderTarget(null); return false; } let q = alvo; if (suave.enabled) { suave.renderToScreen = false; suave.render(r, meio, alvo, dt); q = meio; } const u = fim.uniforms; u.branco.value = Math.max(p.veu, u.branco.value * Math.exp(-2.2 * dt)); fim.renderToScreen = true; fim.render(r, null, q, dt); v.placar.desenha(r, p, r.domElement.width / r.domElement.height, dt); return true; } };
    voo = v; v.tamanho(); // compila e manda as pinturas para a placa antes, para não travar na decolagem
    const pai = noel.grupo.parent, compilaVoo = (c, k) => { r.setRenderTarget(alvo); const x = r.compileAsync(c, k); r.setRenderTarget(null); return x; }; p.cena.add(noel.grupo); const a = compilaVoo(p.cena, p.cam); pai.add(noel.grupo); await Promise.all([a, compilaVoo(p.cenaG, p.camG), compilaVoo(p.cenaM, p.camM)]);
    for (const c of [p.cena, p.cenaG, p.cenaM]) c.traverse(o => { for (const x of [o.material].flat()) if (x) for (const k of Object.values(x)) if (k?.isTexture && k.image && !vistas.has(k)) { vistas.add(k); r.initTexture(k); } }); await espera(.05);
    for (const [c, k] of [[p.cena, p.cam], [p.cenaG, p.camG], [p.cenaM, p.camM]]) { if (v.ligado) break; // desenha cada cenário uma vez, escondido: o primeiro desenho é o que trava
      const fora = [], some = [], com = c === p.cena, onde = noel.grupo.parent; if (com) c.add(noel.grupo); c.traverse(o => { if (o.frustumCulled) { o.frustumCulled = false; fora.push(o); } if (!o.visible) { o.visible = true; some.push(o); } }); r.setRenderTarget(alvo); r.render(c, k); r.setRenderTarget(null); fora.forEach(o => o.frustumCulled = true); some.forEach(o => o.visible = false); if (com) onde.add(noel.grupo); await espera(.05); }
    reg('passeio_pronto', { s: (performance.now() - i) / 1000 }); return v;
  })().catch(e => { preparo = null; voo = null; throw e; });
}
function falaVoo(buf, f) { // voz das etapas do voo, com a boca acompanhando
  if (!f) return; legenda(f.t); if (!buf) return; const s = tocaFila.s = ctx.createBufferSource(); s.buffer = buf; s.connect(saida); const t0 = ctx.currentTime + .02, lat = ctx.outputLatency || 0; s.start(t0); noel.estado = 'falando'; noel.falar(f.v || [], () => ctx.currentTime - t0 - lat); s.onended = () => { if (tocaFila.s === s) { noel.calar(); noel.estado = 'ocioso'; legenda(''); } };
}
async function passear(a) {
  let v, vivo, chegada; const saiu = () => !iniciado && !par.has('solo');
  try {
    vivo = setInterval(() => enviar({ tipo: 'passeio_vivo' }), 3000); [v, chegada] = await Promise.all([prepararVoo(), a.chegada ? som(a.chegada.audio).catch(() => null) : null]); if (saiu() || v.ligado) return;
    magia.guardar(); $('#rotulo').classList.remove('on'); if (document.body.dataset.espelho === 'grande') modoEspelho(false); dupla?.some(); lugar = 'renas'; v.ligado = true; document.body.classList.add('voando'); fim.uniforms.branco.value = 1; fa.solta(noel.grupo.position.x, 1.2, noel.grupo.position.z, 60, 1);
    await v.p.comecar({ nome: a.lugar, regiao: a.regiao, lat: a.lat, lon: a.lon, osm: a.osm }, f => { reg('passeio_etapa', f); if (f === 'casa') falaVoo(chegada, a.chegada); else if (f !== 'agenda') falaVoo(v.sons[f], v.falas[f]); });
    reg('passeio_acabou', { faltou: v.p.faltou });
  } catch (e) { reg('passeio_falhou', e); console.error('passeio', e); clearInterval(vivo); enviar({ tipo: 'passeio_fim', falhou: true }); return; }
  finally { clearInterval(vivo); if (v?.ligado) { v.ligado = false; document.body.classList.remove('voando'); fim.uniforms.branco.value = 1; const L = LUGARES[lugar]; noel.grupo.position.set(L.p[0], 0, L.p[1]); noel.grupo.rotation.y = L.g; noel.estado = 'ocioso'; legenda(''); camera.corte = true; plano('aberto', 6); } }
  if (!saiu()) enviar({ tipo: 'passeio_fim' });
}
// Mamãe Noel e palhaçadas: baixadas só quando alguém pede
let dupla = null, trazendo = null, gracaP = null; const pegaGraca = () => gracaP ||= import('./graca.js').then(m => window.palco.graca = m.ligarGraca(window.palco)).catch(e => { gracaP = null; throw e; });
const trazMamae = () => trazendo ||= Promise.all([import('./dupla.js'), pegaGraca()]).then(([m]) => m.chamarMamae(window.palco)).then(d => dupla = d).catch(e => { trazendo = null; throw e; });
async function chamaMamae(g) { if (dupla?.aqui) return dupla.chegou; const d = await Promise.race([trazMamae(), espera(75).then(() => { throw new Error('demorou'); })]); if (g !== geracao) return; if (document.body.dataset.espelho === 'grande') modoEspelho(false); return d.chegou = d.chega(); }
let esperandoEla = false; setInterval(() => { if (esperandoEla || dupla?.cena.ativa && !pausado) enviar({ tipo: 'cena_viva' }); }, 3000);
async function executar(a) { const i = performance.now(); reg('acao_inicio', a); try { const x = await agir(a); reg('acao_fim', { nome: a?.nome, s: (performance.now() - i) / 1000, noel: [noel.grupo.position.x, noel.grupo.position.z] }); return x; } catch (e) { reg('acao_falhou', { a, erro: e }); console.error('ação', a?.nome, e); } }
async function agir(a) {
  switch (a?.nome) {
    case 'ir': return ir(a.lugar);
    case 'gesto': return noel.andando && a.qual !== 'rir' ? undefined : noel.gesticula(a.qual, a.qual === 'comemorar' ? 2 : 2.6);
    case 'presente': return presente(a);
    case 'vestir': await modoEspelho(a.peca !== 'nenhuma'); return espelho?.vestir(a.peca, a.tom || a.cor);
    case 'espelho': return modoEspelho(!!a.ligado);
    case 'neve': amb.neveDentro.visible = !!a.ligado; espelho?.neve?.(!!a.ligado); return;
    case 'musica': return a.parar ? vitrola.parar() : void vitrola.tocar(a.busca);
    case 'passeio': return passear(a);
    case 'mamae': return a.prepara ? void trazMamae().catch(e => reg('mamae_falhou', e)) : undefined; // chegar e sair: tocaFila
    case 'cena': return a.faz === 'pausa' || a.faz === 'respiro' ? undefined : dupla?.cena.agir(a);
    case 'corpo': return (await pegaGraca()).corpo(a.jeito, a.seg);
    case 'cor': return (await pegaGraca()).cor(a.peca, a.tom);
    case 'efeito': { const G = await pegaGraca(); return a.qual === 'universo' || a.qual === 'galaxia' ? G.ceu(a.qual) : G[a.qual]?.(a.q); }
    case 'foto': return foto(a.grupo).finally(() => LOCAL && enviar({ tipo: 'foto_fim' }));
    case 'grupo': return a.pessoas ? enquadraGrupo(a.pessoas) : enquadraGrupo(0);
  }
}

// ---------- espelho ----------
let espelho = null, camPerm = false, criando;
// criado já na capa: os modelos de visão congelam a imagem por alguns segundos ao carregar
const criarEspelho = () => criando ||= (async () => { const m = await import('./camera.js'); espelho = new m.Espelho({ video: $('#webcam'), canvas: $('#espelho canvas'), aoAviso: a => { reg('camera_aviso', a); if (a.nivel === 'erro') aviso(a.texto); }, aoEvento: e => { enviar(e); if (e.tipo === 'presenca') document.body.classList.toggle('gente', e.pessoas > 0); } }); espelho.leve = FRACO; espelho.aoFormato = formatoCamera; return espelho; })();
const formatoCamera = () => { const v = $('#webcam'); if (!v.videoWidth) return; const f = v.videoWidth / v.videoHeight; document.body.style.setProperty('--camera', f.toFixed(4)); document.body.dataset.camera = f < 1.2 ? 'empe' : 'deitada'; };
let ligandoCam = null; const prepararEspelho = () => camPerm ? Promise.resolve() : ligandoCam ||= abreCamera().finally(() => ligandoCam = null);
async function abreCamera() {
  try { await criarEspelho(); await espelho.ligar(); camPerm = true; formatoCamera(); const f = $('#webcam').srcObject?.getVideoTracks()[0]; reg('camera_ligou', { nome: f?.label, ...f?.getSettings() }); espelho.prontos?.then(() => reg('camera_modelos', espelho.metricas().modelos)); document.body.dataset.espelho = 'pequeno'; } catch (e) { reg('camera_falhou', e); console.warn('espelho', e); aviso('Câmera indisponível. ' + (e.name === 'NotReadableError' ? 'Feche outro programa que a esteja usando.' : e.name === 'NotAllowedError' ? 'Permita o acesso à câmera.' : e.message || '')); }
}
async function modoEspelho(g) { if (!camPerm) { reg('espelho_sem_camera', g); return; } reg('espelho', g ? 'grande' : 'pequeno'); document.body.dataset.espelho = g ? 'grande' : 'pequeno'; }
// foto da roda: o espelho abre grande e dá zoom até caber todo mundo, com folga. Quem ainda não foi achado não pode ficar de fora: aí vale a imagem inteira
function enquadraGrupo(n) {
  clearInterval(enquadraGrupo.t); const quadroCam = $('#espelho'); delete quadroCam.dataset.grupo; enquadraGrupo.cabe = false; if (!espelho) return; const c = $('#espelho canvas'); document.body.classList.toggle('grupo', !!n);
  const poe = q => { espelho.corte = q; c.style.transform = q ? `scale(${1 / q.w}) translate(${-q.x * 100}%,${-q.y * 100}%)` : ''; c.style.clipPath = q ? `inset(${q.y * 100}% ${(1 - q.x - q.w) * 100}% ${(1 - q.y - q.h) * 100}% ${q.x * 100}% round .6vw)` : 'inset(0% 0% 0% 0% round .7vw)'; };
  if (!n || !camPerm) return poe(null); modoEspelho(true); espelho.abrirLente(); const olha = () => { const v0 = espelho.inteiros(); enquadraGrupo.cabe = v0 >= n; quadroCam.dataset.grupo = v0 >= n ? 'Todo mundo na foto!' : `Estou vendo ${v0} de ${n}. Juntem mais, um pouco para trás`; const q = espelho.grupo(n), v = espelho.corte; if (!q !== !v || q && Math.max(Math.abs(q.w - v.w), Math.abs(q.x - v.x), Math.abs(q.y - v.y)) > .05) poe(q); }; olha(); enquadraGrupo.t = setInterval(olha, 600);
}
async function foto(grupo) {
  if (!camPerm) return; if (grupo) { if (!document.body.classList.contains('grupo')) enquadraGrupo(grupo); for (let i = 0; i < 40 && !enquadraGrupo.cabe; i++) await espera(.2); reg('foto_grupo', { pessoas: grupo, coube: enquadraGrupo.cabe }); } // até 8 s para todo mundo entrar no quadro
  await modoEspelho(true); const c = $('#conta'); for (const n of ['3', '2', '1']) { c.textContent = n; c.className = 'on'; await espera(.85); c.className = ''; await espera(.1); } $('#flash').className = 'on'; setTimeout(() => $('#flash').className = '', 500);
  const b = await espelho.foto(); if (grupo) setTimeout(() => enquadraGrupo(0), 1500); const u = URL.createObjectURL(b), f = $('#foto'); f.querySelector('img').src = u; f.querySelector('a').href = u; f.querySelector('a').download = `natal-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.jpg`; f.classList.add('on'); setTimeout(() => f.classList.remove('on'), 12000);
}

// ---------- fala ----------
const ctx = new AudioContext(), saida = ctx.createGain(), mistura = ctx.createGain(), medidor = ctx.createAnalyser(); saida.connect(mistura); mistura.connect(ctx.destination); /* saida: só a voz; mistura: voz e música de fundo */ saida.connect(medidor); medidor.fftSize = 2048; const onda = new Float32Array(2048);
const volume = () => { medidor.getFloatTimeDomainData(onda); let m = 0; for (const x of onda) m = Math.max(m, Math.abs(x)); return m; }; ctx.onstatechange = () => reg('som_estado', ctx.state); const gravador = new Gravador(ctx, mistura, () => ({ falando: !!tocando || volume() > .004, musica: vitrola.ativa, atencao: performance.now() < vitrola.atencaoAte }), r.domElement), gravaPalco = !navigator.mediaDevices?.getDisplayMedia;
async function gravar() {
  try {
    if (gravador.ativo) { document.body.classList.remove('gravando'); const f = await gravador.parar(); aviso(f?.erro ? 'A gravação falhou. ' + f.erro.message : `Vídeo salvo em ${LONGE ? 'Downloads' : 'Vídeos › Papai Noel'} (${f.mb} MB).` + (f.micMax < .01 ? ' Atenção: não ouvi o seu microfone.' : '')); return; }
    await ctx.resume(); await gravador.comecar(); document.body.classList.add('gravando'); gravador.fim.then(() => document.body.classList.remove('gravando'));
  } catch (e) { document.body.classList.remove('gravando'); reg('gravacao_falhou', e); aviso('Não consegui gravar. ' + e.message); }
}
const botaoGravar = document.querySelector('#gravar'); if (!Gravador.pode) document.body.classList.add('sem-gravar'); if (gravaPalco) document.body.classList.add('grava-palco'); // celular: o navegador não deixa gravar a tela, então grava o desenho, com a webcam dentro
new MutationObserver(() => { botaoGravar.title = document.body.classList.contains('gravando') ? 'Parar e salvar' : 'Gravar'; botaoGravar.setAttribute('aria-label', botaoGravar.title); }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
botaoGravar.addEventListener('click', e => { e.stopPropagation(); botaoGravar.blur(); if (botaoGravar.disabled) return; botaoGravar.disabled = true; gravar().finally(() => botaoGravar.disabled = false); });
const fila = []; let tocando = null, geracao = 0;
// O Windows pode ter prendido o navegador a um cabo de áudio virtual. Aqui o palco escolhe a saída física pelo nome:
// a padrão do Windows (alto-falante ou TV), nunca um cabo. Não altera nenhuma configuração do Windows.
const VIRTUAL = /cable|vb-audio|voicemeeter|nvidia broadcast|virtual/i; let saidaAtual = '';
async function escolherSaida() {
  if (LONGE) { saidaAtual = 'padrão do aparelho'; return; } // no aparelho da pessoa, quem escolhe a saída é ela
  try {
    let ds = await navigator.mediaDevices.enumerateDevices(); if (!ds.some(d => d.kind === 'audiooutput' && d.label)) { (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach(x => x.stop()); ds = await navigator.mediaDevices.enumerateDevices(); }
    const s = ds.filter(d => d.kind === 'audiooutput'), pad = s.find(d => d.deviceId === 'default'), fis = s.filter(d => !['default', 'communications'].includes(d.deviceId) && !VIRTUAL.test(d.label));
    const e = fis.find(d => pad?.label.endsWith(d.label)) || fis[0]; if (!e) { aviso('Nenhuma caixa de som encontrada.'); return; } if (e.deviceId !== ctx.sinkId) await ctx.setSinkId(e.deviceId); saidaAtual = e.label; reg('som_saida', { usando: e.label, padrao_windows: pad?.label, todas: s.map(d => d.label), estado: ctx.state });
  } catch (e) { console.error('saída de som', e); aviso('Não consegui escolher a caixa de som. ' + e.message); }
}
navigator.mediaDevices?.addEventListener('devicechange', () => { if (iniciado) escolherSaida(); });
async function tocaFila() {
  if (tocando) return; const g = geracao; while (fila.length && g === geracao) {
    const m = tocando = fila.shift(); let buf = null; const ini = performance.now(); try { buf = await m.buf; } catch (e) { reg('fala_sem_audio', { id: m.id, erro: e }); console.error(e); } const esperou = performance.now() - ini; if (g !== geracao) break;
    const acoes = m.acoes || [], cenica = acoes.find(a => a.nome === 'mamae' && a.vem), ela = m.quem === 'mamae', tempo = f => acoes.reduce((s, a) => s + (a.nome === 'cena' && a.faz === f ? a.seg : 0), 0);
    if (cenica) { // ela entra em cena; a fala dela (ou a ceninha) espera ela chegar
      const p = chamaMamae(g); p.catch(() => { }); if (ela || acoes.some(a => a.nome === 'cena')) {
        esperandoEla = true; try { await p; } catch (e) { reg('mamae_falhou', e); if (g === geracao) { calar(); enviar({ tipo: 'mamae_falhou' }); } return; } finally { esperandoEla = false; } if (g !== geracao) break; }
    } else if (dupla?.aqui) dupla.sai(); // o assunto mudou
    let feito = false; if (tempo('pausa')) { for (const a of acoes) executar(a); feito = true; legenda(''); if (noel.estado === 'falando') noel.estado = 'ouvindo'; await espera(tempo('pausa')); if (g !== geracao) break; } // primeiro acontece, depois ele comenta
    const quem = ela ? dupla.m : noel; estado('falando'); if (ela) { noel.estado = 'ouvindo'; quem.estado = 'falando'; dupla.falou(m.dur || 3); }
    quem.humor = m.emocao || 'alegre'; legenda(m.texto); if (!feito) for (const a of acoes) if (ela && a.nome === 'gesto') quem.gesticula(a.qual, 2.6); else executar(a); if (m.emocao === 'riso') quem.rir(Math.min(3, m.dur || 2.5)); enviar({ tipo: 'fala_inicio', id: m.id });
    if (buf) { const s = tocaFila.s = ctx.createBufferSource(); s.buffer = buf; if (ela) { const v = ctx.createGain(); v.gain.value = .64; s.connect(v).connect(saida); } else s.connect(saida); /* a voz dela é gravada mais alta */ const t0 = ctx.currentTime + .02; const lat = ctx.outputLatency || 0; s.start(t0); quem.falar(m.visemas || [], () => ctx.currentTime - t0 - lat); let pico = 0, leituras = 0, cedo = performance.now(); const olho = setInterval(() => { leituras++; pico = Math.max(pico, volume()); }, 60); reg('fala_tocando', { id: m.id, texto: m.texto, dur: buf.duration, esperou_audio_ms: esperou, na_fila_ms: cedo - (m.chegou || cedo), atraso_saida_ms: lat * 1000, som: ctx.state, saida: saidaAtual });
      const fimok = await Promise.race([new Promise(f => s.onended = () => f(true)), espera(buf.duration + 1).then(() => false)]); clearInterval(olho); reg('fala_tocou', { id: m.id, tocou_s: (performance.now() - cedo) / 1000, dur: buf.duration, volume_max: pico, terminou: fimok, cortada: g !== geracao }); if (leituras > 10 && pico < .01 && g === geracao) reg('PROBLEMA', { oque: 'a fala tocou sem volume', id: m.id, som: ctx.state }); }
    if (g !== geracao) break; quem.calar(); if (ela) quem.estado = 'ocioso'; if (cenica?.sai) dupla.sai(); if (tempo('respiro')) { await espera(tempo('respiro')); if (g !== geracao) break; } setTimeout(() => enviar({ tipo: 'fala_fim', id: m.id }), paraTV?.atraso || 0);
  } if (g === geracao) { tocando = null; if (document.body.dataset.estado === 'falando') estado('ouvindo'); }
}
function calar() { geracao++; fila.length = 0; try { tocaFila.s?.stop(); } catch { } tocando = null; noel.calar(); if (dupla) { if (dupla.cena.ativa) amb.neveDentro.visible = false; dupla.cena.fim(); dupla.m.calar(); dupla.m.estado = 'ocioso'; } }
let sumir; function legenda(x) { const l = $('#legenda'); l.textContent = x || ''; l.classList.toggle('on', !!x); clearTimeout(sumir); sumir = setTimeout(() => l.classList.remove('on'), 9000); }
let sumirA; function aviso(x) { const a = $('#aviso'); a.textContent = x; a.classList.add('on'); clearTimeout(sumirA); sumirA = setTimeout(() => a.classList.remove('on'), 9000); }
function estado(e) { const m = { carregando: 'ocioso', pausado: 'ocioso', erro: 'ocioso' }; if (tocando && e !== 'falando' && e !== 'pausado') return; if (document.body.dataset.estado !== e) reg('estado_na_tela', e); if (voo?.ligado && e !== 'falando' && e !== 'pausado') e = 'ocioso'; noel.estado = m[e] || e; document.body.dataset.estado = e; $('#estado span').textContent = { ouvindo: 'Pode falar, estou ouvindo', pensando: 'Hmm, deixa eu ver…', falando: '', carregando: 'Acendendo a lareira…', pausado: 'Conversa pausada', erro: '', ocioso: '' }[e] || ''; if (e === 'ouvindo' && t > camera.ate - 3) camera.ate = t + .5; }

// ---------- motor ----------
const LONGE = 'servidor' in document.documentElement.dataset; // modo servidor: a pessoa acessa de outro aparelho
const LOCAL = 'local' in document.documentElement.dataset; // site sem servidor de conversa: o motor roda no próprio navegador
const recepcao = LOCAL ? new Recepcao(m => paraTV.receber(m)?.catch(e => reg('tv_falhou', e))) : null;
let somTV; const paraTV = LONGE ? new ParaTV({ canvas: r.domElement, tipo: par.get('video'), som: () => (somTV ||= ctx.createMediaStreamDestination()).stream.getAudioTracks()[0], sinal: m => recepcao ? recepcao.manda(m) : enviar({ tipo: 'rtc', ...m }), chegou: m => vitrola.daTV(m), mudou: l => {
  const tocava = vitrola.ativa; if (tocava) vitrola.parar(); naTv = l; reg('na_tv', l); document.body.classList.toggle('na-tv', l); if (l) $('#d-tv').close(); vitrola.longe = l ? m => paraTV.diz(m) : null;
  mistura.disconnect(l ? ctx.destination : somTV); mistura.connect(l ? somTV : ctx.destination); mudaNivel(nivel); // a voz sai em um lugar só; a nitidez começa no que o aparelho já aguenta e sobe sozinha
} }) : null; if (paraTV) setInterval(async () => { if (naTv) reg('tv_envio', await paraTV.medida().catch(() => null)); }, 5000);
const microfone = LOCAL ? new Escuta() : LONGE ? new Microfone(b => { if (iniciado && !pausado && ws?.readyState === 1 && ws.bufferedAmount < 65536) ws.send(b); }, m => enviar(m)) : null;
let ws; function enviar(m) { if (ws?.readyState !== 1) return false; ws.send(JSON.stringify(m)); return true; }
ligarRegistro(enviar);
function receber(m) {
  if (pausado && (m.tipo === 'fala' || m.tipo === 'estado')) return; // atrasados de antes da pausa
  if (m.tipo === 'estado') { estado(m.valor); if (m.texto) aviso(m.texto); } else if (m.tipo === 'ouvido') { const o = $('#ouvido'); o.textContent = '“' + m.texto + '”'; o.classList.add('on'); clearTimeout(receber.o); receber.o = setTimeout(() => o.classList.remove('on'), 6000); }
  else if (m.tipo === 'rtc') { paraTV?.receber(m)?.catch(e => reg('tv_falhou', e)); }
  else if (m.tipo === 'atencao') vitrola.atencao();
  else if (m.tipo === 'calar') calar(); // apertou um botão no meio da fala dele
  else if (m.tipo === 'passeio_prepara') prepararVoo().catch(e => reg('passeio_falhou', e));
  else if (m.tipo === 'fala') { m.chegou = performance.now(); m.buf = m.audio ? fetch(m.audio).then(x => { if (!x.ok) throw new Error('áudio ' + x.status); return x.arrayBuffer(); }).then(b => ctx.decodeAudioData(b)) : espera(m.dur || 2).then(() => null); m.buf.catch(() => { }); fila.push(m); tocaFila(); } else if (m.tipo === 'nivel') document.body.style.setProperty('--nivel', m.valor);
}
async function ligar() { if (par.has('solo') || 'breve' in document.documentElement.dataset) return; try { ws = LOCAL ? new MotorLocal(microfone) : new WebSocket(await ligacao()); } catch (e) { reg('motor_longe', e); aviso('O Papai Noel já vem. Estou chamando de novo.'); return void setTimeout(ligar, 4000); } ws.onmessage = e => receber(JSON.parse(e.data)); ws.onopen = () => { if (microfone?.ok || microfone?.erro) microfone.contar(); if (iniciado && saidaAtual) enviar({ tipo: 'iniciar' }); }; ws.onclose = e => { reg('motor_desconectou', { codigo: e.code }); if (e.code === 4401) return location.reload(); if (e.code === 4409) return aviso('O Papai Noel foi aberto em outra aba.'); if (e.code === 4503) aviso('A oficina está cheia agora. Já já abre uma vaga.'); setTimeout(ligar, e.code === 4503 ? 8000 : 1500); }; }
const trilha = LOCAL ? new Trilha(ctx, mistura, () => ({ ativa: iniciado && !pausado && !document.hidden, calada: vitrola.ativa, falando: !!tocando || volume() > .004, ouvindo: document.body.dataset.estado === 'ouvindo' })) : null;
let iniciado = false; async function iniciar() { if (iniciado) return; iniciado = true; trilha?.ligar(); reg('entrou_na_oficina'); if (!par.has('janela') && !par.has('solo') && innerHeight < screen.height - 2) document.documentElement.requestFullscreen({ navigationUI: 'hide' }).catch(e => reg('sem_tela_cheia', e)); document.body.classList.add('ativo'); ctx.resume(); plano('medio', 6); acordado(); if (microfone && !await microfone.ligar()) aviso(microfone.erro + '. Sem ele o Papai Noel não ouve você.'); await escolherSaida(); enviar({ tipo: 'iniciar' }); if (!par.has('semcamera')) prepararEspelho(); }
async function acordado() { try { if (LONGE && !document.hidden) await navigator.wakeLock?.request('screen'); } catch { /* o celular pode apagar a tela sozinho */ } } document.addEventListener('visibilitychange', () => { if (iniciado) acordado(); });
let pausado = false; function pausar(sim) { // responde na hora, sem esperar o motor
  if (!iniciado || sim === pausado) return; pausado = sim; reg(sim ? 'pausou' : 'continuou'); $('[data-tecla=p]').textContent = sim ? 'Continuar' : 'Pausar'; document.body.classList.toggle('pausado', sim);
  if (voo?.ligado) { sim ? ctx.suspend() : ctx.resume(); estado(sim ? 'pausado' : 'ocioso'); vitrola.pausar(sim); return; } // o voo congela no ar e segue de onde parou
  if (sim) { calar(); legenda(''); estado('pausado'); } else estado('ouvindo'); vitrola.pausar(sim); enviar({ tipo: sim ? 'pausar' : 'iniciar' });
}
let saindo = false; async function voltarAoMenu() { // salva o que estiver gravando e deixa tudo como na abertura
  if (!iniciado || saindo) return; saindo = true; reg('voltou_ao_menu');
  try {
    if (voo?.ligado) { iniciado = false; ctx.resume(); voo.p.parar(); await espera(0); } calar(); pausado = false; $('[data-tecla=p]').textContent = 'Pausar'; document.body.classList.remove('pausado'); enquadraGrupo(0); enviar({ tipo: 'sair' }); vitrola.parar(); if (gravador.ativo) await gravar();
    iniciado = false; document.body.classList.remove('ativo', 'gente'); delete document.body.dataset.espelho; legenda(''); $('#ouvido').classList.remove('on'); $('#foto').classList.remove('on'); $('#rotulo').classList.remove('on');
    espelho?.vestir('nenhuma'); espelho?.neve?.(false); amb.neveDentro.visible = false; if (camPerm) { camPerm = false; espelho.desligar(); } magia.guardar(); dupla?.some(); window.palco.graca?.zera(); estado('ocioso'); ir('centro'); plano('medio', 6);
  } finally { saindo = false; }
}
$('#menu').onclick = e => { e.currentTarget.blur(); voltarAoMenu(); };
const entrada = new Entrada(iniciar, microfone), dispensaCam = () => { if (!iniciado && !entrada.aberta && camPerm) { camPerm = false; espelho.desligar(); delete document.body.dataset.espelho; } }, chegar = () => { if (iniciado || entrada.aberta) return; LOCAL || par.has('solo') || par.has('direto') ? iniciar() : entrada.abrir(); };
// botões sempre inteiros: sobe o que a barra do navegador ou do celular estiver cobrindo embaixo
{ const v = window.visualViewport, mede = () => { if (!v) return; const falta = v.scale < 1.02 ? Math.max(0, innerHeight - v.height - v.offsetTop) : 0; document.documentElement.style.setProperty('--sobra', Math.min(160, falta) + 'px'); };
  let espera_ = 0; const muda = () => { mede(); clearTimeout(espera_); espera_ = setTimeout(() => { const q = k => { const b = $(k)?.getBoundingClientRect(); return b?.width ? [b.left, b.top, b.right, b.bottom].map(Math.round) : null; }; reg('enquadre', { janela: [innerWidth, innerHeight], visivel: v && [v.width, v.height, v.offsetLeft, v.offsetTop, v.scale].map(x => +x.toFixed(2)), monitor: [screen.width, screen.height], cheia: !!document.fullscreenElement, gravar: q('#gravar'), menu: q('#menu'), tv: q('#tv') }); }, 900); };
  v?.addEventListener('resize', muda); v?.addEventListener('scroll', mede); addEventListener('fullscreenchange', muda); new MutationObserver(() => { if (document.body.classList.contains('ativo') !== muda.on) { muda.on = !muda.on; muda(); } }).observe(document.body, { attributes: true, attributeFilter: ['class'] }); muda(); }
// a webcam liga já na janela de entrada, para não pesar na hora de conversar; quem desiste de entrar fica com ela desligada
entrada.aoAbrir = () => { if (!par.has('semcamera')) prepararEspelho().then(dispensaCam); }; entrada.aoFechar = () => setTimeout(dispensaCam);
$('#comecar').onclick = chegar; if (LONGE) botaoTv(recepcao && (() => recepcao.codigo())); $('#na-tv-parar').onclick = () => vitrola.parar();
addEventListener('keydown', e => { if (entrada.aberta) return; if (e.key === 'Enter' && !iniciado) chegar(); else if (e.key === 'F11') return; else if (e.key.toLowerCase() === 'p' && !e.repeat) pausar(!pausado); else if (e.key.toLowerCase() === 'r') voltarAoMenu(); else if (e.key.toLowerCase() === 'g' && !e.repeat) gravar(); else if (e.key.toLowerCase() === 'm') voltarAoMenu(); else if (e.key.toLowerCase() === 'e') modoEspelho(document.body.dataset.espelho !== 'grande'); });
let mouse; addEventListener('mousemove', () => { document.body.classList.add('mouse'); clearTimeout(mouse); mouse = setTimeout(() => document.body.classList.remove('mouse'), 2500); });
document.querySelectorAll('[data-tecla]').forEach(b => b.onclick = () => dispatchEvent(new KeyboardEvent('keydown', { key: b.dataset.tecla })));

// ---------- prévia sem motor (?solo): botões para comandar as ações ----------
if (par.has('solo') && !par.has('teste')) {
  const d = document.createElement('div'); d.id = 'previa'; d.innerHTML = '<b>Prévia sem voz</b>'; document.body.append(d);
  const A = { 'Ver as renas': { nome: 'ir', lugar: 'renas' }, 'Voltar ao centro': { nome: 'ir', lugar: 'centro' }, 'Sentar': { nome: 'ir', lugar: 'poltrona' }, 'Bancada': { nome: 'ir', lugar: 'bancada' }, 'Televisão': { nome: 'presente', item: 'televisao', rotulo: 'Televisão' }, 'Filhote': { nome: 'presente', item: 'cachorrinho', rotulo: 'Um filhote' }, 'Acenar': { nome: 'gesto', qual: 'acenar' }, 'Rir': { nome: 'gesto', qual: 'rir' }, 'Dançar': { nome: 'gesto', qual: 'dancar' }, 'Gorro': { nome: 'vestir', peca: 'gorro', cor: 'vermelho' }, 'Luvas': { nome: 'vestir', peca: 'luvas' }, 'Chifres': { nome: 'vestir', peca: 'chifres' }, 'Nariz': { nome: 'vestir', peca: 'nariz' }, 'Barba': { nome: 'vestir', peca: 'barba' }, 'Tirar tudo': { nome: 'vestir', peca: 'nenhuma' }, 'Foto': { nome: 'foto' } };
  for (const [n, a] of Object.entries(A)) { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { executar(a); b.blur(); }; d.append(b); }
}

// ---------- laço ----------
const custo = []; let segundos = 0, pior = 0, engasgos = 0; const situacao = () => ({ voo: voo?.ligado ? voo.p.fase : undefined, estado: noel.estado, lugar, andando: noel.andando, espelho: document.body.dataset.espelho, presente: magia.g.visible });
let t = 0, ant = performance.now(), quadros = [], ajuste = 0, lento = 0, par_ = 0; const medidas = { fps: 0, ms: 0 };
// na TV a webcam vai dentro da imagem, com a mesma moldura. O espelho é desenhado aqui mesmo: a imagem dele só vale até o fim desta tarefa
let camTex = null; const areaCam = new T.Vector4(), corteTv = new T.Vector4();
function webcamNaTv(dt) {
  const u = fim.uniforms, c = $('#espelho canvas'), modo = document.body.dataset.espelho, dentro = naTv || gravaPalco && gravador.ativo, tem = dentro && camPerm && modo && espelho?.cena?.desenhar();
  u.mostra.value = tem ? Math.min(1, u.mostra.value + dt * 3) : 0; if (!tem) { if (!dentro && camTex) { camTex.dispose(); camTex = u.cam2.value = null; } return; }
  const g = modo === 'grande', f = c.width / c.height, [W, H] = tela(), k = H / W; let h = g ? .62 : .3, w = h * f * k; if (w > (g ? .4 : .2)) { w = g ? .4 : .2; h = w / f / k; }
  areaCam.set(1 - .025 - w, 1 - .045 - h, w, h); if (!naTv) { const q = c.getBoundingClientRect(); areaCam.set(q.left / W, 1 - q.bottom / H, q.width / W, q.height / H); u.mostra.value = 1; } // gravando: no mesmo lugar da tela
  u.area.value.w ? u.area.value.lerp(areaCam, 1 - Math.exp(-6 * dt)) : u.area.value.copy(areaCam); u.borda.value.set(.0045, .0045 / k);
  if (!camTex || camTex.userData.w !== c.width || camTex.userData.h !== c.height) { camTex?.dispose(); camTex = new T.CanvasTexture(c); camTex.generateMipmaps = false; camTex.minFilter = T.LinearFilter; camTex.userData = { w: c.width, h: c.height }; u.cam2.value = camTex; }
  const z = espelho.corte; u.corte.value.lerp(corteTv.set(z ? z.x : 0, z ? 1 - z.y - z.h : 0, z ? z.w : 1, z ? z.h : 1), 1 - Math.exp(-5 * dt)); camTex.needsUpdate = true;
}
function quadro(agora) {
  if (agora - ant < (naTv || calmo ? 30 : 14.5)) return; // trava em ~60 qps e deixa folga para a câmera; o vídeo da TV tem 30
  const bruto = (agora - ant) / 1000, justo = naTv || calmo ? Math.max(.0167, bruto - .0167) : bruto, c0 = performance.now(); ant = agora; const dt = Math.min(bruto, .05), voa = voo?.ligado; if (voa) { t += dt; fim.uniforms.t.value = t % 10; fim.uniforms.preto.value *= Math.exp(-1.6 * dt); } else passo(dt); const c1 = performance.now(); r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = ++par_ % NIVEIS[nivel][4] === 0; // sombra só de vez em quando
  webcamNaTv(dt); if (!voa) comp.render(dt); else if (!pausado) voo.desenha(dt); const c2 = performance.now(); custo.push([c1 - c0, c2 - c1]); segundos += bruto; pior = Math.max(pior, bruto); if (bruto > .12) { engasgos++; if (engasgos <= 8) reg('engasgo', { ms: bruto * 1000, ultimo_quadro_ms: c2 - c0, ...situacao() }); }
  if (segundos >= 5) { const med = k => custo.map(x => x[k]).sort((a, b) => a - b)[custo.length >> 1]; reg('fluidez', { qps: custo.length / segundos, pior_ms: pior * 1000, engasgos, conta_ms: med(0), desenho_cpu_ms: med(1), nitidez_pct: 100 * escala / cheia(), memoria_mb: performance.memory?.usedJSHeapSize / 1048576, ...situacao() }); if (camPerm && espelho) { const c = espelho.metricas(); delete c.modelos; reg('camera_uso', c); } custo.length = 0; segundos = pior = engasgos = 0; }
  if (!par.has('teste') && !par.has('escala') && !par.has('nivel') && !(gravaPalco && gravador.ativo)) vigia(justo, bruto); // o vídeo não aceita trocar de tamanho no meio
  quadros.push(justo); if (quadros.length >= 90) { const m = quadros.slice().sort((a, b) => a - b); medidas.fps = +(quadros.length / quadros.reduce((a, b) => a + b)).toFixed(1); medidas.ms = +(m[45] * 1000).toFixed(1); medidas.p95 = +(m[85] * 1000).toFixed(1); medidas.escala = escala; quadros = []; if (!nivel && !par.has('teste') && !par.has('escala') && !(gravaPalco && gravador.ativo)) { // só cede nitidez se a lentidão durar, e nunca abaixo do piso
    const c = cheia(); lento = medidas.fps < 38 ? lento + 1 : 0; if (lento >= 3 && escala > c * PISO) { escala = Math.max(c * PISO, escala * .93); tamanho(); lento = ajuste = 0; } else if (medidas.fps > 55 && escala < c && ++ajuste > 3) { escala = Math.min(c, escala * 1.06); tamanho(); ajuste = 0; } } }
}
// a cada ~1,5 s olha a fluidez. Toda troca de qualidade é um teste: baixar só fica se acelerar de verdade; subir só fica se não pesar.
// Assim o aparelho não perde nitidez à toa quando o que segura é outra coisa (câmera, reconhecimento, carga).
// aparelho fraco que não segura 60: fica em 30 firmes, que esquenta menos, antes de perder nitidez
let jan = [], cru = 0, fraco = 0, folga = 0, calmo = false, prova = null, pausaDesce = 0, pausaSobe = 20, esperaDesce = 40, esperaSobe = 40;
function vigia(b, real = b) {
  if (real > 1) { jan = []; cru = 0; return; } // aba escondida ou carregando
  jan.push(b); cru += real; const s = jan.reduce((x, y) => x + y); if (s < 1.5 || jan.length < 8) return;
  const f = 1 / jan.sort((x, y) => x - y)[jan.length >> 1], q = jan.length / cru; jan = []; cru = 0; pausaDesce--; pausaSobe--;
  if (prova) {
    if (prova.pula-- > 0) return; prova.q.push(q); if (prova.q.length < 3) return;
    const depois = prova.q.sort((x, y) => x - y)[1], desceu = nivel > prova.de, fica = depois >= prova.antes * (desceu ? 1.12 : .9);
    reg('nivel_prova', { de: prova.de, para: nivel, antes: prova.antes, depois, fica });
    if (!fica) { mudaNivel(prova.de); if (desceu) { pausaDesce = esperaDesce; esperaDesce = Math.min(640, esperaDesce * 2); } else { pausaSobe = esperaSobe; esperaSobe = Math.min(640, esperaSobe * 2); } } else if (desceu) pausaSobe = esperaSobe; else pausaDesce = 4;
    prova = null; fraco = folga = 0; return;
  }
  if (FRACO && !calmo && !naTv && f < 50 && (f < 38 || ++fraco >= 2)) { calmo = true; fraco = folga = 0; reg('trinta', { fps: f, nivel }); return; }
  fraco = f < 38 ? fraco + 1 : f < 50 && FRACO && !calmo ? fraco : 0; folga = f > 56 ? folga + 1 : 0;
  let n = nivel; if (pausaDesce <= 0 && (f < 28 || fraco >= 2)) n = Math.min(NIVEIS.length - 1, nivel + (f < 14 ? 2 : 1)); if (n === nivel && nivel > TOPO && pausaSobe <= 0 && (folga >= 4 || pausaDesce > 0 || nivel === NIVEIS.length - 1)) n = nivel - 1;
  if (n === nivel) return; prova = { de: nivel, antes: q, pula: 1, q: [] }; reg('nivel', { de: nivel, para: n, fps: q }); mudaNivel(n);
}
function passo(dt) { t += dt; for (const f of amb.tempo) f(t); noel.update(dt); magia.update(dt, t); fa.update(dt); moveCamera(dt); luzes(dt); fim.uniforms.t.value = t % 10; fim.uniforms.preto.value *= Math.exp(-1.6 * dt); fim.uniforms.branco.value *= Math.exp(-2.2 * dt); for (const p of amb.pontos) p.material.uniforms.alt.value = tela()[1] * escala; }
mudaNivel(par.has('nivel') ? +par.get('nivel') : TOPO);
for (let i = 0; i < 20; i++) passo(.05); await compila(cena); sobeTexturas(cena);
{ const fora = []; cena.traverse(o => { if (o.frustumCulled) { o.frustumCulled = false; fora.push(o); } }); comp.render(.016); fora.forEach(o => o.frustumCulled = true); } // desenha tudo uma vez atrás da capa: sem tranco ao andar
if (!par.has('semcamera') && !par.has('parado')) { const i = performance.now(), pronta = Promise.race([criarEspelho().then(e => e.aquecer()), espera(20)]).catch(e => reg('camera_falhou', e)).then(() => reg('camera_aquecida', { s: (performance.now() - i) / 1000 })); if (!FRACO) await pronta; }
carga(1); document.body.classList.add('pronto');
{ const g = r.getContext(), x = g.getExtension('WEBGL_debug_renderer_info'); r.domElement.addEventListener('webglcontextlost', () => reg('PROBLEMA', { oque: 'a placa de vídeo reiniciou' })); r.domElement.addEventListener('webglcontextrestored', () => reg('placa_voltou')); reg('tela_pronta', { nivel, carregou_s: performance.now() / 1000, placa: x && g.getParameter(x.UNMASKED_RENDERER_WEBGL), janela: [innerWidth, innerHeight], escala_windows: devicePixelRatio, desenho: [r.domElement.width, r.domElement.height], navegador: navigator.userAgent.match(/Chrome\/[\d.]+/)?.[0], nucleos: navigator.hardwareConcurrency }); }
ligar(); if (!par.has('parado')) r.setAnimationLoop(quadro);
window.palco = { get dupla() { return dupla; }, get lugar() { return lugar; }, tempo: amb.tempo, luzes: amb.luzes, enviar, ctx, mistura, paraTV, trilha, get voo() { return voo; }, prepararVoo, get naTv() { return naTv; }, get nivel() { return nivel; }, mudaNivel, pausar, voltarAoMenu, vitrola, gravar, gravador, get saida() { return saidaAtual + ' | ' + ctx.state; }, noel, executar, receber, estado, plano, passo, cena, cam, camera, magia, medidas, ir, desenha: () => comp.render(.016), avanca: (s, fps = 30) => { for (let i = 0; i < s * fps; i++) passo(1 / fps); comp.render(.016); }, vivo: async s => { const f = performance.now() + s * 1000; let u = performance.now(); while (performance.now() < f) { await espera(.03); const n = performance.now(); passo(Math.min(.05, (n - u) / 1000)); u = n; } comp.render(.016); }, info: () => ({ ...r.info.render, ...r.info.memory }) }; window.info = { ok: 1 };
