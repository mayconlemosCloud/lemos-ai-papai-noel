// Nível de detalhe pelo tamanho na tela: a cada quadro cada malha usa a versão mais leve cuja diferença não chega a um
// ponto da imagem. As versões vêm de "<modelo>.glb.malhas" (ferramentas/malhas.mjs); vértices e pintura são os mesmos.
import * as T from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const TOLERA = 1, SOMBRA = 1.5, PERSONAGEM = .5; // diferença aceita, em pontos da imagem e do mapa de sombra; o Papai Noel é mais exigente
const quadro = new T.Vector2(), centro = new T.Vector3(), esfera = new T.Sphere();
export const malhas = { ligado: !new URLSearchParams(location.search).has('inteiras') };

export async function lerMalhas(url) {
  if (!malhas.ligado) return null;
  try { const q = await fetch(url + '.malhas'); if (!q.ok) return null; await MeshoptDecoder.ready; const b = new Uint8Array(await q.arrayBuffer()), n = new DataView(b.buffer).getUint32(0, true); return { cab: JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + n))), dados: b.subarray(4 + n) }; } catch { return null; }
}
export function usarMalhas(gltf, x) {
  if (!x) return; const { cab, dados } = x;
  gltf.scene.traverse(o => {
    const a = o.isMesh && gltf.parser.associations.get(o), r = a && cab.find(c => c.m === a.meshes && c.p === (a.primitives ?? 0)), g = o.geometry; if (!r || g.index?.count !== r.n) return;
    if (!g.userData.niveis) {
      const extra = new Uint32Array(r.c); MeshoptDecoder.decodeIndexBuffer(new Uint8Array(extra.buffer), r.c, 4, dados.subarray(r.b[0], r.b[0] + r.b[1]));
      const tudo = new (g.attributes.position.count > 65535 ? Uint32Array : Uint16Array)(r.n + r.c); tudo.set(g.index.array); tudo.set(extra, r.n); g.setIndex(new T.BufferAttribute(tudo, 1));
      const L = q => [[0, r.n, 0], ...q.map(([d, c, e]) => [r.n + d, c, e])]; g.userData.niveis = { v: L(r.v), s: L(r.s) }; g.setDrawRange(0, r.n); if (!g.boundingSphere) g.computeBoundingSphere();
    }
  });
  ligarMalhas(gltf.scene);
}
const escolhe = (L, erro) => { let q = L[0]; if (!malhas.ligado) return q; for (const n of L) if (n[2] <= erro) q = n; return q; };
// quanto mede, em unidades da malha, um ponto da imagem na parte mais próxima dela
function ponto(o, camera, altura) {
  // com esqueleto quem dá o tamanho são os ossos: a malha já está em metros e fica onde está o quadril
  const osso = o.isSkinnedMesh && o.skeleton.bones[0], M = o.matrixWorld, k = osso ? 1 : M.getMaxScaleOnAxis(), e = esfera.copy(o.geometry.boundingSphere); osso ? centro.setFromMatrixPosition(osso.matrixWorld) : centro.copy(e.center).applyMatrix4(M);
  const d = Math.max(.25, centro.distanceTo(camera.getWorldPosition(e.center)) - e.radius * k); return 2 * d / (camera.projectionMatrix.elements[5] * altura) / k;
}
const antes = function (r, cena, camera, g) { const L = g.userData.niveis; if (!L) return; const alvo = r.getRenderTarget(), h = alvo ? alvo.height : r.getDrawingBufferSize(quadro).y, q = escolhe(L.v, (this.isSkinnedMesh ? PERSONAGEM : TOLERA) * ponto(this, camera, h)); g.setDrawRange(q[0], q[1]); };
const antesSombra = function (r, o, camera, sombra, g) { const L = g.userData.niveis; if (!L) return; const q = escolhe(L.s, SOMBRA * ponto(this, sombra, r.getRenderTarget()?.height || 1024)); g.setDrawRange(q[0], q[1]); };
// clones não herdam os avisos do three.js: chamar também depois de clonar
export function ligarMalhas(raiz) { raiz.traverse(o => { if (o.isMesh && o.geometry.userData.niveis) { o.onBeforeRender = antes; o.onBeforeShadow = antesSombra; } }); }
