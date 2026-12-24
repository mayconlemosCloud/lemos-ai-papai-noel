// Espelho mágico: câmera, presença, gestos e realidade aumentada.
//
//   const espelho = new Espelho({ video, canvas, aoEvento });
//   await espelho.vigiar();              // modo leve: só conta pessoas (~2 leituras/s, CPU)
//   await espelho.ligar();               // mostra a pessoa no canvas e carrega rosto e mãos
//   espelho.vestir('gorro', 'verde');    // gorro | luvas | chifres | nariz | barba | neve | nenhuma
//   espelho.fundo(true);                 // troca o fundo da sala pelo cenário de neve
//   espelho.neve(true);                  // neve caindo na frente
//   const blob = await espelho.foto();   // JPEG com moldura; não salva nem envia nada
//   espelho.desligar();                  // volta ao modo leve se vigiar() foi pedido; senão solta a câmera
//   espelho.desligar({ tudo: true });    // solta a câmera sempre
//   espelho.aquecer();                   // opcional: carrega os modelos antes de ligar (mais memória)
//   espelho.metricas();                  // tempos de inferência, fps, atraso
//
// aoEvento recebe { tipo:'presenca', pessoas } e { tipo:'gesto_convidado', qual }.
// aoAviso (opcional) recebe { nivel:'aviso'|'erro', texto } para mostrar ou registrar.
//
// O <video> pode ficar escondido com CSS (opacity:0 ou 1px), mas não com display:none.
// O canvas tem resolução própria (1280x720); ajuste o tamanho na tela com CSS object-fit: cover.
// gorro e chifres se substituem. As outras peças se acumulam e valem para todos (até 4 rostos).
// ligar() resolve assim que a imagem aparece; `await espelho.prontos` espera os modelos.
// Nenhuma imagem sai do navegador; a rede externa é bloqueada dentro do worker de visão.

import { CenaRA, tamanhoMao, emoldurar } from './ar.js';

const POR_SEGUNDO = 16;                 // teto de quadros analisados por segundo
const PESADOS = ['rosto', 'maos', 'fundo'];
const DESCANSO = 60_000;                // modelos pesados saem da memória depois disso
const INTEIRO = { x: 0, y: 0, w: 1, h: 1 };
// celular: medido num aparelho real, a placa já ocupada com o palco leva 510 ms por rosto e 50 s para carregar; o processador, 190 ms
const VISAO = new URLSearchParams(location.search).get('visao'), CELULAR = /Android|iPhone|iPad/.test(navigator.userAgent);
const prende = (x, a, b) => Math.min(b, Math.max(a, x));

/** Transforma leituras tremidas em um número estável de pessoas. */
export class Presenca {
  constructor(aoMudar) { this.aoMudar = aoMudar; this.valor = null; this.cand = null; }
  ler(n, t) {
    if (n === this.valor) { this.cand = null; return; }
    if (this.cand === null || Math.sign(this.cand - this.valor) !== Math.sign(n - this.valor)) { this.cand = n; this.desde = t; this.vezes = 0; }
    this.cand = n; this.vezes++;
    // entrar é rápido; sair demora, porque virar o rosto não é ir embora
    const espera = this.valor === null || n > this.valor ? 350 : n === 0 ? 4000 : 2500;
    if (this.vezes >= 2 && t - this.desde >= espera) { this.valor = n; this.cand = null; this.aoMudar(n); }
  }
}

/** Reconhece os três gestos e avisa uma vez por gesto feito. */
export class Gestos {
  constructor(aoGesto) { this.aoGesto = aoGesto; this.folga = 400; this.est = {}; this.trilha = new Map(); }
  marcar(qual, ativo, t, segurar) {
    const e = (this.est[qual] ??= { desde: 0, visto: -1e9, feito: -1e9, armado: true });
    if (ativo) {
      if (t - e.visto > this.folga) e.desde = t;
      e.visto = t;
      if (e.armado && t - e.desde >= segurar && t - e.feito > 3500) { e.armado = false; e.feito = t; this.aoGesto(qual); }
    } else if (t - e.visto > 700) e.armado = true;
  }
  ler(maos, rostos, aspecto, t) {
    const erguida = (m, r) => m.v[12 * 3 + 1] < r.caixa.y && m.v[1] < r.caixa.y + r.caixa.h && Math.abs(m.v[27] / aspecto - r.cx) < r.larg * 3.6;
    const cima = rostos.some((r) => { const a = maos.filter((m) => erguida(m, r)); return a.some((m) => m.v[27] / aspecto < r.cx) && a.some((m) => m.v[27] / aspecto > r.cx); });
    this.marcar('maos_para_cima', cima, t, 300);
    this.marcar('joinha', maos.some((m) => m.gesto === 'Thumb_Up' && m.nota > 0.55), t, 300);
    let aceno = false;
    for (const m of maos) {
      const v = m.v, s = tamanhoMao(v), abertos = [8, 12, 16, 20].filter((k) => Math.hypot(v[k * 3] - v[0], v[k * 3 + 1] - v[1]) > s * 1.45).length;
      const tr = this.trilha.get(m.id) ?? []; this.trilha.set(m.id, tr);
      if (abertos >= 3 && v[37] < v[1] - s * 0.5) tr.push({ t, x: v[36] });
      while (tr.length && t - tr[0].t > 1900) tr.shift();
      let voltas = 0, ref = tr[0]?.x, sentido = 0; // conta idas e voltas maiores que um terço da palma
      for (const p of tr) { const d = p.x - ref; if (sentido === 0 ? Math.abs(d) > s * 0.33 : d * sentido < -s * 0.33) { if (sentido) voltas++; sentido = Math.sign(d); ref = p.x; } else if (d * sentido > 0) ref = p.x; }
      if (voltas >= 2) aceno = true;
    }
    for (const k of this.trilha.keys()) if (!maos.some((m) => m.id === k)) this.trilha.delete(k);
    this.marcar('acenou', aceno, t, 0);
  }
}

class Medida { // últimos 60 valores
  constructor() { this.v = []; }
  poe(x) { this.v.push(x); if (this.v.length > 60) this.v.shift(); }
  get mediana() { return this.quantil(0.5); } // mediana: a primeira inferência compila shaders e demora segundos
  quantil(k) { return this.v.length ? [...this.v].sort((a, b) => a - b)[Math.floor(this.v.length * k)] : 0; }
  get p95() { return this.quantil(0.95); }
}

export class Espelho {
  constructor({ video, canvas, aoEvento = () => {}, aoAviso = () => {}, delegate = 'GPU' }) {
    Object.assign(this, { video, canvas, aoEvento, aoAviso, delegate });
    this.modo = 'desligado'; this.quisVigiar = false;
    this.presenca = new Presenca((pessoas) => this.aoEvento({ tipo: 'presenca', pessoas }));
    this.gestos = new Gestos((qual) => this.aoEvento({ tipo: 'gesto_convidado', qual }));
    this.recorte = { ...INTEIRO }; this.modelos = {}; this.vez = 0; this.zerar();
  }

  zerar() { this.ultima = {}; this.ultimoEnvio = 0; this.ocupado = false; this.tempos = {}; this.latencia = new Medida(); this.desenho = new Medida(); this.envio = new Medida(); this.quadrosDesenhados = []; this.analises = []; }

  // ---------- modos ----------
  async vigiar() {
    this.quisVigiar = true;
    if (this.modo !== 'desligado') return;
    this.modo = 'vigia'; const vez = ++this.vez;
    try { await this.abrirCamera(); } catch (e) { if (vez === this.vez) this.modo = 'desligado'; throw e; }
    if (vez !== this.vez) return;
    this.preparar(['presenca']); this.iniciarVigia();
  }

  async ligar() {
    if (this.modo === 'espelho') return this.abrindo;
    const antes = this.modo; this.modo = 'espelho'; const vez = ++this.vez; clearTimeout(this.tSoltar); clearInterval(this.tVigia);
    this.abrindo = (async () => {
      try {
        await this.abrirCamera(); if (vez !== this.vez) return;
        this.medir();
      } catch (e) { if (vez === this.vez) { this.modo = 'desligado'; if (antes === 'vigia') this.vigiar().catch(() => {}); } throw e; }
      this.prontos = this.carregar();
      this.recorte = { ...INTEIRO }; this.ouvirQuadros(vez); this.girar(vez);
    })();
    return this.abrindo;
  }

  /** Aparelho fraco: um modelo de cada vez, e as mãos só depois de tudo calmo ou quando alguém pede luvas. */
  async carregar() {
    const fundo = this.fundoLigado ? ['fundo'] : []; if (!this.leve) return this.preparar(['presenca', 'rosto', 'maos', ...fundo]);
    const vez = this.vez; await this.preparar(['presenca']); await this.preparar(['rosto', ...fundo]);
    if (!this.cena?.vestidas.has('luvas')) await new Promise((ok) => setTimeout(ok, 8000));
    if (vez === this.vez && this.modo === 'espelho') await this.preparar(['maos']);
  }

  /** Formato da câmera (muda quando o celular gira) e tamanho do desenho: só os pontos que aparecem, com uma folga. */
  medir() {
    const l = this.video.videoWidth, a = this.video.videoHeight; if (!l) return; const [w, h] = this.pontos();
    if (!this.cena) { this.cena = new CenaRA(this.canvas, w, h); this.aplicarPedidos(); }
    else if (Math.abs(this.cena.aspecto - l / a) > 0.01) { this.cena.aspecto = l / a; this.cena.texCena = null; this.redimensiona(w, h); this.aplicarPedidos(); }
    if (!this.olhaTamanho) {
      let espera = 0; const ajusta = () => { espera = 0; if (this.modo === 'espelho' && this.cena) this.redimensiona(...this.pontos()); };
      this.olhaTamanho = new ResizeObserver(() => { espera ||= setTimeout(ajusta, 200); }); this.olhaTamanho.observe(this.canvas);
      this.video.addEventListener('resize', () => { if (this.modo === 'espelho') this.medir(); this.aoFormato?.(); });
    }
  }
  pontos(largura) {
    const l = this.video.videoWidth, a = this.video.videoHeight, c = this.canvas, cabe = Math.max(c.clientWidth / l, c.clientHeight / a) * Math.min(devicePixelRatio || 1, 3) * 1.25;
    const w = largura ?? Math.min(1280, Math.max(256, Math.ceil((l * cabe) / 32) * 32)); return [w, Math.round((w * a) / l)];
  }
  redimensiona(w, h) { const c = this.canvas; if (c.width === w && c.height === h) return; c.width = w; c.height = h; this.cena.desenhar(); }

  desligar({ tudo = false } = {}) {
    if (tudo) this.quisVigiar = false;
    const era = this.modo; this.modo = 'desligado'; this.vez++; clearInterval(this.tVigia); cancelAnimationFrame(this.raf); if (this.rvfc) this.video.cancelVideoFrameCallback?.(this.rvfc);
    if (era === 'espelho') this.cena?.limpar();
    clearTimeout(this.tSoltar); this.tSoltar = setTimeout(() => this.soltar(this.quisVigiar ? PESADOS : [...PESADOS, 'presenca']), tudo ? 0 : DESCANSO);
    if (this.quisVigiar) { this.modo = 'vigia'; if (this.fluxo) { this.preparar(['presenca']); this.iniciarVigia(); } else { this.modo = 'desligado'; this.vigiar().catch(() => {}); } }
    else this.fecharCamera();
  }

  /** Opcional: carrega rosto e mãos antes, para o espelho já abrir com as peças prontas. */
  aquecer() { clearTimeout(this.tSoltar); return this.preparar(this.leve ? ['presenca', 'rosto'] : ['presenca', 'rosto', 'maos']); }

  // ---------- pedidos ----------
  vestir(peca, cor) {
    if (peca === 'nenhuma') this.roupa = []; else this.roupa = [...(this.roupa ?? []).filter(([p]) => p !== peca), [peca, cor]];
    if (peca === 'neve') this.nevando = true;
    this.cena?.vestir(peca, cor); if (peca === 'luvas' && this.modo === 'espelho') this.preparar(['maos']);
  }
  neve(ligado = true) { this.nevando = !!ligado; if (this.cena) this.cena.nevando = this.nevando; }
  fundo(ligado = true) {
    this.fundoLigado = !!ligado; if (this.cena) this.cena.trocaFundo = this.fundoLigado;
    if (ligado && this.modo === 'espelho') return this.preparar(['fundo']);
    return Promise.resolve();
  }
  aplicarPedidos() { for (const [p, c] of this.roupa ?? []) if (p !== 'neve') this.cena.vestir(p, c); this.cena.nevando = !!this.nevando; this.cena.trocaFundo = !!this.fundoLigado; }

  /** Quantos rostos inteiros estão no quadro; quem está cortado na beirada não conta. */
  inteiros() { const ok = (l) => l.filter((c) => c.x > 0.01 && c.x + c.w < 0.99 && c.y > 0.01 && c.y + c.h < 0.99).length; return Math.max(ok(this.vistos ?? []), ok(this.cena?.rostos.map((r) => r.caixa) ?? [])); }
  /** Pedaço da imagem, já espelhada, em que cabe todo mundo com folga. null = a imagem inteira. */
  grupo(pessoas = 1) {
    const achados = [this.vistos ?? [], this.cena?.rostos.map((r) => r.caixa) ?? []], todos = achados.flat(); if (!todos.length || Math.max(...achados.map((a) => a.length)) < pessoas) return null;
    const x0 = Math.min(...todos.map((c) => c.x - c.w * 1.2)), x1 = Math.max(...todos.map((c) => c.x + c.w * 2.2)), y0 = Math.min(...todos.map((c) => c.y - c.h * 1.1)), y1 = Math.max(...todos.map((c) => c.y + c.h * 2.4));
    const w = Math.max(x1 - x0, y1 - y0, 0.55); if (w > 0.92) return null; // zoom até 1,8 vez: mais que isso perde nitidez
    return { w, h: w, x: prende(1 - (x0 + x1) / 2 - w / 2, 0, 1 - w), y: prende((y0 + y1) / 2 - w / 2, 0, 1 - w) };
  }
  /** Câmeras com zoom próprio abrem no mais largo, para caber mais gente. */
  async abrirLente() { try { const f = this.fluxo?.getVideoTracks()[0], z = f?.getCapabilities?.().zoom; if (z && f.getSettings().zoom > z.min) await f.applyConstraints({ advanced: [{ zoom: z.min }] }); } catch { /* sem zoom próprio */ } }

  async foto() {
    if (this.modo !== 'espelho' || !this.cena) throw new Error('Ligue o espelho antes da foto');
    this.redimensiona(...this.pontos(1280)); // a foto sai sempre em alta
    if (!this.cena.desenhar()) throw new Error('A câmera ainda não mandou imagem');
    let origem = this.canvas; const q = this.corte;
    if (q) { origem = document.createElement('canvas'); origem.width = Math.round(this.canvas.width * q.w); origem.height = Math.round(this.canvas.height * q.h); origem.getContext('2d').drawImage(this.canvas, -q.x * this.canvas.width, -q.y * this.canvas.height); }
    const c = emoldurar(origem); this.redimensiona(...this.pontos());
    return new Promise((ok, falha) => c.toBlob((b) => (b ? ok(b) : falha(new Error('Não deu para montar a foto'))), 'image/jpeg', 0.93));
  }

  // ---------- câmera ----------
  async abrirCamera() {
    if (this.fluxo?.getVideoTracks()[0]?.readyState === 'live') return;
    if (this.abrindoCamera) return this.abrindoCamera;
    this.abrindoCamera = (async () => {
      let fluxo;
      try {
        fluxo = await navigator.mediaDevices.getUserMedia({ audio: false, video: { width: { ideal: 960 }, height: { ideal: 540 }, frameRate: { ideal: 30, max: 30 }, facingMode: 'user' } });
      } catch (e) {
        const porque = { NotAllowedError: 'a permissão da câmera foi negada', NotFoundError: 'nenhuma câmera encontrada', NotReadableError: 'outro programa está usando a câmera' }[e.name] ?? e.message;
        this.aoAviso({ nivel: 'erro', texto: 'Câmera: ' + porque }); throw new Error('Câmera: ' + porque, { cause: e });
      }
      if (this.modo === 'desligado') { fluxo.getTracks().forEach((t) => t.stop()); return; }
      this.fluxo = fluxo; Object.assign(this.video, { muted: true, playsInline: true, srcObject: fluxo });
      fluxo.getVideoTracks()[0].addEventListener('ended', () => this.cameraCaiu(fluxo));
      await this.video.play();
      if (!this.video.videoWidth) await new Promise((ok) => this.video.addEventListener('loadeddata', ok, { once: true }));
    })().finally(() => { this.abrindoCamera = null; });
    return this.abrindoCamera;
  }
  fecharCamera() { this.fluxo?.getTracks().forEach((t) => t.stop()); this.fluxo = null; this.video.srcObject = null; }
  cameraCaiu(fluxo) { // cabo solto ou outro programa: tenta de novo sem derrubar a festa
    if (fluxo !== this.fluxo) return;
    this.fluxo = null; this.aoAviso({ nivel: 'aviso', texto: 'A câmera parou; tentando de novo' });
    const tentar = async () => { if (this.modo === 'desligado' || this.fluxo) return; const vez = this.vez; try { await this.abrirCamera(); if (this.modo === 'espelho' && vez === this.vez) this.ouvirQuadros(vez); } catch { setTimeout(tentar, 3000); } };
    setTimeout(tentar, 1000);
  }

  // ---------- worker ----------
  preparar(nomes) {
    if (!this.worker) {
      this.worker = new Worker(new URL('../vendor/mediapipe/visao-worker.js', import.meta.url), { type: 'module' });
      this.worker.onmessage = ({ data }) => this.receber(data);
      this.worker.onerror = (e) => { this.ocupado = false; this.aoAviso({ nivel: 'erro', texto: 'Visão: ' + (e.message || 'o worker não abriu') }); };
      if (VISAO) this.delegate = VISAO.toUpperCase(); else if (this.leve && CELULAR) this.delegate = 'CPU';
      this.limite = 0; this.worker.postMessage({ tipo: 'config', delegate: this.delegate });
    }
    const falta = nomes.filter((n) => !this.modelos[n]);
    for (const n of falta) { const m = (this.modelos[n] = { pronto: false }); m.espera = new Promise((ok) => { m.ok = ok; }); }
    if (falta.length) this.worker.postMessage({ tipo: 'preparar', quais: falta });
    return Promise.all(nomes.map((n) => this.modelos[n].espera));
  }
  soltar(nomes) {
    const tem = nomes.filter((n) => this.modelos[n]); if (!tem.length) return;
    // o wasm só devolve memória quando o worker morre: recomeça com o que fica (ou nada)
    this.trocarWorker(Object.keys(this.modelos).filter((n) => !tem.includes(n)));
  }
  receber(d) {
    if (d.tipo === 'pronto') { const m = this.modelos[d.nome]; if (m) { Object.assign(m, { pronto: true, delegate: d.delegate, cargaMs: Math.round(d.ms) }); m.ok(true); } return; }
    if (d.tipo === 'falha') { this.modelos[d.nome]?.ok(false); this.aoAviso({ nivel: 'erro', texto: `Visão (${d.nome}): ${d.erro}` }); return; }
    if (d.tipo === 'aviso') { if (this.modelos[d.nome]) this.modelos[d.nome].pronto = false; this.aoAviso({ nivel: 'aviso', texto: `Visão (${d.nome}) passou para a CPU: ${d.erro}` }); return; }
    if (d.tipo !== 'resultado') return;
    this.ocupado = false; const agora = performance.now();
    for (const [n, ms] of Object.entries(d.tempos)) (this.tempos[n] ??= new Medida()).poe(ms);
    if (this.modo === 'desligado') return;
    if (d.presenca) this.vistos = d.presenca;
    if (this.modo === 'espelho' && this.cena) {
      if (Object.keys(d.tempos).some((n) => n !== 'presenca')) { this.latencia.poe(agora - d.t); this.analises.push(agora); }
      if (d.rosto) this.cena.receberRostos(d.rosto, d.t, d.recorte);
      if (d.maos) { if (this.leve) this.gestos.folga = 900; this.cena.receberMaos(d.maos, d.t, d.recorte); this.gestos.ler(this.cena.maos, this.cena.rostos, this.cena.aspecto, d.t); }
      if (d.fundo) this.cena.receberMascara(d.fundo, d.t);
      if (d.presenca) { this.enquadrar(); this.limitar(); }
      if (d.rosto) this.conferirRitmo();
    }
    if (d.presenca) this.presenca.ler(Math.max(d.presenca.length, this.modo === 'espelho' ? this.cena?.rostos.length ?? 0 : 0), agora);
  }

  /** Placa integrada ou ocupada demais: a CPU analisa mais rápido e libera o desenho. */
  conferirRitmo() {
    const m = this.tempos.rosto; if (this.modelos.rosto?.delegate !== 'GPU' || m.v.length < 12 || m.mediana < 90) return;
    this.aoAviso({ nivel: 'aviso', texto: `Visão lenta na placa de vídeo (${Math.round(m.mediana)} ms); passando para a CPU` });
    const nomes = Object.keys(this.modelos); this.delegate = 'CPU'; this.trocarWorker(nomes); this.tempos = {}; this.latencia = new Medida();
  }
  trocarWorker(nomes) { this.worker.terminate(); this.worker = null; for (const m of Object.values(this.modelos)) m.ok(false); this.modelos = {}; this.ocupado = false; if (nomes.length) this.prontos = this.preparar(nomes); }

  /** Aparelho fraco: o detector procura só o número de pessoas que está na frente. */
  limitar() {
    if (!this.leve) return; const n = Math.max(1, this.vistos?.length ?? 0, this.cena.rostos.length, this.presenca.valor ?? 0);
    if (n !== this.limite) { this.limite = n; this.worker?.postMessage({ tipo: 'limite', pessoas: n }); }
  }

  /** De longe o rosto fica pequeno demais para o detector: analisa só o pedaço onde há gente. */
  enquadrar() {
    const caixas = [...(this.vistos ?? []), ...this.cena.rostos.map((r) => r.caixa)]; if (!caixas.length) { this.recorte = { ...INTEIRO }; return; }
    const maior = Math.max(...caixas.map((c) => c.w)), asp = this.cena.aspecto, x0 = Math.min(...caixas.map((c) => c.x - c.w * 1.6)), x1 = Math.max(...caixas.map((c) => c.x + c.w * 2.6)), y0 = Math.min(...caixas.map((c) => c.y - c.h * 1.3)), y1 = Math.max(...caixas.map((c) => c.y + c.h * 2.6));
    let w = Math.max(x1 - x0, y1 - y0, maior * 5, 0.3); if ((maior > 0.15 && (this.vistos?.length ?? 0) <= this.cena.rostos.length && this.recorte.w === 1) || w > 0.85) w = 1;
    const r = this.recorte, cabe = x0 >= r.x - 0.02 && x1 <= r.x + r.w + 0.02 && y0 >= r.y - 0.02 && y1 <= r.y + r.h + 0.02;
    if ((cabe || r.w === 1) && Math.abs(Math.log(w / r.w)) < 0.35) return; // mudar toda hora atrapalha o rastreio
    this.recorte = { w, h: w, x: prende((x0 + x1) / 2 - w / 2, 0, 1 - w), y: prende((y0 + y1) / 2 - w / 2, 0, 1 - w) };
  }

  iniciarVigia() {
    clearInterval(this.tVigia); this.ultima.presenca = 0;
    this.tVigia = setInterval(() => { if (this.modo === 'vigia' && !this.ocupado && this.modelos.presenca?.pronto && this.video.readyState >= 2) this.enviar(['presenca'], performance.now(), 640); }, 500);
  }

  escolher(t) { // cada detector no seu ritmo, no máximo dois ou três por quadro
    const roupa = this.cena.vestidas, facial = ['gorro', 'chifres', 'nariz', 'barba'].some((p) => roupa.has(p));
    const ritmo = { rosto: facial ? POR_SEGUNDO : 6, maos: roupa.has('luvas') ? POR_SEGUNDO : 8, fundo: this.fundoLigado ? POR_SEGUNDO : 0, presenca: this.cena.rostos.length ? 1.2 : 2.5 };
    if (this.leve) {
      if (this.vistos && !this.vistos.length && !this.cena.rostos.length) ritmo.rosto = ritmo.maos = 0; // ninguém na frente: só a presença trabalha
      // sem peça (e sem mão à vista, por causa dos gestos), cada detector ocupa no máximo um terço do tempo; senão, ritmo cheio
      for (const [n, livre, parte] of [['rosto', !facial, 0.33], ['maos', !roupa.has('luvas') && !this.cena.maos.length, 0.33], ['presenca', this.cena.rostos.length > 0, 0.12]]) { const m = this.tempos[n], c = m?.v.length > 2 && m.mediana; if (livre && c && ritmo[n]) ritmo[n] = Math.min(ritmo[n], (1000 * parte) / c); }
    }
    const fila = Object.keys(ritmo).filter((n) => ritmo[n] && this.modelos[n]?.pronto).map((n) => ({ n, atraso: ((t - (this.ultima[n] ?? 0)) * ritmo[n]) / 1000 })).filter((f) => f.atraso > 0.85).sort((a, b) => b.atraso - a.atraso);
    const saida = []; let gasto = 0; // cabe no intervalo entre dois quadros analisados
    for (const f of fila) { const custo = this.tempos[f.n]?.mediana ?? 15; if (saida.length && gasto + custo > 40) continue; saida.push(f.n); gasto += custo; }
    return saida;
  }

  async enviar(quais, t, largura) {
    this.ocupado = true; const w = this.worker, t0 = performance.now(); for (const n of quais) this.ultima[n] = t;
    try {
      const l = this.video.videoWidth, bitmap = await createImageBitmap(this.video, largura && largura < l ? { resizeWidth: largura, resizeHeight: Math.round((largura * this.video.videoHeight) / l), resizeQuality: 'low' } : undefined);
      this.envio.poe(performance.now() - t0);
      if (w !== this.worker) { bitmap.close(); return; }
      w.postMessage({ tipo: 'quadro', bitmap, t, quais, recorte: { ...this.recorte } }, [bitmap]);
    } catch { this.ocupado = false; }
  }

  ouvirQuadros(vez) {
    const passo = (agora) => {
      if (vez !== this.vez || this.modo !== 'espelho') return;
      const t = performance.now(); this.cena.receberQuadro(this.video, t);
      if (!this.ocupado && t - this.ultimoEnvio >= 1000 / POR_SEGUNDO - 6) { const quais = this.escolher(t); if (quais.length) { this.ultimoEnvio = t; this.enviar(quais, t); } }
      this.rvfc = this.video.requestVideoFrameCallback(passo);
    };
    if (this.rvfc) this.video.cancelVideoFrameCallback(this.rvfc);
    this.rvfc = this.video.requestVideoFrameCallback(passo);
  }

  girar(vez) {
    const passo = () => {
      if (vez !== this.vez || this.modo !== 'espelho') return;
      const t0 = performance.now(); this.raf = requestAnimationFrame(passo);
      if (t0 - this.cena.ultimo < (this.leve ? 28 : 13)) return; // a câmera manda 30 por segundo; no aparelho fraco não repete quadro
      const precisa = this.cena.vestidas.size || this.fundoLigado;
      // atraso só o bastante para a pose chegar junto com a imagem
      const alvo = precisa ? prende(this.latencia.mediana + 1000 / POR_SEGUNDO + 8, 50, 170) : 0; this.cena.atraso += (alvo - this.cena.atraso) * 0.05;
      if (this.cena.desenhar(t0)) { this.desenho.poe(performance.now() - t0); this.quadrosDesenhados.push(t0); if (this.quadrosDesenhados.length > 600) this.quadrosDesenhados.shift(); }
    };
    this.raf = requestAnimationFrame(passo);
  }

  metricas() {
    const r = (x) => Math.round(x * 10) / 10, t = performance.now(), taxa = (v) => r(v.filter((x) => x > t - 3000).length / 3); this.analises = this.analises.slice(-90);
    return {
      modo: this.modo, pessoas: this.presenca.valor, rostos: this.cena?.rostos.length ?? 0, maos: this.cena?.maos.length ?? 0, recorte: this.recorte,
      camera: this.video.videoWidth ? `${this.video.videoWidth}x${this.video.videoHeight}` : null, fps: taxa(this.quadrosDesenhados), analisesPorSegundo: taxa(this.analises),
      inferenciaMs: Object.fromEntries(Object.entries(this.tempos).map(([n, m]) => [n, { mediana: r(m.mediana), p95: r(m.p95) }])), latenciaMs: r(this.latencia.mediana), atrasoImagemMs: r(this.cena?.atraso ?? 0),
      desenhoCpuMs: { mediana: r(this.desenho.mediana), p95: r(this.desenho.p95) }, copiaMs: r(this.envio.mediana), modelos: Object.fromEntries(Object.entries(this.modelos).map(([n, m]) => [n, { pronto: m.pronto, delegate: m.delegate, cargaMs: m.cargaMs }])),
    };
  }
}
