// Passar para a TV: este aparelho desenha tudo e manda o vídeo e a voz prontos. A TV só mostra.
import { reg } from './registro.js';
const $ = s => document.querySelector(s);
// Vai direto de um aparelho ao outro pela rede da casa; o servidor só apresenta os dois.
// Jeitos de comprimir o vídeo, do melhor para o de reserva. A peça de vídeo de alguns aparelhos trava em pouquíssimos dados e a imagem vira blocos: aí passa ao próximo.
const TIPOS = ['h264.*id=64', 'h264.*id=42', 'vp8', 'vp9'];
export class ParaTV {
  constructor(o) { Object.assign(this, o); this.tvs = new Map(); this.ligada = false; this.tipos = this.tipo ? [this.tipo, ...TIPOS] : [...TIPOS]; setInterval(() => this.confereImagem().catch(() => { }), 2000); // o: { canvas, som(), sinal, mudou(ligada), chegou(m) }
    const olha = new MutationObserver(() => { if (this.ligada && !this.junta) this.junta = setTimeout(() => { this.junta = 0; this.diz(this.textos()); }, 30); }); olha.observe(document.body, { attributes: true, attributeFilter: ['data-estado'] }); for (const k of ['#legenda', '#rotulo', '#ouvido', '#estado']) olha.observe($(k), { attributes: true, attributeFilter: ['class'], childList: true, characterData: true, subtree: true }); }
  textos() { const e = document.body.dataset.estado, p = k => [$(k).textContent, $(k).classList.contains('on')], l = p('#legenda'); if (e === 'ouvindo' || e === 'pensando') l[1] = false; return { estado: e, legenda: l, rotulo: p('#rotulo'), ouvido: p('#ouvido'), frase: [$('#estado').textContent.trim(), ['ouvindo', 'pensando', 'pausado', 'carregando'].includes(e)] }; }
  diz(m) { const x = JSON.stringify(m); for (const c of this.tvs.values()) if (c.canal.readyState === 'open') c.canal.send(x); }
  receber(m) { const c = this.tvs.get(m.tv); if (m.quer) return this.nova(m.tv, m.lista); if (m.saiu) return this.larga(m.tv); if (!c) return; if (m.resposta) return c.pc.setRemoteDescription({ type: 'answer', sdp: m.resposta.sdp.replace(/(a=fmtp:\d+ [^\r\n]*profile-(?:level-)?id[^\r\n]*)/g, '$1;x-google-start-bitrate=9000;x-google-min-bitrate=3000;x-google-max-bitrate=14000') }); /* é rede de casa: já começa nítido */ if (m.gelo) return c.pc.addIceCandidate(m.gelo); }
  async nova(tv, lista) {
    this.larga(tv, true); const pc = new RTCPeerConnection(), c = { pc, lista, canal: pc.createDataChannel('tv') }; this.tvs.set(tv, c); this.imagem ||= this.canvas.captureStream(30); const v = this.imagem.getVideoTracks()[0]; v.contentHint = 'motion';
    const tv_ = pc.addTransceiver(v, { direction: 'sendonly', streams: [this.imagem], sendEncodings: [{ maxBitrate: 14e6, maxFramerate: 30 }] }); const jeito = tv_.sender.getParameters(); jeito.degradationPreference = 'maintain-resolution'; tv_.sender.setParameters(jeito).catch(e => reg('tv_falhou', e)); // na tela grande, borrado incomoda mais que um quadro a menos
    pc.addTrack(this.som(), this.imagem);
    try { const cs = RTCRtpReceiver.getCapabilities('video').codecs, nota = x => { const i = this.tipos.findIndex(q => new RegExp(q, 'i').test(x.mimeType + ' ' + x.sdpFmtpLine)); return i < 0 ? 99 : i; }; tv_.setCodecPreferences(cs.sort((a, b) => nota(a) - nota(b))); } catch { /* fica o padrão do navegador */ }
    pc.onicecandidate = e => { if (e.candidate) this.sinal({ tv, gelo: e.candidate }); }; c.canal.onopen = () => c.canal.send(JSON.stringify(this.textos())); c.canal.onmessage = e => this.chegou(JSON.parse(e.data));
    pc.onconnectionstatechange = () => { if (this.tvs.get(tv) !== c) return; reg('tv_ligacao', pc.connectionState); if (pc.connectionState === 'failed') this.larga(tv); else this.confere(); };
    await pc.setLocalDescription(); this.sinal({ tv, oferta: pc.localDescription });
  }
  larga(tv, volta) { const c = this.tvs.get(tv); if (!c) return; this.tvs.delete(tv); c.pc.close(); if (!this.tvs.size && !volta) { this.imagem?.getTracks().forEach(x => x.stop()); this.imagem = null; } this.confere(); }
  confere() { const l = [...this.tvs.values()].some(c => ['connected', 'disconnected'].includes(c.pc.connectionState)); if (l !== this.ligada) { this.ligada = l; this.mudou(l); } }
  get atraso() { return !this.ligada ? 0 : [...this.tvs.values()].some(c => c.lista) ? 900 : 350; } // a TV fala um pouco depois: o microfone espera ela terminar
  async confereImagem() { // vale para celular e computador: blocos na imagem com folga na rede = o compressor travou
    for (const [tv, c] of this.tvs) {
      const x = [...(await c.pc.getStats()).values()].find(k => k.type === 'outbound-rtp' && k.kind === 'video'), a = c.olhou; if (!x) continue; c.olhou = x; if (!a || x.framesEncoded - a.framesEncoded < 10) continue;
      const qp = (x.qpSum - a.qpSum) / (x.framesEncoded - a.framesEncoded), taxa = (x.bytesSent - a.bytesSent) * 8000 / (x.timestamp - a.timestamp), h264 = /AVC|H264|OpenH264|Accelerator|MediaCodec/i.test(x.encoderImplementation || '');
      c.ruim = h264 && qp > 38 && taxa < x.targetBitrate * .4 ? (c.ruim || 0) + 1 : 0; if (c.ruim < 2 || this.trocas > 2) continue;
      this.trocas = (this.trocas || 0) + 1; this.tipos.push(this.tipos.shift()); reg('tv_troca', { qp: Math.round(qp), mbps: taxa / 1e6, alvo: x.targetBitrate / 1e6, por: x.encoderImplementation, para: this.tipos[0] }); await this.nova(tv, c.lista);
    }
  }
  async medida() { // qp: quanto a compressão estragou a imagem (até ~28 é limpo; acima de 36 aparecem blocos)
    for (const c of this.tvs.values()) { const R = [...(await c.pc.getStats()).values()], x = R.find(k => k.type === 'outbound-rtp' && k.kind === 'video'), par = R.find(k => k.type === 'candidate-pair' && k.nominated), a = c.antes || {}; if (!x) continue; c.antes = { q: x.qpSum, n: x.framesEncoded, b: x.bytesSent, t: x.timestamp };
      return { qps: x.framesPerSecond || 0, tamanho: [x.frameWidth, x.frameHeight], mbps: +((x.bytesSent - (a.b || 0)) * 8 / 1000 / (x.timestamp - (a.t || 0))).toFixed(1), alvo: +(x.targetBitrate / 1e6).toFixed(1), livre: +(par?.availableOutgoingBitrate / 1e6).toFixed(1), qp: Math.round((x.qpSum - (a.q || 0)) / (x.framesEncoded - (a.n || 0))), limite: x.qualityLimitationReason, por: x.encoderImplementation, na_placa: x.powerEfficientEncoder, tipo: R.find(k => k.id === x.codecId)?.sdpFmtpLine }; }
  }
}
// Lista de TVs no Chrome, igual no celular e no computador. A TV abre a nossa página e recebe a imagem direto: o Chrome não copia nem comprime a tela de novo.
// usa a peça oficial do Google (Cast) e um receptor público e gratuito, o DashCast, que só abre o endereço da nossa página na TV.
const RECEPTOR = '84912283', CANAL = 'urn:x-cast:com.madmod.dashcast';
const elenco = { pronto: false, tem: null, sessao: null };
function prepararElenco() {
  if (!/Chrome\//.test(navigator.userAgent) || !navigator.presentation || location.protocol !== 'https:' && !new URLSearchParams(location.search).has('elenco')) return; // a TV precisa alcançar o endereço
  window.__onGCastApiAvailable = ok => { if (!ok || elenco.pronto) return; const c = window.chrome.cast; c.initialize(new c.ApiConfig(new c.SessionRequest(RECEPTOR), () => { }, x => { elenco.tem = x === c.ReceiverAvailability.AVAILABLE; reg('tv_por_perto', elenco.tem); }, c.AutoJoinPolicy.PAGE_SCOPED), () => { elenco.pronto = true; reg('tv_lista_pronta'); }, e => reg('tv_falhou', { onde: 'preparo', codigo: e.code, texto: e.description })); };
  const s = document.createElement('script'); s.src = 'https://www.gstatic.com/cv/js/sender/v1/cast_sender.js'; s.onerror = () => reg('tv_falhou', { onde: 'script' }); document.head.append(s);
}
const recado = (x, s = 9) => { const a = $('#aviso'); a.textContent = x; a.classList.add('on'); clearTimeout(recado.t); recado.t = setTimeout(() => a.classList.remove('on'), s * 1000); };
// quem cria o código que junta a TV e o aparelho: o servidor da festa ou, no site sem ele, apresenta.js
let pedeCodigo = async () => { const r = await fetch('/tv/codigo', { method: 'POST' }); if (!r.ok) throw new Error('código ' + r.status); const { codigo } = await r.json(); return { codigo, url: `/tv?c=${codigo}` }; };
async function pelaLista() { // um toque: o celular mostra as TVs por perto. Devolve false se não deu e é preciso o outro caminho
  const c = window.chrome.cast; reg('tv_lista', { receptor: true, tem: elenco.tem }); if (document.fullscreenElement && !/Android/.test(navigator.userAgent)) await document.exitFullscreen().catch(() => { }); // no computador, a lista não aparece em tela cheia
  const codigo = pedeCodigo(true); codigo.catch(() => { });
  try {
    const s = await new Promise((ok, erro) => c.requestSession(ok, erro)); elenco.sessao = s; recado(`Ligando ${s.receiver?.friendlyName || 'a TV'}…`, 20); s.addUpdateListener(viva => { if (!viva && elenco.sessao === s) { elenco.sessao = null; reg('tv_lista_saiu'); } });
    const url = location.origin + (await codigo).url + '#cast'; await new Promise((ok, erro) => s.sendMessage(CANAL, { url, force: true, reload: false, reload_time: 0 }, ok, erro)); reg('tv_transmitindo', { receptor: true }); return true;
  } catch (e) { reg('tv_falhou', { onde: 'lista', codigo: e.code || e.name, texto: e.description || e.message }); if (e.code === c.ErrorCode.CANCEL) return true; try { elenco.sessao?.stop(() => { }, () => { }); } catch { /* já saiu */ } elenco.sessao = null; return false; }
}
export function botaoTv(outroCodigo) {
  const semCodigo = !!outroCodigo; if (semCodigo) pedeCodigo = outroCodigo; // no site sem servidor a pessoa só escolhe a TV na lista
  prepararElenco();
  const d = $('#d-tv'); let pedido = null, abrindo = false; const diz = x => { $('#tv-aviso').textContent = x; };
  // reserva, para TV que não aparece na lista: espelhar a tela é do próprio celular e leva tudo junto
  const ua = navigator.userAgent, passos = /iPhone|iPad/.test(ua) ? ['Abra a Central de Controle: deslize o dedo do canto de cima, à direita, para baixo.', 'Toque em <strong>Espelhar Tela</strong>.', 'Escolha a sua TV.'] : /Android/.test(ua) ? ['Deslize o dedo do alto da tela para baixo, duas vezes.', 'Toque em <strong>Smart View</strong> ou <strong>Transmitir</strong>.', 'Escolha a sua TV e volte para cá.'] : semCodigo ? ['Abra esta página no Chrome.', 'Toque de novo no botão da TV e escolha a sua na lista.', 'A TV precisa estar ligada e na mesma internet.'] : null;
  $('#tv-celular').hidden = !passos; if (passos) $('#tv-celular ol').innerHTML = passos.map(p => `<li>${p}</li>`).join(''); $('#tv-navegador').open = !passos; $('#tv-navegador summary').textContent = passos ? 'Ou pelo navegador da TV' : 'Pelo navegador da TV';
  if (semCodigo) { $('#tv-navegador').hidden = true; if (!/iPhone|iPad|Android/.test(ua)) $('#tv-celular h3').textContent = 'Para a lista de TVs aparecer'; }
  $('#tv-fechar').onclick = () => d.close();
  $('#tv').onclick = async e => {
    e.currentTarget.blur(); if (abrindo) return; let motivo = '';
    if (elenco.sessao) { elenco.sessao.stop(() => { }, () => { }); elenco.sessao = null; return recado('O Papai Noel voltou para este aparelho.', 5); }
    if (semCodigo && window.chrome && navigator.presentation) for (let i = 0; i < 15 && !elenco.pronto; i++) await new Promise(f => setTimeout(f, 200)); // a lista do Google ainda está carregando
    if (elenco.pronto) { abrindo = true; const foi = await pelaLista().finally(() => abrindo = false); if (foi) return; motivo = semCodigo ? 'Não consegui ligar a TV. Veja se ela está ligada e na mesma internet.' : 'Não achei uma TV pela lista. Tente assim:'; }
    if (semCodigo) { diz(motivo); d.showModal(); d.scrollTop = 0; return; }
    $('#tv-endereco').textContent = location.host + '/tv'; $('#tv-codigo').textContent = '······'; $('#tv-transmitir').hidden = true; diz(motivo); d.showModal(); d.scrollTop = 0;
    try {
      const { codigo, url } = await pedeCodigo(); $('#tv-codigo').textContent = codigo;
      if ('PresentationRequest' in window && isSecureContext) { // Chrome com Chromecast ou TV compatível na mesma rede
        pedido = new PresentationRequest([url]); const v = await pedido.getAvailability().catch(() => null), mostra = () => { $('#tv-transmitir').hidden = !v?.value; }; if (v) { v.onchange = mostra; mostra(); }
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
