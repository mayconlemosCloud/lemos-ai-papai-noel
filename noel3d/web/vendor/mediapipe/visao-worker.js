// Worker de visão do espelho mágico. Roda o MediaPipe fora da thread que desenha.
// Recebe quadros da câmera (ImageBitmap) só pela memória do navegador e devolve pontos,
// matrizes e máscaras. Nenhum quadro é gravado ou enviado.

// O MediaPipe 1.5 manda estatísticas de uso ao Google (odml.pa.googleapis.com). Aqui dentro
// só passa pedido para o próprio servidor local; o resto é recusado antes de sair.
const doLugar = (u) => { try { return new URL(String(u?.url ?? u), self.location.href).origin === self.location.origin; } catch { return false; } };
const fetchReal = self.fetch.bind(self);
self.fetch = (u, o) => (doLugar(u) ? fetchReal(u, o) : Promise.reject(new TypeError('rede externa bloqueada')));
const abrirReal = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function (m, u, ...r) {
  if (!doLugar(u)) throw new TypeError('rede externa bloqueada');
  return abrirReal.call(this, m, u, ...r);
};

let mp = null, arquivos = null, preferencia = 'GPU';
const base = new URL('./', self.location.href).href;
const tarefas = {};      // nome -> { obj, delegate }
const carregando = {};   // nome -> Promise
let numero = 0;
let relogio = 0;         // o MediaPipe exige tempo sempre crescente

const RECEITAS = {
  presenca: { classe: 'FaceDetector', modelo: 'blaze_face_full_range.tflite', soCpu: true,
    op: { minDetectionConfidence: 0.55, minSuppressionThreshold: 0.3 } },
  rosto: { classe: 'FaceLandmarker', modelo: 'face_landmarker.task',
    op: { numFaces: 4, minFaceDetectionConfidence: 0.5, minFacePresenceConfidence: 0.5, minTrackingConfidence: 0.5,
      outputFacialTransformationMatrixes: true, outputFaceBlendshapes: false } },
  maos: { classe: 'GestureRecognizer', modelo: 'gesture_recognizer.task',
    op: { numHands: 4, minHandDetectionConfidence: 0.5, minHandPresenceConfidence: 0.5, minTrackingConfidence: 0.5 } },
  fundo: { classe: 'ImageSegmenter', modelo: 'selfie_segmenter.tflite',
    op: { outputConfidenceMasks: true, outputCategoryMask: false } },
};

async function biblioteca() {
  if (!mp) {
    mp = await import('./vision_bundle.mjs');
    arquivos = await mp.FilesetResolver.forVisionTasks(base + 'wasm', true);
  }
  return mp;
}

// A primeira passada de cada rede na GPU compila shaders e leva segundos. Aqui ela acontece antes de
// a pessoa aparecer: com a confiança quase zero até uma imagem de ruído percorre todas as redes.
async function aquecer(obj, r, nome) {
  try {
    const c = new OffscreenCanvas(256, 144), g = c.getContext('2d');
    for (let i = 0; i < 400; i++) { g.fillStyle = `hsl(${(i * 47) % 360} 50% ${(i * 31) % 100}%)`; g.fillRect((i * 73) % 256, (i * 37) % 144, 30, 30); }
    const zeros = Object.fromEntries(Object.keys(r.op).filter((k) => k.startsWith('min')).map((k) => [k, 0.001]));
    if (Object.keys(zeros).length) await obj.setOptions(zeros);
    for (let i = 0; i < 2; i++) { relogio = Math.max(relogio + 1, Math.round(performance.now())); EXECUTAR[nome](obj, c, relogio, []); }
    if (Object.keys(zeros).length) await obj.setOptions(r.op);
  } catch { /* só aquecimento */ }
}

async function criar(nome, forcarCpu = false) {
  const r = RECEITAS[nome];
  const m = await biblioteca();
  const ordem = r.soCpu || forcarCpu || preferencia === 'CPU' ? ['CPU'] : ['GPU', 'CPU'];
  let erro;
  for (const delegate of ordem) {
    const t0 = performance.now();
    try {
      // o carregador some depois do primeiro uso; o número na URL faz o import() rodar de novo
      const wasm = { ...arquivos, wasmLoaderPath: arquivos.wasmLoaderPath + '?n=' + ++numero };
      const obj = await m[r.classe].createFromOptions(wasm, {
        ...r.op, runningMode: 'VIDEO', baseOptions: { modelAssetPath: base + 'modelos/' + r.modelo, delegate },
      });
      if (delegate === 'GPU') await aquecer(obj, r, nome);
      tarefas[nome] = { obj, delegate, falhas: 0 }; if (limite) await limitar(limite);
      postMessage({ tipo: 'pronto', nome, delegate, ms: performance.now() - t0 });
      return;
    } catch (e) { erro = e; }
  }
  throw erro;
}

function preparar(nomes) {
  for (const n of nomes) {
    if (tarefas[n] || carregando[n]) continue;
    // um de cada vez: carregar tudo junto daria um pico de memória
    const fila = Promise.all(Object.values(carregando)).catch(() => {});
    carregando[n] = fila.then(() => criar(n))
      .catch((e) => postMessage({ tipo: 'falha', nome: n, erro: String(e?.message ?? e) }))
      .finally(() => { delete carregando[n]; });
  }
}

// Enquanto acha menos gente que o limite, o MediaPipe procura de novo na imagem inteira a cada quadro.
// Com o limite igual ao número de pessoas ele só acompanha quem já achou, que é bem mais leve.
async function limitar(pessoas) {
  limite = pessoas; const n = Math.min(4, Math.max(1, pessoas));
  for (const [nome, op] of [['rosto', { numFaces: n }], ['maos', { numHands: Math.min(4, 2 * n) }]]) { const f = tarefas[nome]; if (f && f.limite !== n) { f.limite = n; await f.obj.setOptions(op); } }
}
let limite = 0;

async function soltar(nomes) {
  for (const n of nomes) {
    await carregando[n];
    tarefas[n]?.obj.close();
    delete tarefas[n];
  }
}

const EXECUTAR = {
  presenca(o, img, t) {
    return o.detectForVideo(img, t).detections.map((d) => ({
      x: d.boundingBox.originX / img.width, y: d.boundingBox.originY / img.height,
      w: d.boundingBox.width / img.width, h: d.boundingBox.height / img.height,
    }));
  },
  rosto(o, img, t, passar) {
    const r = o.detectForVideo(img, t);
    return r.faceLandmarks.map((pts, i) => {
      const lm = new Float32Array(468 * 2);
      for (let k = 0; k < 468; k++) { lm[k * 2] = pts[k].x; lm[k * 2 + 1] = pts[k].y; }
      const matriz = new Float32Array(r.facialTransformationMatrixes[i].data);
      passar.push(lm.buffer, matriz.buffer);
      return { lm, matriz };
    });
  },
  maos(o, img, t, passar) {
    const r = o.recognizeForVideo(img, t);
    return r.landmarks.map((pts, i) => {
      const lm = new Float32Array(63);
      pts.forEach((p, k) => { lm[k * 3] = p.x; lm[k * 3 + 1] = p.y; lm[k * 3 + 2] = p.z; });
      passar.push(lm.buffer);
      const g = r.gestures[i]?.[0];
      return { lm, gesto: g?.categoryName ?? 'None', nota: g?.score ?? 0 };
    });
  },
  fundo(o, img, t, passar) {
    const r = o.segmentForVideo(img, t);
    const m = r.confidenceMasks[r.confidenceMasks.length - 1];
    const f = m.getAsFloat32Array();
    const dados = new Uint8Array(f.length);
    for (let i = 0; i < f.length; i++) dados[i] = f[i] * 255;
    const saida = { w: m.width, h: m.height, dados };
    r.close();
    passar.push(dados.buffer);
    return saida;
  },
};

async function quadro({ bitmap, t, quais, recorte }) {
  const saida = { tipo: 'resultado', t, recorte, tempos: {} };
  const passar = [];
  let corte = null;
  try {
    if (recorte && (recorte.w < 0.999) && quais.some((q) => q === 'rosto' || q === 'maos')) {
      corte = await createImageBitmap(bitmap, Math.round(recorte.x * bitmap.width), Math.round(recorte.y * bitmap.height),
        Math.round(recorte.w * bitmap.width), Math.round(recorte.h * bitmap.height));
    }
    relogio = Math.max(relogio + 1, Math.round(performance.now()));
    for (const nome of quais) {
      const tarefa = tarefas[nome];
      if (!tarefa) continue;
      const t0 = performance.now();
      try {
        const img = (nome === 'rosto' || nome === 'maos') && corte ? corte : bitmap;
        saida[nome] = EXECUTAR[nome](tarefa.obj, img, relogio, passar);
        tarefa.falhas = 0;
      } catch (e) {
        // GPU perdida no meio da festa: refaz na CPU
        if (++tarefa.falhas >= 3) {
          try { tarefa.obj.close(); } catch { /* já caiu */ }
          delete tarefas[nome];
          postMessage({ tipo: 'aviso', nome, erro: String(e?.message ?? e) });
          carregando[nome] = criar(nome, true)
            .catch((x) => postMessage({ tipo: 'falha', nome, erro: String(x?.message ?? x) }))
            .finally(() => { delete carregando[nome]; });
        }
      }
      saida.tempos[nome] = performance.now() - t0;
    }
  } finally {
    bitmap.close();
    corte?.close();
    postMessage(saida, passar);
  }
}

self.onmessage = ({ data }) => {
  if (data.tipo === 'quadro') quadro(data);
  else if (data.tipo === 'preparar') preparar(data.quais);
  else if (data.tipo === 'limite') limitar(data.pessoas).catch(() => {});
  else if (data.tipo === 'soltar') soltar(data.quais);
  else if (data.tipo === 'config') preferencia = data.delegate;
};
