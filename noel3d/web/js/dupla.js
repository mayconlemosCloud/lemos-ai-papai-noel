// Mamãe Noel: entra andando quando alguém a chama, fica ao lado do Papai Noel durante a ceninha e vai embora depois.
// Só é baixada na primeira vez que alguém a chama: a abertura não fica mais pesada.
import * as T from 'three';
import { modelo } from './palco-cena.js';
import { Mamae } from './mamae.js';
import { Oculos } from './oculos.js';
import { ligarCenas } from './cenas.js';
import { reg } from './registro.js';

const espera = s => new Promise(r => setTimeout(r, s * 1000)), sorteio = (a, b) => a + Math.random() * (b - a);
const LADO = [-.80, .62], PORTA = [-3.3, 1.35]; // onde ela fica, ao lado dele, e por onde entra e sai

export async function chamarMamae(palco) {
  const i = performance.now(), { noel } = palco, [gm, an, go] = await Promise.all([modelo('assets/mamae-noel.glb'), fetch('assets/anima.json').then(x => x.json()), modelo('assets/itens/sunglasses.glb')]);
  const m = new Mamae(gm, an), g = m.grupo; g.position.set(PORTA[0], 0, PORTA[1]); m.humor = 'alegre';
  go.scene.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); o.material.color.set('#17171b'); o.material.roughness = .16; o.material.metalness = 0; } });
  const oculos = [new Oculos(noel, 'noel', go.scene.clone()), new Oculos(m, 'mamae', go.scene.clone())];
  await palco.magia.preparar(g, noel.grupo); g.visible = false; palco.cena.add(g);
  const d = { m, oculos, aqui: false }; let vez = 0;
  const marca = sim => document.body.classList.toggle('teatro', sim);
  d.chega = async () => {
    marca(true); const v = ++vez, longe = !g.visible; d.aqui = true; if (longe) { g.position.set(PORTA[0], 0, PORTA[1]); g.rotation.y = 1.3; g.visible = true; } reg('mamae_chegou');
    noel.olhe(new T.Vector3(-1.6, 1.3, 1.2), 3); await Promise.all([palco.ir('centro'), Math.hypot(g.position.x - LADO[0], g.position.z - LADO[1]) > .12 && Promise.race([m.irPara([LADO], .16), espera(9)])]);
    if (v === vez) palco.plano('dupla', 4);
  };
  d.sai = async () => { if (!d.aqui) return; marca(false); const v = ++vez; d.aqui = false; d.cena.fim(); m.calar(); m.estado = 'ocioso'; m.gesticula('acenar', 1.6); await espera(1.2); if (v !== vez) return; await Promise.race([m.irPara([PORTA], -1.3), espera(9)]); if (v === vez) g.visible = false; };
  d.some = () => { marca(false); vez++; d.aqui = false; d.cena.fim(true); m.calar(); m.estado = 'ocioso'; g.visible = false; }; // voltou ao menu: na hora
  // ela está falando: a câmera mostra os dois ou chega perto dela, e ele olha para ela
  d.falou = dur => { if (!d.cena.ativa) palco.plano(Math.random() < .4 ? 'mamae' : 'dupla', dur + .8); noel.olhe(m.o.Head.getWorldPosition(new T.Vector3()), dur); };
  ligarCenas(palco, d);
  let t = 0, antes = performance.now(), olhar = 0;
  palco.tempo.push(() => {
    const agora = performance.now(), dt = Math.min(.05, (agora - antes) / 1000); antes = agora; t += dt; for (const o of oculos) o.update(dt); if (!g.visible) return;
    m.alvo.copy(noel.alvo); if (noel.estado === 'falando' && t > olhar) { olhar = t + sorteio(4, 9); m.olhe(noel.o.Head.getWorldPosition(new T.Vector3()), sorteio(1.5, 3)); if (Math.random() < .3) m.nods = 1; }
    m.update(dt); if (m.acao.Dance && noel.acao.Dance && m.avulso && noel.avulso) m.acao.Dance.time = noel.acao.Dance.time; // no mesmo passo
  });
  reg('mamae_pronta', { s: (performance.now() - i) / 1000 }); return d;
}
