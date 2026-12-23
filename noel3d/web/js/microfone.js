// Modo servidor: o microfone é o da pessoa. O navegador manda a voz em pedacinhos de 32 ms (16 kHz, 16 bits).
import { reg } from './registro.js';
const PECA = `registerProcessor('pedacos', class extends AudioWorkletProcessor {
  constructor() { super(); this.b = new Int16Array(512); this.n = 0; }
  process(e) { const c = e[0][0]; if (c) for (const x of c) { this.b[this.n++] = Math.max(-1, Math.min(1, x)) * 32767; if (this.n === 512) { this.port.postMessage(this.b.buffer, [this.b.buffer]); this.b = new Int16Array(512); this.n = 0; } } return true; }
});`;
export class Microfone {
  constructor(mandar, avisar) { this.mandar = mandar; this.avisar = avisar; this.ok = false; this.nome = ''; }
  async ligar() {
    if (this.ok) { this.ctx.resume(); return true; }
    try {
      if (!navigator.mediaDevices) throw new Error('o endereço precisa começar com https');
      const f = this.fluxo = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
      this.ctx = new AudioContext({ sampleRate: 16000 }); const u = URL.createObjectURL(new Blob([PECA], { type: 'text/javascript' })); await this.ctx.audioWorklet.addModule(u); URL.revokeObjectURL(u);
      const no = new AudioWorkletNode(this.ctx, 'pedacos', { numberOfOutputs: 0 }); no.port.onmessage = e => this.mandar(e.data); this.ctx.createMediaStreamSource(f).connect(no); await this.ctx.resume();
      const t = f.getAudioTracks()[0]; this.nome = t.label; this.ok = true; if (new URLSearchParams(location.search).has('comparar')) this.comparar(t); t.onended = () => { this.ok = false; reg('microfone_caiu'); this.contar(); }; reg('microfone_ligou', { nome: t.label, ...t.getSettings() });
    } catch (e) { this.erro = e.name === 'NotAllowedError' ? 'Permita o microfone no navegador' : e.name === 'NotFoundError' ? 'Nenhum microfone encontrado' : e.message; reg('microfone_falhou', e); }
    this.contar(); return this.ok;
  }
  // Só com ?comparar no endereço: a escuta do próprio aparelho roda junto e vai para o registro, sem mandar na conversa.
  comparar(faixa) {
    const R = window.SpeechRecognition || window.webkitSpeechRecognition; if (!R) return reg('escuta_aparelho', { tem: false });
    let vazias = 0; const r = new R(); r.lang = 'pt-BR'; r.continuous = true; r.interimResults = false;
    const ligar = () => { try { r.start(faixa); } catch { try { r.start(); } catch (e) { reg('escuta_aparelho', { erro: e.message }); } } };
    r.onresult = e => { vazias = 0; for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) reg('escuta_aparelho', { texto: e.results[i][0].transcript, certeza: e.results[i][0].confidence }); };
    r.onerror = e => reg('escuta_aparelho', { erro: e.error }); r.onend = () => { if (this.ok && ++vazias < 40 && !document.hidden) setTimeout(ligar, 400); }; ligar(); reg('escuta_aparelho', { tem: true });
  }
  contar() { this.avisar({ tipo: 'microfone', ok: this.ok, texto: this.ok ? '' : this.erro || '' }); }
}
