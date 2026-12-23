// Passar para a TV: a TV mostra a oficina e toca a voz; o celular continua sendo o microfone e o espelho.
import { reg } from './registro.js';
const $ = s => document.querySelector(s), SOU_TV = 'tv' in document.documentElement.dataset;
export { SOU_TV };
export function botaoTv() {
  const d = $('#d-tv'); let pedido = null;
  $('#tv-fechar').onclick = () => d.close();
  $('#tv').onclick = async e => {
    e.currentTarget.blur(); $('#tv-endereco').textContent = location.host + '/tv'; $('#tv-codigo').textContent = '······'; $('#tv-transmitir').hidden = true; d.showModal();
    try {
      const r = await fetch('/tv/codigo', { method: 'POST' }); if (!r.ok) throw new Error('código ' + r.status); const { codigo } = await r.json(); $('#tv-codigo').textContent = codigo;
      if ('PresentationRequest' in window && isSecureContext) { // Chrome com Chromecast ou TV compatível na mesma rede
        pedido = new PresentationRequest([`/tv?c=${codigo}`]); const v = await pedido.getAvailability().catch(() => null), mostra = () => { $('#tv-transmitir').hidden = !v?.value; }; if (v) { v.onchange = mostra; mostra(); }
      }
    } catch (x) { reg('tv_falhou', x); $('#tv-codigo').textContent = 'não consegui criar'; }
  };
  $('#tv-transmitir').onclick = () => pedido?.start().then(() => reg('tv_transmitindo'), x => reg('tv_falhou', x));
}
