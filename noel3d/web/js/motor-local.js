// Motor dentro do navegador (só quando a página tem data-local): faz o papel do servidor da festa, com as mesmas mensagens do CONTRATO.md.
// Escuta: a do próprio aparelho. Regras: /api/conversa. Voz: falas gravadas ou /api/falar.
import { reg } from './registro.js';
import { PainelRoda } from './roda.js';
import { Opcoes } from './opcoes.js';
import { aparelho } from './ponte.js';
import { adiantaFoto } from './palco-presentes.js';
const CAUDA = 350, SILENCIO = [13, 22, 32], SEM_NINGUEM = 25, agora = () => performance.now() / 1000, dorme = ms => new Promise(f => setTimeout(f, ms));
const plano = s => s.normalize('NFD').toLowerCase().replace(/[^a-z0-9\s\u0300-\u036f]/g, ' ').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim();
// com música tocando, só vale o que for para ele (igual a servidor.PARA_ELE)
const PARA_ELE = /\bnoel\b|\b(toca|toque|tocar|quero ouvir)\b \w+|\b(para|pare|parar|desliga|desligar|chega|troca|trocar|muda|outra|proxima|abaixa)\b.*\b(musica|som|essa|outra)\b|^(ta bom |ta |ja |pode |ai |ok |agora )*(para|pare|parar|chega|desliga|deu|outra|proxima)( ja| ai| agora| chega| por favor)*$/;
const Reconhecedor = window.SpeechRecognition || window.webkitSpeechRecognition;

// Escuta do aparelho. Uma rodada por vez; enquanto estiver aberta, recomeça sozinha.
export class Escuta {
  constructor() { this.ok = false; this.erro = ''; this.aberta = false; this.mudas = 0; }
  async ligar() { this.ok = !!Reconhecedor; if (!this.ok) this.erro = 'Este navegador não ouve. Abra no Chrome ou no Safari'; return this.ok; }
  contar() { }
  abrir(sim) { if (sim === this.aberta) return; this.aberta = sim; if (sim) this.rodada(); else this.solta(); }
  solta() { const r = this.r; this.r = null; clearTimeout(this.limite); try { r?.abort(); } catch { /* já parou */ } }
  rodada() {
    if (!this.aberta || !this.ok) return; this.solta(); const r = this.r = new Reconhecedor(); let parcial = '', erro = '', viva = false;
    const fim = texto => { if (this.r !== r) return; this.solta(); this.falando = false; if (texto) { this.mudas = 0; reg('escuta_ouviu', { texto }); return this.aoOuvir(texto); }
      if (['not-allowed', 'service-not-allowed'].includes(erro)) { this.ok = false; reg('escuta_falhou', erro); return this.aoFalhar('Permita o microfone no navegador e abra a página de novo', true); }
      if (erro === 'no-speech' || viva) this.mudas = 0; else if (++this.mudas === 2) { reg('escuta_travou', erro || 'sem resposta'); this.aoFalhar('Não estou ouvindo. Toque na tela e fale'); } // no iPhone a escuta pode só voltar com um toque
      setTimeout(() => this.r || this.rodada(), Math.min(4000, 250 + this.mudas * 700)); };
    r.lang = 'pt-BR'; r.interimResults = true; r.continuous = false;
    r.onaudiostart = () => { viva = true; }; r.onspeechstart = () => { viva = this.falando = true; this.aoComecar(); };
    r.onresult = e => { viva = this.falando = true; let s = '', pronto = false; for (const x of e.results) { s += x[0].transcript; pronto = x.isFinal; } parcial = s.trim(); clearTimeout(this.limite); this.limite = setTimeout(() => fim(parcial), 4000); if (pronto && parcial) fim(parcial); };
    r.onerror = e => { erro = e.error; }; r.onend = () => fim(parcial);
    this.limite = setTimeout(() => fim(parcial), 15000); try { r.start(); } catch (e) { erro = e.name; fim(''); }
  }
  toque() { if (this.aberta && this.ok && !this.falando) { this.mudas = 0; this.rodada(); } }
}

// Mesma forma de um WebSocket, para o palco não precisar saber a diferença.
export class MotorLocal {
  constructor(escuta) {
    this.aparelho = aparelho(); this.escuta = escuta; this.readyState = 0; this.bufferedAmount = 0; this.modo = 'parado'; this.vez = 0; this.n = 0; this.pendentes = new Map(); this.painel = new PainelRoda(que => { if (!['parado', 'pausado'].includes(this.modo) && !this.pendentes.has('passeio')) { this.silencios = 0; this.palco({ tipo: 'calar' }); this.modo = 'conversa'; this.pedir({ tipo: 'roda', que }); } }); this.opcoes = new Opcoes(qual => this.escolher(qual)); this.botaoMamae(); this.zerar();
    escuta.aoOuvir = t => this.ouviu(t); escuta.aoFalhar = (x, grave) => this.palco({ tipo: 'estado', valor: grave ? 'erro' : 'ouvindo', texto: x }); escuta.aoComecar = () => { if (this.musica) this.palco({ tipo: 'atencao' }); };
    addEventListener('pointerdown', e => { if (e.target.closest?.('button,a,dialog')) return; if (this.modo === 'ocioso' && !this.ocupado) this.pedir({ tipo: 'abrir' }); else escuta.toque(); });
    setInterval(() => this.ritmo(), 1000); setTimeout(() => { this.readyState = 1; this.onopen?.(); });
  }
  zerar() { this.opcoes.esconde(); this.estado = {}; this.painel.mostra(null); this.musica = null; this.silencios = 0; this.calado = agora(); this.riso = 9; this.pessoas = this.vazio = null; this.gestos = {}; this.despediu ??= -99; this.retomar = null; this.ultimo = null; }
  get ocupado() { return this.gerando || this.pendentes.size > 0; }
  palco(m) { this.onmessage?.({ data: JSON.stringify(m) }); }
  escolher(qual, texto) { // um dos globos, tocado ou falado
    if (['parado', 'pausado'].includes(this.modo) || this.pendentes.has('passeio')) return; this.silencios = 0; this.palco({ tipo: 'calar' }); this.modo = 'conversa'; this.opcoes.escolhe(qual, texto ? 'voz' : 'toque'); this.pedir({ tipo: 'opcao', qual, ...(texto ? { texto } : {}) });
  }
  botaoMamae() { // para quem não sabe que dá para pedir por voz
    const b = document.createElement('button'); b.id = 'mamae-abre'; b.type = 'button'; b.textContent = 'Chamar a Mamãe Noel'; document.body.append(b);
    b.onclick = () => { b.blur(); if (['parado', 'pausado'].includes(this.modo) || this.pendentes.has('passeio')) return; this.silencios = 0; this.palco({ tipo: 'calar' }); this.modo = 'conversa'; this.pedir({ tipo: 'cena', cena: 'outra' }); };
  }
  cancelar() { this.vez++; this.gerando = false; this.pendentes.clear(); }

  // ---------- falar
  async som(url) { try { return await this.pegaSom(url); } catch { await dorme(700); return this.pegaSom(url); } } // uma falha de rede não derruba a resposta inteira
  async pegaSom(url) { // -> endereço do áudio, duração e movimentos da boca
    const gravada = url.startsWith('/falas/'), [q, j] = await Promise.all([fetch(url), gravada ? fetch(url.replace(/\.\w+$/, '.json')).then(x => x.json()) : null]); if (!q.ok) throw new Error('voz ' + q.status);
    const b = await q.blob(), u = URL.createObjectURL(b); setTimeout(() => URL.revokeObjectURL(u), 180000); return { audio: u, dur: j?.dur ?? (b.size - 44) / 48000, visemas: j?.visemas ?? JSON.parse(q.headers.get('x-boca') || '[]') };
  }
  async completar(f) { for (const a of f.acoes) if (a.chegada) { const s = await this.som(a.chegada.som); a.chegada = { t: a.chegada.t, audio: s.audio, dur: s.dur, v: s.visemas }; } return this.som(f.som); }
  falar(f, s) {
    if (f.acoes.some(a => a.nome === 'foto')) this.fotoFeita = new Promise(ok => { this.fotoPronta = ok; });
    const id = 'l' + ++this.n; this.pendentes.set(id, Math.max(agora(), ...this.pendentes.values()) + s.dur + 7 + f.acoes.reduce((t, a) => t + (/^(pausa|respiro)$/.test(a.faz) ? a.seg : 0), 0));
    if (f.acoes.some(a => a.nome === 'passeio')) this.pendentes.set('passeio', agora() + 120); if (f.prepara) this.palco({ tipo: 'passeio_prepara' });
    this.palco({ tipo: 'fala', id, texto: f.texto, emocao: f.emocao, acoes: f.acoes, ...(f.quem ? { quem: f.quem } : {}), ...s });
  }
  async rir(vez) { const s = await this.som('/falas/riso.wav'); if (vez === this.vez) this.falar({ texto: 'Ho ho ho!', emocao: 'riso', acoes: [] }, s); }
  async enrolar(vez) { // demorou: um "deixa eu pensar", já gravado
    try { const l = this.enrola ||= await fetch('/falas/espera.json').then(x => x.json()); if (!l.length) return; const [texto, k] = l[this.n % l.length], s = await this.som(`/falas/${k}.wav`); if (vez === this.vez && this.gerando && !this.pendentes.size) this.falar({ texto, emocao: 'curioso', acoes: [{ nome: 'gesto', qual: 'pensar' }] }, s); } catch (e) { reg('enrolar_falhou', e); }
  }
  async pedir(pedido) {
    this.cancelar(); const vez = this.vez, abrir = pedido.tipo === 'abrir'; this.gerando = true; this.ultimo = pedido; this.escuta.abrir(false); this.palco({ tipo: 'estado', valor: 'pensando' }); if (!['silencio', 'puxar'].includes(pedido.tipo)) this.opcoes.esconde(); if (abrir) { this.modo = 'conversa'; this.silencios = 0; }
    let espera = pedido.tipo === 'fala' && setTimeout(() => this.enrolar(vez), 2600), tchau = false; const t0 = performance.now();
    try {
      const corpo = JSON.stringify({ pedido: { ...pedido, musica: !!this.musica, pessoas: this.pessoas, camera: 'espelho' in document.body.dataset }, estado: this.estado }); let r, q;
      for (let i = 0; !r; i++) { try { q = await fetch('/api/conversa', { method: 'POST', headers: { 'content-type': 'application/json', 'x-aparelho': this.aparelho }, body: corpo, signal: AbortSignal.timeout(28000) }); if (!q.ok) throw new Error('conversa ' + q.status); r = await q.json(); } catch (e) { if (i) throw e; await dorme(500); } }
      if (vez !== this.vez) return; tchau = r.tchau; const conversa = performance.now() - t0, sons = r.falas.map(f => this.completar(f)); sons.forEach(s => s.catch(() => { })); const fotos = r.falas.map(f => { const a = f.acoes.find(a => a.nome === 'presente'); return a && adiantaFoto(a.item, a.rotulo); });
      if (abrir) { await this.rir(vez).catch(e => reg('riso_falhou', e)); this.riso = 0; } if (vez !== this.vez) return; this.estado = r.estado; this.painel.mostra(r.estado.roda); if (!r.opcoes) this.opcoes.esconde(); if (pedido.tipo === 'opcao') await this.opcoes.fim; if (vez !== this.vez) return; for (const u of r.adianta || []) fetch(u).catch(() => { });
      for (const [i, f] of r.falas.entries()) {
        const s = await sons[i]; if (r.falas[i - 1]?.acoes.some(a => a.nome === 'foto')) await Promise.race([this.fotoFeita, dorme(18000)]); if (r.opcoes && i === r.falas.length - 1) for (let k = 0; k < 65 && document.querySelector('#foto.on'); k++) await dorme(200); /* a foto fica na tela até o fim; só depois vêm os globos */ if (fotos[i - 1]) { await Promise.race([fotos[i - 1], dorme(22000)]); await dorme(2500); } else if (f.acoes.some(a => a.nome === 'grupo' && a.pessoas)) await dorme(4500); /* a vez do próximo espera o presente aparecer */ if (vez !== this.vez) return; clearTimeout(espera); if (!i) reg('tempos', { conversa_ms: conversa, ate_a_voz_ms: performance.now() - t0 });
        if (f.emocao === 'riso' && this.riso >= 3 && !f.acoes.some(a => a.nome === 'mamae')) { this.riso = 0; await this.rir(vez).catch(() => { }); if (vez !== this.vez) return; } if (r.opcoes && i === r.falas.length - 1) this.abreOpcoes = 'l' + (this.n + 1); this.falar(f, s); this.ultimaFala = f.texto;
      }
      this.riso++; this.retomar = null;
    } catch (e) { reg('motor_local_falhou', e); if (vez === this.vez) this.palco({ tipo: 'estado', valor: 'ouvindo', texto: 'O Papai Noel não conseguiu responder. Confira a internet e fale de novo.' }); }
    finally { clearTimeout(espera); if (vez === this.vez) { this.gerando = false; if (tchau) { this.vazio = null; this.despediu = agora(); } if (tchau || pedido.tipo === 'recolher') this.modo = 'ocioso'; this.talvezOuvir(); } }
  }

  // ---------- ouvir
  async talvezOuvir() {
    const pode = () => !this.ocupado && !['parado', 'pausado'].includes(this.modo); if (!pode()) return; const vez = this.vez; this.calado = agora(); await dorme(CAUDA); if (vez !== this.vez || !pode()) return; this.calado = agora();
    if (this.modo === 'ocioso') { this.escuta.abrir(false); return this.palco({ tipo: 'estado', valor: 'ocioso', texto: 'Toque na tela para falar com o Papai Noel' }); } // em descanso o microfone fica desligado
    this.palco({ tipo: 'estado', valor: 'ouvindo' }); if (this.escuta.ok) this.escuta.abrir(true); else if (this.escuta.erro) this.escuta.aoFalhar(this.escuta.erro, true);
  }
  ouviu(texto) {
    if (this.modo !== 'conversa' || this.ocupado) return; if (this.musica && !PARA_ELE.test(plano(texto))) { reg('ignorou_fala', { texto, porque: 'música tocando' }); this.escuta.r || this.escuta.rodada(); return; }
    this.silencios = 0; this.palco({ tipo: 'ouvido', texto }); const q = this.opcoes.reconhece(plano(texto)); if (q) return this.escolher(q, texto); this.pedir({ tipo: 'fala', texto });
  }

  // ---------- iniciativa
  ritmo() {
    const t = agora(); let venceu = false; for (const [i, p] of this.pendentes) if (t > p) { this.pendentes.delete(i); venceu = true; } if (venceu) { reg('palco_nao_confirmou'); this.talvezOuvir(); }
    if (this.modo !== 'conversa' || this.ocupado) return; if (this.musica || document.hidden) { this.calado = t; return; } if (this.escuta.falando) { this.calado = Math.max(this.calado, t - 6); return; }
    const c = t - this.calado; if (this.vazio && t - this.vazio > SEM_NINGUEM && c > 10) return void this.pedir({ tipo: 'recolher' });
    if (this.silencios < 3 && c > (this.estado.roda?.fase === 'foto' ? 7 : SILENCIO[this.silencios] + (this.opcoes.aberta ? 10 : 0))) this.pedir({ tipo: ['silencio', 'puxar', 'recolher'][this.silencios++] });
  }
  presenca(n) {
    const t = agora(), antes = this.pessoas; this.pessoas = n; if (!n) { this.vazio ||= t; return; } const fora = this.vazio ? t - this.vazio : 0; this.vazio = null;
    if (this.modo === 'ocioso' && !this.ocupado && t - this.despediu > 20 && antes === 0 && fora > 4) this.pedir({ tipo: 'abrir' });
  }
  gesto(qual) { // mesmas travas de servidor.Motor.gesto
    if (this.estado.roda) return; // na roda, só vale a fala de quem foi chamado
    const t = agora(), faz = t - (this.gestos[qual] ?? -99), u = this.ultimaFala || ''; if (!['maos_para_cima', 'acenou', 'joinha'].includes(qual) || faz < (qual === 'acenou' ? 20 : 6)) return;
    if (this.modo === 'ocioso' && qual === 'acenou' && !this.ocupado && t - this.despediu > 8) { this.gestos[qual] = t; this.pedir({ tipo: 'abrir' }); return; }
    if (this.modo !== 'conversa' || this.ocupado || this.escuta.falando || qual === 'acenou') return; const pediu = /\b(maos?|bracos?)\b/.test(plano(u));
    if (qual === 'maos_para_cima' && !pediu && (faz < 60 || this.estado.roteiro?.assunto)) return;
    if (qual === 'joinha' && (!u.includes('?') || /^(e )?(quem|qual|que (jogo|nome)|o que|como|onde|por ?que|para onde)\b/.test(plano(u.trim().split(/(?<=[.!?])\s+/).pop())))) return;
    this.gestos[qual] = t; this.silencios = 0; this.pedir({ tipo: 'gesto', gesto: qual, ...(qual === 'joinha' ? { texto: 'sim (fez joinha)' } : {}) });
  }

  // ---------- o que chega do palco
  send(texto) {
    if (typeof texto !== 'string') return; const m = JSON.parse(texto), t = m.tipo;
    if (t === 'iniciar') { if (this.modo === 'pausado') { this.modo = 'conversa'; this.silencios = 0; const r = this.retomar; this.retomar = null; r ? this.pedir(r) : this.talvezOuvir(); } else if (this.modo !== 'conversa') this.pedir({ tipo: 'abrir' }); }
    else if (t === 'pausar') { this.retomar = this.gerando ? this.ultimo : null; this.cancelar(); this.opcoes.esconde(); this.modo = 'pausado'; this.escuta.abrir(false); this.palco({ tipo: 'estado', valor: 'pausado' }); }
    else if (t === 'sair') { this.cancelar(); this.zerar(); this.modo = 'parado'; this.escuta.abrir(false); this.palco({ tipo: 'estado', valor: 'ocioso' }); }
    else if (t === 'reiniciar') { this.zerar(); this.pedir({ tipo: 'abrir' }); }
    else if (t === 'fala_inicio') { if (this.pendentes.has(m.id)) { this.palco({ tipo: 'estado', valor: 'falando' }); if (m.id === this.abreOpcoes && !this.musica) this.opcoes.mostra(); } }
    else if (t === 'fala_fim') { if (this.pendentes.delete(m.id)) { if (this.gerando && !this.pendentes.size) this.palco({ tipo: 'estado', valor: 'pensando' }); this.talvezOuvir(); } }
    else if (t === 'foto_fim') this.fotoPronta?.();
    else if (t === 'cena_viva') { for (const [k, p] of this.pendentes) this.pendentes.set(k, Math.max(p, agora() + 30)); } // a Mamãe Noel está chegando ou a ceninha está andando
    else if (t === 'mamae_falhou') { if (this.modo === 'conversa') this.pedir({ tipo: t }); }
    else if (t === 'passeio_vivo') { if (this.pendentes.has('passeio')) this.pendentes.set('passeio', agora() + 20); }
    else if (t === 'passeio_fim') { if (this.pendentes.delete('passeio') && this.modo === 'conversa') this.pedir({ tipo: m.falhou ? 'voo_falhou' : 'voltou' }); }
    else if (t === 'musica') { this.musica = m.tocando ? m.titulo || 'música' : null; this.calado = agora(); if (m.falhou && this.modo === 'conversa' && !this.gerando) this.pedir({ tipo: 'sem_musica' }); }
    else if (t === 'presenca') this.presenca(+m.pessoas || 0); else if (t === 'gesto_convidado') this.gesto(m.qual);
    else if (t === 'texto' && m.texto?.trim() && !['parado', 'pausado'].includes(this.modo)) { this.cancelar(); this.modo = 'conversa'; this.ouviu(m.texto.trim().slice(0, 450)); }
  }
}
