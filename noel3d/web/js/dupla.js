// Mamãe Noel ao lado do Papai Noel na live. De vez em quando os dois põem óculos escuros e dançam juntos.
// Carrega depois que o palco já está no ar: se faltar memória para ela, ele continua sozinho.
import * as T from 'three';
import { modelo } from './palco-cena.js';
import { Mamae } from './mamae.js';
import { Oculos } from './oculos.js';
import { ligarCenas } from './cenas.js';
import { reg } from './registro.js';

const espera = s => new Promise(r => setTimeout(r, s * 1000)), sorteio = (a, b) => a + Math.random() * (b - a);
const LADO = [-.80, .62], OUTRO = [.45, .75], PERTO = { centro: LADO, poltrona: OUTRO, arvore: [.55, -.2], lareira: [-3.05, -.55], bancada: [-2.85, .2], renas: [6.2, .8] }; // ao lado dele; e onde fica quando ele senta na poltrona, para não tampar
const INTERVALO = [55, 95], DANCA = 9;        // s entre um show e outro; quanto dançam

export async function chamarMamae(palco) {
  const { noel } = palco, [gm, an, go] = await Promise.all([modelo('assets/mamae-noel.glb'), fetch('assets/anima.json').then(x => x.json()), modelo('assets/itens/sunglasses.glb')]);
  const m = new Mamae(gm, an), g = m.grupo; g.position.set(LADO[0], 0, LADO[1]); g.rotation.y = .16; m.humor = 'alegre';
  go.scene.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); o.material.color.set('#17171b'); o.material.roughness = .16; o.material.metalness = 0; } });
  const oculos = [new Oculos(noel, 'noel', go.scene.clone()), new Oculos(m, 'mamae', go.scene.clone())];
  await palco.magia.preparar(g, noel.grupo); palco.cena.add(g);
  const d = { m, oculos, dancando: false, proximo: 0, pronta: true };
  const livre = () => !d.cena?.ativa && palco.lugar === 'centro' && !noel.andando && !noel.sentado && !palco.magia.g.visible && !palco.voo?.ligado && document.body.classList.contains('ativo');
  d.show = async () => {
    if (d.dancando || !livre()) return false; d.dancando = true; reg('dupla', 'danca');
    try {
      palco.plano('dupla', DANCA + 5, false); m.olhe(noel.o.Head.getWorldPosition(new T.Vector3()), 1.2); oculos[0].por(); await espera(.5); oculos[1].por(); await espera(1.2);
      noel.proxAto = noel.t + DANCA + 4; m.proxAto = m.t + DANCA + 4; // sem gesto solto no meio da dança
      noel.encena('Dance', DANCA); m.encena('Dance', DANCA); const fim = performance.now() + DANCA * 1000;
      while (performance.now() < fim && livre()) await espera(.2); // chegou presente ou voo: para na hora
      if (!livre()) { noel.avulso = m.avulso = null; }
      await espera(1.5);
    } finally { oculos.forEach(o => o.por(false)); d.dancando = false; d.proximo = t + sorteio(...INTERVALO); }
    return true;
  };
  // ela está falando: a câmera mostra os dois ou chega perto dela, e ele olha para ela
  d.falou = dur => { if (!d.cena?.ativa && !d.dancando) palco.plano(Math.random() < .5 ? 'mamae' : 'dupla', dur + .8); noel.olhe(m.o.Head.getWorldPosition(new T.Vector3()), dur); };
  const avisa = () => palco.enviar({ tipo: 'mamae' }); avisa(); setInterval(avisa, 5000); // sem isto o motor não escreve fala para ela
  ligarCenas(palco, d);
  let t = 0, antes = performance.now(), olhar = 0, indo = LADO; d.proximo = 20;
  palco.tempo.push(() => {
    const agora = performance.now(), dt = palco.passoFixo || Math.min(.05, (agora - antes) / 1000); antes = agora; t += dt;
    m.alvo.copy(noel.alvo);
    if (noel.estado === 'falando' && t > olhar && !d.dancando) { olhar = t + sorteio(4, 9); m.olhe(noel.o.Head.getWorldPosition(new T.Vector3()), sorteio(1.5, 3)); if (Math.random() < .3) m.nods = 1; }
    const vai = PERTO[palco.lugar] || LADO; // vai atrás dele pela oficina, sempre pela frente dos móveis
    if (!d.cena?.ativa && !palco.voo?.ligado && vai !== indo && !(vai === LADO && noel.andando)) { indo = vai; const p = g.position, longe = Math.abs(p.x - vai[0]) > .9; m.irPara([...(longe && Math.abs(p.z - 1.3) > .5 ? [[p.x + Math.sign(vai[0] - p.x) * .25, 1.35]] : []), ...(longe && Math.abs(vai[1] - 1.3) > .5 ? [[vai[0] - Math.sign(vai[0] - p.x) * .3, 1.35]] : []), vai], vai === LADO ? .16 : vai === OUTRO ? -.2 : .2); }
    m.update(dt); for (const o of oculos) o.update(dt);
    if (d.dancando && m.acao.Dance && noel.acao.Dance) m.acao.Dance.time = noel.acao.Dance.time; // no mesmo passo
    if (t > d.proximo) { const papo = document.body.dataset.estado === 'falando'; d.proximo = t + (papo ? 3 : 5); if (!papo) d.show(); } // não dança no meio da conversa
  });
  addEventListener('live', e => { if (e.detail?.acao?.nome === 'dupla') d.show(); });
  reg('mamae_pronta', { s: performance.now() / 1000 }); return d;
}
