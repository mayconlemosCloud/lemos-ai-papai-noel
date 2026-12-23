// Passar para a TV: este aparelho desenha tudo e manda o vídeo e a voz prontos. A TV só mostra.
import { reg } from './registro.js';
const $ = s => document.querySelector(s);
// Vai direto de um aparelho ao outro pela rede da casa; o servidor só apresenta os dois.
export class ParaTV {
  constructor(o) { Object.assign(this, o); this.tvs = new Map(); this.ligada = false; // o: { canvas, som(), sinal, mudou(ligada), chegou(m) }
    const olha = new MutationObserver(() => { if (this.ligada && !this.junta) this.junta = setTimeout(() => { this.junta = 0; this.diz(this.textos()); }, 30); }); olha.observe(document.body, { attributes: true, attributeFilter: ['data-estado'] }); for (const k of ['#legenda', '#rotulo', '#ouvido', '#estado']) olha.observe($(k), { attributes: true, attributeFilter: ['class'], childList: true, characterData: true, subtree: true }); }
  textos() { const e = document.body.dataset.estado, p = k => [$(k).textContent, $(k).classList.contains('on')], l = p('#legenda'); if (e === 'ouvindo' || e === 'pensando') l[1] = false; return { estado: e, legenda: l, rotulo: p('#rotulo'), ouvido: p('#ouvido'), frase: [$('#estado').textContent.trim(), ['ouvindo', 'pensando', 'pausado', 'carregando'].includes(e)] }; }
  diz(m) { const x = JSON.stringify(m); for (const c of this.tvs.values()) if (c.canal.readyState === 'open') c.canal.send(x); }
  receber(m) { const c = this.tvs.get(m.tv); if (m.quer) return this.nova(m.tv, m.lista); if (m.saiu) return this.larga(m.tv); if (!c) return; if (m.resposta) return c.pc.setRemoteDescription({ type: 'answer', sdp: m.resposta.sdp.replace(/(a=fmtp:\d+ [^\r\n]*profile-level-id[^\r\n]*)/g, '$1;x-google-start-bitrate=5000;x-google-min-bitrate=1500') }); /* é rede de casa: já começa nítido */ if (m.gelo) return c.pc.addIceCandidate(m.gelo); }
  async nova(tv, lista) {
    this.larga(tv, true); const pc = new RTCPeerConnection(), c = { pc, lista, canal: pc.createDataChannel('tv') }; this.tvs.set(tv, c); this.imagem ||= this.canvas.captureStream(30); const v = this.imagem.getVideoTracks()[0]; v.contentHint = 'motion';
    const tv_ = pc.addTransceiver(v, { direction: 'sendonly', streams: [this.imagem], sendEncodings: [{ maxBitrate: 8e6, maxFramerate: 30 }] }); pc.addTrack(this.som(), this.imagem);
    try { const cs = RTCRtpReceiver.getCapabilities('video').codecs; tv_.setCodecPreferences([...cs.filter(x => /h264/i.test(x.mimeType)), ...cs.filter(x => !/h264/i.test(x.mimeType))]); } catch { /* fica o padrão do navegador */ } // H.264: quase todo aparelho tem peça própria para ele
    pc.onicecandidate = e => { if (e.candidate) this.sinal({ tv, gelo: e.candidate }); }; c.canal.onopen = () => c.canal.send(JSON.stringify(this.textos())); c.canal.onmessage = e => this.chegou(JSON.parse(e.data));
    pc.onconnectionstatechange = () => { if (this.tvs.get(tv) !== c) return; reg('tv_ligacao', pc.connectionState); if (pc.connectionState === 'failed') this.larga(tv); else this.confere(); };
    await pc.setLocalDescription(); this.sinal({ tv, oferta: pc.localDescription });
  }
  larga(tv, volta) { const c = this.tvs.get(tv); if (!c) return; this.tvs.delete(tv); c.pc.close(); if (!this.tvs.size && !volta) { this.imagem?.getTracks().forEach(x => x.stop()); this.imagem = null; } this.confere(); }
  confere() { const l = [...this.tvs.values()].some(c => ['connected', 'disconnected'].includes(c.pc.connectionState)); if (l !== this.ligada) { this.ligada = l; this.mudou(l); } }
  get atraso() { return !this.ligada ? 0 : [...this.tvs.values()].some(c => c.lista) ? 900 : 350; } // a TV fala um pouco depois: o microfone espera ela terminar
  async medida() { for (const c of this.tvs.values()) for (const x of (await c.pc.getStats()).values()) if (x.type === 'outbound-rtp' && x.kind === 'video') return { qps: x.framesPerSecond || 0, tamanho: [x.frameWidth, x.frameHeight], limite: x.qualityLimitationReason, por: x.encoderImplementation, na_placa: x.powerEfficientEncoder, ms: +(1000 * x.totalEncodeTime / (x.framesEncoded || 1)).toFixed(1) }; }
}
export function botaoTv() {
  const d = $('#d-tv'); let pedido = null, abrindo = false; const diz = x => { $('#tv-aviso').textContent = x; };
  $('#tv-fechar').onclick = () => d.close();
  $('#tv').onclick = async e => {
    e.currentTarget.blur(); $('#tv-endereco').textContent = location.host + '/tv'; $('#tv-codigo').textContent = '······'; $('#tv-transmitir').hidden = true; diz(''); d.showModal();
    try {
      const r = await fetch('/tv/codigo', { method: 'POST' }); if (!r.ok) throw new Error('código ' + r.status); const { codigo } = await r.json(); $('#tv-codigo').textContent = codigo;
      if ('PresentationRequest' in window && isSecureContext) { // Chrome com Chromecast ou TV compatível na mesma rede
        pedido = new PresentationRequest([`/tv?c=${codigo}`]); const v = await pedido.getAvailability().catch(() => null), mostra = () => { $('#tv-transmitir').hidden = !v?.value; }; if (v) { v.onchange = mostra; mostra(); }
      }
    } catch (x) { reg('tv_falhou', x); $('#tv-codigo').textContent = 'não consegui criar'; }
  };
  $('#tv-transmitir').onclick = async () => {
    if (!pedido) return; if (abrindo) return diz('A lista de TVs já está aberta no alto do Chrome. Se não aparecer, recarregue a página ou use o código.');
    abrindo = true; diz('Escolha a sua TV na lista que o Chrome abre no alto da tela.'); reg('tv_lista', { tela_cheia: !!document.fullscreenElement });
    try { if (document.fullscreenElement) await document.exitFullscreen(); d.close(); d.show(); const c = await pedido.start(); reg('tv_transmitindo', { estado: c.state }); diz('Ligando a TV…'); } // em tela cheia, ou atrás de uma janela modal, a lista do Chrome não aparece
    catch (x) { reg('tv_falhou', x); diz(x.name === 'NotAllowedError' ? 'Nenhuma TV foi escolhida.' : x.name === 'NotFoundError' ? 'O Chrome não achou nenhuma TV compatível. Use o código.' : 'Não deu para abrir a lista. Use o código.'); } finally { abrindo = false; }
  };
}
