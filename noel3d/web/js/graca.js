// Palhaçadas do Noel: corpo que derrete, dá cambalhota ou vira duende, cor do gorro e das luvas, confete, corações, rosa e planeta.
// Tudo feito aqui, sem arquivo para baixar. Carregado só quando alguém pede.
import * as T from 'three';
const espera = s => new Promise(r => setTimeout(r, s * 1000));

export function ligarGraca(palco) {
document.body.insertAdjacentHTML('beforeend', '<canvas id="fx" aria-hidden="true" style="position:fixed;inset:0;z-index:2;pointer-events:none"></canvas>');
// ---------- efeitos em 2D: leves e por cima da cena ----------
const cv = document.querySelector('#fx'), g = cv.getContext('2d'); let ps = [], rodando = false, ant = 0;
const mede = () => { cv.width = innerWidth; cv.height = innerHeight; }; mede(); addEventListener('resize', mede);
const rnd = (a, b) => a + Math.random() * (b - a), CORES = ['#e8323c', '#ffd23f', '#2fae66', '#ffffff', '#3d8bfd', '#ff7ab6'];
function coracao(x, y, s) { g.beginPath(); g.moveTo(x, y + s * .35); g.bezierCurveTo(x - s, y - s * .35, x - s * .5, y - s, x, y - s * .4); g.bezierCurveTo(x + s * .5, y - s, x + s, y - s * .35, x, y + s * .35); g.fill(); }
function anda(agora) {
  const dt = Math.min(.05, (agora - ant) / 1000); ant = agora; g.clearRect(0, 0, cv.width, cv.height);
  ps = ps.filter(p => (p.t += dt) < p.vida && p.y < cv.height + 30);
  for (const p of ps) {
    if (p.t < 0) continue; p.x += (p.vx + Math.sin(p.t * p.f) * p.b) * dt; p.y += p.vy * dt; g.globalAlpha = Math.min(1, (p.vida - p.t) * 2); g.fillStyle = p.cor;
    if (p.tipo === 'coracao') coracao(p.x, p.y, p.s); else { p.vy = Math.min(p.vy + 420 * dt, p.max); g.save(); g.translate(p.x, p.y); g.rotate(p.t * p.f); g.fillRect(-p.s / 2, -p.s * .3 * Math.abs(Math.cos(p.t * p.f)), p.s, p.s * .6 * Math.abs(Math.cos(p.t * p.f)) + 1); g.restore(); }
  } g.globalAlpha = 1; if (ps.length) requestAnimationFrame(anda); else { rodando = false; g.clearRect(0, 0, cv.width, cv.height); }
}
function solta(novos) { ps = ps.concat(novos).slice(-420); if (!rodando) { rodando = true; ant = performance.now(); requestAnimationFrame(anda); } }
const W = () => cv.width, H = () => cv.height;
const coracoes = () => solta(Array.from({ length: 26 }, () => ({ tipo: 'coracao', x: rnd(.15, .85) * W(), y: rnd(.6, .72) * H(), vx: rnd(-14, 14), vy: -rnd(.09, .2) * H(), f: rnd(2, 4), b: 34, s: rnd(.025, .055) * W(), t: -rnd(0, 1.1), vida: rnd(2, 3.4), cor: ['#ff3b5c', '#ff7ab6', '#ffb3c7'][Math.random() * 3 | 0] })));
const confete = () => solta(Array.from({ length: 170 }, () => ({ tipo: 'papel', x: rnd(0, 1) * W(), y: -rnd(0, .25) * H(), vx: rnd(-30, 30), vy: rnd(40, 160), max: rnd(.16, .34) * H(), f: rnd(3, 9), b: 40, s: rnd(.014, .028) * W(), t: 0, vida: 6, cor: CORES[Math.random() * CORES.length | 0] })));

// ---------- a rosa que ele devolve: feita aqui, sem arquivo de terceiros ----------
function fazRosa() {
  const r = new T.Group(), petala = new T.MeshStandardMaterial({ color: 0xc3122f, roughness: .55, side: T.DoubleSide, emissive: 0x4a0008, emissiveIntensity: .5 }), verde = new T.MeshStandardMaterial({ color: 0x2c7a37, roughness: .7, side: T.DoubleSide });
  const flor = new T.Group(), folha = (R, abre) => { // pétala: base estreita, ponta redonda e borda virada para fora
    const f = new T.PlaneGeometry(2, 1, 10, 10), a = f.attributes.position; for (let i = 0; i < a.count; i++) { const u = a.getX(i), v = a.getY(i) + .5, w = Math.sqrt(Math.max(0, 1 - Math.pow(Math.max(0, v - .5) / .5, 2.6))) * (.45 + .55 * Math.min(1, v * 1.8)), x = u * w * R * .82; a.setXYZ(i, x, v * R * (1.25 - abre * .35), R * .62 - x * x / R * .75 + abre * R * (v * .45 + Math.pow(v, 4) * .55) - (1 - v) * R * .45); }
    f.computeVertexNormals(); return new T.Mesh(f, petala); };
  for (const [n, R, abre, y] of [[3, .042, -.35, .018], [4, .056, -.1, .01], [5, .07, .25, .002], [6, .084, .62, -.008]]) for (let i = 0; i < n; i++) { const p = folha(R, abre); p.rotation.y = (i + R * 9) / n * 6.283; p.position.y = y; flor.add(p); }
  flor.position.y = .215; r.add(flor);
  const c = new T.Mesh(new T.CylinderGeometry(.008, .01, .46, 8), verde); r.add(c);
  for (const [y, a] of [[.03, .5], [-.07, 3.4]]) { const f = new T.Mesh(new T.SphereGeometry(.07, 10, 6), verde); f.scale.set(1, .12, .5); f.position.set(Math.cos(a) * .065, y, Math.sin(a) * .065); f.rotation.set(0, -a, .5); r.add(f); }
  const s = new T.Mesh(new T.ConeGeometry(.04, .06, 7, 1, true), verde); s.position.y = .215; s.rotation.x = Math.PI; r.add(s); return r;
}
const vaso = new T.Group(); vaso.visible = false; palco.cena.add(vaso); const rosas = Array.from({ length: 5 }, fazRosa); rosas.forEach((r, i) => { r.userData.a = (i - 2) * .3; vaso.add(r); });
let rosaVez = 0; async function rosa(q = 1) {
  const v = ++rosaVez, n = q <= 1 ? 1 : q < 5 ? 3 : 5; rosas.forEach((r, i) => { const k = [2, 1, 3, 0, 4].indexOf(i); r.visible = k < n; r.rotation.z = n > 1 ? -r.userData.a : 0; r.position.x = n > 1 ? r.userData.a * .32 : 0; r.position.z = n > 1 ? -Math.abs(r.userData.a) * .1 : 0; });
  palco.noel.gesto = { qual: 'magia', ini: palco.noel.t, fim: palco.noel.t + 2 }; await espera(.5); if (v !== rosaVez) return;
  const ini = performance.now(), dur = 5200; vaso.visible = true; coracoes();
  const passo = () => { if (v !== rosaVez) return; const k = (performance.now() - ini) / dur; if (k >= 1) { vaso.visible = false; return; } const p = palco.noel.grupo.position, c = palco.cam.position, m = 1 - Math.pow(1 - Math.min(1, k * 2.4), 3); // sai do peito dele e vem na direção de quem assiste
    const de = new T.Vector3(p.x, 1.0, p.z + .42), ate = de.clone().lerp(c, .2); ate.x += n > 1 ? .04 : .2; ate.y += n > 1 ? -.1 : .02; vaso.position.lerpVectors(de, ate, m); const e = Math.min(1, k * 7) * Math.min(1, (1 - k) * 7) * 1.12; vaso.scale.setScalar(Math.max(.01, e)); vaso.rotation.set(.62, Math.sin(k * 7) * .5, Math.sin(k * 5) * .07); requestAnimationFrame(passo); }; passo();
}
// ---------- universo e galáxia: feitos aqui também ----------
function fazPlaneta() {
  const c = document.createElement('canvas'); c.width = 256; c.height = 128; const x = c.getContext('2d'); for (let y = 0; y < 128; y++) { const k = Math.sin(y * .16) * .5 + Math.sin(y * .43 + 1) * .3; x.fillStyle = `hsl(${265 + k * 55},70%,${46 + k * 16}%)`; x.fillRect(0, y, 256, 1); }
  for (let i = 0; i < 26; i++) { x.fillStyle = `hsla(${rnd(180, 330)},80%,72%,.28)`; x.beginPath(); x.ellipse(rnd(0, 256), rnd(14, 114), rnd(6, 26), rnd(1.5, 5), 0, 0, 7); x.fill(); }
  const mapa = new T.CanvasTexture(c); mapa.colorSpace = T.SRGBColorSpace; const g = new T.Group(), bola = new T.Mesh(new T.SphereGeometry(.2, 40, 28), new T.MeshStandardMaterial({ map: mapa, roughness: .6, emissive: 0xffffff, emissiveMap: mapa, emissiveIntensity: .28 })); g.add(bola);
  for (const [a, b, cor, op] of [[.26, .32, 0xffd9a0, .85], [.33, .38, 0xff9ad5, .55]]) { const an = new T.Mesh(new T.RingGeometry(a, b, 72), new T.MeshBasicMaterial({ color: cor, transparent: true, opacity: op, side: T.DoubleSide })); an.rotation.x = 1.25; an.rotation.y = .3; g.add(an); }
  const luas = [0x9fd8ff, 0xffe08a, 0xff8f6b].map((cor, i) => { const m = new T.Mesh(new T.SphereGeometry(.028 + i * .008, 16, 12), new T.MeshStandardMaterial({ color: cor, emissive: cor, emissiveIntensity: .35 })); g.add(m); return m; });
  g.userData.anda = s => { bola.rotation.y = s * .9; luas.forEach((m, i) => { const a = s * (1.5 - i * .3) + i * 2.1, r = .43 + i * .05; m.position.set(Math.cos(a) * r, Math.sin(a) * .12 + i * .03, Math.sin(a) * r); }); }; return g;
}
function fazGalaxia() {
  const n = 2600, p = new Float32Array(n * 3), k = new Float32Array(n * 3), cor = new T.Color(); for (let i = 0; i < n; i++) { const r = Math.pow(Math.random(), .7) * .46, a = r * 13 + (i % 2) * Math.PI + rnd(-.38, .38), h = rnd(-1, 1) * .05 * (1 - r * 1.8); p.set([Math.cos(a) * r, h, Math.sin(a) * r], i * 3); cor.setHSL(r < .08 ? .12 : .62 + r * .6, .85, r < .08 ? .8 : .66).toArray(k, i * 3); }
  const f = new T.BufferGeometry(); f.setAttribute('position', new T.BufferAttribute(p, 3)); f.setAttribute('color', new T.BufferAttribute(k, 3)); const pts = new T.Points(f, new T.PointsMaterial({ size: .013, vertexColors: true, transparent: true, depthWrite: false })), g = new T.Group(); g.add(pts); g.userData.anda = s => { pts.rotation.y = -s * .8; }; g.rotation.x = .75; return g;
}
const ceus = { universo: fazPlaneta(), galaxia: fazGalaxia() }; for (const o of Object.values(ceus)) { o.visible = false; palco.cena.add(o); }
let ceuVez = 0; async function ceu(qual) { // fica ao lado do rosto, na altura do ombro
  const v = ++ceuVez; Object.values(ceus).forEach(o => { o.visible = false; }); const o = ceus[qual]; palco.noel.gesto = { qual: 'magia', ini: palco.noel.t, fim: palco.noel.t + 2 }; await espera(.4); if (v !== ceuVez) return; const ini = performance.now(), dur = 9000; o.visible = true;
  const passo = () => { if (v !== ceuVez) return; const s = (performance.now() - ini) / 1000, k = s * 1000 / dur; if (k >= 1) { o.visible = false; return; } const p = palco.noel.grupo.position, m = 1 - Math.pow(1 - Math.min(1, s / 1.4), 3); o.position.set(p.x + .1 + .27 * m, .95 + .3 * m + Math.sin(s * 1.6) * .02, p.z + .5); o.scale.setScalar(Math.max(.01, Math.min(1, s * 1.3) * Math.min(1, (1 - k) * 8))); o.userData.anda(s); requestAnimationFrame(passo); }; passo();
}

const volta = {}, muda = {}; function cor(peca, tom) { // tom '' = original
  const u = palco.noel.u[peca === 'luvas' ? 'uLuvas' : 'uGorro'].value, de = u.clone(), v = muda[peca] = (muda[peca] || 0) + 1, ini = performance.now(), c = new T.Color(tom || '#000');
  const ate = tom ? new T.Vector4(c.r, c.g, c.b, 1) : new T.Vector4(de.x, de.y, de.z, 0); if (!de.w) { de.x = ate.x; de.y = ate.y; de.z = ate.z; }
  if (tom) palco.noel.gesto = { qual: peca === 'luvas' ? 'comemorar' : 'magia', ini: palco.noel.t, fim: palco.noel.t + 2.2 };
  const passo = () => { if (v !== muda[peca]) return; const k = Math.min(1, (performance.now() - ini) / 900); u.lerpVectors(de, ate, k * k * (3 - 2 * k)); if (k < 1) requestAnimationFrame(passo); }; passo();
  clearTimeout(volta[peca]); if (tom) volta[peca] = setTimeout(() => cor(peca, ''), 240000); // depois de um tempo volta ao normal
}

// ---------- palhaçadas com o corpo ----------
const CORPO = { // k = força de 0 a 1 (entra e sai macio), t = segundos; m = modelo do Noel dentro do grupo, que continua andando normalmente
  espirra: (m, k, t) => { const a = Math.max(0, Math.sin((t - .9) * 3.4)) ** 6 * k; m.rotation.x = .42 * a; m.position.y = .1 * a; },
  derrete: (m, k) => { const w = Math.sin(performance.now() / 170) * .03 * k; m.scale.set(1 + .42 * k + w, 1 - .52 * k, 1 + .42 * k - w); },
  tonto: (m, k, t) => { m.rotation.y = t * 4.6 * k; m.rotation.z = Math.sin(t * 3) * .16 * k; },
  engorda: (m, k, t) => { const w = Math.sin(t * 7) * .025 * k; m.scale.set(1 + .58 * k + w, 1 - .05 * k, 1 + .5 * k + w); },
  duende: (m, k, t) => { m.scale.setScalar(1 - .5 * k); m.position.y = Math.abs(Math.sin(t * 5)) * .1 * k; },
  discoteca: (m, k, t) => { m.rotation.y = Math.sin(t * 5) * .5 * k; m.position.y = Math.abs(Math.sin(t * 5)) * .07 * k; },
  flutua: (m, k, t) => { m.position.y = (.3 + Math.sin(t * 2) * .07) * k; m.rotation.z = Math.sin(t * 1.4) * .14 * k; },
  pula: (m, k, t) => { const p = Math.abs(Math.sin(t * 4.6)); m.position.y = p * .28 * k; m.scale.set(1 + (.5 - p) * .12 * k, 1 - (.5 - p) * .16 * k, 1 + (.5 - p) * .12 * k); },
  cambalhota: (m, k, t, d) => { const v = Math.min(1, Math.max(0, (t - 1.2) / (d - 2.6))); m.rotation.z = v * v * (3 - 2 * v) * Math.PI * 4; const r = m.rotation.z; m.position.x = Math.sin(r) * .85; m.position.y = .85 - Math.cos(r) * .85 + .22 * k; },
  acelera: (m, k, t) => { m.position.x = Math.sin(t * 5) * .3 * k; m.rotation.z = -Math.cos(t * 5) * .16 * k; m.position.z = Math.sin(t * 38) * .008 * k; },
  treme: (m, k, t) => { m.scale.setScalar(1 - .24 * k); m.position.x = Math.sin(t * 47) * .017 * k; m.rotation.z = Math.sin(t * 39) * .016 * k; },
  gigante: (m, k, t) => { m.scale.setScalar(1 + .34 * k + Math.sin(t * 3) * .012 * k); },
};
let vez = 0; function corpo(jeito, seg = 8) {
  const faz = CORPO[jeito], m = palco.noel.modelo; if (!faz || palco.voo?.ligado) return; const v = ++vez, ini = performance.now(), zera = () => { m.scale.setScalar(1); m.position.set(0, 0, 0); m.rotation.set(0, 0, 0); };
  if (jeito === 'duende') { cor('gorro', '#1f7a3a'); cor('luvas', '#1f7a3a'); setTimeout(() => { cor('gorro', ''); cor('luvas', ''); }, seg * 1000); }
  if (jeito === 'discoteca') for (let i = 0; i < seg - 1; i++) setTimeout(() => v === vez && cor('gorro', CORES[i % CORES.length]), i * 1000); if (jeito === 'discoteca') setTimeout(() => cor('gorro', ''), seg * 1000);
  const passo = () => { if (v !== vez) return; const t = (performance.now() - ini) / 1000; zera(); if (t >= seg) return; const x = Math.min(1, t / .7, (seg - t) / .7); faz(m, x * x * (3 - 2 * x), t, seg); requestAnimationFrame(passo); }; passo();
}

  const zeraTudo = () => { vez++; rosaVez++; ceuVez++; ps = []; vaso.visible = false; for (const o of Object.values(ceus)) o.visible = false; const m = palco.noel.modelo; m.scale.setScalar(1); m.position.set(0, 0, 0); m.rotation.set(0, 0, 0); for (const p of ['gorro', 'luvas']) cor(p, ''); };
  return { corpo, cor, confete, coracoes, rosa, ceu, zera: zeraTudo, prepara: () => palco.magia.preparar(vaso, ...Object.values(ceus)) };
}
