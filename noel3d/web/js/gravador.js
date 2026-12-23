// Gravação do espetáculo: a tela inteira do palco + a voz do Noel + o microfone, num MP4.
// Os pedaços vão para o motor local, que grava em Vídeos\Papai Noel. Nada fica na memória nem sai do computador.
import { reg } from './registro.js';
import { fecharMp4 } from './mp4.js';
const VIRTUAL = /cable|vb-audio|voicemeeter|virtual/i;
const LONGE = 'servidor' in document.documentElement.dataset; // modo servidor: o vídeo fica no aparelho da pessoa
export class Gravador {
  static get pode() { return !!navigator.mediaDevices && 'MediaRecorder' in window && (!!navigator.mediaDevices.getDisplayMedia || !!HTMLCanvasElement.prototype.captureStream); }
  constructor(ctx, vozNoel, situacao, palco) { this.palco = palco; this.ctx = ctx; // palco: o desenho, para o celular, que não deixa gravar a tela
    this.voz = vozNoel; this.situacao = situacao; // situacao() -> { falando, musica, atencao }
    this.ativo = false; }
  async comecar() {
    if (this.ativo) return; this.ativo = true; this.faixas = [];
    try {
      const tela = !navigator.mediaDevices.getDisplayMedia ? this.palco.captureStream(30) : await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: 'browser', frameRate: 30, width: { max: 1920 }, height: { max: 1080 } }, audio: { suppressLocalAudioPlayback: false, echoCancellation: false, noiseSuppression: false, autoGainControl: false }, preferCurrentTab: true, selfBrowserSurface: 'include' });
      this.faixas.push(...tela.getTracks());
      // tamanho fixo do começo ao fim: se a tela vira tela cheia no meio, o vídeo mudaria de tamanho e perderia a parte de baixo
      const imagem = navigator.mediaDevices.getDisplayMedia ? this.quadroFixo(tela.getVideoTracks()[0]) : tela.getVideoTracks()[0];
      const op = { echoCancellation: true, noiseSuppression: true, autoGainControl: false };
      let mic = await navigator.mediaDevices.getUserMedia({ audio: op });
      if (VIRTUAL.test(mic.getAudioTracks()[0].label)) { // microfone padrão é um cabo virtual: procura um de verdade
        const m = (await navigator.mediaDevices.enumerateDevices()).find(d => d.kind === 'audioinput' && !['default', 'communications'].includes(d.deviceId) && !VIRTUAL.test(d.label) && !/broadcast/i.test(d.label));
        if (m) { mic.getTracks().forEach(t => t.stop()); mic = await navigator.mediaDevices.getUserMedia({ audio: { ...op, deviceId: { exact: m.deviceId } } }); }
      }
      this.faixas.push(...mic.getTracks());
      // Mistura: a voz do Noel vai direto (som original). O som da página só entra com música tocando.
      // O microfone fecha enquanto o Noel fala (senão grava a caixa de som, com eco) e é nivelado pela voz dele.
      const c = this.ctx, junta = c.createMediaStreamDestination(), teto = c.createDynamicsCompressor(), entrada = c.createMediaStreamSource(mic), olho = c.createAnalyser(), g = v => { const x = c.createGain(); x.gain.value = v; x.connect(teto); return x; };
      teto.threshold.value = -3; teto.knee.value = 0; teto.ratio.value = 20; teto.attack.value = .002; teto.connect(junta); olho.fftSize = 4096;
      const gMic = g(0), gNoel = g(1), gPagina = g(0), som = tela.getAudioTracks()[0], pagina = som && c.createMediaStreamSource(new MediaStream([som]));
      entrada.connect(gMic); entrada.connect(olho); this.voz.connect(gNoel); pagina?.connect(gPagina);
      const onda = new Float32Array(4096); let nivel = .8, livre = 0; this.micMax = 0;
      this.relogio = setInterval(() => {
        const s = this.situacao(), agora = c.currentTime; olho.getFloatTimeDomainData(onda); let q = 0, pico = 0; for (const x of onda) { q += x * x; pico = Math.max(pico, Math.abs(x)); } const rms = Math.sqrt(q / 4096);
        if (s.falando) livre = agora + .3; const aberto = agora >= livre;
        if (aberto && !s.musica) { this.micMax = Math.max(this.micMax, pico); if (rms > .012) { const quer = Math.min(4, Math.max(.08, .085 / rms)); nivel += (quer - nivel) * (quer < nivel ? .5 : .06); } }
        gMic.gain.setTargetAtTime(aberto ? nivel * (s.musica && !s.atencao ? .3 : 1) : 0, agora, aberto ? .03 : .012);
        const m = !!(pagina && s.musica); gPagina.gain.setTargetAtTime(m ? 1.6 : 0, agora, .05); gNoel.gain.setTargetAtTime(m ? 0 : 1, agora, .05);
      }, 40);
      this.soltar = () => { entrada.disconnect(); pagina?.disconnect(); this.voz.disconnect(gNoel); teto.disconnect(); };
      const tipo = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/mp4;codecs=avc1.42E01F,mp4a.40.2', 'video/mp4', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      const r = this.r = new MediaRecorder(new MediaStream([imagem, ...junta.stream.getAudioTracks()]), { mimeType: tipo, videoBitsPerSecond: 8e6, audioBitsPerSecond: 192e3 });
      const nome = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 19).replace('T', '_').replace(/:/g, '-') + (tipo.includes('mp4') ? '.mp4' : '.webm'); let n = 0, erro = null; this.fila = Promise.resolve();
      const partes = [], guarda = async (corpo, fim) => { if (corpo) partes.push(corpo); if (!fim) return; let b = new Blob(partes, { type: tipo }); if (tipo.includes('mp4')) b = await fecharMp4(b).catch(e => { reg('gravacao_indice', e); return b; }); const l = document.createElement('a'); l.href = URL.createObjectURL(b); l.download = 'Papai Noel ' + nome; l.click(); setTimeout(() => URL.revokeObjectURL(l.href), 6e4); return { arquivo: l.download, mb: +(b.size / 1e6).toFixed(1) }; };
      const manda = LONGE ? guarda : (corpo, fim) => fetch(`/gravacao/${nome}?parte=${n++}${fim ? '&fim=1' : ''}`, { method: 'POST', body: corpo }).then(async x => { if (!x.ok) throw new Error('gravação ' + x.status); return x.json(); });
      r.ondataavailable = e => { if (e.data.size) this.fila = this.fila.then(() => manda(e.data)).catch(x => { erro ||= x; if (r.state !== 'inactive') r.stop(); }); };
      this.fim = new Promise(ok => r.onstop = async () => { this.limpar(); let x = null; try { await this.fila; if (erro) throw erro; x = await manda('', true); } catch (e) { erro = e; } reg('gravacao_fim', { arquivo: x?.arquivo, mb: x?.mb, voz_do_convidado_max: this.micMax, erro }); ok({ ...x, erro, micMax: this.micMax }); });
      tela.getVideoTracks()[0].onended = () => this.parar(); r.start(2000); this.nome = nome; reg('gravacao_inicio', { nome, tipo, microfone: mic.getAudioTracks()[0].label, som_da_pagina: !!som, video: tela.getVideoTracks()[0].getSettings() });
    } catch (e) { this.limpar(); throw e; }
  }
  // o navegador muda o tamanho da imagem junto com a janela; aqui ela é encaixada, sem deformar, num quadro que nunca muda
  quadroFixo(faixa) {
    const k = Math.min(1, 1920 / (screen.width * devicePixelRatio), 1080 / (screen.height * devicePixelRatio)), par = x => Math.round(x * devicePixelRatio * k / 2) * 2, c = document.createElement('canvas'); c.width = par(screen.width); c.height = par(screen.height);
    const g = c.getContext('2d', { alpha: false }), v = document.createElement('video'); v.muted = true; v.playsInline = true; v.srcObject = new MediaStream([faixa]); g.imageSmoothingQuality = 'high'; let vivo = true, w = 0, h = 0;
    const desenha = () => { if (!vivo) return; const e = Math.min(c.width / v.videoWidth, c.height / v.videoHeight), a = v.videoWidth * e, b = v.videoHeight * e; if (w !== v.videoWidth || h !== v.videoHeight) { w = v.videoWidth; h = v.videoHeight; g.fillRect(0, 0, c.width, c.height); } g.drawImage(v, (c.width - a) / 2, (c.height - b) / 2, a, b); v.requestVideoFrameCallback(desenha); };
    v.requestVideoFrameCallback(desenha); v.play().catch(e => reg('gravacao_tamanho', e)); const sai = c.captureStream(30).getVideoTracks()[0]; this.faixas.push(sai); this.soltaQuadro = () => { vivo = false; v.srcObject = null; }; return sai;
  }
  limpar() { clearInterval(this.relogio); this.soltaQuadro?.(); this.soltaQuadro = null; try { this.soltar?.(); } catch { /* já solto */ } this.soltar = null; this.faixas.forEach(t => t.stop()); this.ativo = false; }
  async parar() { if (this.r && this.r.state !== 'inactive') this.r.stop(); return this.fim; }
}
