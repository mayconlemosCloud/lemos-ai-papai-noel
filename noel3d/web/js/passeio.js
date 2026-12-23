// Passeio de trenó: agenda, embarque, voo e chegada na casa da pessoa. O trenó fica parado na origem e o mundo se move em volta dele.
// Leve de propósito: a oficina não é desenhada durante o voo, não há sombra calculada e o satélite desce como imagem (uma por nível).
import * as T from 'three';
import { peca, modelo } from './palco-cena.js';
import { ruido } from './noel.js';
import { ligarMalhas } from './malhas.js';

const V = (...a) => new T.Vector3(...a), RAD = Math.PI / 180, sua = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); }, mix = (a, b, k) => a + (b - a) * k;
export const FASES = [['agenda', 9.5], ['prepara', 5.5], ['sobe', 6.5], ['voa', 7], ['nuvens', 6], ['globo', 13], ['desce', 11], ['casa', 12]];
export const ATRIBUICAO = 'Imagens: NASA · Sentinel-2 cloudless – s2maps.eu por EOX IT Services GmbH (dados Copernicus Sentinel modificados 2016 e 2017)';
const MOSAICO = (z, x, y) => `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/${z}/${y}/${x}.jpg`, Z0 = 4, Z1 = 13, N = 4;
const merc = (lat, lon, z) => { const n = 2 ** z; return [(lon + 180) / 360 * n, (1 - Math.asinh(Math.tan(lat * RAD)) / Math.PI) / 2 * n]; };
const naEsfera = (lat, lon, r = 1) => V(Math.cos(lat * RAD) * Math.sin(lon * RAD), Math.sin(lat * RAD), Math.cos(lat * RAD) * Math.cos(lon * RAD)).multiplyScalar(r);
export const distancia = lat => Math.round((90 - lat) * 111.19); // km em linha reta a partir do Polo Norte

const borrao = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'); for (let i = 0; i < 26; i++) { const a = i * 2.4, d = 30 * Math.sqrt(i / 26), x = 64 + Math.cos(a) * d, y = 68 + Math.sin(a) * d * .55, r = 16 + (i * 7 % 12), q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, 'rgba(255,255,255,.20)'); q.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); } const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t; })();
const brilho = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), q = g.createRadialGradient(32, 32, 0, 32, 32, 32); q.addColorStop(0, 'rgba(255,255,255,1)'); q.addColorStop(.25, 'rgba(255,240,190,.55)'); q.addColorStop(1, 'rgba(255,210,120,0)'); g.fillStyle = q; g.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); })();

function ceu() {
  return new T.Mesh(new T.SphereGeometry(300, 24, 16), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: { t: { value: 0 }, aurora: { value: 1 } }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform float t,aurora;varying vec3 d;float h(vec3 p){return fract(sin(dot(p,vec3(12.98,78.23,37.71)))*43758.5);}
    void main(){vec3 n=normalize(d);float y=n.y;vec3 c=mix(vec3(.10,.15,.30),vec3(.012,.022,.075),smoothstep(-.05,.7,y));c+=vec3(.22,.16,.20)*exp(-abs(y)*9.);
    vec3 g=floor(n*95.);float s=h(g);vec3 f=fract(n*95.)-.5;c+=step(.988,s)*smoothstep(.34,.0,length(f))*(.55+.45*sin(t*2.+s*900.))*smoothstep(.0,.25,y+.05);
    float a=atan(n.x,n.z);for(int i=0;i<2;i++){float k=float(i),b=.30+k*.13+.05*sin(a*3.+t*.25+k*2.)+.025*sin(a*8.-t*.4);float q=smoothstep(0.,.02,y-b)*exp(-(y-b)*(7.+k*3.));c+=aurora*q*(.45+.35*sin(a*22.+t*.8+k)+.2*sin(a*47.-t))*mix(vec3(.12,.75,.45),vec3(.42,.25,.75),smoothstep(0.,.28,y-b))*.55;}
    vec3 l=normalize(vec3(-.55,.42,.75));float m=dot(n,l);c+=vec3(1.,.95,.82)*smoothstep(.9972,.9976,m)*(.62+.10*sin(n.x*150.+sin(n.y*90.)*2.)*sin(n.y*130.))+vec3(.26,.28,.38)*pow(max(m,0.),60.);gl_FragColor=vec4(c,1.);}` }));
}
// rena que galopa: cabeça e pernas mexem no próprio desenho dela
function galope(rena, s, tempo) {
  rena.traverse(m => {
    if (!m.isMesh) return; m.material = m.material.clone(); const cx = new T.Box3().setFromBufferAttribute(m.geometry.attributes.position), e = cx.getSize(V()), o = cx.min, u = { rP: { value: 0 }, rF: { value: 0 }, rC: { value: 0 } }, f = v => v.toFixed(5);
    tempo.push((x, forca) => { u.rP.value = x * 8.5 + s; u.rF.value = forca; u.rC.value = ruido(x * .5, s) * .22; });
    m.material.onBeforeCompile = sh => { Object.assign(sh.uniforms, u); sh.vertexShader = 'uniform float rP,rF,rC;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {vec3 e=vec3(${f(e.x)},${f(e.y)},${f(e.z)}),o=vec3(${f(o.x)},${f(o.y)},${f(o.z)}),q=(position-o)/e;float p=1.-smoothstep(.06,.46,q.y),fr=smoothstep(.35,.62,q.z);transformed.z+=e.z*p*rF*mix(-.13+.10*sin(rP),.15+.10*sin(rP+2.4),fr);transformed.y+=e.y*p*rF*.10*mix(.5+.5*cos(rP),.6+.4*cos(rP+2.4),fr);
      float w=smoothstep(.60,.85,q.z)*smoothstep(.45,.65,q.y);vec3 v=o+e*vec3(.5,.55,.62),r=transformed-v;float c=(rC+.10*sin(rP)*rF)*w;r.yz=mat2(cos(c),sin(c),-sin(c),cos(c))*r.yz;transformed=v+r;}`); };
  });
}

async function baixa(u, vezes = 3) { for (let i = 1; ; i++) try { const q = await fetch(u, { signal: AbortSignal.timeout(9000) }); if (!q.ok) throw new Error(q.status); return await createImageBitmap(await q.blob()); } catch (e) { if (i === vezes) throw e; await new Promise(f => setTimeout(f, 500 * i)); } }

export class Passeio {
  constructor(r, noel) { this.r = r; this.noel = noel; this.cam = new T.PerspectiveCamera(38, 1, .08, 700); this.camG = new T.PerspectiveCamera(38, 1, .01, 60); this.camM = new T.PerspectiveCamera(38, 1, .01, 4000); this.t = 0; this.fase = ''; this.ativo = false; this.niveis = []; this.tempo = []; this.centro = V(); }
  async carregar() {
    const s = this.cena = new T.Scene(), I = n => `assets/itens/${n}.glb`; this.ceu = ceu(); s.add(this.ceu);
    { const pm = new T.PMREMGenerator(this.r), a = new T.Scene(); a.add(new T.Mesh(new T.SphereGeometry(20), new T.MeshBasicMaterial({ color: 0x33456e, side: T.BackSide }))); for (const [x, y, z, c] of [[-6, 9, 8, 0xdfe8ff], [9, 4, 6, 0xffb866]]) { const q = new T.Mesh(new T.SphereGeometry(2.4), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(5) })); q.position.set(x, y, z); a.add(q); } s.environment = pm.fromScene(a).texture; s.environmentIntensity = .75; pm.dispose(); }
    const lua = new T.DirectionalLight(0xbcd0ff, 2.1); lua.position.set(-5, 6, 7); const q = this.quente = new T.PointLight(0xffa850, 9, 9, 1.7); q.position.set(.7, 2.3, 1.3); s.add(lua, new T.HemisphereLight(0x8fa8e8, 0x3a3350, .9), q);
    const [tr, rena, casa, pin] = await Promise.all([peca(I('realistic-santa-sleigh'), { unico: 1 }), modelo(I('reindeer'), true), peca(I('snowy-cabin'), { unico: 1, rico: 1 }), peca(I('snowy-pine-tree'), { unico: 1, rico: 1 })]);
    const v = this.veiculo = new T.Group(); s.add(v); this.treno = tr; tr.rotation.y = TRENO.giro; tr.scale.setScalar(TRENO.escala); v.add(tr);
    this.renas = [[-.52, 3.15], [.52, 3.15], [-.52, 5.0], [.52, 5.0]].map(([x, z], i) => { const c = rena.scene.clone(); c.traverse(m => m.isMesh && (m.material.envMapIntensity = .8)); galope(c, i * 1.7, this.tempo); ligarMalhas(c); c.position.set(x, 0, z); c.userData = { y: 0, i }; v.add(c); return c; }); // primeira dupla mais perto do trenó
    { const p = [], l = (a, b) => { for (let i = 0; i < 12; i++) for (const k of [i, i + 1]) { const x = k / 12; p.push(mix(a[0], b[0], x), mix(a[1], b[1], x) - Math.sin(x * Math.PI) * .10, mix(a[2], b[2], x)); } }; for (const x of [-.52, .52]) { l([x * .7, 1.02, 1.35], [x - .17, 1.0, 3.35]); l([x * .7, 1.02, 1.35], [x + .17, 1.0, 3.35]); l([x + .17, 1.0, 3.35], [x + .17, 1.0, 5.2]); l([x - .17, 1.0, 3.35], [x - .17, 1.0, 5.2]); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); this.redeas = new T.LineSegments(g, new T.LineBasicMaterial({ color: 0xc9933f })); v.add(this.redeas); }
    // pátio de partida
    const y = this.patio = new T.Group(); y.matrixAutoUpdate = false; s.add(y); const chao = new T.Mesh(new T.CircleGeometry(120, 48), new T.MeshStandardMaterial({ color: 0xcfdcf6, roughness: .95 })); chao.rotation.x = -Math.PI / 2; y.add(chao);
    { const m = new T.TextureLoader().load('assets/tex/neve_nor.jpg'); m.wrapS = m.wrapT = T.RepeatWrapping; m.repeat.set(50, 50); chao.material.normalMap = m; }
    for (const [x, z, e] of [[-6, 3, 1], [-8, 9, 1.3], [7.5, -5, 1.2], [6.5, 13, 1.2], [-5.5, -5, 1.1], [10, 5, 1.4], [-7, 17, 1.2], [8, 21, 1.3], [-10, 27, 1.5], [12, 30, 1.5], [-12, -2, 1.5], [3.5, -9, 1.1]]) { const c = pin.clone(); c.position.set(x, -.04, z); c.scale.setScalar(e); c.rotation.y = x * z; ligarMalhas(c); y.add(c); }
    casa.position.set(-4.2, 0, -7.5); casa.rotation.y = .45; y.add(casa);
    const nuvem = new T.SpriteMaterial({ map: borrao, transparent: true, depthWrite: false, opacity: .5, color: 0xb9c6ea }); this.nuvens = new T.Group(); for (let i = 0; i < 34; i++) { const n = new T.Sprite(nuvem.clone()); n.userData = { x: (i % 2 ? 1 : -1) * (5 + (i * 37 % 23)), y: -3.2 - (i * 13 % 9) * .8, z: i / 34 * 90, e: 9 + i * 7 % 9 }; this.nuvens.add(n); } s.add(this.nuvens);
    this.faiscas = this._pontos(260, .16, brilho, T.AdditiveBlending, 0xffd27a); this.neve = this._pontos(500, .05, brilho, T.NormalBlending, 0xffffff); s.add(this.faiscas, this.neve);
    // agenda mágica
    this.folha = document.createElement('canvas'); this.folha.width = 1024; this.folha.height = 700; const ft = this.folhaTex = new T.CanvasTexture(this.folha); ft.colorSpace = T.SRGBColorSpace; ft.anisotropy = 8; const ag = this.agenda = new T.Group(); const capa = new T.Mesh(new T.BoxGeometry(1.12, .78, .035), new T.MeshStandardMaterial({ color: 0x6b1016, roughness: .5 })), pg = new T.Mesh(new T.PlaneGeometry(1.05, .72), new T.MeshBasicMaterial({ map: ft, toneMapped: false })); pg.position.z = .021; ag.add(capa, pg); s.add(ag);
    this._globo(); this._mapa(casa); this._arrumaNoel();
  }
  _pontos(n, tam, map, blending, color) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(new Float32Array(n * 3).fill(-99), 3)); const p = new T.Points(g, new T.PointsMaterial({ size: tam, map, blending, color, transparent: true, depthWrite: false })); p.frustumCulled = false; p.v = new Float32Array(n * 3); p.l = new Float32Array(n); p.i = 0; return p; }
  solta(x, y, z, n, f = 1) { const p = this.faiscas, a = p.geometry.attributes.position.array; for (let j = 0; j < n; j++) { const i = p.i++ % p.l.length, k = i * 3; a[k] = x + (Math.random() - .5) * .3; a[k + 1] = y + (Math.random() - .5) * .3; a[k + 2] = z + (Math.random() - .5) * .3; for (let c = 0; c < 3; c++) p.v[k + c] = (Math.random() - .5) * 2 * f; p.v[k + 1] += .7 * f; p.l[i] = 1; } }
  _arrumaNoel() { const n = this.noel; this.casaNoel = n.grupo.parent; }

  // ---------- planeta ----------
  _globo() {
    const s = this.cenaG = new T.Scene(), t = new T.TextureLoader().load('assets/passeio/globo.jpg'); t.anisotropy = 8; t.generateMipmaps = true; this.ceuG = ceu(); this.ceuG.scale.setScalar(.15); this.ceuG.material.uniforms.aurora.value = 0; s.add(this.ceuG);
    this.terra = new T.Mesh(new T.SphereGeometry(1, 96, 64), new T.ShaderMaterial({ uniforms: { m: { value: t }, sol: { value: V(.3, .7, .6).normalize() } }, vertexShader: 'varying vec3 n,p;void main(){n=position;p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}',
      fragmentShader: `uniform sampler2D m;uniform vec3 sol;varying vec3 n,p;void main(){vec3 q=normalize(n);float la=asin(clamp(q.y,-1.,1.)),lo=atan(q.x,q.z);vec2 u=vec2(lo/6.2831853+.5,.5+log(tan(.7853981+clamp(la,-1.4835,1.4835)*.5))/6.2831853);vec2 dx=dFdx(u),dy=dFdy(u);dx.x-=floor(dx.x+.5);dy.x-=floor(dy.x+.5);vec3 c=textureGrad(m,u,dx,dy).rgb;c=mix(c,vec3(.88,.93,1.),smoothstep(1.36,1.47,la));float d=.38+.72*max(0.,dot(q,sol));c=pow(c,vec3(.72))*vec3(.92,.98,1.12)*d*1.12;float f=pow(1.-max(0.,dot(q,normalize(cameraPosition-p))),3.);c+=vec3(.22,.46,1.)*f*.75;gl_FragColor=vec4(c,1.);}` }));
    const ar = new T.Mesh(new T.SphereGeometry(1.09, 64, 48), new T.ShaderMaterial({ side: T.BackSide, transparent: true, depthWrite: false, blending: T.AdditiveBlending, vertexShader: 'varying vec3 n,p;void main(){n=position;p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}', fragmentShader: 'varying vec3 n,p;void main(){float f=max(0.,-dot(normalize(n),normalize(cameraPosition-p)));gl_FragColor=vec4(vec3(.25,.5,1.)*pow(f*2.3,3.)*.55,1.);}' }));
    s.add(this.terra, ar); this.polo = this._luz(.09); this.polo.position.copy(naEsfera(90, 0, 1.01)); this.alvoG = this._luz(.10); s.add(this.polo, this.alvoG);
  }
  _luz(e) { const m = new T.Sprite(new T.SpriteMaterial({ map: brilho, blending: T.AdditiveBlending, transparent: true, depthWrite: false, depthTest: false, color: 0xffd27a })); m.scale.setScalar(e); return m; }
  _rota(la, lo) {
    const volta = 26 * (lo > 0 ? -1 : 1), p = []; for (let i = 0; i <= 80; i++) { const u = i / 80; p.push(naEsfera(mix(88.5, la, u), lo + volta * Math.sin(u * Math.PI) * (1 - u * .4), 1.012 + .085 * Math.sin(u * Math.PI))); } this.curva = new T.CatmullRomCurve3(p);
    if (this.traco) { this.cenaG.remove(this.traco); this.traco.geometry.dispose(); this.traco.material.dispose(); }
    this.traco = new T.Mesh(new T.TubeGeometry(this.curva, 220, .0042, 6), new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: { u: { value: 0 }, t: { value: 0 } }, vertexShader: 'varying float x;void main(){x=uv.x;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float u,t;varying float x;void main(){if(x>u)discard;float a=.55+.45*exp(-(u-x)*22.)+.25*sin(x*160.-t*9.);gl_FragColor=vec4(vec3(1.,.74,.30)*a,1.);}' })); this.cenaG.add(this.traco); this.alvoG.position.copy(naEsfera(la, lo, 1.012));
  }

  // ---------- descida pelo satélite ----------
  _mapa(casa) {
    const s = this.cenaM = new T.Scene(); s.environment = this.cena.environment; s.environmentIntensity = .8; const l = new T.DirectionalLight(0xffe0b0, 2.2); l.position.set(-3, 5, 4); s.add(l, new T.HemisphereLight(0xa9bcf0, 0x4a4058, 1.2));
    this.geoM = new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); this.casa = casa.clone(); ligarMalhas(this.casa); this.casa.position.set(0, 0, 0); this.casa.rotation.y = -.35; this.casa.scale.setScalar(.001); this.luzCasa = this._luz(1); this.anel = new T.Mesh(new T.RingGeometry(.86, 1, 64).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ color: 0xffd27a, transparent: true, depthTest: false, blending: T.AdditiveBlending })); this.anel.renderOrder = 50; this.luzCasa.renderOrder = 51; this.casa.traverse(m => { m.renderOrder = 60; if (m.isMesh) { m.material = m.material.clone(); m.material.transparent = true; } }); // depois do mapa, que é desenhado como camada
    this.nuvM = new T.Group(); for (let i = 0; i < 14; i++) { const n = new T.Sprite(new T.SpriteMaterial({ map: borrao, transparent: true, depthWrite: false, depthTest: false, color: 0xdfe6fb })); n.renderOrder = 80; n.userData = { a: i * 2.4, i }; this.nuvM.add(n); } s.add(this.casa, this.luzCasa, this.anel, this.nuvM);
  }
  async _ladrilhos(la, lo) { // baixa na hora do embarque; cada nível vira uma imagem só
    for (const n of this.niveis) { this.cenaM.remove(n); n.material.uniforms.m.value.dispose(); n.material.dispose(); } this.niveis = []; this.faltou = 0; const vez = this.vez = (this.vez || 0) + 1, tudo = [];
    for (let z = Z0; z <= Z1; z++) {
      const [x, y] = merc(la, lo, z), n = 2 ** z, x0 = Math.round(x) - N / 2, y0 = Math.min(n - N, Math.max(0, Math.round(y) - N / 2)), c = document.createElement('canvas'); c.width = c.height = N * 256; const g = c.getContext('2d'), tx = new T.CanvasTexture(c); tx.generateMipmaps = false; tx.minFilter = T.LinearFilter; tx.anisotropy = 8;
      const m = new T.Mesh(this.geoM, new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { m: { value: tx }, ok: { value: 0 }, borda: { value: z === Z0 ? 0 : .10 }, neblina: { value: 1 } }, vertexShader: 'varying vec2 u;varying vec3 p;void main(){u=uv;p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}',
        fragmentShader: `uniform sampler2D m;uniform float ok,borda,neblina;varying vec2 u;varying vec3 p;void main(){vec4 x=texture2D(m,u);vec3 c=x.rgb;float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,1.2);c=pow(c,vec3(.86))*vec3(.80,.90,1.16);c+=vec3(1.,.62,.22)*smoothstep(.34,.62,l)*.20;vec2 q=min(u,1.-u);float a=borda>0.?smoothstep(0.,borda,min(q.x,q.y)):1.;c=mix(c,vec3(.13,.19,.36),smoothstep(neblina*2.2,neblina*7.,distance(p.xz,cameraPosition.xz)));gl_FragColor=vec4(c,a*ok*x.a);}` }));
      const e = 2 ** (Z1 - z); m.scale.set(N * e, 1, N * e); m.position.set((x0 + N / 2 - x) * e, 0, (y0 + N / 2 - y) * e); m.renderOrder = z; m.frustumCulled = false; this.niveis.push(m); this.cenaM.add(m);
      let k = 0; for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) tudo.push(baixa(MOSAICO(z, ((x0 + i) % n + n) % n, y0 + j)).then(b => { g.drawImage(b, i * 256, j * 256); b.close(); }).catch(e => { this.faltou++; (this.falhas ||= []).push([z, x0 + i, y0 + j, String(e)]); }).then(() => { if (++k === N * N && vez === this.vez) { tx.needsUpdate = true; this.r.initTexture(tx); m.userData.pronto = 1; } }) // pedaço que não veio fica transparente e mostra o nível de cima
        );
    }
    await Promise.all(tudo); return this.faltou;
  }

  // ---------- agenda ----------
  _escreve(k) {
    if (k === this.escrito) return; this.escrito = k; const g = this.folha.getContext('2d'), W = 1024, H = 700; g.fillStyle = '#f4e6c6'; g.fillRect(0, 0, W, H); const s = g.createLinearGradient(W / 2 - 60, 0, W / 2 + 60, 0); s.addColorStop(0, 'rgba(90,50,10,0)'); s.addColorStop(.5, 'rgba(90,50,10,.42)'); s.addColorStop(1, 'rgba(90,50,10,0)'); g.fillStyle = s; g.fillRect(0, 0, W, H); g.strokeStyle = 'rgba(120,80,30,.22)'; g.lineWidth = 2; for (let y = 170; y < 660; y += 74) for (const x of [50, 562]) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + 412, y); g.stroke(); }
    const esc = (t, x, y, f, c, l = 412) => { g.font = f; const w = g.measureText(t).width; g.save(); g.translate(x, y); g.scale(Math.min(1, l / w), 1); g.fillStyle = c; g.fillText(t, 0, 0); g.restore(); }, mao = '38px "Segoe Print","Ink Free","Bradley Hand",cursive';
    esc('Dezembro', 50, 104, 'bold 54px Georgia,serif', '#8a1a1f'); esc('Alimentar as renas', 90, 232, mao, '#4a2f18', 350); esc('Conferir a lista', 90, 306, mao, '#4a2f18', 350); esc('Provar os biscoitos', 90, 380, mao, '#4a2f18', 350); g.strokeStyle = '#2f7a43'; g.lineWidth = 6; for (const y of [220, 294, 368]) { g.beginPath(); g.moveTo(52, y - 8); g.lineTo(62, y + 2); g.lineTo(80, y - 22); g.stroke(); }
    esc('Passeio de trenó', 562, 104, 'bold 46px Georgia,serif', '#8a1a1f'); const alvo = this.destino?.nome || ''; esc('Levar até', 562, 232, mao, '#4a2f18'); if (k > 0) esc(alvo.slice(0, Math.ceil(alvo.length * Math.min(1, k))), 562, 310, '52px "Segoe Print","Ink Free","Bradley Hand",cursive', '#2a1a70'); if (k >= 1 && this.destino?.regiao) esc(this.destino.regiao, 562, 382, mao, '#4a2f18'); if (k > 1) { g.strokeStyle = '#c0272d'; g.lineWidth = 9; g.beginPath(); g.ellipse(740, 296, 205, 62, -.03, 0, Math.PI * 2 * Math.min(1, k - 1)); g.stroke(); } this.folhaTex.needsUpdate = true;
  }

  // ---------- roteiro ----------
  async comecar(destino, aoFase) {
    this.destino = destino; this.aoFase = aoFase; this.escrito = null; this._rota(destino.lat, destino.lon); this._ladrilhos(destino.lat, destino.lon); const n = this.noel; this.antes = { pai: n.grupo.parent, p: n.grupo.position.clone(), g: n.grupo.rotation.y }; this.cena.add(n.grupo); n.grupo.position.set(2.05, 0, .55); n.grupo.rotation.y = .5; n.sentado = false; n.rota = []; this.t = 0; this.fase = ''; this.ativo = true; return new Promise(f => this.fim = f);
  }
  parar() { if (!this.ativo) return; this.ativo = false; const n = this.noel; n.calar(); n.sentado = false; n.transita = null; if (this.antes?.pai) { this.antes.pai.add(n.grupo); n.grupo.position.copy(this.antes.p); n.grupo.rotation.y = this.antes.g; } this.fim?.(); }
  _entra(f) {
    const n = this.noel; if (f === 'agenda') { n.gesto = { qual: 'magia', ini: n.t, fim: n.t + 2.2 }; this.solta(2.9, 1.25, 1.5, 70, .7); } if (f === 'prepara') { n.gesticula('comemorar', 2); }
    if (f === 'sobe') n.irPara([[1.35, .1]], -1.2); if (f === 'voa' || f === 'nuvens') this._senta(); this.aoFase?.(f);
  }
  _senta() { const n = this.noel; if (n.sentado) return; n.rota = []; n.sentado = true; n.transita = null; n.avulso = null; n.gesto = null; n.grupo.position.set(...TRENO.noel); n.grupo.rotation.y = 0; this.solta(...TRENO.noel.map((x, i) => x + (i === 1 ? 1 : 0)), 120, 1); }
  quadro(dt) {
    if (!this.ativo) return; this.t += dt; let t = this.t, i = 0; while (i < FASES.length && t >= FASES[i][1]) t -= FASES[i++][1]; if (i === FASES.length) return this.parar(); const [f, dur] = FASES[i]; if (f !== this.fase) { this.fase = f; if (f === 'desce' && !this.niveis.some(m => m.userData.pronto)) return this.parar(); /* o mapa não veio: volta do planeta */ this._entra(f); } const T1 = this.t, r = this.r, el = r.domElement, asp = el.width / el.height, pe = asp < 1 ? 1 : 0, n = this.noel; this.k = t / dur;
    // altura e inclinação do trenó no pátio
    const v = f === 'voa' ? t : 0, alt = f === 'voa' ? .16 * v * v * v * .55 + sua(.4, 2, v) * .3 : 0, anda = f === 'voa' ? 1.1 * v * v : 0, sobe = f === 'voa' ? sua(.6, 2.4, v) * .30 : f === 'nuvens' ? .06 : 0, voando = f === 'voa' ? sua(.1, 1.2, v) : ['nuvens', 'globo', 'desce', 'casa'].includes(f) ? 1 : 0;
    for (const x of this.tempo) x(T1, voando); for (const x of this.renas) x.position.y = voando * Math.sin(T1 * 8.5 + x.userData.i * 1.7) * .07; this.quente.intensity = 8 + Math.sin(T1 * 7) * .7;
    const nopatio = i < 4; this.patio.visible = nopatio; if (nopatio) { const m = new T.Matrix4().makeRotationX(-sobe); m.setPosition(0, alt, anda); this.patio.matrix.copy(m.invert()); this.patio.matrixWorldNeedsUpdate = true; } this.ceu.rotation.x = sobe; this.ceu.material.uniforms.t.value = T1; this.ceu.visible = i < 5;
    this.nuvens.visible = f === 'nuvens' || f === 'voa' && v > 4; if (this.nuvens.visible) for (const c of this.nuvens.children) { const u = c.userData, z = ((u.z - T1 * 13) % 90 + 90) % 90 - 25; c.position.set(u.x, u.y - (f === 'voa' ? 6 * (1 - sua(4, 7, v)) : 0), z); c.scale.set(u.e, u.e * .5, 1); c.material.opacity = .55 * sua(-25, -12, z) * (1 - sua(45, 64, z)) * (f === 'voa' ? sua(4, 6, v) : 1); }
    // agenda
    const ag = this.agenda; ag.visible = f === 'agenda' || f === 'prepara' && t < .7; if (ag.visible) { const s = f === 'agenda' ? sua(.3, 1.1, t) : 1 - sua(0, .6, t); ag.scale.setScalar(Math.max(.001, s)); ag.position.set(2.95, 1.22 + Math.sin(T1 * 1.6) * .015, 1.55); ag.rotation.set(-.12, .28 + (1 - s) * 2, .02); this._escreve(Math.round((sua(2.6, 5.2, t) + (t > 5.6 ? sua(5.6, 6.8, t) : 0)) * 40) / 40); }
    if (f === 'prepara' && Math.random() < .5) { const x = this.renas[Math.random() * 4 | 0].position; this.solta(x.x, 1.1, x.z, 3, .4); } if (f === 'sobe' && t > 2.1) this._senta(); if (voando && i < 5 && Math.random() < .7) this.solta((Math.random() - .5) * 1.2, .15, -1.7, 2, .3);
    this._particulas(dt, voando, i);
    // câmera (no espaço do trenó)
    const c = this.cam; let p, o, fov = 38; const sac = V(ruido(T1 * .5, 3), ruido(T1 * .6, 4), 0).multiplyScalar(voando ? .035 : .015);
    if (f === 'agenda') { const k = sua(1.6, 3.4, t); p = V(mix(3.6, 3.32, k), mix(1.55, 1.42, k), mix(pe ? 6 : 5.1, pe ? 4.15 : 3.05, k)); o = V(mix(2.35, pe ? 2.93 : 2.62, k), mix(1.12, 1.27, k), 1.0); fov = pe ? 50 : 36; }
    else if (f === 'prepara') { const k = sua(0, dur, t); p = V(mix(4.6, 5.2, k), mix(1.5, 1.9, k), mix(7.6, 5.2, k)); o = V(.2, .95, mix(3.0, 1.4, k)); fov = pe ? 62 : 40; }
    else if (f === 'sobe') { const k = sua(1.6, 4.6, t), z = sua(4.2, 6.5, t); p = V(mix(4.4, OLHO.x, k), mix(1.7, OLHO.y, k) + Math.sin(k * Math.PI) * .45, mix(2.6, OLHO.z, k)); o = V(mix(.4, mix(-.36, .12, z), k), mix(1.1, mix(1.36, 1.45, z), k), mix(.3, mix(.15, 4, z), k)); fov = mix(pe ? 54 : 42, pe ? 66 : 52, k); }
    else if (f === 'voa') { const z = sua(1.5, 2.6, t) * (1 - sua(3.6, 4.6, t)); p = V(OLHO.x, OLHO.y, OLHO.z); o = V(mix(.12, -.36, z), mix(1.45, 1.36, z) - sua(4.4, 6, t) * .15, mix(4, pe ? -.02 : .16, z)); fov = pe ? 66 : 54; }
    else { const a = mix(1.15, .55, sua(0, dur, t)), d = pe ? 17 : 9; p = V(Math.sin(a) * d, 1.4 + t * .18, 1.6 + Math.cos(a) * d); o = V(0, .9, 2.3); fov = pe ? 50 : 40; }
    c.position.copy(p).add(sac); c.lookAt(o); this._lente(c, fov, asp); n.alvo.copy(c.position); n.update(dt); r.autoClear = false; r.clear();
    if (i < 5) { r.render(this.cena, c); } else if (f === 'globo') this._quadroGlobo(t, dur, asp, pe, T1); else this._quadroMapa(f, t, dur, asp, pe, T1);
  }
  // clarão de nuvem que esconde a troca de um cenário para o outro
  get veu() { const k = this.k || 0, m = Math.max; return { nuvens: m(0, 1 - k * 9, (k - .88) / .12), globo: m(0, 1 - k * 14, (k - .93) / .07), desce: m(0, 1 - k * 10), casa: m(0, (k - .95) / .05) }[this.fase] || 0; }
  _lente(c, fov, asp) { c.fov = fov; c.aspect = asp; c.updateProjectionMatrix(); c.updateMatrixWorld(); }
  _particulas(dt, voando, i) {
    const p = this.faiscas, a = p.geometry.attributes.position.array; for (let j = 0; j < p.l.length; j++) { const k = j * 3; if (p.l[j] <= 0) { a[k + 1] = -99; continue; } p.l[j] -= dt * .75; p.v[k + 1] -= dt * .8; for (let c = 0; c < 3; c++) a[k + c] += p.v[k + c] * dt; if (voando) a[k + 2] -= 7 * dt; } p.geometry.attributes.position.needsUpdate = true;
    const q = this.neve, b = q.geometry.attributes.position.array; q.visible = i < 5; for (let j = 0; j < q.l.length; j++) { const k = j * 3; if (b[k + 1] < -1) { b[k] = (Math.random() - .5) * 16; b[k + 1] = q.l[j] ? 6 : Math.random() * 6; b[k + 2] = Math.random() * 16 - 5; q.l[j] = 1; } b[k + 1] -= (.55 + j % 5 * .1) * dt; b[k] += Math.sin(this.t + j) * .1 * dt; if (voando) { b[k + 2] -= 9 * dt; if (b[k + 2] < -5) b[k + 2] += 16; } } q.geometry.attributes.position.needsUpdate = true;
  }
  // desenha o trenó por cima do mundo: a mesma câmera, vista de dentro do espaço dele
  _comTreno(cw, matriz) {
    const inv = matriz.clone().invert(), c = this.cam; new T.Matrix4().multiplyMatrices(inv, cw.matrixWorld).decompose(c.position, c.quaternion, V()); this._lente(c, cw.fov, cw.aspect); this.patio.visible = this.ceu.visible = this.nuvens.visible = this.neve.visible = false; this.r.clearDepth(); this.r.render(this.cena, c);
  }
  _quadroGlobo(t, dur, asp, pe, T1) {
    const u = sua(1.4, dur - 1.6, t), P = this.curva.getPointAt(u), tg = this.curva.getTangentAt(Math.min(.999, u)), up = P.clone().normalize(), lado = V().crossVectors(up, tg).normalize(), fr = V().crossVectors(lado, up), D = naEsfera(this.destino.lat, this.destino.lon), c = this.camG; this.u = u;
    const olho = up.clone().multiplyScalar(1).addScaledVector(lado, -.34).addScaledVector(fr, -.18).normalize().multiplyScalar(mix(mix(pe ? 4.3 : 3.0, pe ? 3.2 : 2.35, sua(0, 6, t)), pe ? 1.75 : 1.5, sua(dur - 3, dur, t))); c.position.copy(olho); c.up.copy(Math.abs(up.y) > .9 ? V().copy(fr) : V(0, 1, 0)).lerp(fr.y < 0 ? fr.clone().negate() : fr, 1 - sua(0, .45, 1 - Math.abs(up.y))).normalize(); c.lookAt(P.clone().multiplyScalar(mix(.55, .95, sua(dur - 3, dur, t)))); this._lente(c, 40, asp);
    this.ceuG.material.uniforms.t.value = T1; this.traco.material.uniforms.u.value = u; this.traco.material.uniforms.t.value = T1; this.alvoG.scale.setScalar(.09 + .03 * Math.sin(T1 * 5)); this.polo.scale.setScalar(.10); this.r.render(this.cenaG, c);
    const e = mix(.032, .017, sua(dur - 3, dur, t)) * (pe ? .85 : 1), m = new T.Matrix4().makeBasis(lado, up, fr).scale(V(e, e, e)); m.setPosition(P); this._comTreno(c, m);
  }
  _quadroMapa(f, t, dur, asp, pe, T1) {
    const casa = f === 'casa', k = casa ? 1 : sua(0, dur, t), alto = 1.5 * 2 ** (mix(8, 0, casa ? 1 : Math.pow(k, .92))) * (casa ? mix(1, .72, sua(0, 5, t)) : 1) * (pe ? 1.35 : 1), inc = casa ? mix(.62, .86, sua(0, 6, t)) : .62 * sua(.55, 1, k), gira = casa ? t * .045 : -.5 * (1 - k), c = this.camM;
    c.up.set(0, 1, 0); c.position.set(Math.sin(gira) * Math.sin(inc) * alto, Math.cos(inc) * alto, Math.cos(gira) * Math.sin(inc) * alto + alto * .0001); if (inc < .02) c.up.set(-Math.sin(gira), 0, -Math.cos(gira)); else c.up.set(-Math.sin(gira), .0, -Math.cos(gira)).lerp(V(0, 1, 0), sua(0, .6, inc)).normalize(); c.lookAt(0, casa ? .05 : 0, 0); c.near = alto * .02; c.far = alto * 60; this._lente(c, 42, asp);
    for (const m of this.niveis) { const u = m.material.uniforms; if (m.userData.pronto) u.ok.value = Math.min(1, u.ok.value + .05); u.neblina.value = alto; const largo = m.scale.x; m.visible = u.ok.value > 0 && largo > alto * .28 && (largo < alto * 90 || m === this.niveis[0]); }
    const ch = casa ? sua(1.2, 2.2, t) * (1 + .16 * Math.sin(Math.min(1, Math.max(0, (t - 1.8) / .9)) * Math.PI)) : 0; this.casa.scale.setScalar(Math.max(.0001, (pe ? .036 : .045) * ch)); this.casa.visible = ch > .01; const lz = alto * .11; this.luzCasa.scale.setScalar(lz * (1.1 + .25 * Math.sin(T1 * 4))); this.luzCasa.position.set(0, casa ? .16 * ch : 0, 0); this.luzCasa.visible = k > .45; const a = T1 * .7 % 1; this.anel.visible = k > .45; this.anel.scale.setScalar(alto * (.03 + a * .16)); this.anel.material.opacity = (1 - a) * .8;
    const nu = casa ? 0 : (1 - sua(0, .20, k)) + sua(.52, .62, k) * (1 - sua(.62, .78, k)) * .8; this.nuvM.visible = nu > .01; for (const n of this.nuvM.children) { const { a, i } = n.userData, d = alto * (.10 + (i % 5) * .09) * (1 + k * 2), y = c.position.y - alto * (.45 + i % 3 * .12); n.position.set(Math.cos(a) * d, y, Math.sin(a) * d); n.scale.set(alto * .62, alto * .36, 1); n.material.opacity = Math.min(1, nu); }
    this.r.render(this.cenaM, c);
    // trenó: acompanha a descida e, na chegada, dá uma volta em torno da casa
    const m = new T.Matrix4(); if (!casa) { const e = alto * .021, fr = V(Math.sin(gira) * -1, 0, -Math.cos(gira)), up = V(0, 1, 0), la = V().crossVectors(up, fr); m.makeBasis(la, up, fr).scale(V(e, e, e)); m.setPosition(fr.clone().multiplyScalar(-alto * (.15 - .04 * k)).addScaledVector(la, alto * .05 * Math.sin(T1)).setY(alto * .22)); }
    else { const s = -T1 * .62, R = alto * .27, e = alto * .017, fr = V(-Math.sin(s), 0, Math.cos(s)).negate(), up = V(-Math.cos(s) * .35, 1, -Math.sin(s) * .35).normalize(), la = V().crossVectors(up, fr).normalize(); m.makeBasis(la, V().crossVectors(fr, la), fr).scale(V(e, e, e)); m.setPosition(Math.cos(s) * R, alto * .20 + Math.sin(T1) * alto * .01, Math.sin(s) * R); }
    this._comTreno(c, m);
  }
}
export const TRENO = { giro: Math.PI / 2, escala: 1.38, noel: [-.36, .34, .22] }, OLHO = V(.50, 2.02, -.16);

// Textos do voo desenhados na própria imagem: assim aparecem também na TV e na gravação
const km = new Intl.NumberFormat('pt-BR');
export class Placar {
  constructor() {
    this.cena = new T.Scene(); this.cam = new T.Camera(); const q = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const tx = new T.CanvasTexture(c); tx.generateMipmaps = false; tx.minFilter = T.LinearFilter; const m = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: { m: { value: tx }, a: { value: 0 }, r: { value: new T.Vector4() } }, vertexShader: 'uniform vec4 r;varying vec2 v;void main(){v=uv;gl_Position=vec4((r.xy+uv*r.zw)*2.-1.,0.,1.);}', fragmentShader: 'uniform sampler2D m;uniform float a;varying vec2 v;void main(){vec4 c=texture2D(m,v);gl_FragColor=vec4(c.rgb,c.a*a);}' })); m.frustumCulled = false; this.cena.add(m); return { c, tx, u: m.material.uniforms, m }; };
    this.a = q(900, 210); this.b = q(1500, 150);
  }
  _texto(q, linhas) { const g = q.c.getContext('2d'); g.clearRect(0, 0, q.c.width, q.c.height); g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 10; for (const [t, x, y, f, cor] of linhas) { g.font = f; g.fillStyle = cor; const w = g.measureText(t).width; g.save(); g.translate(x, y); g.scale(Math.min(1, (q.c.width - x - 12) / w), 1); g.fillText(t, 0, 0); g.fillText(t, 0, 0); g.restore(); } q.tx.needsUpdate = true; }
  desenha(r, p, asp, dt) {
    const g = p.fase === 'globo', d = p.fase === 'desce' || p.fase === 'casa', pe = asp < 1, D = p.destino, grande = 'bold 104px Georgia,serif', leve = '46px "Segoe UI",system-ui,sans-serif';
    const t = g ? km.format(Math.round(distancia(D.lat) * (p.u || 0) / 10) * 10) + ' km' : D.nome, s = g ? 'desde o Polo Norte' : D.regiao || ''; if ((g || d) && t + s !== this.antes) { this.antes = t + s; this._texto(this.a, [[t, 12, 108, grande, '#f0c886'], [s, 14, 178, leve, '#fff6e4']]); }
    const cr = ATRIBUICAO + (D.osm ? ' · Lugar: © OpenStreetMap' : ''), chave = cr + pe; if (chave !== this.cr) { this.cr = chave; this.b.tx.dispose(); this.b.c.width = pe ? 800 : 1500; this.b.c.height = pe ? 250 : 40; const n = pe ? 36 : 200, ls = []; for (const w of cr.split(' ')) ls.length && (ls.at(-1) + ' ' + w).length <= n ? ls[ls.length - 1] += ' ' + w : ls.push(w); this._texto(this.b, ls.slice(0, 5).map((l, i) => [l, 8, (pe ? 40 : 28) + i * 48, (pe ? 40 : 22) + 'px "Segoe UI",system-ui,sans-serif', '#e4eaf8'])); }
    for (const q of [this.a, this.b]) q.u.a.value = Math.max(0, Math.min(1, q.u.a.value + (g || d ? dt : -dt) * 2)); if (!this.a.u.a.value) return;
    const w = pe ? .56 : .30, W = pe ? .56 : .80; this.a.u.r.value.set(pe ? .035 : .025, (pe ? .985 : .965) - w * asp * 210 / 900, w, w * asp * 210 / 900); const H = W * asp * (pe ? 250 / 800 : 40 / 1500); this.b.u.r.value.set(pe ? .035 : .012, pe ? .985 - w * asp * 210 / 900 - H : .004, W, H); // em pé fica embaixo do nome: no pé da tela estão os botões
     const ac = r.autoClear; r.autoClear = false; r.render(this.cena, this.cam); r.autoClear = ac;
  }
}
