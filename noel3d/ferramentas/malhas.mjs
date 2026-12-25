// Prepara as malhas: para cada modelo .glb grava ao lado um "<modelo>.glb.malhas" com versões mais leves da mesma malha.
// O .glb não muda: as versões usam os mesmos vértices e a mesma pintura, só com menos triângulos, e trazem o erro de cada uma.
// Uso (precisa de `npm i @gltf-transform/core @gltf-transform/extensions meshoptimizer`): node malhas.mjs <pasta ou .glb> [parte/total]
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const req = createRequire(path.resolve(process.env.MODULOS || '.', 'x.js')), imp = async n => import(pathToFileURL(req.resolve(n)).href);
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions');
const { MeshoptDecoder: D, MeshoptEncoder: E, MeshoptSimplifier: S } = await imp('meshoptimizer'); await Promise.all([D.ready, E.ready, S.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': D });
const MINIMO = 4000; // malha menor que isso já é leve

function ordena(ix) { const c = new Uint32Array(ix), [mapa] = E.reorderMesh(c, true, true), volta = []; mapa.forEach((n, a) => { if (n !== 0xffffffff) volta[n] = a; }); return c.map(i => volta[i]); }
function cadeia(ix, pos, at, pesos, trava, bandeiras) {
  const esc = S.getScale(pos, 3), saida = []; let antes = ix.length;
  for (const f of [.6, .36, .2, .11, .06, .03]) {
    const [n, e] = at ? S.simplifyWithAttributes(ix, pos, 3, at, pesos.length, pesos, trava, Math.floor(ix.length * f / 3) * 3, .06, bandeiras) : S.simplify(ix, pos, 3, Math.floor(ix.length * f / 3) * 3, .06, bandeiras);
    if (n.length < 900 || n.length > antes * .82) continue; antes = n.length; saida.push([ordena(n), e * esc]);
  }
  return saida;
}
const PESOS = [.25, .25, .25, .5, .5];
// junta as duas tentativas: do mesmo peso, fica a de menor erro
function melhor(a, b) { const t = [...a, ...b].sort((x, y) => y[0].length - x[0].length || x[1] - y[1]), r = []; for (const q of t) { while (r.length && r.at(-1)[1] >= q[1]) r.pop(); if (!r.length || q[0].length < r.at(-1)[0].length * .82) r.push(q); } return r; }
async function modelo(arq) {
  const rosto = /mamae/.test(arq) ? [1.24, 1.48] : [1.42, 1.67], doc = await io.read(arq), prims = [], blocos = []; let total = 0, deslocado = 0;
  doc.getRoot().listMeshes().forEach((m, im) => m.listPrimitives().forEach((p, ip) => {
    const P = p.getAttribute('POSITION'), I = p.getIndices(); if (!I || p.getMode() !== 4 || I.getCount() / 3 < MINIMO) return;
    const n = P.getCount(), N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0'), pele = !!p.getAttribute('JOINTS_0'), pos = new Float32Array(n * 3), at = new Float32Array(n * 5), a = [], ix = Uint32Array.from(I.getArray()), trava = pele ? new Uint8Array(n) : null;
    for (let i = 0; i < n; i++) { P.getElement(i, a); pos.set(a.slice(0, 3), i * 3); if (pele && a[1] > rosto[0] && a[1] < rosto[1] && a[2] > .03) trava[i] = 1; if (N) { N.getElement(i, a); at.set(a.slice(0, 3), i * 5); } if (U) { U.getElement(i, a); at.set(a.slice(0, 2), i * 5 + 3); } }
    const v = melhor(cadeia(ix, pos, at, PESOS, trava, ['Prune']), pele ? [] : cadeia(ix, pos, at, PESOS, trava, ['Prune', 'Permissive'])), s = cadeia(ix, pos, null, null, null, ['Prune', 'Permissive']);
    const guarda = L => L.map(([x, e]) => { const o = total; blocos.push(x); total += x.length; return [o, x.length, +e.toPrecision(4)]; });
    if (v.length || s.length) { const de = total, r = { m: im, p: ip, n: ix.length, v: guarda(v), s: guarda(s) }; const junto = new Uint32Array(total - de); let k = 0; for (const b of blocos) { junto.set(b, k); k += b.length; } blocos.length = 0;
      for (const L of [r.v, r.s]) for (const q of L) q[0] -= de; const c = E.encodeIndexBuffer(new Uint8Array(junto.buffer), junto.length, 4); r.c = junto.length; r.b = [deslocado, c.length]; deslocado += c.length; prims.push([r, c]); }
  }));
  const dest = arq + '.malhas'; if (!prims.length) { fs.rmSync(dest, { force: true }); return null; }
  const cab = Buffer.from(JSON.stringify(prims.map(x => x[0]))), t = Buffer.alloc(4); t.writeUInt32LE(cab.length); fs.writeFileSync(dest, Buffer.concat([t, cab, ...prims.map(x => x[1])]));
  return prims.map(([r]) => `${r.n / 3 | 0} -> ${r.v.map(q => `${q[1] / 3}(${q[2]})`).join(' ')} | sombra ${r.s.map(q => `${q[1] / 3}(${q[2]})`).join(' ')}`).join('\n   ') + `  [${fs.statSync(dest).size / 1024 | 0} KB]`;
}
const acha = d => fs.statSync(d).isFile() ? [d] : fs.readdirSync(d, { withFileTypes: true }).flatMap(x => x.isDirectory() ? acha(path.join(d, x.name)) : x.name.endsWith('.glb') ? [path.join(d, x.name)] : []);
const [k, n] = (process.argv[3] || '0/1').split('/').map(Number);
for (const [i, a] of acha(process.argv[2]).entries()) if (i % n === k) { const r = await modelo(a); if (r) console.log(path.basename(a), r); }
