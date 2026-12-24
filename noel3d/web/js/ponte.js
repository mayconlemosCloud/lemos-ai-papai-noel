// A IA do dono: o link pessoal (#ia=endereço~senha, feito por noel3d/ponte.py) liga este aparelho ao computador dele.
// Sem o link, ou se o computador estiver desligado, a conversa segue com as falas prontas do site.
import { reg } from './registro.js';
const FORMA = /^((?:[a-z0-9-]+\.trycloudflare\.com)|127\.0\.0\.1:8960)~([\w-]{20,64})$/, LOCAL = 'local' in document.documentElement.dataset;
const guarda = { ler: k => { try { return sessionStorage.getItem(k); } catch { return null; } }, por: (k, v) => { try { v ? sessionStorage.setItem(k, v) : sessionStorage.removeItem(k); } catch { /* sem memória: vale até recarregar */ } } };
let ligada = null, aparelho = '';
const texto = s => { const p = document.querySelector('#capa p'); if (p) p.lastChild.textContent = s; };
function ligar(x) { const m = FORMA.exec(x || ''); if (!m) return; ligada = { url: `${m[1].startsWith('127.') ? 'http' : 'https'}://${m[1]}/`, senha: m[2] }; guarda.por('ia', x); aparelho = guarda.ler('ia_aparelho') || crypto.randomUUID(); guarda.por('ia_aparelho', aparelho); texto('IA ligada neste aparelho.'); }
if (LOCAL) {
  const pedido = /^#ia=(.+)$/.exec(location.hash)?.[1]; if (pedido) history.replaceState(null, '', location.pathname + location.search); // a senha não fica na barra
  if (pedido && FORMA.test(pedido) && pedido !== guarda.ler('ia')) { // pergunta antes: um link de outra pessoa mandaria a conversa para o computador dela
    const b = document.createElement('button'); b.id = 'liga-ia'; b.textContent = 'Ligar a minha IA'; b.style.cssText = 'display:block;margin-top:14px;font:inherit;font-size:20px;min-height:48px;padding:.5em 1.2em;border:2px solid var(--ouro);border-radius:6px;background:#0008;color:#ffdf9f;cursor:pointer'; b.onclick = () => { ligar(pedido); b.remove(); };
    texto('Este link manda a conversa para o computador de quem o criou. Só ligue se ele for seu.'); document.querySelector('#capa')?.append(b);
  } else ligar(guarda.ler('ia'));
}
export async function perguntar(corpo) { // -> resposta da IA, ou null para usar o site
  if (!ligada) return null;
  try {
    const q = await fetch(ligada.url, { method: 'POST', headers: { 'content-type': 'application/json', 'x-senha': ligada.senha, 'x-aparelho': aparelho }, body: corpo, signal: AbortSignal.timeout(25000) });
    if (q.status === 403) { ligada = null; guarda.por('ia', null); } if (!q.ok) throw new Error('ia ' + q.status); return await q.json();
  } catch (e) { reg('ia_longe', e); return null; }
}
