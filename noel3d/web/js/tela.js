// Página da TV: só recebe o vídeo e a voz prontos do aparelho da pessoa. Nada de 3D aqui.
import { reg, ligarRegistro } from './registro.js';
import { Vitrola } from './musica.js';
import { ligacao } from './motor.js';
import { LigacaoTV } from './apresenta.js';
const $ = s => document.querySelector(s), eu = Math.random().toString(36).slice(2), LISTA = !!navigator.presentation?.receiver, CAST = location.hash === '#cast', video = $('#video');
let ws, pc = null, canal = null, ligada = false, relogio;
const enviar = m => { if (ws?.readyState !== 1) return false; ws.send(JSON.stringify(m)); return true; }, sinal = m => enviar({ tipo: 'rtc', tv: eu, ...m });
const diz = x => { $('#capa p').textContent = x; $('#capa').hidden = !x; };
const vitrola = new Vitrola(m => { if (canal?.readyState === 'open') canal.send(JSON.stringify(m)); }); // só o vídeo do YouTube toca aqui: o navegador não deixa repassar o som dele
ligarRegistro(enviar);
function pedir() { // pede a imagem; se não chegar, avisa e tenta de novo
  if (!ligada) return; clearTimeout(relogio); pc?.close(); pc = null; diz('Recebendo a imagem do seu aparelho…'); sinal({ quer: true, lista: LISTA });
  relogio = setTimeout(() => { reg('tv_sem_imagem'); pedir(); diz('A imagem ainda não chegou. Deixe o Papai Noel aberto no aparelho e os dois na mesma rede Wi-Fi.'); }, 12000);
}
function mostra(m) {
  if (m.musica) return void vitrola.tocar(m.musica); if (m.parar) return vitrola.parar(m.quieto); if ('pausar' in m) return vitrola.pausar(m.pausar); if (m.atencao) return vitrola.atencao();
  document.body.dataset.estado = m.estado; for (const k of ['legenda', 'rotulo', 'ouvido', 'frase']) { const e = $(k === 'frase' ? '#estado' : '#' + k), [x, on] = m[k]; if (x) e.textContent = x; e.classList.toggle('on', !!on && !!x); }
}
async function receber(m) {
  if (m.chama) return pedir(); if (m.tv !== eu) return;
  if (m.oferta) {
    pc?.close(); const p = pc = new RTCPeerConnection(), s = new MediaStream(); video.srcObject = s;
    p.ontrack = e => s.addTrack(e.track); p.onicecandidate = e => { if (e.candidate) sinal({ gelo: e.candidate }); };
    p.ondatachannel = e => { canal = e.channel; canal.onmessage = x => mostra(JSON.parse(x.data)); };
    p.onconnectionstatechange = () => { if (p !== pc) return; reg('tv_ligacao', p.connectionState); if (p.connectionState === 'connected') { clearTimeout(relogio); video.play().then(() => diz(''), x => { reg('tv_sem_som', x); ligada = false; diz('Aperte OK no controle.'); $('#ligar').hidden = false; }); } else if (p.connectionState === 'failed') { vitrola.parar(true); pedir(); } };
    await p.setRemoteDescription(m.oferta); await p.setLocalDescription(); if (p === pc) sinal({ resposta: p.localDescription });
  } else if (m.gelo && pc) await pc.addIceCandidate(m.gelo).catch(x => reg('tv_gelo', x));
  else if (m.saiu) { vitrola.parar(true); pedir(); }
}
async function conectar() {
  try { ws = 'local' in document.documentElement.dataset ? new LigacaoTV(eu) : new WebSocket(await ligacao(true)); } catch { return void setTimeout(conectar, 4000); } ws.onmessage = e => { const m = JSON.parse(e.data); if (m.tipo === 'rtc') receber(m).catch(x => reg('tv_falhou', x)); };
  ws.onopen = () => { if (ligada) { enviar({ tipo: 'tv_pronta', tv: eu }); pedir(); } }; ws.onclose = e => { if (e.code === 4401) return location.reload(); if (e.code === 4404) { return diz('A ligação venceu. Toque de novo no botão da TV, no aparelho.'); } setTimeout(conectar, 1500); };
}
function ligar() { if (ligada) return; ligada = true; $('#ligar').hidden = true; reg('tv_ligou', { lista: LISTA, tela: [innerWidth, innerHeight], navegador: navigator.userAgent }); if (enviar({ tipo: 'tv_pronta', tv: eu })) pedir(); }
$('#ligar').onclick = ligar; $('#ligar').focus(); conectar(); if (LISTA || CAST) ligar();
if (CAST) { // aberta pela lista do celular: avisa a TV que a página está viva, senão ela fecha sozinha
  const s = document.createElement('script'); s.src = 'https://www.gstatic.com/cast/sdk/libs/receiver/2.0.0/cast_receiver.js'; s.onload = () => { try { const g = window.cast.receiver.CastReceiverManager.getInstance(); g.start({ statusText: 'Papai Noel', maxInactivity: 3600 }); reg('tv_receptor', 'vivo'); } catch (x) { reg('tv_falhou', x); } }; s.onerror = () => reg('tv_falhou', { onde: 'receptor' }); document.head.append(s);
}
let ant = 0; setInterval(async () => { // quanto da imagem está chegando
  if (pc?.connectionState !== 'connected') return; for (const x of (await pc.getStats()).values()) if (x.type === 'inbound-rtp' && x.kind === 'video') { reg('tv_imagem', { qps: x.framesPerSecond || 0, tamanho: [x.frameWidth, x.frameHeight], mbps: +((x.bytesReceived - ant) * 8 / 5e6).toFixed(1), perdidos: x.framesDropped, travadas: x.freezeCount, espera_ms: Math.round(1000 * x.jitterBufferDelay / (x.jitterBufferEmittedCount || 1)) }); ant = x.bytesReceived; }
}, 5000);
