// Videogames montados por código, peça por peça, com medidas próximas das reais (1 unidade = altura do PS5 em pé). Sem marcas nem logotipos.
import * as T from 'three';

/** Caixa de cantos redondos: um cubo subdividido, com cada ponto a r de distância da caixa interna. */
function caixaRedonda(x, y, z, r) {
  const n = 9, geo = new T.BoxGeometry(1, 1, 1, n, n, n), a = geo.attributes.position, N = geo.attributes.normal, d = new T.Vector3(), m = [x / 2 - r, y / 2 - r, z / 2 - r], k = [x, y, z];
  for (let i = 0; i < a.count; i++) {
    const v = [a.getX(i), a.getY(i), a.getZ(i)].map(c => { const q = Math.round((c + .5) * n), l = q <= 4 ? -1 : 1, f = q <= 4 ? 1 - q / 4 : (q - 5) / 4; return [l, f]; }); // metade dos pontos em cada canto; o trecho reto fica entre os dois do meio
    d.set(v[0][0] * v[0][1], v[1][0] * v[1][1], v[2][0] * v[2][1]).normalize(); a.setXYZ(i, v[0][0] * m[0] + d.x * r, v[1][0] * m[1] + d.y * r, v[2][0] * m[2] + d.z * r); N.setXYZ(i, d.x, d.y, d.z);
  } return geo;
}

const mat = (cor, r = .45, m = 0, o = {}) => new T.MeshStandardMaterial({ color: cor, roughness: r, metalness: m, ...o });
const luz = (cor, f = 2.4) => new T.MeshStandardMaterial({ color: 0x000000, emissive: cor, emissiveIntensity: f });
const caixa = (g, x, y, z, m, p = [0, 0, 0], r = .02) => { const o = new T.Mesh(caixaRedonda(x, y, z, Math.min(r, x / 2.01, y / 2.01, z / 2.01)), m); o.position.set(...p); g.add(o); return o; };
const rolo = (g, r, h, m, p, gira = [Math.PI / 2, 0, 0], r2 = r) => { const o = new T.Mesh(new T.CylinderGeometry(r, r2, h, 40), m); o.position.set(...p); o.rotation.set(...gira); g.add(o); return o; };

/** Placa branca do PS5: cantos redondos e bordas que se abrem para fora. */
function aba(lado, m) {
  const H = 1.0, P = .68, geo = new T.BoxGeometry(.022, 1, 1, 1, 48, 36), a = geo.attributes.position;
  for (let i = 0; i < a.count; i++) {
    let u = a.getZ(i) * 2, v = a.getY(i) * 2; const n = 7, k = Math.max(Math.abs(u), Math.abs(v)) / (Math.pow(Math.abs(u) ** n + Math.abs(v) ** n, 1 / n) || 1); u *= k; v *= k; // canto arredondado
    const abre = .085 + .05 * Math.max(0, v) ** 2.2 + .028 * Math.max(0, -v) ** 2.4 + .045 * Math.max(0, u) ** 2.6 + .02 * Math.max(0, u) * v; a.setXYZ(i, lado * (abre + a.getX(i) * lado), v * H / 2 * (1 + .035 * u), u * P / 2 + .012 * v);
  }
  geo.computeVertexNormals(); const o = new T.Mesh(geo, m); return o;
}
/** Controle de dois punhos, usado nos três aparelhos, com cores próprias. */
function controle(c) {
  const g = new T.Group(), s = new T.Shape(); s.moveTo(-.10, .085); s.bezierCurveTo(-.17, .10, -.205, .06, -.222, -.02); s.bezierCurveTo(-.24, -.10, -.235, -.165, -.195, -.17); s.bezierCurveTo(-.15, -.172, -.135, -.075, -.09, -.062); s.lineTo(.09, -.062); s.bezierCurveTo(.135, -.075, .15, -.172, .195, -.17); s.bezierCurveTo(.235, -.165, .24, -.10, .222, -.02); s.bezierCurveTo(.205, .06, .17, .10, .10, .085); s.closePath();
  const corpo = new T.Mesh(new T.ExtrudeGeometry(s, { depth: .035, bevelEnabled: true, bevelSize: .016, bevelThickness: .022, bevelSegments: 6, curveSegments: 20 }), c.corpo); g.add(corpo); const f = .058;
  const alav = (x, y) => { rolo(g, .034, .01, c.escuro, [x, y, f]); rolo(g, .016, .03, c.escuro, [x, y, f + .014]); rolo(g, .027, .012, c.escuro, [x, y, f + .032]); };
  if (c.xbox) { alav(-.135, .035); alav(.065, -.028); } else { alav(-.068, -.03); alav(.068, -.03); }
  const cx = c.xbox ? -.065 : -.135, cy = c.xbox ? -.028 : .032; caixa(g, .052, .017, .012, c.botao, [cx, cy, f], .005); caixa(g, .017, .052, .012, c.botao, [cx, cy, f], .005); // direcional
  [[0, .026], [.026, 0], [0, -.026], [-.026, 0]].forEach(([x, y], i) => rolo(g, .0115, .012, c.cores ? mat(c.cores[i], .35) : c.botao, [.135 + x, .034 + y, f]));
  if (!c.xbox) { caixa(g, .115, .062, .012, c.toque ?? c.corpo, [0, .048, f - .002], .008); if (c.azul) { caixa(g, .003, .06, .013, c.azul, [-.061, .048, f - .001], .001); caixa(g, .003, .06, .013, c.azul, [.061, .048, f - .001], .001); } } else rolo(g, .015, .012, luz(0xffffff, 1.2), [0, .055, f]);
  for (const l of [-1, 1]) caixa(g, .07, .026, .05, c.escuro, [l * .145, .098, .018], .011); g.traverse(m => { if (m.isMesh) m.castShadow = true; }); return g;
}
const poe = (g, o, p, r, e = 1) => { o.position.set(...p); o.rotation.set(...r); o.scale.setScalar(e); g.add(o); };

const FAZ = {
  ps5() {
    const g = new T.Group(), branco = mat(0xa9acb3, .5), preto = mat(0x0b0c10, .16, .1), fosco = mat(0x15161b, .6), azul = luz(0x3f8cff, 3);
    caixa(g, .155, .965, .60, preto, [0, 0, -.012], .03); g.add(aba(-1, branco), aba(1, branco));
    for (const l of [-1, 1]) caixa(g, .007, .86, .008, azul, [l * .074, .03, .292], .003); // filetes de luz junto às placas
    for (let i = 0; i < 9; i++) caixa(g, .13, .004, .02, fosco, [0, .44 - i * .011, .286], .001); // grades de ar
    caixa(g, .020, .006, .006, fosco, [0, -.16, .292], .001); caixa(g, .012, .032, .006, fosco, [0, -.10, .292], .003); caixa(g, .006, .30, .010, fosco, [.045, -.20, .290], .002); // entradas e leitor de disco
    rolo(g, .19, .028, fosco, [0, -.515, 0], [0, 0, 0], .2); poe(g, controle({ corpo: branco, escuro: fosco, botao: mat(0xd9dce2, .4), toque: branco, azul: luz(0x3f8cff, 2) }), [.42, -.34, .20], [-.18, -.30, .05], 1.0); return g;
  },
  ps4() {
    const g = new T.Group(), fosco = mat(0x1c1d21, .62), brilho = mat(0x0a0a0c, .12, .15), escuro = mat(0x08080a, .5), corpo = new T.Group(); // dois blocos inclinados com um vão no meio
    const bloco = (y, h, m1, m2) => { for (const [x, w, m] of [[-.175, .60, m1], [.325, .385, m2]]) { const o = caixa(corpo, w, h, .86, m, [x, y, 0], .008), a = o.geometry.attributes.position; for (let i = 0; i < a.count; i++) a.setZ(i, a.getZ(i) + (a.getY(i) + y) * .55 * (a.getZ(i) > 0 ? 1 : -1) * (a.getZ(i) > 0 ? 1 : .8)); o.geometry.computeVertexNormals(); } };
    bloco(.053, .082, fosco, brilho); bloco(-.053, .082, fosco, fosco); caixa(corpo, .96, .022, .80, escuro, [.02, 0, 0], .004); caixa(corpo, .006, .002, .84, luz(0x3f7dff, 3.2), [.129, .0955, .02], .001); caixa(corpo, .30, .004, .006, luz(0x222630, .4), [-.22, .004, .402], .001);
    corpo.position.set(0, .12, 0); corpo.rotation.x = .12; g.add(corpo); poe(g, controle({ corpo: fosco, escuro, botao: brilho, toque: mat(0x26272c, .5), cores: [0x3fc79a, 0xe0484a, 0x5a86e0, 0xd87fc0] }), [.05, .33, .46], [-.55, .12, .04], 1.15); return g;
  },
  xbox() {
    const g = new T.Group(), preto = mat(0x131416, .7), escuro = mat(0x050506, .5), verde = luz(0x2fd04a, 1.1); caixa(g, .52, 1.0, .52, preto, [0, 0, 0], .022);
    const topo = rolo(g, .222, .02, escuro, [0, .492, 0], [0, 0, 0]); topo.renderOrder = 1; for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) if (Math.hypot(x, z) < 4.5) rolo(g, .0165, .006, Math.hypot(x, z) > 2.4 && x + z > 0 ? verde : mat(0x1d1f22, .6), [x * .047, .503, z * .047], [0, 0, 0]); // furos com o fundo verde
    rolo(g, .019, .008, luz(0xffffff, 1.6), [-.19, .43, .261]); caixa(g, .008, .30, .006, escuro, [-.19, -.12, .260], .002); caixa(g, .030, .012, .006, escuro, [.18, -.42, .260], .002); caixa(g, .50, .022, .50, escuro, [0, -.51, 0], .008);
    poe(g, controle({ xbox: 1, corpo: mat(0x1b1c1f, .55), escuro, botao: mat(0x2a2c30, .4), cores: [0xf0c02a, 0xe2483c, 0x46b84c, 0x3a7be0] }), [.40, -.36, .34], [-.20, -.28, .05], 1.05); return g;
  },
  switch() {
    const g = new T.Group(), corpo = mat(0x1a1b1f, .5), escuro = mat(0x0a0a0c, .4), tela = new T.MeshStandardMaterial({ color: 0x05070c, roughness: .08, emissive: 0x1a4f8f, emissiveIntensity: .55 });
    caixa(g, .86, .50, .06, corpo, [0, 0, 0], .012); caixa(g, .76, .43, .01, tela, [0, 0, .029], .006);
    for (const [l, cor] of [[-1, 0x12b5e8], [1, 0xff4a3d]]) { const s = new T.Shape(), w = .19, h = .25, r = .12; s.moveTo(0, -h); s.lineTo(w - r, -h); s.quadraticCurveTo(w, -h, w, -h + r); s.lineTo(w, h - r); s.quadraticCurveTo(w, h, w - r, h); s.lineTo(0, h); s.closePath(); const m = new T.Mesh(new T.ExtrudeGeometry(s, { depth: .05, bevelEnabled: true, bevelSize: .006, bevelThickness: .008, bevelSegments: 4, curveSegments: 18 }), mat(cor, .5)); m.position.set(l * .436, 0, l > 0 ? -.025 : .025); if (l < 0) m.rotation.y = Math.PI; g.add(m);
      const x = l * .525, ya = l < 0 ? .12 : -.05, yb = l < 0 ? -.05 : .12; rolo(g, .043, .012, escuro, [x, ya, .038]); rolo(g, .034, .03, escuro, [x, ya, .052]); for (const [a, b] of [[0, .04], [.04, 0], [0, -.04], [-.04, 0]]) rolo(g, .0155, .014, escuro, [x + a, yb + b, .038]); caixa(g, .034, .009, .01, escuro, [x - l * .03, .20, .036], .003); }
    g.rotation.x = -.12; const fora = new T.Group(); fora.add(g); return fora;
  },
};
/** Texto do pedido -> qual aparelho, ou null. "PlayStation" sem número é o mais novo. */
export function acharConsole(...textos) { const s = textos.join(' ').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); if (/\bps ?4\b|play ?station ?(4|quatro)/.test(s)) return 'ps4'; if (/\bps ?5\b|play ?station/.test(s)) return 'ps5'; if (/\bx ?box\b/.test(s)) return 'xbox'; if (/\bswitch\b|\bnintendo\b/.test(s)) return 'switch'; return null; }
export function montar(qual) { const g = FAZ[qual](); g.traverse(m => { if (m.isMesh) { m.castShadow = true; m.material.envMapIntensity = .9; } }); return g; }
export const CONSOLES = Object.keys(FAZ);
