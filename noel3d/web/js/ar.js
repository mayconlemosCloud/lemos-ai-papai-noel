// Cena de realidade aumentada do espelho mágico (WebGL2 puro, sem Three.js).
// Tudo é desenhado por código: gorro, chifres, nariz, barba, luvas, neve e cenário.
//
// As peças são geometria 3D em centímetros, presas à matriz facial do MediaPipe, e a malha do
// rosto entra só no depth buffer para esconder o que fica atrás da cabeça.
//
// O vídeo é mostrado com um pequeno atraso (o tempo da inferência): assim cada quadro aparece
// junto com a pose calculada para ele e a peça não "corre atrás" da cabeça.

import { VERTICES, TRIANGULOS } from '../vendor/mediapipe/rosto-canonico.js';

/** '#rrggbb' -> cor linear guardada em CORES, para qualquer cor que a pessoa pedir. */
const tomLivre = (h) => /^#[0-9a-f]{6}$/i.test(h) && (CORES[h] = [1, 3, 5].map((i) => Math.max(.012, (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2 * .78)));
export const PECAS = ['gorro', 'chifres', 'nariz', 'barba', 'luvas'];
const CORES = { vermelho: [0.46, 0.008, 0.014], verde: [0.012, 0.17, 0.048] };
const F = 1 / Math.tan((63 * Math.PI) / 360); // câmera padrão do módulo de geometria facial
const PERTO = 1, LONGE = 1500;
const N_LM = 468;

// ---------- contas ----------
const lerp = (a, b, k) => a + (b - a) * k;
const prende = (x, a, b) => Math.min(b, Math.max(a, x));
const suave = (a, b, x) => { const k = prende((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
const norma = (v) => { const n = Math.hypot(...v) || 1; return v.map((x) => x / n); };
const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const ponto3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function sorteio(semente) { // determinístico: os fios ficam sempre no mesmo lugar
  let s = semente >>> 0;
  return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const quat = {
  vezes: (a, b) => [
    a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
    a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
    a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]],
  entre(a, b) { const c = cruz(a, b); return norma([...c, 1 + ponto3(a, b)]); },
  mistura(a, b, k) { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1; return norma(a.map((x, i) => lerp(x, b[i] * s, k))); },
  gira(q, v) { const u = [q[0], q[1], q[2]]; const t = cruz(u, v).map((x) => 2 * x); const c = cruz(u, t); return [v[0] + q[3] * t[0] + c[0], v[1] + q[3] * t[1] + c[1], v[2] + q[3] * t[2] + c[2]]; },
  daMatriz(m) { // colunas já sem escala
    const [a, b, c, , d, e, f, , g, h, i] = m; const tr = a + e + i;
    if (tr > 0) { const s = Math.sqrt(tr + 1) * 2; return [(f - h) / s, (g - c) / s, (b - d) / s, s / 4]; }
    if (a > e && a > i) { const s = Math.sqrt(1 + a - e - i) * 2; return [s / 4, (b + d) / s, (g + c) / s, (f - h) / s]; }
    if (e > i) { const s = Math.sqrt(1 + e - a - i) * 2; return [(b + d) / s, s / 4, (f + h) / s, (g - c) / s]; }
    const s = Math.sqrt(1 + i - a - e) * 2; return [(g + c) / s, (f + h) / s, s / 4, (b - d) / s];
  },
};

function matrizDe({ p, q, s }) {
  const x = quat.gira(q, [s, 0, 0]), y = quat.gira(q, [0, s, 0]), z = quat.gira(q, [0, 0, s]);
  return new Float32Array([...x, 0, ...y, 0, ...z, 0, ...p, 1]);
}

/** Filtro One Euro para vetores: firme quando parado, rápido quando a pessoa mexe. */
export class UmEuro {
  constructor(corteMin = 1.5, beta = 0.05, corteD = 1) { Object.assign(this, { corteMin, beta, corteD, x: null }); }
  static alfa(corte, dt) { const r = 2 * Math.PI * corte * dt; return r / (r + 1); }
  passa(v, t) {
    if (!this.x || t - this.t > 500) { this.x = [...v]; this.d = v.map(() => 0); this.t = t; return this.x; }
    const dt = Math.max(1e-3, (t - this.t) / 1000); this.t = t;
    const ad = UmEuro.alfa(this.corteD, dt);
    let vel = 0;
    const d = v.map((x, i) => lerp(this.d[i], (x - this.x[i]) / dt, ad));
    for (const k of d) vel += k * k;
    const a = UmEuro.alfa(this.corteMin + this.beta * Math.sqrt(vel), dt);
    this.d = d;
    this.x = v.map((x, i) => lerp(this.x[i], x, a));
    return this.x;
  }
}

// ---------- pose e formato do rosto ----------
/** Matriz do MediaPipe (feita no recorte) -> pose na câmera do quadro inteiro. */
function poseNoQuadro(m, rec, aspecto) {
  const s = Math.hypot(m[0], m[1], m[2]) || 1;
  const rot = Array.from(m, (x, i) => (i < 12 ? x / s : x));
  let q = quat.daMatriz(rot);
  const p = [m[12], m[13], m[14]];
  if (rec && rec.w < 0.999) {
    const Z = p[2] / rec.w;
    const cx = 2 * (rec.x + rec.w / 2) - 1, cy = 1 - 2 * (rec.y + rec.h / 2);
    const novo = [p[0] + ((cx * aspecto) / F) * -Z, p[1] + (cy / F) * -Z, Z];
    q = quat.vezes(quat.entre(norma(p), norma(novo)), q);
    return { p: novo, q, s };
  }
  return { p, q, s };
}

/** Projeta os pontos da imagem de volta no espaço da cabeça: mede o rosto real da pessoa. */
function formatoDoRosto(lm, pose, aspecto, anterior) {
  const inv = [-pose.q[0], -pose.q[1], -pose.q[2], pose.q[3]];
  const o = quat.gira(inv, pose.p.map((x) => -x / pose.s));
  const saida = new Float32Array(VERTICES.length);
  const k = anterior ? 0.35 : 1;
  for (let i = 0; i < N_LM; i++) {
    const cx = VERTICES[i * 3], cy = VERTICES[i * 3 + 1], cz = VERTICES[i * 3 + 2];
    const d = quat.gira(inv, norma([((2 * lm[i * 2] - 1) * aspecto) / F, (1 - 2 * lm[i * 2 + 1]) / F, -1]));
    const w = suave(0.45, 0.8, Math.abs(d[2]));
    const n = (cz - o[2]) / (Math.abs(d[2]) < 0.05 ? 0.05 : d[2]);
    const x = lerp(cx, prende(o[0] + (d[0] * n) / 1, cx - 3, cx + 3), w), y = lerp(cy, prende(o[1] + d[1] * n, cy - 5, cy + 4), w);
    saida[i * 3] = anterior ? lerp(anterior[i * 3], x, k) : x;
    saida[i * 3 + 1] = anterior ? lerp(anterior[i * 3 + 1], y, k) : y;
    saida[i * 3 + 2] = cz;
  }
  return saida;
}

// ---------- geometria ----------
class Malha { // pos3 normal3 cor3 peso1 material1
  constructor() { this.v = []; this.i = []; }
  grade(nu, nv, fn, { cor, peso = () => 0, mat = 0, fecha = true }) {
    const base = this.v.length / 11, P = [];
    for (let b = 0; b <= nv; b++) for (let a = 0; a <= nu; a++) P.push(fn(a / nu, b / nv));
    const em = (a, b) => P[b * (nu + 1) + a];
    for (let b = 0; b <= nv; b++) for (let a = 0; a <= nu; a++) {
      const a0 = fecha ? (a - 1 + nu) % nu : Math.max(0, a - 1), a1 = fecha ? (a + 1) % nu : Math.min(nu, a + 1);
      const du = em(a1, b).map((x, k) => x - em(a0, b)[k]);
      const dv = em(a, Math.min(nv, b + 1)).map((x, k) => x - em(a, Math.max(0, b - 1))[k]);
      const n = norma(cruz(du, dv));
      const c = typeof cor === 'function' ? cor(a / nu, b / nv) : cor;
      this.v.push(...em(a, b), ...n, ...c, peso(a / nu, b / nv), mat);
    }
    for (let b = 0; b < nv; b++) for (let a = 0; a < nu; a++) {
      const k = base + b * (nu + 1) + a;
      this.i.push(k, k + 1, k + nu + 1, k + 1, k + nu + 2, k + nu + 1);
    }
    return this;
  }
  esfera(c, r, op) {
    const R = Array.isArray(r) ? r : [r, r, r];
    return this.grade(24, 16, (u, v) => { const a = u * 2 * Math.PI, b = v * Math.PI; return [c[0] + R[0] * Math.sin(b) * Math.cos(a), c[1] - R[1] * Math.cos(b), c[2] - R[2] * Math.sin(b) * Math.sin(a)]; }, op);
  }
  tubo(pts, raio, op, nu = 14, nv = 26) { // Catmull-Rom
    const curva = (t) => {
      const n = pts.length - 1, x = Math.min(t * n, n - 1e-6), i = Math.floor(x), f = x - i;
      const a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(n, i + 2)];
      return b.map((_, k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * f + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * f * f + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * f ** 3));
    };
    return this.grade(nu, nv, (u, v) => {
      const p = curva(v), t = norma(curva(Math.min(1, v + 0.01)).map((x, k) => x - curva(Math.max(0, v - 0.01))[k]));
      const a = norma(cruz(t, Math.abs(t[2]) > 0.9 ? [0, 1, 0] : [0, 0, 1])), b = cruz(t, a), g = u * 2 * Math.PI, r = raio(v, u);
      return p.map((x, k) => x + r * (Math.cos(g) * a[k] + Math.sin(g) * b[k]));
    }, op);
  }
}

// Eixo do gorro: sobe, dobra para o lado e cai com o pompom.
const EIXO = (() => {
  const pts = [[0, 0, 0]], dir = [[0, 1, 0]], n = 60, comp = 31;
  for (let i = 1; i <= n; i++) {
    const v = i / n, g = 2.75 * suave(0.2, 0.92, v);
    const d = norma([Math.sin(g), Math.cos(g), 0.22 * Math.sin(g)]);
    pts.push(pts[i - 1].map((x, k) => x + (d[k] * comp) / n)); dir.push(d);
  }
  return { em(v) { const i = Math.round(prende(v, 0, 1) * n); return { p: pts[i], d: dir[i] }; } };
})();
const A_X = 8.6, A_Z = 9.5; // meia largura e meia profundidade da borda, já contando cabelo

function geoGorro() {
  const m = new Malha();
  m.grade(56, 60, (u, v) => {
    const { p, d } = EIXO.em(v), g = u * 2 * Math.PI, enc = lerp(1, 0.13, Math.pow(v, 0.95));
    const lado = norma(cruz(d, [0, 0, 1])), fr = cruz(lado, d);
    const dobra = 1 + suave(0.12, 0.45, v) * 0.055 * Math.sin(v * 40 + 1.7 * Math.sin(g + v * 5)) + 0.02 * Math.sin(g * 5 + v * 9) * suave(0, 0.2, v);
    const rx = A_X * enc * dobra, rz = A_Z * enc * dobra;
    return p.map((x, k) => x + rx * Math.cos(g) * lado[k] - rz * Math.sin(g) * fr[k]);
  }, { cor: [1, 1, 1], peso: (u, v) => v * v, mat: 1 });
  m.grade(56, 12, (u, v) => anel(u, v, 1.35), { cor: [0.86, 0.86, 0.90], mat: 2 });
  m.esfera(EIXO.em(1).p, 1.9, { cor: [0.86, 0.86, 0.90], peso: () => 1, mat: 2 });
  return m;
}
function anel(u, v, r) { const g = u * 2 * Math.PI, h = v * 2 * Math.PI, c = Math.cos(h) * r; return [(A_X + 0.35 + c) * Math.cos(g), Math.sin(h) * r * 1.25 + 0.2, -(A_Z + 0.35 + c) * Math.sin(g)]; }

function fiosGorro() { // raiz3 direção3 comp larg semente peso
  const r = sorteio(7), f = [];
  for (let i = 0; i < 13000; i++) {
    const u = r(), v = r(), p = anel(u, v, 1.3), c = anel(u, 0, 0), n = norma(p.map((x, k) => x - c[k]));
    if (n[0] * Math.cos(u * 6.2832) - n[2] * Math.sin(u * 6.2832) < -0.88) continue; // lado de dentro não aparece
    const d = norma(n.map((x) => x + (r() - 0.5) * 0.95));
    f.push(...p, ...d, 0.8 + r() * 0.85, 0.10 + r() * 0.12, r(), 0);
  }
  const c = EIXO.em(1).p;
  for (let i = 0; i < 3600; i++) {
    const y = 1 - 2 * r(), a = r() * 6.2832, s = Math.sqrt(1 - y * y), n = [s * Math.cos(a), y, s * Math.sin(a)];
    f.push(...c.map((x, k) => x + n[k] * 1.75), ...norma(n.map((x) => x + (r() - 0.5) * 0.7)), 0.8 + r() * 0.8, 0.10 + r() * 0.12, r(), 1);
  }
  return new Float32Array(f);
}

function geoChifres() {
  const m = new Malha(), marrom = (u, v) => [lerp(0.23, 0.62, v ** 2), lerp(0.115, 0.42, v ** 2), lerp(0.05, 0.24, v ** 2)];
  const casca = (g0, g1) => (v, u) => lerp(g0, g1, v) * (1 + 0.07 * Math.sin(v * 31 + u * 12) + 0.05 * Math.sin(u * 25)) * (v > 0.94 ? Math.sqrt(Math.max(0, (1 - v) / 0.06)) : 1);
  const peso = (u, v) => 0.12 * v;
  m.tubo([[-8.9, -3, 0], [-9.1, 3, 0], [-6.4, 8.6, 0], [0, 11.2, 0], [6.4, 8.6, 0], [9.1, 3, 0], [8.9, -3, 0]], () => 0.62, { cor: [1, 1, 1], mat: 1 }, 12, 50);
  for (const L of [-1, 1]) {
    const x = (p) => p.map((q) => [q[0] * L, q[1], q[2]]);
    m.tubo(x([[4.4, 9.4, 0], [6.0, 13, -0.6], [9.6, 16.4, -0.8], [11.6, 20.8, 0.2], [11, 25.4, 1.4]]), casca(1.12, 0.42), { cor: marrom, peso, mat: 3 }, 16, 44);
    m.tubo(x([[6.4, 13.4, -0.6], [5.4, 16.4, 0.8], [5.7, 19.6, 2]]), casca(0.82, 0.36), { cor: marrom, peso, mat: 3 });
    m.tubo(x([[10.2, 17.2, -0.7], [13.4, 18.6, 0.2], [15.8, 21.6, 1.2]]), casca(0.78, 0.34), { cor: marrom, peso, mat: 3 });
    m.tubo(x([[11.5, 21, 0.2], [9.4, 22.8, 1.2], [8.5, 25, 2.1]]), casca(0.62, 0.30), { cor: marrom, peso, mat: 3 });
    // orelha: folha côncava, clara por dentro
    m.grade(18, 14, (u, v) => {
      const larg = 2.0 * Math.sin(Math.PI * Math.min(1, v * 0.93 + 0.07)) ** 0.8, g = u * 2 * Math.PI, c = v * 6.4;
      const fx = Math.cos(g) * larg, fz = Math.sin(g) * 0.42 - (1 - (Math.cos(g)) ** 2) * 0.5;
      return [L * (7.6 + c * 0.9 + fx * 0.42), 7.6 + c * 0.32 + fx * 0.9 - v * v * 1.2, fz + 0.4];
    }, { cor: (u) => (u > 0.08 && u < 0.42 ? [0.72, 0.42, 0.36] : [0.33, 0.18, 0.09]), peso: (u, v) => v * 0.25, mat: 3 });
    m.esfera([L * 3.0, 11.3, 1.1], 1.05, { cor: [0.95, 0.62, 0.12], mat: 5 });
  }
  return m;
}
const geoNariz = () => new Malha().esfera([0, 0, 0], 1, { cor: [0.62, 0.006, 0.012], mat: 4 });
const geoCranio = () => new Malha().esfera([0, 2.2, -3.6], [6.8, 9.2, 7.8], { cor: [0, 0, 0] });

// Contornos do rosto que seguram a barba, da orelha direita à esquerda.
const FORA = [234, 93, 132, 58, 172, 136, 150, 149, 176, 152, 400, 378, 379, 365, 397, 288, 361, 323, 454];
const BOCA = [61, 61, 61, 61, 61, 61, 146, 91, 84, 17, 314, 321, 375, 291, 291, 291, 291, 291, 291];
const PUXA = [0.0, 0.05, 0.16, 0.30, 0.48, 0.70, 0.9, 0.93, 0.9, 0.88, 0.9, 0.93, 0.9, 0.70, 0.48, 0.30, 0.16, 0.05, 0.0];
function fiosBarba() { // u v camada . | comp larg semente modo
  const r = sorteio(21), f = [];
  const poe = (n, fn) => { for (let i = 0; i < n; i++) f.push(...fn(i)); };
  // camada larga por baixo tapa a pele; por cima, mechas cada vez mais finas
  poe(420, () => [r(), 0.12 + r() * 0.88, 0, 0, 0, 0, 0.75 + r() * 0.2, 2.1, r(), 2]);
  poe(2000, () => [r(), r() ** 0.8, 0.5, 0, 0, 0, 0.7 + r() * 0.4, 0.45 + r() * 0.4, r(), 2]);
  poe(5200, () => [r(), r() ** 0.9, 1, 0, 0, 0, 0.45 + r() * 0.7, 0.10 + r() * 0.15, r(), 2]);
  poe(1300, (i) => [(i % 2 ? 1 : -1) * r() ** 0.85, r(), r(), 0, 0, 0, 0.65 + r() * 0.45, 0.16 + r() * 0.24, r(), 3]);
  return new Float32Array(f);
}

// ---------- shaders ----------
const RUIDO = `
float ac(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ru(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(ac(i),ac(i+vec2(1,0)),f.x),mix(ac(i+vec2(0,1)),ac(i+vec2(1,1)),f.x),f.y);}
float camada(vec2 uv,float t,float esc,float vel,float mole){
  uv.y+=t*vel; uv.x+=.05*sin(t*.35+uv.y*2.5); vec2 g=uv*esc,i=floor(g),f=fract(g)-.5;
  float a=ac(i),b=ac(i+7.7); if(b<.45) return 0.;
  vec2 o=(vec2(a,ac(i+3.1))-.5)*.62+vec2(.12*sin(t*(.6+a)+a*20.),0.);
  float r=mix(.045,.13,ac(i+1.9)); return smoothstep(r,r*mole,length(f-o))*mix(.45,1.,b);
}`;
const V_TELA = `#version 300 es
in vec2 a; out vec2 uv; void main(){uv=a*.5+.5;gl_Position=vec4(a,0,1);}`;
const F_FUNDO = `#version 300 es
precision highp float; in vec2 uv; out vec4 c;
uniform sampler2D uVideo,uMasc,uCena; uniform vec2 uPx; uniform float uTroca,uT,uAsp,uTemMasc; ${RUIDO}
void main(){
  vec2 p=vec2(1.-uv.x,1.-uv.y); vec3 v=texture(uVideo,p).rgb;
  v=mix(v,v*vec3(1.035,1.,.955),.7);
  if(uTroca>.001){
    vec2 q=vec2(uv.x,1.-uv.y); vec3 f=texture(uCena,q).rgb;
    vec2 n=vec2(uv.x*uAsp,uv.y);
    f+=(camada(n,uT,9.,.10,.2)*.55+camada(n+3.,uT,17.,.07,.2)*.4+camada(n+9.,uT,30.,.05,.2)*.3)*vec3(.9,.95,1.);
    float s=0.,w=0.;
    for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){ // alisa a máscara sem atravessar bordas da foto
      vec2 o=vec2(x,y)*uPx*2.6; vec3 d=texture(uVideo,p+o).rgb-texture(uVideo,p).rgb;
      float k=exp(-dot(d,d)*38.-float(x*x+y*y)*.16); s+=k*texture(uMasc,p+o).r; w+=k;
    }
    float m=smoothstep(.38,.80,s/w)*uTemMasc;
    vec3 luz=textureLod(uCena,q,5.).rgb; float borda=m*(1.-smoothstep(.75,1.,s/w));
    vec3 g=v*mix(vec3(1.),vec3(.93,.97,1.06),.6)+luz*borda*.55;
    v=mix(v,mix(f,g,m),uTroca);
  }
  vec2 z=uv-.5; v*=1.-dot(z,z)*.42; c=vec4(v,1);
}`;
const F_NEVE = `#version 300 es
precision highp float; in vec2 uv; out vec4 c; uniform float uT,uAsp,uForca; ${RUIDO}
void main(){vec2 n=vec2(uv.x*uAsp,uv.y);
 float s=camada(n,uT,4.5,.22,.0)*.75+camada(n+5.,uT,8.,.17,.1)*.85+camada(n+11.,uT,14.,.12,.2)*.7;
 c=vec4(vec3(.96,.98,1.)*s*uForca,s*uForca);}`;
const COMUM = `
uniform mat4 uM; uniform vec2 uProj; uniform mat4 uH; uniform vec3 uBal; uniform float uA;
vec4 proj(vec3 p){float z=p.z;return vec4(-p.x*uProj.x,p.y*uProj.y,(-(${LONGE}.+${PERTO}.)*z-2.*${LONGE}.*${PERTO}.)/${LONGE - PERTO}.,-z);}`;
const V_SOLIDO = `#version 300 es
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec3 aC; layout(location=3) in vec2 aW;
out vec3 vN,vV,vC,vL; flat out float vM; ${COMUM}
void main(){vec3 p=(uH*vec4(aP,1)).xyz+uBal*aW.x; vec4 v=uM*vec4(p,1); vN=mat3(uM)*mat3(uH)*aN; vV=-v.xyz; vC=aC; vL=aP; vM=aW.y; gl_Position=proj(v.xyz);}`;
const F_SOLIDO = `#version 300 es
precision highp float; in vec3 vN,vV,vC,vL; flat in float vM; out vec4 o; uniform vec3 uCor,uLuz; uniform float uT; ${RUIDO}
void main(){
  vec3 n=normalize(vN),v=normalize(vV); if(dot(n,v)<0.) n=-n;
  vec3 L=normalize(vec3(.45,.75,.65)),h=normalize(L+v); float nl=dot(n,L),w=clamp(nl*.6+.4,0.,1.),nv=max(dot(n,v),0.); vec3 c=vC;
  if(vM<1.5){ // veludo
    c*=uCor; float g=ru(vL.xy*9.+vL.z*7.)*.5+ru(vL.zy*23.+vL.x*11.)*.5; vec3 b=c*(.72+.5*g);
    c=b*(.16+.98*w*w)+(c*1.6+.012)*pow(1.-nv,2.8)*.8*(.3+w)+c*pow(max(dot(n,h),0.),7.)*.22;
  } else if(vM<2.5) c*=.52+.46*w;
  else if(vM<3.5){ float g=ru(vec2(vL.x*5.+vL.z*4.,vL.y*2.2))*.6+ru(vL.xy*13.)*.4; c*=(.55+.75*g)*(.30+1.05*w*w); c+=vec3(.5,.38,.24)*pow(1.-nv,3.)*.35; }
  else if(vM<4.5){ float s=pow(max(dot(n,h),0.),90.),s2=pow(max(dot(n,normalize(vec3(-.6,.25,.7)+v)),0.),28.);
    c=c*(.12+.62*w*w)+vec3(1.,.05,.02)*(.13+.06*sin(uT*3.2))*nv+vec3(1.,.93,.88)*s*.95+vec3(1.,.5,.42)*s2*.22+vec3(.5,.02,.03)*pow(1.-nv,3.); }
  else { vec3 r=reflect(-v,n); float k=smoothstep(-.3,.9,r.y)+.6*pow(max(dot(r,L),0.),18.); c=mix(vec3(.30,.13,.02),vec3(1.,.80,.33),k*.8)+pow(max(dot(n,h),0.),60.); }
  o=vec4(pow(clamp(c*uLuz,0.,1.),vec3(vM<1.5||vM>2.5?.4545:1.)),1);
}`;
const V_FIOS = `#version 300 es
layout(location=0) in vec2 aF; layout(location=1) in vec3 aR; layout(location=2) in vec3 aD; layout(location=3) in vec4 aQ;
out float vT,vX,vS,vK; out vec3 vN; ${COMUM}
uniform vec3 uFora[19],uDentro[19],uBig[3]; uniform vec3 uGrav;
vec3 eixo(float t){
  float s=aQ.z,comp=aQ.x; vec3 p;
  if(aQ.w<1.5){ // pelo do gorro e do pompom
    p=aR+aD*comp*t+vec3(sin(s*40.+t*3.),cos(s*70.+t*2.),sin(s*90.))*.16*t; p=(uH*vec4(p,1)).xyz+uBal*aQ.w; p+=uGrav*t*t*comp*.22; return p;
  }
  if(aQ.w<2.5){ // barba
    float u=aR.x*17.999; int i=int(u); float f=u-float(i);
    vec3 A=mix(uDentro[i],uDentro[i+1],f),B=mix(uFora[i],uFora[i+1],f); vec3 r=mix(A,B,aR.y);
    float lado=abs(aR.x*2.-1.),cen=1.-smoothstep(.0,.92,lado);
    vec3 n=normalize(r-vec3(0.,r.y*.75-1.5,-3.5));
    float L=mix(1.3,9.2,cen)*comp*mix(.75,1.05,aR.y); float sobe=.30+.55*aR.z*mix(.5,1.,cen);
    r+=n*sobe*smoothstep(0.,.25,aR.y+.12);
    float o=sin(t*6.5+floor(aR.x*30.)*2.1+s*1.3)*.42*t+sin(t*11.+s*31.)*.14*t;
    p=r+n*(sin(t*2.6)*.95*mix(.35,1.,cen))+uGrav*L*t*uA; p.x+=o; p.x-=(r.x)*.42*t*t*cen; p.z+=.35*sin(s*50.+t*4.)*t; return p;
  }
  float g=sign(aR.x),a=abs(aR.x); vec3 C=g<0.?uBig[1]:uBig[2]; // bigode
  vec3 r=mix(uBig[0]+vec3(g*.12,-.15,.25),C+vec3(-g*.35,.95,.55),a); r.y+=(aR.y-.55)*1.05*(1.-a*.55); r.z+=.35+aR.z*.55;
  float L=mix(4.6,2.9,a)*comp*uA; vec3 d=normalize(vec3(g*1.,-.50-.3*(aR.y-.5),-.16));
  p=r+d*L*t; p.y+=(-.55*sin(t*3.1)+1.15*t*t*t)*.9; p.z+=.55*sin(t*2.8)-.8*t*t; p.y+=.12*sin(t*6.+s*6.28); return p;
}
void main(){
  float t=aF.y; vec3 p=eixo(t),q=eixo(min(1.,t+.06)),b=eixo(max(0.,t-.06));
  vec4 v=uM*vec4(p,1); vec3 tg=normalize(mat3(uM)*(q-b)),lado=normalize(cross(tg,normalize(v.xyz)));
  float lg=aQ.y; if(aQ.w>1.5&&aQ.w<2.5) lg*=mix(1.,.28,smoothstep(.45,.85,abs(aR.x*2.-1.)));
  float afina=aQ.w<1.5?(1.-t*t*.85):(1.-pow(t,2.4))*smoothstep(-.15,.25,t+.06); float esc=length(uM[0].xyz);
  v.xyz+=lado*aF.x*lg*.5*afina*esc*min(1.,uA*1.5);
  vec3 fora=aQ.w<1.5?mat3(uM)*mat3(uH)*aD:mat3(uM)*normalize(p-vec3(0.,p.y*.8-1.,-5.));
  vN=normalize(normalize(fora)+lado*aF.x*.55); vT=t; vX=aF.x; vS=aQ.z; vK=aQ.w<1.5?0.:(aQ.w<2.5?1.+aR.z:2.4); gl_Position=proj(v.xyz);
}`;
const F_FIOS = `#version 300 es
precision highp float; in float vT,vX,vS,vK; in vec3 vN; out vec4 o; uniform vec3 uLuz; ${RUIDO}
void main(){
  vec3 n=normalize(vN),L=normalize(vec3(.45,.75,.65)); float w=clamp(dot(n,L)*.55+.45,0.,1.);
  float fi=ru(vec2(vX*(vK>.5?7.:3.)+vS*90.,vT*2.+vS*30.)); // risquinhos: a mecha parece feita de fios
  float raiz=vK<.5?mix(.70,1.,smoothstep(0.,.7,vT)):mix(.70,1.,smoothstep(0.,.35,vT)); if(vK>.5&&vK<1.2) raiz*=.90;
  vec3 c=mix(vec3(.76,.78,.86),vec3(1.,.99,.97),w)*(.72+.36*w)*raiz*(.82+.26*fi)*(.93+.12*vS);
  c+=vec3(.10)*pow(max(n.z,0.),3.)*w; o=vec4(clamp(c*uLuz,0.,1.),1);
}`;
const V_ROSTO = `#version 300 es
layout(location=0) in vec3 aP; out vec3 vP; ${COMUM} void main(){vP=aP; gl_Position=proj((uM*vec4(aP,1)).xyz);}`;
const F_SOMBRA = `#version 300 es
precision highp float; in vec3 vP; out vec4 o; uniform vec4 uS; uniform vec3 uNz;
void main(){float g=uS.x*smoothstep(uS.w-3.4,uS.w+.4,vP.y+(vP.z-4.5)*-.17)*.60; float n=uS.y*(1.-smoothstep(.9,2.5,length(vP-uNz)))*.42;
 float b=uS.z*smoothstep(-1.2,-3.6,vP.y)*.12; o=vec4(vec3(.10,.03,.02)*0.,max(g,max(n,b)));}`;
const V_LUVA = `#version 300 es
in vec2 a; out vec2 p; uniform vec4 uCx; uniform float uAsp; void main(){p=mix(uCx.xy,uCx.zw,a*.5+.5); gl_Position=vec4(1.-2.*p.x/uAsp,1.-2.*p.y,0,1);}`;
const F_LUVA = `#version 300 es
precision highp float; in vec2 p; out vec4 o; uniform vec3 uP[21]; uniform float uS,uA,uPx; uniform vec3 uCor,uLuz; ${RUIDO}
const int A[24]=int[24](1,2,3, 5,6,7, 9,10,11, 13,14,15, 17,18,19, 0,0,0,0,0, 5,9,13, 2);
const int B[24]=int[24](2,3,4, 6,7,8, 10,11,12, 14,15,16, 18,19,20, 1,5,9,13,17, 9,13,17, 5);
void main(){
  float d=1e3,sw=0.,alt=-1e3,k=26./uS; vec3 n=vec3(0.); vec2 tx=vec2(0.);
  for(int i=0;i<24;i++){
    vec3 a=uP[A[i]],b=uP[B[i]]; bool palma=i>14; float ra=palma?.27:.132,rb=palma?.25:.124; if(i<3){ra=.165;rb=.14;} if(i==15) ra=rb=.22; if(i==23) ra=rb=.19;
    if(!palma&&i%3==2) b+= (b-a)*.16;
    vec2 e=b.xy-a.xy,q=p-a.xy; float h=clamp(dot(q,e)/max(dot(e,e),1e-9),0.,1.),r=mix(ra,rb,h)*uS*uA; vec2 f=q-e*h; float l=length(f);
    d=min(d,l-r)-.0; float x=clamp(l/r,0.,1.),z=mix(a.z,b.z,h)*-.55+r*sqrt(max(0.,1.-x*x));
    if(l<r*1.25){ float w=exp((z-uS*.2)*k)*smoothstep(1.25,.8,l/r); vec3 m=vec3(f/r,sqrt(max(.02,1.-x*x))); n+=m*w; sw+=w; if(z>alt){alt=z; vec2 u=normalize(e+1e-6); tx=vec2(dot(q,u),dot(q,vec2(-u.y,u.x)))/uS;} }
  }
  float al=smoothstep(uPx,-uPx,d); n=normalize(n+vec3(0,0,1e-4)); n.y=-n.y; n.x=-n.x;
  vec3 L=normalize(vec3(.45,.75,.65)); float w=clamp(dot(n,L)*.6+.4,0.,1.);
  vec2 g=tx*vec2(30.,24.); float tr=abs(fract(g.y)-.5)*2.; float pt=.5+.5*sin((g.x+tr*.9)*6.2832); float tric=mix(.74,1.08,pt*.65+.35*(1.-tr*tr)); // ponto de tricô
  tric=mix(tric,.95,smoothstep(.004,.0009,uS*.02));
  vec3 c=uCor*tric*(.25+1.05*w*w)+uCor*1.3*pow(1.-n.z,2.5)*.7;
  c=pow(clamp(c*uLuz,0.,1.),vec3(.4545));
  // punho de pelo
  vec2 ei=normalize(uP[0].xy-mix(uP[5].xy,uP[17].xy,.5)),la=vec2(-ei.y,ei.x),ce=uP[0].xy+ei*uS*.10; float lg=uS*.33*uA; vec2 q=p-ce; float hx=clamp(dot(q,la),-lg,lg); vec2 f=q-la*hx;
  float ang=atan(f.y,f.x),pelo=ru(vec2(hx/uS*26.+ang*4.,ang*6.))*.055+ru(p/uS*48.)*.03; float rc=(.185*uA)*uS+pelo*uS-.03*uS,dc=length(f)-rc;
  if(dc<uPx){ float x=clamp(length(f)/rc,0.,1.); vec3 m=vec3(f.x/rc,-f.y/rc,sqrt(max(.0,1.-x*x))); m.x=-m.x; float y=clamp(dot(m,L)*.55+.45,0.,1.);
    float fi=ru(vec2(dot(q,la)/uS*70.,dot(q,ei)/uS*16.))*.6+ru(p/uS*60.)*.4; vec3 b=mix(vec3(.62,.64,.72),vec3(1.,.985,.96),y)*(.58+.46*y)*(.76+.34*fi); float a2=smoothstep(uPx,-uPx,dc);
    c=mix(c,b*uLuz,a2); al=max(al,a2); }
  o=vec4(c*al,al);
}`;
const V_BRILHO = `#version 300 es
in vec4 a; in vec4 b; out vec4 c; uniform float uAlt; void main(){gl_Position=vec4(-a.x,a.y,0,1); gl_PointSize=a.z*uAlt; c=vec4(b.rgb,a.w);}`;
const F_BRILHO = `#version 300 es
precision highp float; in vec4 c; out vec4 o; void main(){vec2 p=gl_PointCoord*2.-1.; float r=length(p);
 float g; if(c.a<0.) g=pow(max(0.,1.-r),2.2)*-c.a; else g=(pow(max(0.,1.-r),3.)*.9+max(0.,1.-r)*(.05/(abs(p.x)+.05)*.05/(abs(p.y)+.05))*2.2)*c.a; o=vec4(c.rgb*g,0.);}`;

// ---------- cenário de neve ----------
function pintarCenario(l, a) {
  const c = new OffscreenCanvas(l, a), g = c.getContext('2d'), r = sorteio(99);
  const grad = (x0, y0, x1, y1, ...cs) => { const q = g.createLinearGradient(x0, y0, x1, y1); cs.forEach(([p, k]) => q.addColorStop(p, k)); return q; };
  const halo = (x, y, raio, cor) => { const q = g.createRadialGradient(x, y, 0, x, y, raio); q.addColorStop(0, cor); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(x - raio, y - raio, raio * 2, raio * 2); };
  g.fillStyle = grad(0, 0, 0, a * 0.75, [0, '#071233'], [0.45, '#16346b'], [0.8, '#4a6fa8'], [1, '#c39ab0']); g.fillRect(0, 0, l, a);
  g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 150; i++) { g.fillStyle = `rgba(255,255,255,${0.2 + r() * 0.7})`; const s = 0.5 + r() * r() * 1.8; g.beginPath(); g.arc(r() * l, r() * a * 0.5, s, 0, 7); g.fill(); }
  g.filter = `blur(${l / 90}px)`; // aurora
  for (let k = 0; k < 3; k++) for (let x = 0; x < l; x += 8) {
    const y = a * (0.17 + k * 0.07) + Math.sin(x / l * 7 + k * 2) * a * 0.05, h = a * (0.13 + 0.05 * Math.sin(x / l * 23 + k));
    g.fillStyle = grad(0, y - h, 0, y, [0, 'rgba(60,220,170,0)'], [1, ['rgba(60,230,170,.17)', 'rgba(70,170,230,.14)', 'rgba(150,110,230,.10)'][k]]); g.fillRect(x, y - h, 8, h);
  }
  g.filter = 'none'; halo(l * 0.83, a * 0.17, a * 0.34, 'rgba(255,244,210,.40)');
  g.globalCompositeOperation = 'source-over'; g.fillStyle = '#fff6dc'; g.beginPath(); g.arc(l * 0.83, a * 0.17, a * 0.047, 0, 7); g.fill();
  const serra = (y, amp, cor, neve, f) => { // montanhas
    const pts = []; for (let i = 0; i <= 60; i++) { const x = i / 60; pts.push([x * l, a * (y - amp * Math.abs(Math.sin(x * f + 0.7) * 0.7 + Math.sin(x * f * 2.7) * 0.3) - r() * 0.008)]); }
    g.beginPath(); g.moveTo(0, a); pts.forEach((p) => g.lineTo(...p)); g.lineTo(l, a); g.fillStyle = grad(0, a * (y - amp), 0, a * y, [0, neve], [0.55, cor], [1, cor]); g.fill();
  };
  serra(0.60, 0.25, '#4a6596', '#dfe9fb', 5.2); serra(0.64, 0.15, '#36517f', '#b9cbea', 8.6);
  const colina = (y, amp, f, fase, c0, c1) => { g.beginPath(); g.moveTo(0, a); for (let x = 0; x <= l; x += 6) g.lineTo(x, a * (y + amp * Math.sin((x / l) * f + fase))); g.lineTo(l, a); g.fillStyle = grad(0, a * (y - amp), 0, a, [0, c0], [1, c1]); g.fill(); };
  const pinheiro = (x, y, h, luzes) => {
    g.fillStyle = '#2b1a12'; g.fillRect(x - h * 0.025, y - h * 0.1, h * 0.05, h * 0.12);
    for (let k = 0; k < 6; k++) {
      const b = y - h * 0.08 - k * h * 0.145, w = h * 0.30 * (1 - k * 0.145), t = b - h * 0.27;
      g.beginPath(); g.moveTo(x, t); g.quadraticCurveTo(x + w * 0.35, b - h * 0.07, x + w, b); g.quadraticCurveTo(x, b + h * 0.055, x - w, b); g.quadraticCurveTo(x - w * 0.35, b - h * 0.07, x, t);
      g.fillStyle = grad(x - w, 0, x + w, 0, [0, '#0d2b2c'], [0.6, '#1d5145'], [1, '#2a6a58']); g.fill();
      g.beginPath(); g.moveTo(x, t); g.quadraticCurveTo(x + w * 0.35, b - h * 0.07, x + w, b); g.quadraticCurveTo(x + w * 0.55, b - h * 0.028, x + w * 0.3, b - h * 0.055); g.quadraticCurveTo(x, b - h * 0.02, x - w * 0.32, b - h * 0.052); g.quadraticCurveTo(x - w * 0.6, b - h * 0.02, x - w, b); g.quadraticCurveTo(x - w * 0.35, b - h * 0.07, x, t);
      g.fillStyle = grad(0, t, 0, b, [0, '#ffffff'], [1, '#b9d0ee']); g.fill();
    }
    if (luzes) { g.globalCompositeOperation = 'lighter'; const cs = ['255,190,80', '255,70,60', '90,220,130', '110,170,255', '255,220,150'];
      for (let i = 0; i < 46; i++) { const v = r(), px = x + (r() * 2 - 1) * h * 0.27 * (1 - v), py = y - h * 0.1 - v * h * 0.82, k = cs[i % 5]; halo(px, py, h * 0.05, `rgba(${k},.55)`); g.fillStyle = `rgb(${k})`; g.beginPath(); g.arc(px, py, h * 0.008, 0, 7); g.fill(); }
      halo(x, y - h * 1.03, h * 0.2, 'rgba(255,220,120,.9)'); g.globalCompositeOperation = 'source-over'; }
  };
  colina(0.66, 0.02, 6, 0.4, '#a9c2e6', '#8aa8d6');
  for (let i = 0; i < 26; i++) pinheiro(((i + r() * 0.8) / 26) * l, a * (0.665 + r() * 0.02), a * (0.10 + r() * 0.08));
  colina(0.72, 0.025, 4.2, 2.2, '#dbe8fb', '#a4bfe6');
  { // cabana
    const x = l * 0.13, y = a * 0.75, w = l * 0.15, h = a * 0.13;
    g.fillStyle = grad(0, y - h, 0, y, [0, '#6b3f25'], [1, '#432413']); g.fillRect(x, y - h, w, h);
    g.strokeStyle = 'rgba(20,8,2,.45)'; g.lineWidth = a * 0.002; for (let k = 1; k < 7; k++) { g.beginPath(); g.moveTo(x, y - (h * k) / 7); g.lineTo(x + w, y - (h * k) / 7); g.stroke(); }
    g.fillStyle = '#7a4a3a'; g.fillRect(x + w * 0.72, y - h * 2.05, w * 0.12, h * 0.7); g.fillStyle = '#fff'; g.fillRect(x + w * 0.70, y - h * 2.1, w * 0.16, h * 0.12);
    g.beginPath(); g.moveTo(x - w * 0.12, y - h * 0.95); g.lineTo(x + w * 0.5, y - h * 1.95); g.lineTo(x + w * 1.12, y - h * 0.95); g.quadraticCurveTo(x + w * 0.9, y - h * 0.8, x + w * 0.75, y - h * 0.93); g.quadraticCurveTo(x + w * 0.5, y - h * 0.78, x + w * 0.3, y - h * 0.93); g.quadraticCurveTo(x + w * 0.05, y - h * 0.8, x - w * 0.12, y - h * 0.95);
    g.fillStyle = grad(0, y - h * 2, 0, y - h * 0.8, [0, '#ffffff'], [1, '#bdd2f0']); g.fill();
    for (const k of [0.12, 0.66]) { g.fillStyle = grad(0, y - h * 0.7, 0, y - h * 0.3, [0, '#ffe9a8'], [1, '#ffb347']); g.fillRect(x + w * k, y - h * 0.68, w * 0.2, h * 0.36); g.strokeStyle = '#3a1f10'; g.lineWidth = a * 0.004; g.strokeRect(x + w * k, y - h * 0.68, w * 0.2, h * 0.36); g.beginPath(); g.moveTo(x + w * (k + 0.1), y - h * 0.68); g.lineTo(x + w * (k + 0.1), y - h * 0.32); g.stroke(); }
    g.fillStyle = '#8c1c1c'; g.fillRect(x + w * 0.41, y - h * 0.66, w * 0.17, h * 0.66);
    g.globalCompositeOperation = 'lighter'; halo(x + w * 0.22, y - h * 0.5, h * 1.3, 'rgba(255,170,70,.38)'); halo(x + w * 0.76, y - h * 0.5, h * 1.3, 'rgba(255,170,70,.38)'); g.globalCompositeOperation = 'source-over';
  }
  pinheiro(l * 0.06, a * 0.80, a * 0.42); pinheiro(l * 0.35, a * 0.77, a * 0.27); pinheiro(l * 0.68, a * 0.77, a * 0.25); pinheiro(l * 0.95, a * 0.82, a * 0.48);
  pinheiro(l * 0.82, a * 0.82, a * 0.44, true);
  colina(0.82, 0.02, 5, 1, '#f4f8ff', '#b4cbee');
  g.globalCompositeOperation = 'lighter'; halo(l * 0.82, a * 0.86, a * 0.25, 'rgba(255,180,90,.28)'); halo(l * 0.21, a * 0.84, a * 0.2, 'rgba(255,170,80,.25)');
  // leve desfoque de lente: a pessoa fica em primeiro plano
  const d = new OffscreenCanvas(l, a), e = d.getContext('2d'); e.filter = `blur(${l / 900}px)`; e.drawImage(c, 0, 0); return d;
}

// ---------- cena ----------
export class CenaRA {
  constructor(canvas, largura = 1280, altura = 720) {
    this.canvas = canvas; this.aspecto = largura / altura; canvas.width = largura; canvas.height = altura;
    this.vestidas = new Map(); this.estados = new Map(); // `${rosto}:${peça}` -> { ini, fim }
    this.rostos = []; this.maos = []; this.quadros = []; this.mascaras = []; this.brilhos = []; this.proximo = 1;
    this.nevando = false; this.forcaNeve = 0; this.trocaFundo = false; this.forcaFundo = 0; this.atraso = 90; this.luz = [1, 1, 1]; this.ultimo = 0;
    this.pequeno = new OffscreenCanvas(16, 9).getContext('2d', { willReadFrequently: true });
    this.aoPerder = (e) => { e.preventDefault(); this.perdido = true; };
    this.aoVoltar = () => { this.perdido = false; this.montar(); };
    canvas.addEventListener('webglcontextlost', this.aoPerder); canvas.addEventListener('webglcontextrestored', this.aoVoltar);
    this.gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
    if (!this.gl) throw new Error('Este navegador não abriu o WebGL2 para o espelho');
    this.montar();
  }

  montar() {
    const g = this.gl; this.quadros = []; this.mascaras = [];
    const prog = (v, f) => {
      const p = g.createProgram();
      for (const [t, s] of [[g.VERTEX_SHADER, v], [g.FRAGMENT_SHADER, f]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p, h); }
      g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(p));
      const u = {}; for (let i = 0; i < g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i++) { const n = g.getActiveUniform(p, i).name; u[n.replace('[0]', '')] = g.getUniformLocation(p, n); }
      return { p, u };
    };
    this.pr = { fundo: prog(V_TELA, F_FUNDO), neve: prog(V_TELA, F_NEVE), solido: prog(V_SOLIDO, F_SOLIDO), fios: prog(V_FIOS, F_FIOS), rosto: prog(V_ROSTO, F_SOMBRA), luva: prog(V_LUVA, F_LUVA), brilho: prog(V_BRILHO, F_BRILHO) };
    const buf = (d, alvo = g.ARRAY_BUFFER, uso = g.STATIC_DRAW) => { const b = g.createBuffer(); g.bindBuffer(alvo, b); g.bufferData(alvo, d, uso); return b; };
    const vao = (fn) => { const v = g.createVertexArray(); g.bindVertexArray(v); fn(); g.bindVertexArray(null); return v; };
    const at = (i, n, passo, ini, div = 0) => { g.enableVertexAttribArray(i); g.vertexAttribPointer(i, n, g.FLOAT, false, passo * 4, ini * 4); if (div) g.vertexAttribDivisor(i, div); };
    const tela = buf(new Float32Array([-1, -1, 3, -1, -1, 3])), quadra = buf(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]));
    const doisD = (pr, b) => vao(() => { g.bindBuffer(g.ARRAY_BUFFER, b); const l = g.getAttribLocation(pr.p, 'a'); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 2, g.FLOAT, false, 0, 0); });
    this.vFundo = doisD(this.pr.fundo, tela); this.vNeve = doisD(this.pr.neve, tela); this.vLuva = doisD(this.pr.luva, quadra);
    const solido = (m) => ({ n: m.i.length, vao: vao(() => { buf(new Float32Array(m.v)); at(0, 3, 11, 0); at(1, 3, 11, 3); at(2, 3, 11, 6); at(3, 2, 11, 9); buf(new Uint16Array(m.i), g.ELEMENT_ARRAY_BUFFER); }) });
    const SEG = 7, fita = []; for (let i = 0; i <= SEG; i++) fita.push(-1, i / SEG, 1, i / SEG);
    const bFita = buf(new Float32Array(fita)); this.nFita = fita.length / 2;
    const fios = (d) => ({ n: d.length / 10, vao: vao(() => { g.bindBuffer(g.ARRAY_BUFFER, bFita); at(0, 2, 2, 0); buf(d); at(1, 3, 10, 0, 1); at(2, 3, 10, 3, 1); at(3, 4, 10, 6, 1); }) });
    this.geo = { gorro: solido(geoGorro()), chifres: solido(geoChifres()), nariz: solido(geoNariz()), cranio: solido(geoCranio()), pelo: fios(fiosGorro()), barba: fios(fiosBarba()) };
    // têmporas por último na lista: elas recebem sombra, mas não escondem o pelo do gorro
    const meio = [], temporas = [];
    for (let i = 0; i < TRIANGULOS.length; i += 3) { const t = [...TRIANGULOS.subarray(i, i + 3)]; (t.some((k) => VERTICES[k * 3 + 1] > 2 && Math.abs(VERTICES[k * 3]) > 5.4) ? temporas : meio).push(t); }
    this.nMeio = meio.length * 3;
    this.vRosto = vao(() => { this.bRosto = buf(VERTICES, g.ARRAY_BUFFER, g.DYNAMIC_DRAW); at(0, 3, 3, 0); buf(new Uint16Array([...meio, ...temporas].flat()), g.ELEMENT_ARRAY_BUFFER); });
    this.bBrilho = g.createBuffer(); this.vBrilho = vao(() => { g.bindBuffer(g.ARRAY_BUFFER, this.bBrilho); for (const [n, o] of [['a', 0], ['b', 16]]) { const l = g.getAttribLocation(this.pr.brilho.p, n); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 4, g.FLOAT, false, 32, o); } });
    this.texCena = null; this.texVazia = this.textura(); g.texImage2D(g.TEXTURE_2D, 0, g.R8, 1, 1, 0, g.RED, g.UNSIGNED_BYTE, new Uint8Array([0]));
  }

  textura(mip = false) {
    const g = this.gl, t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, mip ? g.LINEAR_MIPMAP_LINEAR : g.LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE); return t;
  }

  /** Guarda um quadro da câmera com a hora em que chegou. */
  receberQuadro(video, t) {
    if (this.perdido || !video.videoWidth) return;
    const g = this.gl; let q;
    if (this.quadros.length >= 8) q = this.quadros.shift(); else q = { tex: this.textura() };
    g.bindTexture(g.TEXTURE_2D, q.tex); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, video);
    q.t = t; this.quadros.push(q);
    if (!(this.tLuz > t - 1000)) { // a peça acompanha a luz da sala
      this.tLuz = t; this.pequeno.drawImage(video, 0, 0, 16, 9); const d = this.pequeno.getImageData(0, 0, 16, 9).data, m = [0, 0, 0];
      for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) m[k] += d[i + k] / 144 / 255;
      const y = 0.3 * m[0] + 0.59 * m[1] + 0.11 * m[2], f = lerp(0.80, 1.06, suave(0.05, 0.45, y));
      const alvo = m.map((x) => f * prende(1 + (x / (y || 1) - 1) * 0.3, 0.88, 1.12)); this.luz = this.luz.map((x, k) => lerp(x, alvo[k], 0.5));
    }
  }

  receberRostos(lista, t, rec) {
    const livres = new Set(this.rostos), asp = this.aspecto;
    for (const { lm, matriz } of lista) {
      if (rec && rec.w < 0.999) for (let i = 0; i < N_LM; i++) { lm[i * 2] = rec.x + lm[i * 2] * rec.w; lm[i * 2 + 1] = rec.y + lm[i * 2 + 1] * rec.h; }
      const pose = poseNoQuadro(matriz, rec, asp);
      const cx = lm[2], cy = lm[3], larg = Math.max(0.02, Math.hypot(lm[454 * 2] - lm[234 * 2], (lm[454 * 2 + 1] - lm[234 * 2 + 1]) / asp));
      let melhor = null, dist = larg * 1.6;
      for (const r of livres) { const d = Math.hypot(r.cx - cx, (r.cy - cy) / asp); if (d < dist) { dist = d; melhor = r; } }
      if (melhor) livres.delete(melhor);
      else { melhor = { id: this.proximo++, hist: [], fp: new UmEuro(1.6, 0.06), fq: new UmEuro(1.5, 1.6), fs: new UmEuro(0.8, 0.5), bal: [0, 0, 0], vel: [0, 0, 0], nasce: t }; this.rostos.push(melhor); }
      melhor.forma = formatoDoRosto(lm, pose, asp, melhor.forma);
      const q = melhor.hist.length ? quat.mistura(melhor.hist.at(-1).q, pose.q, 1) : pose.q;
      melhor.hist.push({ t, p: [...melhor.fp.passa(pose.p, t)], q: norma(melhor.fq.passa(q, t)), s: melhor.fs.passa([pose.s], t)[0] });
      if (melhor.hist.length > 6) melhor.hist.shift();
      Object.assign(melhor, { cx, cy, larg, alto: (lm[152 * 2 + 1] - lm[10 * 2 + 1]), t, caixa: { x: cx - larg / 2, y: lm[21], w: larg, h: lm[305] - lm[21] } });
    }
    this.rostos = this.rostos.filter((r) => t - r.t < 450);
    for (const k of this.estados.keys()) if (!k.endsWith(':luvas') && !this.rostos.some((r) => k.startsWith(r.id + ':'))) this.estados.delete(k);
  }

  receberMaos(lista, t, rec) {
    const livres = new Set(this.maos), asp = this.aspecto;
    for (const m of lista) {
      if (rec && rec.w < 0.999) for (let i = 0; i < 21; i++) { m.lm[i * 3] = rec.x + m.lm[i * 3] * rec.w; m.lm[i * 3 + 1] = rec.y + m.lm[i * 3 + 1] * rec.h; m.lm[i * 3 + 2] *= rec.w; }
      const v = Array.from(m.lm, (x, i) => (i % 3 === 1 ? x : x * asp)); // unidade: altura do quadro
      const s = tamanhoMao(v); let melhor = null, dist = Math.max(0.1, s * 1.8);
      for (const r of livres) { const d = Math.hypot(r.v[27] - v[27], r.v[28] - v[28]); if (d < dist) { dist = d; melhor = r; } }
      if (melhor) livres.delete(melhor); else { melhor = { id: this.proximo++, hist: [], f: new UmEuro(2.5, 2.2, 3), nasce: t }; this.maos.push(melhor); }
      melhor.v = v; melhor.t = t; melhor.gesto = m.gesto; melhor.nota = m.nota;
      melhor.hist.push({ t, v: [...melhor.f.passa(v, t)] }); if (melhor.hist.length > 6) melhor.hist.shift();
    }
    this.maos = this.maos.filter((r) => t - r.t < 350);
  }

  receberMascara({ w, h, dados }, t) {
    if (this.perdido) return;
    const g = this.gl, m = this.mascaras.length >= 3 ? this.mascaras.shift() : { tex: this.textura() };
    g.bindTexture(g.TEXTURE_2D, m.tex); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, g.R8, w, h, 0, g.RED, g.UNSIGNED_BYTE, dados); m.t = t; this.mascaras.push(m);
  }

  vestir(peca, cor = 'vermelho') {
    if (peca === 'nenhuma') { this.vestidas.clear(); return; }
    if (peca === 'neve') { this.nevando = true; return; }
    if (!PECAS.includes(peca)) throw new Error('Peça desconhecida: ' + peca);
    if (peca === 'gorro') this.vestidas.delete('chifres');
    if (peca === 'chifres') this.vestidas.delete('gorro');
    const antes = this.vestidas.get(peca), nova = CORES[cor] || tomLivre(cor) ? cor : 'vermelho';
    this.vestidas.set(peca, nova);
    if (antes && antes !== nova) for (const k of [...this.estados.keys()]) if (k.endsWith(':' + peca)) this.estados.delete(k); // troca de cor também faz mágica
  }

  /** 0..1 com um pequeno exagero no fim; dispara as faíscas quando a peça nasce. */
  aparicao(dono, peca, agora, faisca) {
    const k = dono.id + ':' + peca, quer = this.vestidas.has(peca); let e = this.estados.get(k);
    if (!e) { if (!quer) return 0; e = { ini: agora, cor: this.vestidas.get(peca) }; this.estados.set(k, e); faisca?.(); }
    if (quer) { if (e.fim) { e.ini = agora; e.fim = 0; faisca?.(); } e.cor = this.vestidas.get(peca); const x = prende((agora - e.ini) / 650, 0, 1) - 1; return 1 + 2.4 * x ** 3 + 1.4 * x * x; }
    if (!e.fim) e.fim = agora;
    const y = 1 - (agora - e.fim) / 260; if (y <= 0) { this.estados.delete(k); return 0; } return y * y;
  }

  faiscas(x, y, raio, n) { // x, y em NDC
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.283, d = Math.sqrt(Math.random()) * raio, v = 0.15 + Math.random() * 0.5;
      this.brilhos.push({ x: x + (Math.cos(a) * d) / this.aspecto, y: y + Math.sin(a) * d, vx: (Math.cos(a) * v * raio * 1.6) / this.aspecto, vy: Math.sin(a) * v * raio * 1.6 + 0.1, t: -Math.random() * 0.25, vida: 0.6 + Math.random() * 0.8, tam: 0.018 + Math.random() * 0.045, cor: [[1, 0.82, 0.38], [1, 0.95, 0.8], [1, 0.6, 0.3]][i % 3] });
    }
    if (this.brilhos.length > 700) this.brilhos.splice(0, this.brilhos.length - 700);
  }

  naHora(hist, T, mistura) { // pose no instante do quadro mostrado
    const u = hist.at(-1); if (T >= u.t || hist.length === 1) return u; if (T <= hist[0].t) return hist[0];
    let i = hist.length - 2; while (hist[i].t > T) i--; const a = hist[i], b = hist[i + 1]; return mistura(a, b, (T - a.t) / (b.t - a.t));
  }

  projetar(M, p) { const c = [0, 1, 2].map((k) => M[k] * p[0] + M[4 + k] * p[1] + M[8 + k] * p[2] + M[12 + k]); return [(c[0] * F) / this.aspecto / -c[2], (c[1] * F) / -c[2]]; }

  desenhar(agora = performance.now()) {
    if (this.perdido || !this.quadros.length) return false;
    const g = this.gl, dt = prende((agora - this.ultimo) / 1000, 0.001, 0.05), seg = (agora / 1000) % 3600; this.ultimo = agora;
    const T = agora - this.atraso;
    let quadro = this.quadros[0]; for (const q of this.quadros) if (q.t <= T) quadro = q; const Tq = quadro.t;
    this.forcaNeve += ((this.nevando ? 1 : 0) - this.forcaNeve) * Math.min(1, dt * 2.5); this.forcaFundo += ((this.trocaFundo && this.mascaras.length ? 1 : 0) - this.forcaFundo) * Math.min(1, dt * 4);
    g.viewport(0, 0, this.canvas.width, this.canvas.height); g.depthMask(true); g.disable(g.CULL_FACE); g.disable(g.BLEND); g.disable(g.DEPTH_TEST); g.clear(g.DEPTH_BUFFER_BIT);
    const tex = (n, t, u) => { g.activeTexture(g.TEXTURE0 + n); g.bindTexture(g.TEXTURE_2D, t); g.uniform1i(u, n); };
    { // vídeo e cenário
      if ((this.trocaFundo || this.forcaFundo > 0.01) && !this.texCena) { this.texCena = this.textura(true); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, g.RGBA, g.UNSIGNED_BYTE, pintarCenario(1280, Math.round(1280 / this.aspecto))); g.generateMipmap(g.TEXTURE_2D); }
      const { p, u } = this.pr.fundo; g.useProgram(p); tex(1, (this.mascaras.reduce((a, m) => (!a || Math.abs(m.t - Tq) < Math.abs(a.t - Tq) ? m : a), null) ?? { tex: this.texVazia }).tex, u.uMasc); tex(2, this.texCena ?? this.texVazia, u.uCena); tex(0, quadro.tex, u.uVideo);
      g.uniform2f(u.uPx, 1 / 960, this.aspecto / 960); g.uniform1f(u.uTroca, this.forcaFundo > 0.995 ? 1 : this.forcaFundo); g.uniform1f(u.uT, seg); g.uniform1f(u.uAsp, this.aspecto); g.uniform1f(u.uTemMasc, this.mascaras.length ? 1 : 0);
      g.bindVertexArray(this.vFundo); g.drawArrays(g.TRIANGLES, 0, 3); g.activeTexture(g.TEXTURE0);
    }
    this.halos = [];
    const vivos = this.rostos.filter((r) => r.hist.length).map((r) => this.prepararRosto(r, Tq, agora, dt)).filter((d) => d.alguma);
    if (vivos.length) this.desenharRostos(vivos, seg);
    this.desenharLuvas(Tq, agora);
    g.enable(g.BLEND); g.disable(g.DEPTH_TEST);
    this.desenharBrilhos(dt);
    if (this.forcaNeve > 0.01) { const { p, u } = this.pr.neve; g.useProgram(p); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.uniform1f(u.uT, seg); g.uniform1f(u.uAsp, this.aspecto); g.uniform1f(u.uForca, this.forcaNeve * 0.9); g.bindVertexArray(this.vNeve); g.drawArrays(g.TRIANGLES, 0, 3); }
    g.bindVertexArray(null); return true;
  }

  prepararRosto(r, Tq, agora, dt) {
    const pose = this.naHora(r.hist, Tq, (a, b, k) => ({ p: a.p.map((x, i) => lerp(x, b.p[i], k)), q: quat.mistura(a.q, b.q, k), s: lerp(a.s, b.s, k) }));
    const M = matrizDe(pose), inv = [-pose.q[0], -pose.q[1], -pose.q[2], pose.q[3]];
    // ponta do gorro: mola puxada pela gravidade e pela aceleração da cabeça
    const cab = quat.gira(pose.q, [0, 18, 0]).map((x, k) => x * pose.s + pose.p[k]), v = r.cab ? cab.map((x, k) => prende((x - r.cab[k]) / dt, -150, 150)) : [0, 0, 0]; r.cab = cab;
    const baixo = quat.gira(inv, [0, -1, 0]), puxa = quat.gira(inv, v.map((x) => -x * 0.06)), alvo = [baixo[0] * 5 + puxa[0], (baixo[1] + 1) * 5 + puxa[1], baixo[2] * 4 + puxa[2]];
    for (let k = 0; k < 3; k++) { r.vel[k] += ((alvo[k] - r.bal[k]) * 70 - r.vel[k] * 7) * dt; r.bal[k] = prende(r.bal[k] + r.vel[k] * dt, -7, 7); }
    const fo = r.forma, pt = (i) => [fo[i * 3], fo[i * 3 + 1], fo[i * 3 + 2]], raio = r.alto * 1.1;
    const larg = prende((fo[454 * 3] - fo[234 * 3]) / 15.33, 0.9, 1.14), testa = prende(fo[31] - 8.26, -1.4, 1.4);
    const solta = (p, k, n) => () => this.faiscas(...this.projetar(M, p), raio * k, n);
    const a = { gorro: this.aparicao(r, 'gorro', agora, solta([0, 13, 0], 1.3, 110)), chifres: this.aparicao(r, 'chifres', agora, solta([0, 15, 0], 1.4, 110)), nariz: this.aparicao(r, 'nariz', agora, solta(pt(4), 0.45, 40)), barba: this.aparicao(r, 'barba', agora, solta([0, -10, 4], 1.0, 110)) };
    const cor = (p) => CORES[this.estados.get(r.id + ':' + p)?.cor ?? 'vermelho'];
    return { r, M, pt, a, cor, larg, testa, baixo, alguma: a.gorro + a.chifres + a.nariz + a.barba > 0.001 };
  }

  desenharRostos(vivos, seg) {
    const g = this.gl, asp = this.aspecto, I = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
    const usar = (pr, d, H = I, A = 1, bal = [0, 0, 0]) => { const { p, u } = pr; g.useProgram(p); g.uniformMatrix4fv(u.uM, false, d.M); g.uniform2f(u.uProj, F / asp, F); if (u.uH) g.uniformMatrix4fv(u.uH, false, H); if (u.uBal) g.uniform3fv(u.uBal, bal); if (u.uA) g.uniform1f(u.uA, A); if (u.uLuz) g.uniform3fv(u.uLuz, this.luz); if (u.uT) g.uniform1f(u.uT, seg); return u; };
    const malha = (m) => { g.bindVertexArray(m.vao); g.drawElements(g.TRIANGLES, m.n, g.UNSIGNED_SHORT, 0); };
    const fios = (m) => { g.bindVertexArray(m.vao); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, this.nFita, m.n); };
    const rosto = (forma, temporas = true) => { g.bindVertexArray(this.vRosto); g.bindBuffer(g.ARRAY_BUFFER, this.bRosto); g.bufferSubData(g.ARRAY_BUFFER, 0, forma); g.drawElements(g.TRIANGLES, temporas ? TRIANGULOS.length : this.nMeio, g.UNSIGNED_SHORT, 0); };
    g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL);
    for (const d of vivos) { // sombra das peças na pele
      g.enable(g.BLEND); g.blendFunc(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA);
      const u = usar(this.pr.rosto, d); g.uniform4f(u.uS, prende(d.a.gorro, 0, 1), prende(d.a.nariz, 0, 1), prende(d.a.barba, 0, 1), 8.3 + d.testa); g.uniform3fv(u.uNz, d.pt(4)); rosto(d.r.forma); g.disable(g.BLEND);
    }
    g.clear(g.DEPTH_BUFFER_BIT); g.colorMask(false, false, false, false); // cabeça invisível, um pouco recuada para não morder o pelo
    for (const d of vivos) {
      const H = new Float32Array(I), M = d.M; H[0] = d.larg; usar(this.pr.solido, d, H); malha(this.geo.cranio);
      d.M = new Float32Array(M); for (let k = 0; k < 3; k++) d.M[12 + k] -= M[8 + k] * 1.6; for (let k = 0; k < 3; k++) d.M[k] *= Math.min(1.04, d.larg) * 0.94; usar(this.pr.rosto, d); rosto(VERTICES, false); d.M = M;
    }
    g.colorMask(true, true, true, true);
    for (const d of vivos) {
      const { a, pt } = d;
      const encaixe = (k, cy, cz, incl, tomba) => { // gira em x e z, escala e desce sobre a cabeça
        const s = Math.max(0.001, k), sobe = (1 - Math.min(1, k)) * 7, ci = Math.cos(incl), si = Math.sin(incl), ct = Math.cos(tomba), st = Math.sin(tomba), w = d.larg;
        return new Float32Array([ct * s * w, st * ci * s, st * si * s, 0, -st * s * w, ct * ci * s, ct * si * s, 0, 0, -si * s, ci * s, 0, 0, cy + d.testa + sobe, cz, 1]);
      };
      if (a.gorro > 0) { const H = encaixe(a.gorro, 8.7, -3.7, -0.06, -0.05); let u = usar(this.pr.solido, d, H, 1, d.r.bal.map((x) => x * a.gorro)); g.uniform3fv(u.uCor, d.cor('gorro')); malha(this.geo.gorro);
        u = usar(this.pr.fios, d, H, 1, d.r.bal.map((x) => x * a.gorro)); g.uniform3fv(u.uGrav, d.baixo); fios(this.geo.pelo); }
      if (a.chifres > 0) { const u = usar(this.pr.solido, d, encaixe(a.chifres, 2.6, -2.6, -0.06, 0), 1, d.r.bal.map((x) => x * 0.6 * a.chifres)); g.uniform3fv(u.uCor, d.cor('chifres')); malha(this.geo.chifres); }
      if (a.barba > 0) {
        const fora = [], dentro = [];
        for (let i = 0; i < 19; i++) { const f = pt(FORA[i]), b = pt(BOCA[i]); if (i > 5 && i < 13) b[1] += 0.05; const baixa = PUXA[i] < 0.6 ? -1.2 * Math.sin(PUXA[i] * 5) : 0; fora.push(...f); dentro.push(lerp(f[0] * 0.93, b[0], PUXA[i]), lerp(f[1], b[1], PUXA[i]) + baixa, lerp(f[2] + 1.6, b[2], PUXA[i] ** 0.6)); }
        const u = usar(this.pr.fios, d, I, prende(a.barba, 0, 1.12)); g.uniform3fv(u.uFora, fora); g.uniform3fv(u.uDentro, dentro); g.uniform3fv(u.uBig, [...pt(164), ...pt(61), ...pt(291)]);
        g.uniform3fv(u.uGrav, norma([d.baixo[0] * 0.65, d.baixo[1] * 0.65 - 0.35, d.baixo[2] * 0.4 + 0.10])); fios(this.geo.barba);
      }
      if (a.nariz > 0) { const n = pt(4), s = 1.5 * a.nariz, u = usar(this.pr.solido, d, new Float32Array([s, 0, 0, 0, 0, s, 0, 0, 0, 0, s, 0, n[0], n[1] + 0.1, n[2] - 0.25, 1])); g.uniform3fv(u.uCor, [1, 1, 1]); malha(this.geo.nariz);
        this.halos.push([...this.projetar(d.M, n), d.r.alto * 0.95 * a.nariz, -(0.30 + 0.09 * Math.sin(seg * 3.2)), 1, 0.13, 0.08, 1]); }
    }
    g.disable(g.DEPTH_TEST);
  }

  desenharLuvas(Tq, agora) {
    const g = this.gl; let pronto = false; const { p, u } = this.pr.luva;
    for (const m of this.maos) {
      if (!m.hist.length) continue;
      const v = this.naHora(m.hist, Tq, (a, b, k) => ({ v: a.v.map((x, i) => lerp(x, b.v[i], k)) })).v, s = tamanhoMao(v);
      const a = this.aparicao(m, 'luvas', agora, () => { if (agora - (this.tMao ?? -1e9) > 2500) { this.tMao = agora; this.nMao = 0; } if (this.nMao++ < 4) this.faiscas((v[27] / this.aspecto) * 2 - 1, 1 - v[28] * 2, s * 1.8, 40); }); if (a <= 0) continue;
      if (!pronto) { g.useProgram(p); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.bindVertexArray(this.vLuva); g.uniform1f(u.uAsp, this.aspecto); g.uniform1f(u.uPx, 0.9 / this.canvas.height); g.uniform3fv(u.uLuz, this.luz); pronto = true; }
      let x0 = 9, y0 = 9, x1 = -9, y1 = -9; for (let i = 0; i < 63; i += 3) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); }
      g.uniform4f(u.uCx, x0 - s * 0.6, y0 - s * 0.6, x1 + s * 0.6, y1 + s * 0.6); g.uniform3fv(u.uP, v); g.uniform1f(u.uS, s); g.uniform1f(u.uA, a); g.uniform3fv(u.uCor, CORES[this.estados.get(m.id + ':luvas')?.cor ?? 'vermelho']); g.drawArrays(g.TRIANGLE_STRIP, 0, 4);
    }
    for (const k of this.estados.keys()) if (k.endsWith(':luvas') && !this.maos.some((m) => k === m.id + ':luvas')) this.estados.delete(k);
  }

  desenharBrilhos(dt) {
    const g = this.gl, d = [];
    for (const b of this.brilhos) { b.t += dt; if (b.t < 0) continue; b.x += b.vx * dt; b.y += b.vy * dt; b.vy -= 0.35 * dt; const k = b.t / b.vida; if (k < 1) d.push(b.x, b.y, b.tam * (0.7 + 0.5 * Math.sin(b.t * 22)), Math.sin(Math.PI * Math.sqrt(k)), ...b.cor, 1); }
    this.brilhos = this.brilhos.filter((b) => b.t < b.vida); for (const h of this.halos) d.push(...h);
    if (!d.length) return; g.bindBuffer(g.ARRAY_BUFFER, this.bBrilho); g.bufferData(g.ARRAY_BUFFER, new Float32Array(d), g.DYNAMIC_DRAW);
    const { p, u } = this.pr.brilho; g.useProgram(p); g.uniform1f(u.uAlt, this.canvas.height); g.blendFunc(g.ONE, g.ONE); g.bindVertexArray(this.vBrilho); g.drawArrays(g.POINTS, 0, d.length / 8);
  }

  limpar() { this.rostos = []; this.maos = []; this.estados.clear(); this.brilhos = []; this.mascaras.forEach((m) => this.gl.deleteTexture(m.tex)); this.quadros.forEach((q) => this.gl.deleteTexture(q.tex)); this.mascaras = []; this.quadros = []; this.forcaFundo = 0; this.gl.clearColor(0, 0, 0, 1); this.gl.clear(this.gl.COLOR_BUFFER_BIT); }
}

export function tamanhoMao(v) { // altura da palma, resistente à mão virada
  const d = (a, b) => Math.hypot(v[a * 3] - v[b * 3], v[a * 3 + 1] - v[b * 3 + 1]); return Math.max(d(0, 9), d(5, 17) * 1.35, d(0, 5) * 0.95);
}

// ---------- foto ----------
/** Moldura natalina em volta do quadro atual. Devolve um canvas; nada é salvo. */
export function emoldurar(origem) {
  const L = 1600, A = Math.round((1600 - 120) / (origem.width / origem.height)) + 60 + 170, c = document.createElement('canvas'); c.width = L; c.height = A;
  const g = c.getContext('2d'), r = sorteio(5), x = 60, y = 60, w = L - 120, h = A - 230;
  let q = g.createLinearGradient(0, 0, L, A); [[0, '#a3121b'], [0.5, '#c81e28'], [1, '#7d0a12']].forEach((k) => q.addColorStop(...k)); g.fillStyle = q; g.fillRect(0, 0, L, A);
  const floco = (px, py, t, o) => { g.save(); g.translate(px, py); g.rotate(r() * 3); g.strokeStyle = `rgba(255,255,255,${o})`; g.lineWidth = Math.max(1.2, t * 0.07); g.lineCap = 'round'; for (let i = 0; i < 6; i++) { g.rotate(Math.PI / 3); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, t); g.moveTo(0, t * 0.55); g.lineTo(t * 0.25, t * 0.8); g.moveTo(0, t * 0.55); g.lineTo(-t * 0.25, t * 0.8); g.stroke(); } g.restore(); };
  for (let i = 0; i < 90; i++) floco(r() * L, r() * A, 8 + r() * 18, 0.10 + r() * 0.20);
  const ouro = g.createLinearGradient(x, y, x + w, y + h); [[0, '#fff0b8'], [0.25, '#c8912c'], [0.5, '#ffe9a0'], [0.75, '#b67a1c'], [1, '#fff0b8']].forEach((k) => ouro.addColorStop(...k));
  const caixa = (m, raio) => { g.beginPath(); g.roundRect(x - m, y - m, w + 2 * m, h + 2 * m, raio); };
  g.save(); g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = 30; g.shadowOffsetY = 8; g.fillStyle = ouro; caixa(10, 30); g.fill(); g.restore();
  g.save(); caixa(0, 22); g.clip(); g.drawImage(origem, x, y, w, h); g.restore();
  const folha = (px, py, rot, t) => { g.save(); g.translate(px, py); g.rotate(rot); g.scale(t, t); g.beginPath(); g.moveTo(0, 0); for (const s of [1, -1]) { const p = s > 0 ? [[25, 22], [50, 26], [75, 20]] : [[75, 20], [50, 26], [25, 22]]; if (s > 0) { p.forEach(([a, b]) => g.quadraticCurveTo(a - 12, b * 0.45, a, b)); g.quadraticCurveTo(84, 8, 104, 0); } else { p.forEach(([a, b]) => g.quadraticCurveTo(a + 12, -b * 0.45, a, -b)); g.quadraticCurveTo(12, -9, 0, 0); } }
    const k = g.createLinearGradient(0, -25, 0, 25); k.addColorStop(0, '#3f9a4c'); k.addColorStop(1, '#0f5224'); g.shadowColor = 'rgba(0,0,0,.4)'; g.shadowBlur = 8; g.fillStyle = k; g.fill(); g.shadowBlur = 0; g.strokeStyle = 'rgba(210,255,200,.5)'; g.lineWidth = 2; g.beginPath(); g.moveTo(4, 0); g.lineTo(94, 0); g.stroke(); g.restore(); };
  const azevinho = (px, py, giro) => { for (const k of [-0.65, 0.55, 1.7]) folha(px, py, giro + k, 1.25); for (const [a, b] of [[-14, -8], [16, -4], [2, 18]]) { const k = g.createRadialGradient(px + a - 6, py + b - 7, 2, px + a, py + b, 19); k.addColorStop(0, '#ffb3a8'); k.addColorStop(0.35, '#e8202a'); k.addColorStop(1, '#7d0509'); g.fillStyle = k; g.beginPath(); g.arc(px + a, py + b, 17, 0, 7); g.fill(); } };
  azevinho(x + 14, y + 14, 0.5); azevinho(x + w - 14, y + 14, 2.0); azevinho(x + 14, y + h - 10, -1.0); azevinho(x + w - 14, y + h - 10, 3.3);
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = ouro; g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 10; g.shadowOffsetY = 3; g.font = `italic 700 92px "Segoe Script","Brush Script MT","Georgia",cursive`; g.fillText(`Feliz Natal ${new Date().getFullYear()}`, L / 2, A - 88); g.shadowColor = 'transparent';
  floco(L / 2 - 520, A - 88, 34, 0.9); floco(L / 2 + 520, A - 88, 34, 0.9); return c;
}
