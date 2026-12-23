// Gravação do espetáculo: a tela inteira do palco + a voz do Noel + o microfone, num MP4.
// Os pedaços vão para o motor local, que grava em Vídeos\Papai Noel. Nada fica na memória nem sai do computador.
import { reg } from './registro.js';
const VIRTUAL = /cable|vb-audio|voicemeeter|virtual/i;
export class Gravador {
  constructor(ctx, vozNoel) { this.ctx = ctx; this.voz = vozNoel; this.ativo = false; }
  async comecar() {
    if (this.ativo) return; this.ativo = true; this.faixas = [];
    try {
      const tela = await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: 'browser', frameRate: 30, width: { max: 1920 }, height: { max: 1080 } }, audio: { suppressLocalAudioPlayback: false, echoCancellation: false, noiseSuppression: false, autoGainControl: false }, preferCurrentTab: true, selfBrowserSurface: 'include' });
      this.faixas.push(...tela.getTracks());
      const op = { echoCancellation: true, noiseSuppression: true, autoGainControl: true };
      let mic = await navigator.mediaDevices.getUserMedia({ audio: op });
      if (VIRTUAL.test(mic.getAudioTracks()[0].label)) { // microfone padrão é um cabo virtual: procura um de verdade
        const m = (await navigator.mediaDevices.enumerateDevices()).find(d => d.kind === 'audioinput' && !['default', 'communications'].includes(d.deviceId) && !VIRTUAL.test(d.label) && !/broadcast/i.test(d.label));
        if (m) { mic.getTracks().forEach(t => t.stop()); mic = await navigator.mediaDevices.getUserMedia({ audio: { ...op, deviceId: { exact: m.deviceId } } }); }
      }
      this.faixas.push(...mic.getTracks());
      const c = this.ctx, junta = c.createMediaStreamDestination(), teto = c.createDynamicsCompressor(), entrada = c.createMediaStreamSource(mic), ganho = c.createGain(), olho = c.createAnalyser(); ganho.gain.value = .8; olho.fftSize = 2048;
      teto.threshold.value = -6; teto.ratio.value = 20; teto.attack.value = .002; teto.connect(junta); entrada.connect(ganho).connect(teto); ganho.connect(olho);
      // o som da própria página já traz o Noel e a música; sem ele, pega só a voz do Noel
      const som = tela.getAudioTracks()[0], fonte = som ? c.createMediaStreamSource(new MediaStream([som])) : this.voz; const reforco = c.createGain(); reforco.gain.value = som ? 1.5 : 1; fonte.connect(reforco).connect(teto); this.soltar = () => { entrada.disconnect(); ganho.disconnect(); fonte.disconnect(reforco); reforco.disconnect(); teto.disconnect(); };
      const onda = new Float32Array(2048); this.micMax = 0; this.relogio = setInterval(() => { olho.getFloatTimeDomainData(onda); for (const x of onda) this.micMax = Math.max(this.micMax, Math.abs(x)); }, 100);
      const tipo = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/mp4;codecs=avc1.42E01F,mp4a.40.2', 'video/mp4', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      const r = this.r = new MediaRecorder(new MediaStream([...tela.getVideoTracks(), ...junta.stream.getAudioTracks()]), { mimeType: tipo, videoBitsPerSecond: 8e6, audioBitsPerSecond: 160e3 });
      const nome = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 19).replace('T', '_').replace(/:/g, '-') + (tipo.includes('mp4') ? '.mp4' : '.webm'); let n = 0, erro = null; this.fila = Promise.resolve();
      const manda = (corpo, fim) => fetch(`/gravacao/${nome}?parte=${n++}${fim ? '&fim=1' : ''}`, { method: 'POST', body: corpo }).then(async x => { if (!x.ok) throw new Error('gravação ' + x.status); return x.json(); });
      r.ondataavailable = e => { if (e.data.size) this.fila = this.fila.then(() => manda(e.data)).catch(x => { erro ||= x; if (r.state !== 'inactive') r.stop(); }); };
      this.fim = new Promise(ok => r.onstop = async () => { this.limpar(); let x = null; try { await this.fila; if (erro) throw erro; x = await manda('', true); } catch (e) { erro = e; } reg('gravacao_fim', { arquivo: x?.arquivo, mb: x?.mb, voz_do_convidado_max: this.micMax, erro }); ok({ ...x, erro, micMax: this.micMax }); });
      tela.getVideoTracks()[0].onended = () => this.parar(); r.start(2000); this.nome = nome; reg('gravacao_inicio', { nome, tipo, microfone: mic.getAudioTracks()[0].label, som_da_pagina: !!som, video: tela.getVideoTracks()[0].getSettings() });
    } catch (e) { this.limpar(); throw e; }
  }
  limpar() { clearInterval(this.relogio); try { this.soltar?.(); } catch { /* já solto */ } this.soltar = null; this.faixas.forEach(t => t.stop()); this.ativo = false; }
  async parar() { if (this.r && this.r.state !== 'inactive') this.r.stop(); return this.fim; }
}
