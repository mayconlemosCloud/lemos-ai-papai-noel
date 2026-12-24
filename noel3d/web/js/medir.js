// Acompanhamento do link no Google Analytics: só o que aconteceu, nunca o que a pessoa disse.
// Sem anúncios, e o código da visita some ao fechar o navegador. Aviso em /privacidade.html.
import { ouvirRegistro } from './registro.js';
const ID = document.documentElement.dataset.medir, t0 = performance.now(); let falas = 0, fim = false;
const origem = new URLSearchParams([...new URLSearchParams(location.search)].filter(([k]) => k.startsWith('utm_'))).toString(); // ?utm_source=whatsapp no link diz de onde a pessoa veio
const seg = () => Math.round((performance.now() - t0) / 1000);
const motivo = d => String(typeof d === 'string' ? d : d instanceof Error ? `${d.name}: ${d.message}` : d?.erro ?? d?.texto ?? d?.msg ?? d?.codigo ?? d?.onde ?? '').split(/[?\n]/)[0].slice(0, 90); // sem endereço completo: ele pode ter uma fala dentro
const erro = onde => d => ['erro', { onde, motivo: motivo(d) }];
const MAPA = {
  entrou_na_oficina: () => ['entrou'], camera_ligou: () => ['camera_ligou'], escuta_ouviu: () => { falas++; return [falas === 1 ? 'primeira_fala' : 'falou', { numero: falas }]; },
  presente: d => ['presente', { modelo: typeof d?.modelo === 'string' ? d.modelo : 'sem_modelo' }], // nome do nosso catálogo, não o pedido
  musica_tocando: () => ['musica'], gravacao_inicio: () => ['gravou'], na_tv: d => d && ['usou_tv'], tv_lista: () => ['abriu_lista_tv'], passeio_acabou: () => ['treno_completo'],
  acao_inicio: d => ({ passeio: ['treno'], foto: ['foto'], vestir: ['vestiu', { peca: d?.peca }], ir: ['lugar', { lugar: d?.lugar }] })[d?.nome],
  opcao_escolhida: d => ['opcao', { qual: d?.qual, como: d?.como }], roda_comecou: () => ['roda'], roda_fim: d => [d.completa ? 'roda_completa' : 'roda_saiu', { pessoas: d.pessoas }],
  tempos: d => ['tempo_resposta', { ms: Math.round(d?.ate_a_voz_ms || 0) }], voltou_ao_menu: () => ['voltou_ao_inicio', { falas, segundos: seg() }],
  camera_falhou: erro('camera'), escuta_falhou: erro('microfone'), escuta_travou: erro('escuta'), motor_local_falhou: erro('conversa'), fala_sem_audio: erro('voz'), musica_falhou: erro('musica'), passeio_falhou: erro('treno'), tv_falhou: erro('tv'), gravacao_falhou: erro('gravacao'), trilha_falhou: erro('trilha'), erro_javascript: erro('pagina'), erro_promessa: erro('pagina'),
};
if (ID) {
  window.dataLayer = window.dataLayer || []; const gtag = window.gtag = function () { dataLayer.push(arguments); };
  gtag('consent', 'default', { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'granted' }); gtag('js', new Date());
  gtag('config', ID, { allow_google_signals: false, allow_ad_personalization_signals: false, cookie_expires: 0, page_location: location.origin + location.pathname + (origem && '?' + origem) });
  const s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID; document.head.append(s);
  ouvirRegistro((e, d) => { const r = Object.hasOwn(MAPA, e) && MAPA[e](d); if (r) gtag('event', r[0], r[1] || {}); });
  addEventListener('pagehide', () => { if (!fim) { fim = true; gtag('event', 'fim_da_visita', { falas, segundos: seg() }); } });
}
