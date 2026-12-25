// O teatrinho dos dois: objetos que caem, andam e derretem, luz que apaga, pista de dança, câmera e barulhinhos.
// O motor manda um roteiro (motor/teatro_cenas.py) em ações { nome: 'cena', faz: ... }. Tudo volta ao normal em 'fim'.
import * as T from 'three';
import { peca, vivifica } from './palco-cena.js';
import { reg } from './registro.js';

const V = (x, y, z) => new T.Vector3(x, y, z), espera = s => new Promise(r => setTimeout(r, s * 1000)), macio = k => k * k * (3 - 2 * k);
const RICO = /realistic|puppy|cat$|horse$|parrot|rabbit|unicorn|dragon|t-rex|reindeer/, CASA = { noel: [.15, 1.0, 0], mamae: [-.80, .62, .16] };

// ---------- barulhinhos feitos na hora, sem arquivo ----------
let ac, alto; function som(qual) { // sai pelo mesmo caminho da voz: vai junto para a TV e para o vídeo gravado
  if (!ac) return; const t0 = ac.currentTime + .01, fim = ac.createGain(); fim.gain.value = .22; fim.connect(alto);
  const nota = (f, t, d, g = 1, tipo = 'sine', ate = f) => { const o = ac.createOscillator(), a = ac.createGain(); o.type = tipo; o.frequency.setValueAtTime(f, t0 + t); o.frequency.exponentialRampToValueAtTime(ate, t0 + t + d); a.gain.setValueAtTime(g, t0 + t); a.gain.exponentialRampToValueAtTime(.001, t0 + t + d); o.connect(a).connect(fim); o.start(t0 + t); o.stop(t0 + t + d); };
  const chiado = (t, d, g, hz, tipo = 'highpass') => { const b = ac.createBuffer(1, ac.sampleRate * d, ac.sampleRate), x = b.getChannelData(0); for (let i = 0; i < x.length; i++) x[i] = Math.random() * 2 - 1; const s = ac.createBufferSource(), f = ac.createBiquadFilter(), a = ac.createGain(); s.buffer = b; f.type = tipo; f.frequency.value = hz; a.gain.setValueAtTime(g, t0 + t); a.gain.exponentialRampToValueAtTime(.001, t0 + t + d); s.connect(f).connect(a).connect(fim); s.start(t0 + t); };
  ({
    tum: () => { nota(150, 0, .3, 1, 'sine', 45); chiado(0, .09, .4, 700, 'lowpass'); },
    piada: () => { nota(190, 0, .13, .9, 'sine', 120); nota(150, .17, .16, .9, 'sine', 90); chiado(.36, .7, .5, 6000); },
    plim: () => [1319, 1760, 2637].forEach((f, i) => nota(f, i * .07, .5, .4)),
    apaga: () => { nota(420, 0, .7, .4, 'sawtooth', 40); chiado(0, .05, .5, 2000); },
    sininhos: () => { for (let i = 0; i < 9; i++) { chiado(i * .16, .09, .35, 7500); nota(3900 + (i % 2) * 500, i * .16, .1, .12); } },
    foguete: () => { chiado(0, 2.2, 1, 500, 'lowpass'); nota(70, 0, 2, .5, 'sawtooth', 260); },
    puf: () => chiado(0, .16, .9, 900, 'lowpass'), vup: () => chiado(0, .22, .3, 1800, 'bandpass'),
    foto: () => { chiado(0, .04, .8, 3000); chiado(.09, .05, .6, 2500); },
    tcharam: () => [[523, 0], [659, 0], [784, 0], [1047, .22], [1319, .22]].forEach(([f, t]) => nota(f, t, t ? .9 : .2, .22, 'triangle')),
  })[qual]?.();
}

export function ligarCenas(palco, d) {
  ac = palco.ctx; alto = palco.mistura;
  const { noel } = palco, quem = q => q === 'mamae' ? d.m : noel, S = d.cena = { ativa: false, vez: 0, obj: new Map(), k: 1, quer: 1, disco: false, viva: 0 }, prontos = new Map(), chegando = new Map();
  const luzes = []; palco.cena.traverse(o => { if (o.isLight && !o.userData.fica && o !== palco.magia.luz) luzes.push([o, o.intensity]); }); let amb0 = palco.cena.environmentIntensity; const { foco, contra } = palco.luzes, cor0 = [foco.color.clone(), contra.color.clone()];
  const brilho = (p, n = 90, v = 1.2) => palco.magia.f.solta(p.x, p.y + .3, p.z, n, v);

  const neve = new T.MeshStandardMaterial({ color: 0xeef4ff, roughness: .95 }), esfera = new T.SphereGeometry(.5, 20, 14), voando = []; // bolinhas de neve
  { const a = esfera.attributes.position; for (let i = 0; i < a.count; i++) { const k = 1 + Math.sin(a.getX(i) * 21 + a.getY(i) * 17) * Math.sin(a.getZ(i) * 19) * .05; a.setXYZ(i, a.getX(i) * k, a.getY(i) * k, a.getZ(i) * k); } esfera.computeVertexNormals(); }
  const bola = tam => { const m = new T.Mesh(esfera, neve); m.scale.setScalar(tam); m.castShadow = true; return m; };
  const estoura = p => { som('puf'); for (let i = 0; i < 14; i++) { const m = bola(.02 + Math.random() * .035); m.position.copy(p); palco.cena.add(m); voando.push({ m, v: V((Math.random() - .5) * 2.4, Math.random() * 2.2, Math.random() * 1.6), t: 0, dur: .8 }); } };
  const fazMesa = () => { // mesa da ceia: toalha vermelha com barra branca
    const g = new T.Group(), verm = new T.MeshStandardMaterial({ color: 0x9c1420, roughness: .9 }), branco = new T.MeshStandardMaterial({ color: 0xefe6d6, roughness: .95 }), cx = (w, h, d, y, m) => { const b = new T.Mesh(new T.BoxGeometry(w, h, d), m); b.position.y = y; b.castShadow = b.receiveShadow = true; g.add(b); };
    cx(1.5, .03, .62, .605, verm); cx(1.47, .5, .59, .345, verm); cx(1.485, .07, .605, .09, branco); cx(.34, .008, .63, .622, branco); return g; };
  let rena; const carrega = item => {
    if (item === 'mesa') return Promise.resolve(fazMesa());
    if (item === 'neve') { const g = new T.Group(), m = bola(1); m.position.y = .5; g.add(m); return Promise.resolve(g); } // o que entra em cena é carregado e compilado antes, para não engasgar
    if (item === 'reindeer') return rena ||= peca('assets/itens/reindeer.glb', { unico: 1 }).then(async q => { vivifica(q, 7.7, palco.tempo); await palco.magia.preparar?.(q); return q; }).catch(e => { rena = null; throw e; });
    if (!prontos.has(item)) prontos.set(item, peca(`assets/${/^(Wooden|wooden_stool)/.test(item) ? 'moveis' : 'itens'}/${item}.glb`, { rico: !RICO.test(item) }).then(async q => { await palco.magia.preparar?.(q); return q; }));
    const p = prontos.get(item); prontos.delete(item); return p;
  };
  const adianta = item => { if (item === 'reindeer') carrega(item).catch(() => { }); else { const p = carrega(item); p.catch(() => { }); prontos.set(item, p); } };
  const joga = o => { palco.cena.remove(o.g); if (/^(reindeer|neve|mesa)$/.test(o.item)) return; solta(o.g); };
  const solta = g => g.traverse(m => { if (!m.isMesh) return; m.geometry.dispose(); for (const x of [m.material].flat()) { for (const t of Object.values(x)) if (t?.isTexture) t.dispose(); x.dispose(); } });

  const FAZ = {
    async poe(a) { // aparece no lugar (ou cai do teto), já no tamanho pedido
      const v = S.vez, q = await carrega(a.item); if (v !== S.vez) { if (!/^(reindeer|neve|mesa)$/.test(a.item)) solta(q); return; }
      q.position.set(0, 0, 0); q.scale.setScalar(1); q.rotation.set(0, 0, 0); const b = new T.Box3().setFromObject(q, true), t = b.getSize(V()), c = b.getCenter(V()), e = a.alt ? a.alt / t.y : a.larg / Math.max(t.x, t.z);
      const dentro = new T.Group(), g = new T.Group(); q.scale.setScalar(e); q.position.set(-c.x * e, -b.min.y * e, -c.z * e); dentro.add(q); g.add(dentro); g.position.set(...a.em); g.rotation.y = a.giro || 0;
      const o = { g, dentro, item: a.item, t: 0, y: a.em[1], cai: a.cai ? 3 : 0, vy: 0, nasce: a.cai || a.seco ? 1 : 0, jeito: a.jeito }; if (a.cai) g.position.y = a.em[1] + 3; S.obj.get(a.id) && joga(S.obj.get(a.id)); S.obj.set(a.id, o); palco.cena.add(g);
      if (!a.cai && !a.seco) { brilho(g.position); som('plim'); }
    },
    leva(a) { const o = S.obj.get(a.id); if (!o) return; o.mao = null; o.rota = { de: o.g.position.clone(), ate: V(...a.para), t: 0, seg: a.seg || 2, pulo: a.pulo || 0, giro: a.giro }; o.y = a.para[1]; if (a.giro == null && !a.reto) { const x = o.rota.ate.clone().sub(o.rota.de); if (Math.hypot(x.x, x.z) > .1) o.vira = Math.atan2(x.x, x.z); } },
    segura(a) { const o = S.obj.get(a.id); if (o) { o.mao = quem(a.quem); o.rota = null; } },
    jeito(a) { const o = S.obj.get(a.id); if (o) { o.jeito = a.jeito; o.t = 0; } },
    some(a) { const o = S.obj.get(a.id); if (!o) return; S.obj.delete(a.id); if (!a.seco) brilho(o.g.position, 60, 1); joga(o); },
    clipe(a) { quem(a.quem).encena(a.clipe, a.seg, a.escala || 1); },
    gesto(a) { quem(a.quem).gesticula(a.qual, a.seg || 2.6); },
    async atira(a) { // bolinha de neve da mão de um até o outro
      const q = quem(a.quem), v = S.vez, o = quem(a.quem === 'mamae' ? 'noel' : 'mamae'); q.encena('OverhandThrow', 1.25, 1.1); await espera(.62); if (v !== S.vez) return;
      const de = q.o.RightHand.getWorldPosition(V()), ate = o.o.Head.getWorldPosition(V()).add(V(0, .12, .1)); if (a.erra) { ate.sub(de).multiplyScalar(2.1).add(de); ate.y += .35; } const m = bola(.11), d_ = a.erra ? .95 : .55; m.position.copy(de); palco.cena.add(m); som('vup');
      voando.push({ m, t: 0, dur: d_, v: ate.clone().sub(de).divideScalar(d_).add(V(0, 4.9 * d_, 0)), bate: a.erra ? null : () => { estoura(ate); o.avulso = null; o.nods = 2; o.gesticula('comemorar', 1); } });
    },
    estoura(a) { estoura(quem(a.quem).o.Head.getWorldPosition(V())); estoura(quem(a.quem).o.Spine.getWorldPosition(V())); },
    vai(a) { quem(a.quem).irPara([a.para], a.giro || 0); },
    vira(a) { quem(a.quem).giro = a.giro; },
    olha(a) { const q = quem(a.quem), o = S.obj.get(a.para); q.olhe(o ? o.g.position.clone().setY(o.g.position.y + .3) : a.para === 'camera' ? palco.cam.position.clone() : Array.isArray(a.para) ? V(...a.para) : quem(a.para).o.Head.getWorldPosition(V()), a.seg || 3); },
    corpo(a) { palco.graca?.corpo(a.jeito, a.seg || 5); },
    oculos(a) { d.oculos.forEach((o, i) => (!a.quem || i === (a.quem === 'mamae' ? 1 : 0)) && o.por(a.sim !== false)); },
    camera(a) { if (a.apos) { const v = S.vez; setTimeout(() => v === S.vez && S.ativa && FAZ.camera({ ...a, apos: 0 }), a.apos * 1000); return; } const c = palco.camera; c.fixa = a.p ? { p: V(...a.p), o: V(...a.o), f: a.f || 31 } : null; if (a.plano) palco.plano(a.plano, a.seg || 5, a.corte); if (a.corte) c.corte = true; },
    escuro() { if (S.k === 1) amb0 = palco.cena.environmentIntensity; S.quer = .035; som('apaga'); }, claro() { S.quer = 1; },
    disco(a) { S.disco = a.sim !== false; if (!S.disco) { foco.color.copy(cor0[0]); contra.color.copy(cor0[1]); } },
    som(a) { som(a.qual); }, confete() { palco.graca?.confete(); },
    flash() { som('foto'); const f = document.querySelector('#flash'); if (f) { f.className = 'on'; setTimeout(() => { f.className = ''; }, 350); } },
  };
  S.solta = solta; S.comeca = a => { S.fim(true); S.vez++; S.ativa = true; S.viva = performance.now(); for (const q of [noel, d.m]) q.proxAto = q.t + 60; for (const i of a.itens || []) adianta(i); if (!a.fora) FAZ.camera({ p: [-.04, 1.6, 9.1], o: [-.04, .85, .6] }); else palco.camera.fixa = null; };
  S.fim = seco => {
    if (!S.ativa) return; S.ativa = false; S.vez++; S.quer = 1; S.disco = false; for (const [id] of [...S.obj]) FAZ.some({ id, seco }); for (const p of prontos.values()) p.then(solta).catch(() => { }); prontos.clear(); chegando.clear();
    foco.color.copy(cor0[0]); contra.color.copy(cor0[1]); palco.camera.fixa = null; d.oculos.forEach(o => o.por(false)); if (seco) return;
    for (const q of ['noel', 'mamae']) { const x = quem(q), c = CASA[q], p = x.grupo.position; x.avulso = x.desvio = null; x.proxAto = x.t + 4; if (q === 'noel' && palco.lugar !== 'centro') continue; if (Math.hypot(p.x - c[0], p.z - c[1]) > .12) x.irPara([[c[0], c[1]]], c[2]); else x.giro = c[2]; }
  };
  S.agir = a => {
    if (a.faz === 'comeca') return S.comeca(a); if (a.faz === 'fim') return S.fim(); if (a.faz === 'som') return som(a.qual); if (!S.ativa || !FAZ[a.faz]) return;
    S.viva = performance.now(); const id = a.id || (typeof a.para === 'string' && a.para), vindo = a.faz !== 'poe' && chegando.get(id), v = S.vez; if (vindo) { vindo.then(() => { if (v === S.vez) S.agir(a); }); return; } // o objeto ainda está carregando: a ordem espera por ele
    try { const r = FAZ[a.faz](a); if (a.faz === 'poe') { const p = r.catch(() => { }).then(() => { if (chegando.get(a.id) === p) chegando.delete(a.id); }); chegando.set(a.id, p); } r?.catch?.(e => reg('cena_falhou', { faz: a.faz, item: a.item, erro: String(e) })); } catch (e) { reg('cena_falhou', { faz: a.faz, erro: String(e) }); console.error('cena', a.faz, e); }
  };

  let antes = performance.now();
  palco.tempo.push(t => {
    const agora = performance.now(), dt = Math.min(.05, (agora - antes) / 1000); antes = agora;
    if (S.ativa && agora - S.viva > 45000) S.fim(); // o motor sumiu no meio: ninguém fica preso no escuro
    if (Math.abs(S.k - S.quer) > .001) { S.k += (S.quer - S.k) * (1 - Math.exp(-(S.quer < 1 ? 14 : 6) * dt)); if (Math.abs(S.k - S.quer) <= .001) S.k = S.quer; for (const [l, i] of luzes) l.intensity = i * S.k; palco.cena.environmentIntensity = amb0 * Math.max(.12, S.k); }
    if (S.disco) { foco.color.setHSL(t * .45 % 1, .75, .62); contra.color.setHSL((t * .45 + .5) % 1, .95, .55); }
    for (let i = voando.length; i--;) { const b = voando[i]; b.t += dt; b.v.y -= 9.8 * dt; b.m.position.addScaledVector(b.v, dt); if (b.t >= b.dur || b.m.position.y < 0) { palco.cena.remove(b.m); voando.splice(i, 1); b.bate?.(); } }
    for (const o of S.obj.values()) {
      o.t += dt; const g = o.g, i = o.dentro, r = o.rota;
      if (o.cai) { o.vy -= 9.8 * dt; g.position.y += o.vy * dt; if (g.position.y <= o.y) { g.position.y = o.y; som('tum'); brilho(g.position, 26, .7); o.vy *= -.28; if (Math.abs(o.vy) < .6) { o.cai = 0; o.vy = 0; } } }
      if (o.nasce < 1) { o.nasce = Math.min(1, o.nasce + dt * 2.2); g.scale.setScalar(Math.max(.01, 1 - Math.pow(1 - o.nasce, 3) * Math.cos(o.nasce * 9))); }
      if (o.mao) { o.mao.o.RightHand.getWorldPosition(g.position); g.position.y -= .04; g.position.z += .08; }
      if (r) { r.t = Math.min(1, r.t + dt / r.seg); g.position.lerpVectors(r.de, r.ate, r.pulo ? r.t : macio(r.t)); if (r.pulo && r.t < 1) g.position.y += Math.abs(Math.sin(r.t * r.seg * 7)) * r.pulo; if (r.t >= 1) { if (r.giro != null) o.vira = r.giro; o.rota = null; } }
      if (r?.giro != null && r.t < 1) o.vira = r.giro; if (o.vira != null) { const x = Math.atan2(Math.sin(o.vira - g.rotation.y), Math.cos(o.vira - g.rotation.y)); g.rotation.y += x * (1 - Math.exp(-6 * dt)); }
      if (o.jeito === 'pula') i.position.y = Math.abs(Math.sin(o.t * 6)) * .12; else if (o.jeito === 'gira') i.rotation.y += dt * 2.2; else if (o.jeito === 'balanca') i.rotation.z = Math.sin(o.t * 5) * .12;
      else if (o.jeito === 'doido') { i.rotation.y += dt * 13; i.position.set(Math.sin(o.t * 9) * .12, Math.abs(Math.sin(o.t * 14)) * .16, Math.cos(o.t * 7) * .1); }
      else if (o.jeito === 'derrete') { const k = Math.min(1, o.t / 5); i.scale.set(1 + k * .7, Math.max(.05, 1 - k * .93), 1 + k * .7); }
      else if (o.jeito === 'treme') i.position.x = Math.sin(o.t * 50) * .012;
      else if (o.jeito === 'cresce') { const k = 1 + Math.min(1, o.t / 1.6) * 2.1; i.scale.setScalar(k); }
      else if (o.jeito === 'sobe') { g.position.y += Math.min(5, o.t * o.t * 1.6) * dt * 2; brilho(g.position.clone().setY(g.position.y - .4), 6, .7); }
    }
  });
  return S;
}
