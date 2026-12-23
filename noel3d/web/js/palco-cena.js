// Cenário: oficina (dentro) e pátio das renas (fora), num único set contínuo. Unidade: metros.
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { ruido } from './noel.js';
import { lerMalhas, usarMalhas, ligarMalhas } from './malhas.js';

export const carregador = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const TX = new T.TextureLoader();
export const LUGARES = {
  centro: { p: [.15, 1.0], g: 0 }, poltrona: { p: [-1.0, .02], g: .12, senta: true }, lareira: { p: [-2.15, -1.0], g: .35 },
  arvore: { p: [1.45, -.75], g: -.15 }, bancada: { p: [-3.75, -.1], g: .3 }, renas: { p: [7.15, .55], g: .3 },
};
const rnd = (a, b) => a + Math.random() * (b - a);

const cacheTex = {};
function tex(n, escala) {
  const ler = (s, cor) => { const c = cacheTex[n + s] ||= TX.load(`assets/tex/${n}_${s}.jpg`); const t = c.clone(); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; if (cor) t.colorSpace = T.SRGBColorSpace; return t; };
  return { map: ler('cor', 1), normalMap: ler('nor'), roughnessMap: ler('rug') };
}
const material = (n, o = {}) => new T.MeshStandardMaterial({ ...tex(n), ...o });

// caixa com UV em metros (textura não estica)
function caixa(w, h, d, mat, x, y, z, esc = 1, gira = false) {
  const g = new T.BoxGeometry(w, h, d), u = g.attributes.uv, dim = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]]; const ox = Math.random(), oy = Math.random();
  for (let f = 0; f < 6; f++) for (let i = 0; i < 4; i++) { const k = f * 4 + i; let a = u.getX(k) * dim[f][0] / esc + ox, b = u.getY(k) * dim[f][1] / esc + oy; gira ? u.setXY(k, b, a) : u.setXY(k, a, b); }
  const m = new T.Mesh(g, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}

// Vidro com a mesma conta do three.js, mas sem "transmission": com ela a cena inteira é desenhada outra vez a cada quadro.
// O fundo passa direto pelo vidro (sem refração), pintado pela cor dele e pela mesma máscara.
function vidroLeve(m, M) {
  const mapa = M.transmissionMap, k = M.transmission; M.transmission = 0; M.transmissionMap = null;
  M.transparent = true; M.depthWrite = false; M.blending = T.CustomBlending; M.blendSrc = T.OneFactor; M.blendDst = T.OneMinusSrcAlphaFactor;
  m.renderOrder = -1;                                  // antes das luzinhas, como era
  M.onBeforeCompile = s => {
    s.uniforms.vidroT = { value: mapa }; s.uniforms.vidroK = { value: k };
    s.fragmentShader = 'uniform sampler2D vidroT; uniform float vidroK;\n' + s.fragmentShader.replace('#include <transmission_fragment>',
      `float vT = vidroK${mapa ? ' * texture2D(vidroT, vMapUv).r' : ''}; totalDiffuse *= 1. - vT; diffuseColor.a = 1. - vT * dot(diffuseColor.rgb, vec3(.3333));`);
  };
  M.customProgramCacheKey = () => 'vidroLeve';
}

// todo modelo entra por aqui: carrega junto as versões leves da malha
const unicos = new Map(); // modelos que aparecem mais de uma vez: um só na memória, cada uso ganha a sua cópia leve
export async function modelo(url, unico) {
  if (unico) { if (!unicos.has(url)) { const p = modelo(url); unicos.set(url, p); p.catch(() => unicos.delete(url)); } const q = await unicos.get(url), scene = q.scene.clone(); ligarMalhas(scene); return { scene, animations: q.animations }; }
  const [q, x] = await Promise.all([carregador.loadAsync(url), lerMalhas(url)]); usarMalhas(q, x); return q;
}

export async function peca(url, o = {}) {
  const g = (await modelo(url, o.unico)).scene; g.traverse(m => {
    if (!m.isMesh) return; m.castShadow = o.sombra !== false; m.receiveShadow = true; const M = m.material; M.envMapIntensity = .8;
    if (M.transmission) vidroLeve(m, M);
    if (o.rico) M.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n{vec3 c=diffuseColor.rgb;float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,1.45);diffuseColor.rgb=max(c,0.)*mix(.45,1.,l);}'); };
    if (o.estofado) M.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n{float l=dot(diffuseColor.rgb,vec3(.333));diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.1,.8,.6),vec3(.34,.022,.026)*l*1.7,smoothstep(.12,.3,l));}'); };
  });
  if (o.p) g.position.set(...o.p); if (o.g) g.rotation.y = o.g; if (o.e) g.scale.setScalar(o.e); return g;
}

// ---------- efeitos ----------
const RUIDO = `float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n2(p);p=p*2.03+7.1;a*=.5;}return s;}`;
function fogo(w, h) {
  return new T.Mesh(new T.PlaneGeometry(w, h), new T.ShaderMaterial({
    transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, s: { value: Math.random() * 9 } },
    vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform float t,s;varying vec2 v;${RUIDO}
    void main(){vec2 p=v;p.x+=(fb(vec2(v.x*3.+s,v.y*2.5-t*1.3))-.5)*.35*v.y;float lar=.46*pow(1.-v.y,.55)+.02;float c=1.-smoothstep(lar*.35,lar,abs(p.x-.5));
    float f=fb(vec2(p.x*5.+s,p.y*2.8-t*2.1));f=c*(f*1.7+.35-p.y*1.35);f=clamp(f,0.,1.);f*=smoothstep(0.,.06,v.y);
    vec3 cor=mix(vec3(1.,.13,.01),vec3(1.,.48,.07),smoothstep(.15,.55,f));cor=mix(cor,vec3(1.,.86,.45),smoothstep(.5,.95,f));gl_FragColor=vec4(cor*f*2.6,f);}`,
  }));
}
function ceu() {
  return new T.Mesh(new T.SphereGeometry(70, 32, 16), new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false, uniforms: { t: { value: 0 } },
    vertexShader: 'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform float t;varying vec3 d;${RUIDO}
    void main(){float y=max(d.y,0.);vec3 c=mix(vec3(.05,.085,.17),vec3(.006,.012,.04),pow(y,.45));
    vec2 q=vec2(atan(d.x,-d.z)*60.,d.y*70.);vec2 i=floor(q),f=fract(q)-.5;float r=h(i);float e=step(.955,r)*smoothstep(.16,.0,length(f+vec2(h(i+3.)-.5,h(i+5.)-.5)*.6))*(.55+.45*sin(t*(1.+r*3.)+r*90.));c+=vec3(.8,.88,1.)*e*smoothstep(.03,.2,y)*1.1;
    float a=atan(d.x,-d.z);float w=fb(vec2(a*2.2+t*.03,t*.05));float fx=y-.20-w*.30;float cor=smoothstep(0.,.03,fx)*exp(-fx*7.5)*(.45+.75*n2(vec2(a*34.+t*.25,t*.2)));
    c+=mix(vec3(.05,.75,.42),vec3(.35,.2,.8),smoothstep(0.,.3,fx))*cor*.42;gl_FragColor=vec4(c,1.);}`,
  }));
}
const bola = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(.25, 'rgba(255,255,255,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); })();
function flocos(n, c, tam, vel, cor, op) { // c = [x0,x1,y0,y1,z0,z1]
  const p = new Float32Array(n * 3), f = new Float32Array(n); for (let i = 0; i < n; i++) { p.set([rnd(c[0], c[1]), rnd(c[2], c[3]), rnd(c[4], c[5])], i * 3); f[i] = Math.random(); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('f', new T.BufferAttribute(f, 1));
  const m = new T.Points(g, new T.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { t: { value: 0 }, m: { value: bola }, cor: { value: new T.Color(cor) }, op: { value: op }, alt: { value: innerHeight } },
    vertexShader: `attribute float f;uniform float t,alt;varying float a;void main(){vec3 p=position;float H=${(c[3] - c[2]).toFixed(2)};p.y=(${c[2].toFixed(2)})+mod(p.y-(${c[2].toFixed(2)})-t*(${vel.toFixed(3)})*(.6+.8*f),H);p.x+=sin(t*(.3+f*.5)+f*60.)*.25;p.z+=cos(t*(.25+f*.4)+f*40.)*.2;a=.45+.55*f;vec4 v=modelViewMatrix*vec4(p,1.);gl_PointSize=alt*${tam.toFixed(4)}*(.5+f)/-v.z;gl_Position=projectionMatrix*v;}`,
    fragmentShader: 'uniform sampler2D m;uniform vec3 cor;uniform float op;varying float a;void main(){gl_FragColor=vec4(cor,texture2D(m,gl_PointCoord).a*a*op);}',
  })); m.frustumCulled = false; return m;
}
export class Faiscas { // brilho mágico
  constructor(n = 900) {
    this.n = n; this.i = 0; this.p = new Float32Array(n * 3).fill(-99); this.v = new Float32Array(n * 3); this.c = new Float32Array(n * 3); this.l = new Float32Array(n);
    const g = this.g = new T.BufferGeometry(); for (const [k, a, s] of [['position', this.p, 3], ['color', this.c, 3], ['l', this.l, 1]]) g.setAttribute(k, new T.BufferAttribute(a, s).setUsage(T.DynamicDrawUsage));
    this.m = new T.Points(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { m: { value: bola }, alt: { value: innerHeight } }, vertexShader: 'attribute vec3 color;attribute float l;uniform float alt;varying vec4 c;void main(){c=vec4(color,min(1.,l*2.));vec4 v=modelViewMatrix*vec4(position,1.);gl_PointSize=l>0.?alt*.03*(.35+l)/-v.z:0.;gl_Position=projectionMatrix*v;}', fragmentShader: 'uniform sampler2D m;varying vec4 c;void main(){gl_FragColor=vec4(c.rgb*2.6,1.)*texture2D(m,gl_PointCoord).a*c.a;}' })); this.m.frustumCulled = false;
  }
  solta(x, y, z, q, vel = 1, esp = .05) { for (let k = 0; k < q; k++) { const i = this.i = (this.i + 1) % this.n, a = rnd(0, 6.283), b = Math.acos(rnd(-1, 1)), r = rnd(.2, 1) * vel; this.p.set([x + rnd(-esp, esp), y + rnd(-esp, esp), z + rnd(-esp, esp)], i * 3); this.v.set([Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r + .3 * vel, Math.sin(b) * Math.sin(a) * r], i * 3); const c = [[1, .72, .25], [1, .9, .6], [.6, .85, 1], [1, .4, .3]][Math.random() * 4 | 0]; this.c.set(c, i * 3); this.l[i] = rnd(.5, 1.5); } }
  update(dt) { for (let i = 0; i < this.n; i++) if (this.l[i] > 0) { this.l[i] -= dt * .8; const k = i * 3, a = Math.exp(-1.6 * dt); this.v[k] *= a; this.v[k + 1] = this.v[k + 1] * a - .5 * dt; this.v[k + 2] *= a; for (let j = 0; j < 3; j++) this.p[k + j] += this.v[k + j] * dt; } for (const k of ['position', 'color', 'l']) this.g.attributes[k].needsUpdate = true; }
}

// rena viva: respira, balança a cabeça e olha em volta, cada uma no seu ritmo
export function vivifica(rena, s, tempo) {
  rena.traverse(m => {
    if (!m.isMesh) return; m.material = m.material.clone(); const caixaL = new T.Box3().setFromBufferAttribute(m.geometry.attributes.position), t = caixaL.getSize(new T.Vector3()), b = caixaL.min;
    const u = { rA: { value: 0 }, rB: { value: 0 }, rR: { value: 0 } }; tempo.push(x => { u.rA.value = ruido(x * .32, s) * .32; u.rB.value = ruido(x * .45, s + 5) * .17; u.rR.value = Math.sin(x * 1.7 + s) * .006; });
    m.material.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, u); const f = v => v.toFixed(5);
      sh.vertexShader = 'uniform float rA,rB,rR;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {vec3 e=vec3(${f(t.x)},${f(t.y)},${f(t.z)}),o=vec3(${f(b.x)},${f(b.y)},${f(b.z)});vec3 q=(position-o)/e;float w=smoothstep(.52,.80,q.z)*smoothstep(.42,.62,q.y);vec3 piv=o+e*vec3(.5,.55,.62);vec3 r=transformed-piv;float a=rA*w,c=rB*w;r.xz=mat2(cos(a),-sin(a),sin(a),cos(a))*r.xz;r.yz=mat2(cos(c),sin(c),-sin(c),cos(c))*r.yz;transformed=piv+r;transformed.x+=(q.x-.5)*e.x*rR*3.*(1.-w)*smoothstep(.3,.5,q.y);}`);
    };
  });
}

export async function montarCena(cena, renderer, avanco = () => { }) {
  const tempo = []; const M = n => `assets/moveis/${n}.glb`, I = n => `assets/itens/${n}.glb`; const g = new T.Group(); cena.add(g); const add = (...o) => { g.add(...o); return o[0]; };
  const pm = new T.PMREMGenerator(renderer); const hdr = await new HDRLoader().loadAsync('assets/tex/fireplace.hdr'); cena.environment = pm.fromEquirectangular(hdr).texture; hdr.dispose(); pm.dispose(); cena.environmentIntensity = .30;
  // estrutura
  const par = material('parede', { color: 0xa8826a, roughness: .95 }), piso = material('piso', { color: 0xa07a5c }), ped = material('pedra', { color: 0x9a8b80 }), vig = material('viga', { color: 0x7d573c }), nev = material('neve', { color: 0xdfe9ff, roughness: .9 });
  const F = -2.75; add(caixa(10.2, .2, 7.2, piso, -.6, -.1, .75, 1.7));
  // parede do fundo com janela (x .15..1.35, y .95..2.35)
  add(caixa(5.45, 3.5, .2, par, -2.975, 1.75, F, 1.6, true)); add(caixa(3.0, 3.5, .2, par, 3.0, 1.75, F, 1.6, true)); add(caixa(1.75, .9, .2, par, .625, .45, F, 1.6, true)); add(caixa(1.75, 1.0, .2, par, .625, 3.0, F, 1.6, true));
  for (const [w, h, x, y] of [[1.95, .1, .625, .9], [1.95, .1, .625, 2.52], [.1, 1.6, -.28, 1.7], [.1, 1.6, 1.53, 1.7], [.05, 1.6, .625, 1.7], [1.8, .05, .625, 1.98], [1.8, .05, .625, 1.43]]) add(caixa(w, h, w > h ? .3 : .16, vig, x, y, F + .06, .8));
  add(caixa(.2, 3.5, 5.4, par, -5.7, 1.75, -.1, 1.6, true));
  // parede direita com passagem para o pátio
  add(caixa(.24, 3.5, 2.3, par, 4.5, 1.75, -1.7, 1.6, true)); add(caixa(.24, .8, 2.4, par, 4.5, 3.1, .65, 1.6)); add(caixa(.3, 3.5, .3, vig, 4.5, 1.75, 1.95, .8, true)); add(caixa(.3, 2.8, .2, vig, 4.5, 1.4, -.5, .8, true)); add(caixa(.34, .2, 2.7, vig, 4.5, 2.72, .72, .8));
  const porta = caixa(.09, 2.55, 1.2, vig, 4.95, 1.3, -1.05, .7, true); porta.rotation.y = -.5; add(porta);
  add(caixa(10.4, .12, 5.6, material('viga', { color: 0x3c2a20 }), -.6, 3.52, -.1, 1.4)); for (const x of [-4.2, -1.9, .4, 2.7]) add(caixa(.22, .24, 5.4, vig, x, 3.36, -.1, .9)); add(caixa(10.2, .12, .06, vig, -.6, .06, F + .13, .8));
  // lareira de pedra
  const L = -2.75, lz = F + .45; add(caixa(.42, 1.35, .8, ped, L - .82, .675, lz, 1.1)); add(caixa(.42, 1.35, .8, ped, L + .82, .675, lz, 1.1)); add(caixa(2.06, .34, .8, ped, L, 1.35, lz, 1.1)); add(caixa(1.5, 1.95, .55, ped, L, 2.5, lz - .12, 1.1)); add(caixa(2.4, .12, 1.25, ped, L, .06, lz + .25, 1.1)); add(caixa(2.36, .12, .98, vig, L, 1.58, lz + .04, .9));
  const preto = new T.MeshStandardMaterial({ color: 0x120a07, roughness: 1 }); add(caixa(1.24, 1.2, .05, preto, L, .7, F + .12, 1));
  for (let i = 0; i < 6; i++) { const t = new T.Mesh(new T.CylinderGeometry(.055, .06, .75, 10), material('viga', { color: 0x4a3020, emissive: 0xff3a08, emissiveIntensity: i < 3 ? .35 : .12 })); t.rotation.set(0, rnd(-.35, .35), Math.PI / 2 + rnd(-.12, .12)); t.position.set(L + rnd(-.1, .1), .2 + (i > 2 ? .12 : 0), lz + (i % 3) * .14 - .1); add(t); }
  const fogos = [[.95, .95, 0, -.05], [.7, .72, -.16, .06], [.66, .8, .17, .1]].map(([w, h, x, z]) => { const f = add(fogo(w, h)); f.position.set(L + x, .2 + h / 2, lz + z); return f; }); tempo.push(t => fogos.forEach(f => f.material.uniforms.t.value = t));
  const luzFogo = add(new T.PointLight(0xff7a2a, 16, 9, 1.8)); luzFogo.position.set(L, .85, lz + .75); luzFogo.userData.fica = true; tempo.push(t => { luzFogo.intensity = 10 + ruido(t * 7, 1) * 2.6 + ruido(t * 17, 2) * 1.4; luzFogo.position.x = L + ruido(t * 5, 3) * .06; });
  const br = add(flocos(26, [L - .4, L + .4, .3, 1.5, lz - .2, lz + .3], .010, -.5, 0xff8a30, 1)); tempo.push(t => br.material.uniforms.t.value = t);
  // tapete com desenho próprio
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 700; const x = cv.getContext('2d'); x.fillStyle = '#5c0f14'; x.fillRect(0, 0, 1024, 700); for (const [m, c, w] of [[18, '#c69a4c', 6], [36, '#1f3d2c', 34], [62, '#c69a4c', 4], [80, '#7d1a1c', 20]]) { x.strokeStyle = c; x.lineWidth = w; x.strokeRect(m, m, 1024 - 2 * m, 700 - 2 * m); }
  const flor = (px, py, r, c) => { x.save(); x.translate(px, py); x.strokeStyle = c; x.lineWidth = r * .09; x.lineCap = 'round'; for (let i = 0; i < 6; i++) { x.rotate(Math.PI / 3); x.beginPath(); x.moveTo(0, 0); x.lineTo(0, -r); for (const k of [.45, .7]) { x.moveTo(0, -r * k); x.lineTo(-r * .22, -r * (k + .2)); x.moveTo(0, -r * k); x.lineTo(r * .22, -r * (k + .2)); } x.stroke(); } x.restore(); }; flor(512, 350, 175, '#d8b66a'); for (const [a, b] of [[190, 190], [834, 190], [190, 510], [834, 510]]) flor(a, b, 74, '#c79f58'); for (let i = 0; i < 26; i++) flor(60 + i * 36.5, 37, 13, '#e2c98f'), flor(60 + i * 36.5, 663, 13, '#e2c98f');
  const tt = new T.CanvasTexture(cv); tt.colorSpace = T.SRGBColorSpace; tt.anisotropy = 8; const tn = tex('veludo'); tn.normalMap.repeat.set(5, 3.5); const tap = new T.Mesh(new T.PlaneGeometry(4.4, 2.9), new T.MeshStandardMaterial({ map: tt, normalMap: tn.normalMap, roughness: 1 })); tap.rotation.x = -Math.PI / 2; tap.position.set(-.1, .012, .85); tap.receiveShadow = true; add(tap);
  avanco(.35);
  // fora
  const cu = add(ceu()); tempo.push(t => cu.material.uniforms.t.value = t);
  const chao = new T.PlaneGeometry(60, 40, 90, 60), cp = chao.attributes.position; for (let i = 0; i < cp.count; i++) { const X = cp.getX(i) + 8, Z = -cp.getY(i) - 12; const perto = T.MathUtils.smoothstep(Math.hypot((X - 8) / 1.6, Z - .5), 3.2, 8); cp.setZ(i, perto * (ruido(X * .35, 3) + ruido(Z * .4, 4)) * .45 + Math.max(0, -Z - 9) * .13 - (X > -8 && X < 4.7 && Z > -3 ? 1.5 : 0)); } chao.computeVertexNormals(); const uvc = chao.attributes.uv; for (let i = 0; i < uvc.count; i++) uvc.setXY(i, uvc.getX(i) * 24, uvc.getY(i) * 16);
  const solo = new T.Mesh(chao, nev); solo.rotation.x = -Math.PI / 2; solo.position.set(8, -.06, -12); solo.receiveShadow = true; add(solo); const frente = new T.Mesh(new T.PlaneGeometry(16, 7), nev.clone()); frente.rotation.x = -Math.PI / 2; frente.position.set(12.5, -.055, 4); frente.receiveShadow = true; frente.material.map = nev.map.clone(); frente.material.map.repeat.set(6, 3); frente.material.normalMap = frente.material.roughnessMap = null; add(frente);
  const nf = add(flocos(1500, [-6, 22, -.1, 8, -16, -3.1], .010, .55, 0xe8f1ff, .85)), nd = add(flocos(700, [4.9, 18, 0, 6, -4, 4], .0085, .5, 0xffffff, .8)), po = add(flocos(110, [-5, 4.2, .3, 3.2, -2.4, 3], .0045, .035, 0xffd9a0, .38)); const nv = add(flocos(700, [-5.4, 4.3, 0, 3.4, -2.6, 3.6], .010, .42, 0xffffff, .9)); nv.visible = false; tempo.push(t => { for (const f of [nf, nd, po, nv]) f.material.uniforms.t.value = t; });
  // luzes
  const foco = new T.SpotLight(0xffdcb4, 40, 16, .5, .7, 1.7); foco.castShadow = true; foco.shadow.mapSize.set(1536, 1536); foco.shadow.bias = -.0004; foco.shadow.normalBias = .018; foco.shadow.camera.near = 1; foco.shadow.camera.far = 14; foco.shadow.radius = 4; add(foco, foco.target);
  const contra = new T.SpotLight(0x9cc4ff, 26, 14, .6, .9, 1.6); add(contra, contra.target); const ench = new T.PointLight(0xffc892, 1.6, 8, 1.6); add(ench); add(new T.HemisphereLight(0x8fa8d8, 0x4a2a18, .45));
  const lj = new T.PointLight(0x7fb0ff, 4, 6, 1.7); lj.position.set(.6, 1.9, F + .7); add(lj); const la = new T.PointLight(0xffc068, 3, 5, 1.6); la.position.set(1.7, 1.7, .1); add(la); const lb = new T.PointLight(0xffb060, 4, 6, 1.7); lb.position.set(-4.4, 2.1, -.6); add(lb); const lf = new T.PointLight(0xffb46a, 16, 12, 1.6); lf.position.set(9.7, 2.6, -.7); lf.userData.fica = true; add(lf); const lg = new T.PointLight(0x9cbcff, 15, 20, 1.3); lg.position.set(8, 5.5, 5); add(lg);
  const luzes = { foco, contra, ench };
  // peças
  const itens = [];
  const p = (u, o, f) => itens.push(peca(u, o).then(q => { add(q); f?.(q); return q; }));
  p(M('ArmChair_01'), { p: [-1.04, 0, -.62], g: .12, e: 1.22, estofado: 1 }); p(M('vintage_grandfather_clock_01'), { p: [-.95, 0, F + .36] });
  p(I('realistic-christmas-tree'), { p: [2.75, 0, -1.65], e: 1.42 }); p(I('realistic-christmas-presents'), { p: [1.95, 0, -1.0], g: .3, e: .85 }); p(I('santa-sack-presents'), { p: [3.55, 0, -.95], g: -.4 }); p(I('realistic-nutcracker'), { p: [-4.3, 0, F + .5], g: .3, e: 1.6 / 1 });
  p(M('wooden_bookshelf_worn'), { p: [-5.05, 0, F + .42], e: 1.05 }); p(I('toy-workbench'), { p: [-4.75, 0, -.75], g: .85, e: 1.05, rico: 1 }); p(M('wooden_stool_01'), { p: [-3.55, 0, -1.55] }); p(M('wicker_basket_01'), { p: [-1.72, .0, F + .62], e: 1.2 }); p(M('wooden_crate_01'), { p: [3.75, .01, -2.1], g: -.3 });
  p(M('brass_candleholders'), { p: [L + .5, 1.64, lz + .1], e: .8 }); p(M('mantel_clock_01'), { p: [L - .1, 1.64, lz + .12], e: 1.2 }); p(M('lantern_chandelier_01'), { p: [.4, 3.28, .1], e: 1.05 }); p(M('wooden_lantern_01'), { p: [-.02, .97, F + .22], e: .7 }); p(I('realistic-christmas-wreath'), { p: [L, 2.32, lz + .2], e: 1.35 });
  for (const [dx, r] of [[-.6, .1], [-.12, -.08], [.38, .06]]) p(I('realistic-christmas-stocking'), { p: [L + dx, 1.02, lz + .5], e: .72, g: r });
  p(I('teddy-bear'), { p: [-4.62, .86, -.78], g: .8, e: 1.0, rico: 1 }); p(I('wooden-toy-train'), { p: [1.0, .02, -.95], g: .25, e: .9, rico: 1 }); p(I('realistic-gingerbread-house'), { p: [-5.1, 1.13, F + .45], e: .4 }); p(I('toy-robot'), { p: [-5.0, 1.49, F + .45], g: .2, e: 1.15, rico: 1 }); p(I('snow-globe'), { p: [L - .75, 1.64, lz + .15], e: 1.9 });
  // pátio
  const renas = []; for (const [i, a] of [[8.35, -.35, -.55, 1], [9.75, -1.25, -.25, 1.08], [6.05, -1.55, .5, .98]].entries()) itens.push(peca(I('reindeer'), { unico: 1, p: [a[0], 0, a[1]], g: a[2], e: a[3] }).then(q => { vivifica(q, i * 3.3 + 1, tempo); renas.push(q); add(q); }));
  p(I('realistic-santa-sleigh'), { unico: 1, p: [11.6, 0, -1.3], g: -.35, e: 1.2 }); p(I('reindeer-stable'), { p: [8.4, 0, -9.2], g: .05, e: .85, rico: 1 }); p(I('christmas-lamp-post'), { p: [7.0, 0, -2.6], rico: 1 }); p(I('realistic-snowman'), { p: [5.75, 0, -3.6], g: .3 }); p(I('snowy-cabin'), { unico: 1, p: [-2.5, .2, -13], g: .3, rico: 1 });
  itens.push(peca(I('snowy-pine-tree'), { unico: 1, rico: 1 }).then(q => { for (const [X, Z, e] of [[-1.2, -15, .8], [2.6, -17, 1], [-4, -18, .9], [4.9, -7.4, .6], [15, -5, 1.05], [13.6, -8, 1.2], [17, -9, 1.3], [4.6, -13, 1.1], [.6, -22, 1.1], [20, -6, 1.2], [-6, -11, 1.3], [11.5, -15, 1.5]]) { const c = q.clone(); c.position.set(X, Math.max(0, -Z - 9) * .11 - .05, Z); c.scale.setScalar(e); c.rotation.y = rnd(0, 6); c.traverse(m => m.castShadow = false); ligarMalhas(c); add(c); } }));
  let k = 0; const falhas = []; await Promise.all(itens.map(i => i.catch(e => falhas.push(String(e))).then(() => avanco(.35 + .55 * ++k / itens.length)))); if (falhas.length) console.error('peças ausentes', falhas);
  // luzinhas: árvore, vigas e porta
  const pts = [], cor = [], pal = [[1, .62, .2], [1, .75, .4], [1, .25, .12], [.3, .8, .4], [.4, .6, 1]]; const luz = (a, b, c, i) => { pts.push(a, b, c); cor.push(...pal[i ?? (Math.random() * 5 | 0)]); };
  for (let i = 0; i < 120; i++) { const h = Math.pow(Math.random(), 1.3), a = i * 2.4, r = (1 - h) * .92 + .05; luz(2.75 + Math.cos(a) * r, .55 + h * 2.0, -1.65 + Math.sin(a) * r); }
  for (let i = 0; i <= 70; i++) { const s = i / 70 * 4; luz(-5.4 + i / 70 * 9.7, 3.12 - .16 * (1 - Math.pow(2 * (s % 1) - 1, 2)), F + .2, 1); } for (let i = 0; i < 26; i++) luz(4.68, i < 9 ? .3 + i * .28 : i < 17 ? 2.62 : .3 + (i - 17) * .28, i < 9 ? -.45 : i < 17 ? -.45 + (i - 8) * .28 : 1.9, 1);
  const lgm = new T.BufferGeometry(); lgm.setAttribute('position', new T.Float32BufferAttribute(pts, 3)); lgm.setAttribute('color', new T.Float32BufferAttribute(cor, 3)); const lm = new T.Points(lgm, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { t: { value: 0 }, m: { value: bola }, alt: { value: innerHeight } }, vertexShader: 'attribute vec3 color;uniform float t,alt;varying vec3 c;void main(){float s=fract(sin(dot(position,vec3(12.9,78.2,37.7)))*4375.5);c=color*(1.3+.9*sin(t*(1.+s*2.)+s*50.));vec4 v=modelViewMatrix*vec4(position,1.);gl_PointSize=alt*.062/-v.z;gl_Position=projectionMatrix*v;}', fragmentShader: 'uniform sampler2D m;varying vec3 c;void main(){float a=texture2D(m,gl_PointCoord).a;gl_FragColor=vec4(c*(a*a*2.2+a*.18),1.);}' })); lm.frustumCulled = false; add(lm); tempo.push(t => lm.material.uniforms.t.value = t);
  // chamas das velas
  g.traverse(o => { if (o.isMesh && !o.material.transparent) o.matrixAutoUpdate = true; }); avanco(.92);
  cena.fog = new T.FogExp2(0x0c1730, .014);
  return { tempo, luzes, renas, neveDentro: nv, pontos: [nf, nd, po, nv, br, lm] };
}
