// Personagem: esqueleto + clipes + camada procedural (olhar, mãos, respiração, riso) + rosto por shader.
// O rosto é deslocado em 3D, no espaço da malha em repouso, antes do esqueleto. Medidas em metros.
import * as T from 'three';

const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
const clamp = T.MathUtils.clamp;
const amort = (a, b, l, dt) => a + (b - a) * (1 - Math.exp(-l * dt));
const sorteio = (a, b) => a + Math.random() * (b - a);

// Ruído suave não periódico, no lugar de senoides.
const tab = Float32Array.from({ length: 512 }, () => Math.random() * 2 - 1);
export function ruido(t, s = 0) {
  t += s * 37.7; const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f);
  return tab[i & 511] * (1 - u) + tab[(i + 1) & 511] * u;
}

const b64 = (s, C) => new C(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer);
function clipes(j) {
  const r = {};
  for (const [nome, c] of Object.entries(j.clipes)) {
    const q = b64(c.q, Int16Array), h = b64(c.h, Float32Array), N = j.ossos.length;
    const t = Float32Array.from({ length: c.n }, (_, i) => Math.min(i / 30, c.dur));
    const tr = j.ossos.map((o, k) => {
      const v = new Float32Array(c.n * 4);
      for (let f = 0; f < c.n; f++) for (let a = 0; a < 4; a++) v[f * 4 + a] = q[(f * N + k) * 4 + a] / 32767;
      return new T.QuaternionKeyframeTrack(o + '.quaternion', t, v);
    });
    tr.push(new T.VectorKeyframeTrack('Hips.position', t, h));
    r[nome] = Object.assign(new T.AnimationClip(nome, c.dur, tr), { repete: c.loop, vel: c.vel });
  }
  return r;
}

const VERT_TOPO = /* glsl */`
uniform float uJaw,uRound,uSorriso,uSobE,uSobD,uFranze,uBoch,uResp; uniform vec3 uBarba,uPompom;
varying vec3 vBind; varying float vBoca;
float gss(float d,float s){return exp(-d*d/(s*s));}
`;
const VERT = /* glsl */`
#include <begin_vertex>
{ vec3 p=position; vBind=p; vBoca=0.;
  float frente=smoothstep(.0,.05,p.z);
  if(p.y>1.2 && frente>0.){
    float ax=abs(p.x);
    float linha=1.506+min(ax*ax*5.4,.009);
    float larg=.0011+.055*smoothstep(.031,.075,ax);
    float w=1.-smoothstep(linha-larg,linha+larg,p.y);
    float bigode=smoothstep(.0,.012,p.z-.086)*step(1.5135,p.y);
    float desce=w*(1.-bigode)*frente*mix(.18,1.,smoothstep(1.27,1.46,p.y))*(1.-smoothstep(.07,.15,ax));
    vBoca=w*(1.-bigode);
    transformed.y-=desce*uJaw*.026; transformed.z-=desce*uJaw*.006;
    float labio=gss(p.y-1.503,.017)*gss(ax,.045)*frente;
    transformed.x-=p.x*labio*uRound*.38; transformed.z+=labio*uRound*.006;
    float canto=gss(ax-.036,.018)*gss(p.y-1.512,.02)*frente;
    transformed.y+=canto*uSorriso*.0055; transformed.x+=sign(p.x)*canto*uSorriso*.004;
    float boch=gss(ax-.058,.026)*gss(p.y-1.558,.022)*frente;
    transformed.y+=boch*(uBoch*.0065); transformed.z+=boch*uBoch*.0055;
    float big=smoothstep(.02,.1,ax)*gss(p.y-1.52,.025)*step(.07,p.z);
    transformed.y+=big*(uSorriso*.005-uJaw*.0025);
    float sob=smoothstep(1.603,1.616,p.y)*(1.-smoothstep(1.638,1.662,p.y))*(1.-smoothstep(.078,.095,ax))*frente;
    transformed.y+=sob*(p.x>0.?uSobE:uSobD)*.0095;
    transformed.x-=sob*sign(p.x)*uFranze*.004*(1.-smoothstep(.02,.06,ax)); transformed.y-=sob*uFranze*.005*(1.-smoothstep(.015,.055,ax));
  }
  float bb=(1.-smoothstep(1.38,1.5,p.y))*smoothstep(1.2,1.27,p.y)*smoothstep(.09,.16,p.z)*(1.-smoothstep(.14,.22,abs(p.x)));
  transformed+=uBarba*bb;
  float pp=smoothstep(.105,.15,p.x)*smoothstep(1.44,1.5,p.y)*(1.-smoothstep(1.62,1.72,p.y));
  transformed+=uPompom*pp;
  float barr=gss(p.y-1.1,.2)*(1.-smoothstep(.2,.3,abs(p.x)));
  transformed+=normalize(vec3(p.x,.0,p.z+.001))*barr*uResp*.007; transformed.y+=smoothstep(1.05,1.3,p.y)*uResp*.004;
}`;
export const FRAG_TOPO = /* glsl */`
uniform float uPiscaE,uPiscaD,uAperta,uJaw,uRound; uniform vec2 uOlhar; uniform vec4 uGorro,uLuvas; // cor e quanto dela aparece (0 = original)
varying vec3 vBind; varying float vBoca; float gOlho=0.; float gBoca=0.;
void olho(vec2 c,float lado,float pisca,inout vec3 cor){
  vec2 e=vBind.xy-c; e.x*=lado; float u=e.x/.0158;
  if(abs(u)>1.25||abs(e.y)>.022||vBind.z<.04) return;
  float k=max(0.,1.-u*u);
  float cima=.0092*pow(k,.62)+.0008*u, baixo=-.0056*pow(k,.8)+.0002;
  float fecha=clamp(pisca+uAperta*.42,0.,1.);
  float topo=mix(cima,baixo+.0004,fecha), base=baixo+uAperta*.0018*k;
  float aa=.0005;
  float area=smoothstep(-aa,aa,cima+.0012-e.y)*smoothstep(-aa,aa,e.y-baixo+.0006)*step(abs(u),1.);
  float aberto=smoothstep(-aa,aa,topo-e.y)*smoothstep(-aa,aa,e.y-base)*step(abs(u),1.);
  vec3 pele=vec3(.84,.40,.27)*mix(.80,1.,smoothstep(-.006,.009,e.y));
  cor=mix(cor,pele,area*(1.-aberto));
  vec2 g=vec2(uOlhar.x*lado,uOlhar.y)*vec2(.0062,.0036)+vec2(0.,.0012);
  vec2 d=e-g; float r=length(d);
  vec3 esc=vec3(.80,.74,.69)*(1.-.45*u*u); esc=mix(esc,vec3(.62,.22,.17),smoothstep(.72,1.,abs(u))*.6);
  float an=atan(d.y,d.x);
  float fio=.5+.5*sin(an*23.+sin(an*7.)*2.);
  vec3 iris=mix(vec3(.10,.24,.42),vec3(.28,.50,.68),smoothstep(.0022,.0056,r)*(.55+.45*fio));
  iris*=.75+.6*smoothstep(.003,-.005,d.y);
  iris=mix(iris,vec3(.015,.03,.06),smoothstep(.0053,.0066,r));
  iris=mix(vec3(.004),iris,smoothstep(.0024,.0030,r));
  vec3 o=mix(iris,esc,smoothstep(.0063,.0069,r));
  o*=mix(.35,1.,smoothstep(.0,.0045,topo-e.y));
  o+=vec3(1.)*(1.-smoothstep(.0009,.0015,length(e-g*.55-vec2(-.0020*lado,.0032))));
  o+=vec3(.35)*(1.-smoothstep(.0004,.0009,length(e-g*.55-vec2(.0022*lado,-.0018))));
  cor=mix(cor,o,aberto); gOlho=max(gOlho,aberto);
  float cilio=(1.-smoothstep(.0003,.0013,abs(e.y-topo)))*step(abs(u),1.04);
  cor=mix(cor,vec3(.09,.035,.025),cilio*.9);
}
`;
const FRAG_COR = /* glsl */`
#include <map_fragment>
{ vec3 m=textureLod(map,vMapUv,4.).rgb; float verm=step(2.2*m.g,m.r)*step(2.*m.b,m.r)*step(.02,m.r)*(1.-step(1.46,vBind.y)*step(vBind.y,1.65)*step(abs(vBind.x),.09));
  float l=dot(diffuseColor.rgb,vec3(.33)),lm=dot(m,vec3(.33));
  diffuseColor.rgb=mix(diffuseColor.rgb,m,verm*smoothstep(1.5,2.4,l/max(lm,.004)));
  float fr=pow(1.-clamp(dot(normalize(vViewPosition),normalize(vNormal)),0.,1.),2.5);
  diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*1.25+vec3(.22,.012,.016)*fr,verm);
  float topo=max(step(1.62,vBind.y)*(1.-step(.06,vBind.z)),step(.1,vBind.x)*step(1.5,vBind.y)); // pano do gorro, sem o rosto
  float gor=max(verm*step(1.48,vBind.y)*(1.-step(vBind.y,1.65)*smoothstep(.02,.05,vBind.z)*step(abs(vBind.x),.12)),topo*(1.-smoothstep(.05,.11,l))); // dobras quase pretas também
  diffuseColor.rgb=mix(diffuseColor.rgb,uGorro.rgb*clamp(max(min(l,lm*1.6),.04)/.055,.6,1.9),gor*uGorro.a);
  float bra=dot(vBind-vec3(sign(vBind.x)*.466,1.,-.008),vec3(sign(vBind.x)*.295,-.93,.22));
  float luv=smoothstep(.166,.176,bra)*step(.4,abs(vBind.x))*step(.5,vBind.y);
  diffuseColor.rgb=mix(diffuseColor.rgb,uLuvas.rgb*clamp(l/.68,.2,1.2),luv*uLuvas.a);
  olho(vec2(.0405,1.5918),1.,uPiscaE,diffuseColor.rgb); olho(vec2(-.0405,1.5918),-1.,uPiscaD,diffuseColor.rgb);
  float b=smoothstep(.03,.10,vBoca)*(1.-smoothstep(.90,.97,vBoca))*smoothstep(.03,.12,uJaw)*step(1.490,vBind.y)*step(vBind.y,1.522)*(1.-smoothstep(.031,.035,abs(vBind.x)))*step(.05,vBind.z);
  if(b>0.){ float v=vBoca; vec3 dentro=mix(vec3(.10,.012,.012),vec3(.022,.003,.004),smoothstep(.1,.5,v));
    float arco=1.-smoothstep(.018,.027,abs(vBind.x));
    float dente=smoothstep(.08,.13,v)*(1.-smoothstep(.27,.33,v))*arco*smoothstep(.22,.5,uJaw)*(1.-.7*uRound);
    float fr2=abs(fract(vBind.x/.0072)-.5); dentro=mix(dentro,vec3(.80,.74,.64)*(1.-.25*smoothstep(.44,.5,fr2)),dente);
    float lin=smoothstep(.60,.8,v)*(1.-smoothstep(.015,.025,abs(vBind.x)));
    dentro=mix(dentro,vec3(.42,.10,.10),lin*.85);
    diffuseColor.rgb=mix(diffuseColor.rgb,dentro,b); gBoca=b; }
}`;

const VIS = { // mandibula, arredondado, largura
  A: [.95, 0, .15], E: [.55, 0, .55], I: [.30, 0, .8], O: [.68, .75, 0], U: [.34, 1, 0], M: [0, .1, 0], F: [.12, 0, .2], L: [.36, 0, .2], S: [.17, 0, .4], sil: [0, 0, 0],
};
const HUMOR = { neutro: [.25, 0, .1], alegre: [.8, .25, .55], riso: [1, .3, 1], surpreso: [.35, 1, .1], curioso: [.4, .55, .2], carinhoso: [.7, .1, .5] };

export class Noel {
  constructor(gltf, anima) {
    this.grupo = new T.Group(); this.modelo = gltf.scene; this.grupo.add(this.modelo);
    this.u = { uJaw: 0, uRound: 0, uSorriso: .3, uSobE: 0, uSobD: 0, uFranze: 0, uBoch: 0, uResp: 0, uPiscaE: 0, uPiscaD: 0, uAperta: 0 };
    for (const k in this.u) this.u[k] = { value: this.u[k] };
    Object.assign(this.u, { uOlhar: { value: new T.Vector2() }, uBarba: { value: V() }, uPompom: { value: V() }, uGorro: { value: new T.Vector4(0, 0, 0, 0) }, uLuvas: { value: new T.Vector4(0, 0, 0, 0) } });
    this.o = {};
    this.modelo.traverse(o => { if (o.isBone) this.o[o.name] = o; if (o.isMesh) this._material(o); });
    this.clip = clipes(anima); this.mixer = new T.AnimationMixer(this.modelo); this.acao = {};
    this.atual = null; this.estado = 'ocioso'; this.humor = 'alegre'; this.sentado = false; this.rota = []; this.avulso = null;
    this.t = 0; this.pisca = 1.5; this.sac = 0; this.sacV = new T.Vector2(); this.yaw = 0; this.pitch = 0; this.rolo = 0;
    this.alvo = V(0, 1.5, 6); this.desvio = null; this.maos = { E: { p: 0, alvo: V(), quer: 0 }, D: { p: 0, alvo: V(), quer: 0 } };
    this.gesto = null; this.inclina = 0; this.riso = 0; this.aceno = 0; this.proxAto = 6; this.fala = null; this.vis = [0, 0, 0];
    this.mola = { b: V(), bv: V(), p: V(), pv: V(), ult: null, ultV: V() }; this.vel = 0;
    { let sk; this.modelo.traverse(o => o.isSkinnedMesh && (sk = o)); const rep = n => { const i = sk.skeleton.bones.findIndex(b => b.name === n), p = V(), q = new T.Quaternion(); sk.skeleton.boneInverses[i].clone().invert().decompose(p, q, V()); return [p, q]; }; this.dirMao = {}; for (const l of ['Left', 'Right']) { const [a] = rep(l + 'ForeArm'), [b, q] = rep(l + 'Hand'); this.dirMao[l] = b.sub(a).normalize().applyQuaternion(q.invert()); } }
    this.tocar('Idle', 0);
  }
  _material(m) {
    m.castShadow = m.receiveShadow = true; m.frustumCulled = false; const mat = m.material; mat.metalness = 0; mat.metalnessMap = null; mat.envMapIntensity = .75;
    for (const t of [mat.map, mat.normalMap, mat.roughnessMap]) if (t) t.anisotropy = 8;
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u);
      s.vertexShader = VERT_TOPO + s.vertexShader.replace('#include <begin_vertex>', VERT);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_TOPO).replace('#include <map_fragment>', FRAG_COR)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.12,gOlho);roughnessFactor=mix(roughnessFactor,.45,gBoca);')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal=normalize(mix(normal,nonPerturbedNormal,max(gOlho,gBoca)));');
    };
  }
  // ---------- clipes ----------
  tocar(nome, fade = .45, escala = 1) {
    if (this.atual === nome) { this.acao[nome].timeScale = escala; return; }
    const c = this.clip[nome]; if (!c) return;
    const a = this.acao[nome] ||= this.mixer.clipAction(c);
    a.reset(); a.setLoop(c.repete ? T.LoopRepeat : T.LoopOnce); a.clampWhenFinished = true; a.timeScale = escala; a.enabled = true; a.setEffectiveWeight(1);
    if (c.repete && fade) a.time = Math.random() * c.duration;
    a.play(); const ant = this.acao[this.atual]; if (ant) ant.crossFadeTo(a, fade, false); this.atual = nome;
  }
  async encena(nome, seg, escala = 1) { // clipe avulso por cima da rotina
    if (!this.clip[nome] || this.rota.length) return;
    const marca = this.avulso = { nome, escala }; await espera((seg || this.clip[nome].duration / escala - .3)); if (this.avulso === marca) this.avulso = null;
  }
  // ---------- locomoção ----------
  async irPara(pontos, giroFinal = 0) {
    if (this.sentado) await this.levantar();
    this.rota.forEach(r => r.fim?.()); this.avulso = null; this.gesto = null;
    return new Promise(fim => { this.rota = pontos.map(p => ({ p: V(p[0], 0, p[1]) })); Object.assign(this.rota.at(-1), { fim, giro: giroFinal }); });
  }
  async sentar() { if (this.sentado) return; this.sentado = true; this.transita = 'Sitting_Enter'; await espera(this.clip.Sitting_Enter.duration * 1.25); this.transita = null; }
  async levantar() { if (!this.sentado) return; this.transita = 'Sitting_Exit'; await espera(this.clip.Sitting_Exit.duration * 1.2); this.transita = null; this.sentado = false; }
  get andando() { return this.rota.length > 0; }
  // ---------- atuação ----------
  gesticula(qual, seg = 2.4) {
    if (qual === 'dancar') return this.sentado ? this.gesticula('comemorar') : this.encena('Dance', 6);
    if (qual === 'concordar') { this.nods = 3; return; }
    if (qual === 'rir') { this.rir(seg); return; }
    this.gesto = { qual, fim: this.t + seg, ini: this.t };
  }
  rir(seg = 2.6) { this.risoFim = this.t + seg; this.gesto = { qual: 'barriga', fim: this.t + seg, ini: this.t }; }
  olhe(ponto, seg = 2) { this.desvio = { p: ponto, fim: this.t + seg }; }
  falar(visemas, relogio) { this.fala = { v: visemas, r: relogio, i: 0 }; }
  calar() { this.fala = null; }

  update(dt) {
    dt = Math.min(dt, .05); this.t += dt; const t = this.t, g = this.grupo;
    this._anda(dt);
    // rotina de base
    const falando = this.estado === 'falando';
    if (this.andando) this.tocar('Walk', .35, clamp(this.vel / 1.08, .45, 1.25));
    else if (this.transita) this.tocar(this.transita, .3, .85);
    else if (this.sentado) this.tocar(falando ? 'Sitting_Talking' : 'Sitting_Idle', .6, falando ? .9 : .7);
    else if (this.avulso) this.tocar(this.avulso.nome, .35, this.avulso.escala);
    else this.tocar(falando && !this.gesto ? 'Idle_Talking' : 'Idle', .6, falando ? .92 : .8);
    // devolve a pose do clipe antes do mixer: ele só regrava ossos que mudaram, e a camada procedural acumularia
    this.pose ||= Object.values(this.o).map(b => [b, b.quaternion.clone()]); for (const [b, q] of this.pose) b.quaternion.copy(q);
    this.mixer.update(dt); for (const [b, q] of this.pose) q.copy(b.quaternion);
    if (this.estado === 'ocioso' && t > this.proxAto && !this.andando) this._ato();
    g.updateMatrixWorld(true);
    this._corpo(dt); this._bracos(dt); this._rosto(dt); this._molas(dt);
  }
  _anda(dt) {
    const g = this.grupo; if (!this.rota.length) { this.vel = amort(this.vel, 0, 8, dt); if (this.giro != null) { g.rotation.y = giraPara(g.rotation.y, this.giro, dt * 2.6); if (Math.abs(difAng(g.rotation.y, this.giro)) < .02) this.giro = null; } return; }
    const r = this.rota[0], d = r.p.clone().sub(g.position); d.y = 0; const dist = d.length(), ult = this.rota.length === 1;
    const quer = Math.atan2(d.x, d.z), dif = Math.abs(difAng(g.rotation.y, quer));
    g.rotation.y = giraPara(g.rotation.y, quer, dt * (dist < .3 ? 5 : 3.1));
    const alvo = (ult ? clamp(dist * 1.6, .35, 1.12) : 1.12) * clamp(1.25 - dif * .85, .22, 1);
    this.vel = amort(this.vel, alvo, 5, dt);
    const passo = Math.min(this.vel * dt, dist); g.position.addScaledVector(d.normalize(), passo * (dif > 1.2 ? .25 : 1));
    if (dist < (ult ? .05 : .35)) { this.rota.shift(); if (ult) { this.giro = r.giro; r.fim?.(); } }
  }
  _ato() {
    this.proxAto = this.t + sorteio(6, 13); const k = Math.random(), p = this.grupo.position;
    if (k < .3) this.gesticula('pensar', sorteio(1.8, 3));
    else if (k < .62) this.olhe(V(p.x + sorteio(-4, 4), sorteio(.6, 2), p.z + sorteio(1, 3)), sorteio(1.2, 2.6));
    else if (k < .74) this.gesticula('acenar', 2.6);
    else if (k < .86 && !this.sentado) this.encena('Idle_FoldArms', 4);
    else this.gesticula('barriga', 2.5);
  }
  _mundo(o, eixo, ang) { // gira um osso em torno de um eixo do mundo
    if (Math.abs(ang) < 1e-5) return; const P = o.parent.getWorldQuaternion(new T.Quaternion()), R = new T.Quaternion().setFromAxisAngle(eixo, ang);
    o.quaternion.premultiply(P.clone().invert().multiply(R).multiply(P)); o.updateWorldMatrix(false, true);
  }
  _corpo(dt) {
    const o = this.o, t = this.t, e = this.estado, g = this.grupo; const X = V(1, 0, 0).applyQuaternion(g.quaternion), Y = V(0, 1, 0), Z = V(0, 0, 1).applyQuaternion(g.quaternion);
    // para onde olhar
    if (this.desvio && t > this.desvio.fim) this.desvio = null;
    let alvo = this.desvio?.p || this.alvo; if (this.andando && !this.desvio) alvo = this.rota.at(-1).p.clone().setY(1.5).lerp(this.alvo, this.estado === 'falando' ? .55 : .15);
    const cab = o.Head.getWorldPosition(V()); cab.y += .16; const d = alvo.clone().sub(cab);
    let yaw = difAng(g.rotation.y, Math.atan2(d.x, d.z)), pit = -Math.atan2(d.y, Math.hypot(d.x, d.z));
    if (Math.abs(yaw) > 2.2) yaw = 0; let rolo = ruido(t * .35, 1) * .035;
    if (e === 'pensando') { yaw += .32 + ruido(t * .5, 2) * .12; pit -= .16; rolo += .06; }
    if (e === 'ouvindo') { rolo += .075 + ruido(t * .4, 3) * .05; pit += .03; if (t > (this.proxNod || 0)) { this.nods = Math.random() < .6 ? 1 : 2; this.proxNod = t + sorteio(1.6, 4.2); } }
    if (e === 'falando') { pit += ruido(t * 1.5, 4) * .05 + this.u.uJaw.value * .035; yaw += ruido(t * .9, 5) * .10; rolo += ruido(t * .8, 6) * .05; }
    else { pit += ruido(t * .45, 7) * .025; yaw += ruido(t * .33, 8) * .05; }
    yaw = clamp(yaw, -1.05, 1.05); pit = clamp(pit, -.45, .5);
    this.yaw = amort(this.yaw, yaw, 3.6, dt); this.pitch = amort(this.pitch, pit, 4.2, dt); this.rolo = amort(this.rolo, rolo, 2.6, dt);
    let nod = 0; if (this.nods > 0) { this.nf = (this.nf || 0) + dt * 2.1; nod = Math.sin(Math.min(1, this.nf) * Math.PI) ** 2 * .13; if (this.nf >= 1) { this.nf = 0; this.nods--; } }
    // riso: impulsos irregulares nos ombros e no tronco
    const rindo = t < (this.risoFim || 0); this.riso = amort(this.riso, rindo ? 1 : 0, rindo ? 7 : 2.5, dt);
    this.fr = (this.fr || 0) + dt * (4.6 + ruido(t * 1.3, 9)); const pul = Math.pow(.5 + .5 * Math.sin(this.fr * 6.283), 1.6) * this.riso;
    const incl = e === 'ouvindo' ? .10 : e === 'pensando' ? -.03 : e === 'falando' ? .03 : 0; this.inclina = amort(this.inclina, incl, 2.2, dt);
    const resp = this._respira(dt); this.u.uResp.value = resp + pul * 1.3;
    const k = this.andando ? .3 : 1;
    this._mundo(o.Spine02, X, this.inclina * .5 - this.riso * .06 + pul * .035); this._mundo(o.Spine, X, this.inclina * .5 - this.riso * .05 + pul * .03 - resp * .012);
    this._mundo(o.Spine02, Z, ruido(t * .28, 10) * .02 * k); this._mundo(o.Spine, Y, this.yaw * .16);
    this._mundo(o.LeftShoulder, Z, resp * .02 + pul * .09); this._mundo(o.RightShoulder, Z, -resp * .02 - pul * .09);
    this._mundo(o.neck, Y, this.yaw * .34); this._mundo(o.neck, X, (this.pitch + nod) * .4);
    this._mundo(o.Head, Y, this.yaw * .42); this._mundo(o.Head, X, (this.pitch + nod) * .6 - this.riso * .10 + pul * .05); this._mundo(o.Head, Z, -this.rolo);
    this.resto = [yaw - this.yaw, pit - this.pitch]; this.pul = pul;
  }
  _respira(dt) { this.rf = (this.rf || 0) + dt * (this.estado === 'falando' ? .34 : .23) * (1 + .25 * ruido(this.t * .2, 11)); const f = this.rf % 1; return f < .4 ? .5 - .5 * Math.cos(f / .4 * Math.PI) : .5 + .5 * Math.cos((f - .4) / .6 * Math.PI); }
  _bracos(dt) {
    const m = this.maos, t = this.t; m.E.quer = m.D.quer = 0; m.E.dir = m.D.dir = null; let q = this.gesto; if (q && t > q.fim) q = this.gesto = null;
    if (this.estado === 'pensando' && !this.andando) q = q || { qual: 'pensar', ini: this.iniPensa ||= t }; else this.iniPensa = 0;
    if (q && !this.avulso) {
      const i = t - q.ini;
      if (q.qual === 'acenar') { m.D.quer = 1; m.D.alvo.set(-.44 + Math.sin(i * 8.2) * .07 * Math.min(1, i * 2), 1.47 + Math.cos(i * 8.2) * .02, .36); m.D.dir = V(Math.sin(i * 8.2 - .5) * .38, 1, .1); }
      if (q.qual === 'pensar') { m.D.quer = 1; const s = ruido(t * .8, 12); m.D.alvo.set(-.13 + s * .02, 1.21 - Math.max(0, ruido(t * .55, 13)) * .07, .33); m.D.dir = V(.6, .75, -.05); }
      if (q.qual === 'barriga') { m.D.quer = m.E.quer = 1; const b = this.pul || 0; m.D.alvo.set(-.15, 1.07 + b * .015, .30 + b * .015); m.E.alvo.set(.15, 1.05 + b * .015, .30 + b * .015); }
      if (q.qual === 'comemorar') { m.D.quer = m.E.quer = 1; const b = Math.abs(Math.sin(i * 5.2)) * .07; m.D.alvo.set(-.42, 1.5 + b, .34); m.E.alvo.set(.42, 1.5 + b, .34); m.D.dir = V(-.2, 1, .1); m.E.dir = V(.2, 1, .1); }
      if (q.qual === 'apontar') { const l = (q.alvo ? this.grupo.worldToLocal(q.alvo.clone()) : V(1, 1.2, .6)); const s = l.x > 0 ? m.E : m.D; s.quer = 1; const dir = l.sub(V(Math.sign(l.x) * .2, 1.3, 0)).normalize(); s.alvo.set(Math.sign(l.x) * .22, 1.28, .02).addScaledVector(dir, .56); if (l.z < .2) s.alvo.z += .12; s.dir = dir.clone(); }
      if (q.qual === 'chamar') { m.D.quer = 1; const b = .5 - .5 * Math.cos(i * 6); m.D.alvo.set(-.32, 1.22 + b * .16, .44 - b * .16); m.D.dir = V(.1, .5 + b, 1 - b * .9); }
      if (q.qual === 'magia') { m.D.quer = m.E.quer = 1; const a = i * 5; m.D.alvo.set(-.26 + Math.cos(a) * .08, 1.33 + Math.sin(a) * .09, .46); m.E.alvo.set(.26 - Math.cos(a) * .08, 1.33 + Math.sin(a) * .09, .46); m.D.dir = m.E.dir = V(0, .7, 1); }
      if (q.qual === 'afagar') { m.E.quer = 1; m.E.alvo.set(.42, 1.28 + ruido(t * 1.6, 15) * .05, .34 + ruido(t * 1.3, 14) * .07); }
    }
    if (this.sentado && !this.transita && !m.D.quer && !m.E.quer && this.estado !== 'falando') { m.D.quer = m.E.quer = 1; m.D.alvo.set(-.21, 1.10, .40); m.E.alvo.set(.21, 1.10, .40); m.D.dir = V(.1, -.35, 1); m.E.dir = V(-.1, -.35, 1); }
    if (this.sentado) for (const s of [m.E, m.D]) s.alvo.y -= .36, s.alvo.z += .02;
    for (const [k, l] of [['E', 'Left'], ['D', 'Right']]) {
      const s = m[k]; s.p = amort(s.p, s.quer, s.quer ? 5.5 : 3.8, dt); s.s ||= s.alvo.clone(); if (s.p < .03) s.s.copy(s.alvo); s.s.lerp(s.alvo, 1 - Math.exp(-14 * dt));
      if (s.p > .004) this._ik(l, this.grupo.localToWorld(s.s.clone()), s.p * s.p * (3 - 2 * s.p), k === 'E' ? 1 : -1, s.dir);
    }
  }
  _ik(l, alvo, peso, lado, dir) {
    const A = this.o[l + 'Arm'], B = this.o[l + 'ForeArm'], C = this.o[l + 'Hand']; const qa = A.quaternion.clone(), qb = B.quaternion.clone();
    const a = A.getWorldPosition(V()), b = B.getWorldPosition(V()), c = C.getWorldPosition(V()); const l1 = a.distanceTo(b), l2 = b.distanceTo(c);
    const d = alvo.clone().sub(a); const D = clamp(d.length(), .12, (l1 + l2) * .985); d.normalize();
    const polo = V(lado * .75, -.75, -.35).applyQuaternion(this.grupo.quaternion); polo.addScaledVector(d, -polo.dot(d)).normalize();
    const x = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)); const cot = a.clone().addScaledVector(d, x).addScaledVector(polo, h); const fim = a.clone().addScaledVector(d, D);
    const gira = (o, de, para) => { const R = new T.Quaternion().setFromUnitVectors(de.normalize(), para.normalize()), P = o.parent.getWorldQuaternion(new T.Quaternion()); o.quaternion.premultiply(P.clone().invert().multiply(R).multiply(P)); o.updateWorldMatrix(false, true); };
    gira(A, b.clone().sub(a), cot.clone().sub(a)); const b2 = B.getWorldPosition(V()), c2 = C.getWorldPosition(V()); gira(B, c2.sub(b2), fim.sub(b2));
    if (peso < .999) { A.quaternion.copy(qa.slerp(A.quaternion, peso)); B.quaternion.copy(qb.slerp(B.quaternion, peso)); A.updateWorldMatrix(false, true); }
    if (dir) { const qc = C.quaternion.clone(), at = this.dirMao[l].clone().applyQuaternion(C.getWorldQuaternion(new T.Quaternion())); gira(C, at, dir.clone().applyQuaternion(this.grupo.quaternion)); C.quaternion.copy(qc.slerp(C.quaternion, peso)); C.updateWorldMatrix(false, true); }
  }
  _rosto(dt) {
    const u = this.u, t = this.t, e = this.estado; let j = 0, r = 0, l = 0;
    if (this.fala) {
      const f = this.fala, s = f.r() + .045, v = f.v; while (f.i < v.length - 1 && v[f.i + 1][0] <= s) f.i++; while (f.i > 0 && v[f.i][0] > s) f.i--;
      const a = v[f.i], n = v[f.i + 1]; if (a && s >= a[0]) { const A = VIS[a[1]] || VIS.sil, B = VIS[n?.[1]] || A, pa = a[2] ?? 1, pb = n?.[2] ?? 1; const m = n ? T.MathUtils.smoothstep((s - a[0]) / Math.max(.02, n[0] - a[0]), .45, 1) * .7 : 0; j = A[0] * pa * (1 - m) + B[0] * pb * m; r = A[1] * (1 - m) + B[1] * m; l = A[2] * (1 - m) + B[2] * m; }
    }
    if (this.riso > .1 && !this.fala) j = Math.max(j, .35 * this.riso + .55 * this.pul);
    u.uJaw.value = amort(u.uJaw.value, j, j > u.uJaw.value ? 30 : 24, dt); u.uRound.value = amort(u.uRound.value, r, 20, dt); this.vis[2] = amort(this.vis[2], l, 16, dt);
    const h = HUMOR[this.humor] || HUMOR.neutro; let so = h[0], sb = h[1], bo = h[2], fr = 0;
    if (e === 'pensando') { sb = .5; fr = .35; so = .15; } if (e === 'ouvindo') { sb = .45 + .3 * ruido(t * .6, 16); so = .6; } if (e === 'falando') sb += .45 * Math.max(0, ruido(t * 1.2, 17)) + u.uJaw.value * .15;
    u.uSorriso.value = amort(u.uSorriso.value, Math.min(1.2, so + this.vis[2] * .3 + this.riso * .4) * (1 - u.uRound.value * .6), 6, dt);
    const as = e === 'pensando' ? .45 : .12 * ruido(t * .3, 18); u.uSobE.value = amort(u.uSobE.value, sb + as, 7, dt); u.uSobD.value = amort(u.uSobD.value, sb - as, 7, dt); u.uFranze.value = amort(u.uFranze.value, fr, 5, dt);
    u.uBoch.value = amort(u.uBoch.value, Math.min(1.1, bo + this.riso * .6), 6, dt); u.uAperta.value = amort(u.uAperta.value, Math.min(1, bo * .28 + this.riso * 1.15), 7, dt);
    // piscadas irregulares, às vezes duplas
    if (t > this.pisca + .30) this.pisca = t + (Math.random() < .16 ? .12 : e === 'ouvindo' ? sorteio(2.2, 6) : sorteio(1.3, 5));
    const p = t - this.pisca, bl = p < 0 ? 0 : p < .07 ? p / .07 : p < .11 ? 1 : Math.max(0, 1 - (p - .11) / .15); u.uPiscaE.value = bl; u.uPiscaD.value = clamp(bl * 1.04, 0, 1);
    // sacadas: o olho chega antes da cabeça
    if (t > this.sac) { this.sac = t + sorteio(.35, e === 'ouvindo' ? 2.4 : 1.7); this.sacV.set(sorteio(-.16, .16), sorteio(-.1, .1)); if (e === 'pensando') this.sacV.set(sorteio(.35, .8), sorteio(.3, .8)); }
    const gx = clamp((this.resto?.[0] || 0) * 1.9 + this.sacV.x + this.yaw * .12, -1, 1), gy = clamp(-(this.resto?.[1] || 0) * 2 + this.sacV.y, -.9, .9);
    u.uOlhar.value.x = amort(u.uOlhar.value.x, gx, 38, dt); u.uOlhar.value.y = amort(u.uOlhar.value.y, gy, 38, dt);
  }
  _molas(dt) { // barba e pompom reagem à aceleração da cabeça
    const m = this.mola, p = this.o.Head.localToWorld(V(0, 20, 15)); if (!m.ult) { m.ult = p; return; } if (dt < .004) return;
    const v = p.clone().sub(m.ult).divideScalar(dt), a = v.clone().sub(m.ultV).divideScalar(dt).clampLength(0, 30); m.ult = p; m.ultV.lerp(v, .6);
    a.applyQuaternion(this.o.Head.getWorldQuaternion(new T.Quaternion()).invert());
    for (const [x, vv, k, c, g, mx, un] of [[m.b, m.bv, 170, 15, .22, .016, this.u.uBarba], [m.p, m.pv, 95, 7, .5, .04, this.u.uPompom]]) { vv.addScaledVector(x, -k * dt).multiplyScalar(Math.exp(-c * dt)).addScaledVector(a, -g * dt); x.addScaledVector(vv, dt).clampLength(0, mx); un.value.copy(x); }
  }
}
export const espera = s => new Promise(r => setTimeout(r, s * 1000));
function difAng(a, b) { return Math.atan2(Math.sin(b - a), Math.cos(b - a)); }
function giraPara(a, b, m) { const d = difAng(a, b); return a + clamp(d * .9, -m, m); }
