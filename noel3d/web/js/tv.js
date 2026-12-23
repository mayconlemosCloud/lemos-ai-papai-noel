// Passar para a TV: a TV mostra a oficina e toca a voz; o celular continua sendo o microfone e o espelho.
import { reg } from './registro.js';
const $ = s => document.querySelector(s), SOU_TV = 'tv' in document.documentElement.dataset;
export { SOU_TV };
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
