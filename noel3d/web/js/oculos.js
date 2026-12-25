// Óculos escuros presos à cabeça. Descem devagar do alto, como no meme, e sobem para sair.
import * as T from 'three';

const ROSTO = { noel: { y: 1.592, z: .128, tam: 1.12 }, mamae: { y: 1.401, z: .142, tam: 1.12 } }; // altura dos olhos e frente do rosto na malha em repouso, em metros
export class Oculos {
  constructor(quem, rosto, modelo) {
    const r = ROSTO[rosto]; this.o = new T.Group(); this.dentro = modelo; this.k = 0; this.quer = 0; let pele; quem.modelo.traverse(o => o.isSkinnedMesh && (pele = o));
    const i = pele.skeleton.bones.findIndex(b => b.name === 'Head'); // da malha em repouso para o osso da cabeça
    new T.Matrix4().copy(pele.skeleton.boneInverses[i]).multiply(new T.Matrix4().compose(new T.Vector3(0, r.y - .0267 * r.tam, r.z - .0664 * r.tam), new T.Quaternion(), new T.Vector3(r.tam, r.tam, r.tam))).decompose(this.o.position, this.o.quaternion, this.o.scale);
    modelo.traverse(m => { if (m.isMesh) { m.frustumCulled = false; m.castShadow = false; } }); this.o.add(modelo); this.o.visible = false; quem.o.Head.add(this.o);
  }
  por(sim = true) { this.quer = sim ? 1 : 0; }
  update(dt) {
    if (this.k === this.quer) return; this.k = T.MathUtils.clamp(this.k + Math.sign(this.quer - this.k) * dt / (this.quer ? 1.3 : .7), 0, 1);
    const e = 1 - this.k; this.o.visible = this.k > .02; this.dentro.position.y = e * e * .38; this.dentro.position.z = e * .05; this.dentro.rotation.z = e * .5; this.dentro.scale.setScalar(Math.min(1, this.k * 5));
  }
}
