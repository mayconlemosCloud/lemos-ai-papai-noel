// Janelinha da entrada: login do ChatGPT (na página da OpenAI) e check-up de verdade antes de começar.
import { reg } from './registro.js';
const $ = s => document.querySelector(s), PLANOS = { free: 'grátis', go: 'Go', plus: 'Plus', pro: 'Pro', prolite: 'Pro', promax: 'Pro', team: 'Team', business: 'Business', edu: 'Edu', enterprise: 'Enterprise' };
export class Entrada {
  constructor(comecar, microfone) {
    this.comecar = comecar; this.microfone = microfone; // só no modo servidor: o microfone é o do navegador
    this.d = $('#entrada'); this.vez = 0; this.aprovado = 0;
    $('#e-login').onclick = () => this.login(); $('#e-abrir').onclick = () => { navigator.clipboard?.writeText($('#e-codigo b').textContent).catch(() => { }); }; $('#e-cancelar').onclick = () => this.pede('desistir').then(() => this.conferir()); $('#e-sair').onclick = async () => { this.aprovado = 0; await this.pede('sair').catch(e => reg('conta_falhou', e)); this.conferir(); };
    $('#e-denovo').onclick = () => { if (!this.semConta) return this.conferir(); this.d.close(); this.direto(); }; $('#e-comecar').onclick = () => this.entrar(); $('#e-sem').onclick = () => this.entrar(); $('#e-fechar').onclick = () => this.d.close(); this.d.addEventListener('close', () => { this.vez++; });
  }
  get aberta() { return this.d.open; }
  // Site: entra direto, sem conta. O login por código exige mexer na segurança do ChatGPT; fica só em ?conta, para teste, até a OpenAI liberar o login de site.
  async direto() { try { await this.pede(); this.entrar(); } catch (e) { this.d.showModal(); this.botoes('denovo'); this.titulo('Não deu para entrar agora'); for (const k of ['ia', 'voz', 'mic']) this.item(k, 'espera', ''); this.item('conta', 'ruim', e.message); } }
  get semConta() { return this.microfone && !this.quer && !new URLSearchParams(location.search).has('conta'); }
  comConta() { this.quer = true; this.d.showModal(); this.conferir().then(() => { if (!$('#e-login').hidden && this.aberta) this.login(); }); } // a pessoa escolheu entrar: já pede o código, sem mais um botão
  abrir() { if (this.semConta) return this.direto(); if (Date.now() - this.aprovado < 15 * 6e4) return this.entrar(); this.d.showModal(); this.conferir(); } // passou no check-up há pouco: não repete a cada convidado
  entrar() { this.d.close(); this.comecar(); }
  item(k, estado, texto) { const l = $(`#entrada [data-item=${k}]`); l.dataset.s = estado; l.querySelector('span').textContent = texto; }
  botoes(...on) { $('#e-codigo').hidden = true; for (const b of ['login', 'cancelar', 'sair', 'denovo', 'comecar', 'sem']) $('#e-' + b).hidden = !on.includes(b); }
  titulo(x) { $('#e-titulo').textContent = x; }
  async pede(fazer) { const r = await fetch('/conta' + (fazer ? '/' + fazer : ''), { method: fazer ? 'POST' : 'GET' }); if (r.status === 401) { location.reload(); throw new Error('a visita venceu, recarregando'); } if (r.status === 503) throw new Error('A oficina está cheia agora. Tente daqui a pouco.'); if (!r.ok) throw new Error('o sistema não respondeu (' + r.status + ')'); return r.json(); }
  async login() {
    const vez = ++this.vez; this.botoes('cancelar'); this.titulo('Entre na sua conta'); this.item('conta', 'indo', 'Abrindo a página do ChatGPT…');
    try {
      let c = await this.pede('entrar'); if (vez !== this.vez) return;
      if (c.codigo) { this.item('conta', 'indo', 'Toque no botão: ele copia o código e abre o ChatGPT. Lá, é só colar e autorizar.'); $('#e-codigo b').textContent = c.codigo; $('#e-abrir').href = c.url; $('#e-codigo').hidden = false; }
      else this.item('conta', 'indo', 'Termine o login no navegador que abriu e volte para cá.');
      while (c.esperando) { await new Promise(f => setTimeout(f, 1000)); if (vez !== this.vez) return; c = await this.pede(); }
      if (vez !== this.vez) return; if (c.erro || !c.conectada) throw new Error(c.erro || 'o login não foi concluído'); this.conferir();
    } catch (e) { if (vez !== this.vez) return; reg('conta_falhou', e); this.titulo('O login não deu certo'); this.item('conta', 'ruim', e.message); this.botoes('login', 'sem'); }
  }
  async conferir() {
    const vez = ++this.vez, vale = () => vez === this.vez && this.aberta; this.botoes(); this.titulo('Conferindo tudo…'); for (const k of ['conta', 'ia', 'voz', 'mic']) this.item(k, 'espera', '');
    let c; this.item('conta', 'indo', 'Verificando…');
    try { c = await this.pede(); } catch (e) { if (vale()) { this.titulo('O sistema não respondeu'); this.item('conta', 'ruim', e.message); this.botoes('denovo'); } return; }
    if (!vale()) return;
    if (c.erro) { this.titulo('Falta algo neste computador'); this.item('conta', 'ruim', c.erro); this.botoes('denovo', 'sem'); return; }
    if (!c.conectada) { this.titulo('Entre com o seu ChatGPT'); this.item('conta', 'espera', 'É ela que faz o Papai Noel conversar. A senha é digitada só na página da OpenAI.'); this.botoes('login', 'sem'); return; }
    this.item('conta', 'bom', 'Conectado' + (PLANOS[c.plano] ? `, plano ${PLANOS[c.plano]}` : '')); this.item('ia', 'indo', 'Mandando um sinal e esperando a resposta…'); this.item('voz', 'indo', 'Verificando…'); this.item('mic', 'indo', 'Verificando…');
    await this.microfone?.ligar(); let r; try { r = await this.pede('testar'); } catch (e) { r = { ia: { ok: false, texto: e.message } }; } if (!vale()) return;
    for (const k of ['ia', 'voz', 'mic']) this.item(k, r[k]?.ok ? 'bom' : 'ruim', r[k]?.texto || 'Sem resposta'); if (this.microfone && !this.microfone.ok) this.item('mic', 'ruim', this.microfone.erro); reg('checkup', r);
    const tudo = r.ia?.ok && r.voz?.ok && r.mic?.ok; if (tudo) this.aprovado = Date.now();
    this.titulo(tudo ? 'Tudo certo!' : r.ia?.limite ? 'A sua cota está no limite' : 'Quase lá, falta um item'); $('#e-comecar').textContent = tudo ? 'Começar' : 'Entrar mesmo assim'; this.botoes('comecar', 'sair', ...(tudo ? [] : ['denovo'])); $('#e-comecar').focus();
  }
}
