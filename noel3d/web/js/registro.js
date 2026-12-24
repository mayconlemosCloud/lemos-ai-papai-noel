// Diário do palco: junta os acontecimentos e manda ao motor, que grava em noel3d/logs.
// Só texto e números; nenhuma imagem ou áudio.
const fila = []; let mandar = null, ouvinte = null;
const enxuga = d => { try { const s = JSON.stringify(d, (k, v) => v instanceof Error ? `${v.name}: ${v.message}` : typeof v === 'number' ? +v.toFixed(3) : v); return s && s.length > 6000 ? s.slice(0, 6000) : s && JSON.parse(s); } catch { return String(d); } };
export function ouvirRegistro(f) { ouvinte = f; } // só no link: medir.js conta o que aconteceu
export function reg(e, d) { try { ouvinte?.(e, d); } catch { /* medir nunca atrapalha */ } fila.push({ t: Date.now() / 1000, e, d: enxuga(d) }); if (fila.length > 1500) fila.shift(); }
export function ligarRegistro(envia) { mandar = envia; }
const descarrega = () => { while (fila.length && mandar) { const lote = fila.slice(0, 200); if (!mandar({ tipo: 'log', itens: lote })) return; fila.splice(0, lote.length); } };
setInterval(descarrega, 2000); addEventListener('pagehide', () => { reg('pagina_fechou'); descarrega(); });
for (const n of ['error', 'warn']) { const o = console[n].bind(console); console[n] = (...a) => { o(...a); reg('console_' + n, a.map(x => x instanceof Error ? x.stack || x.message : typeof x === 'object' ? enxuga(x) : String(x)).slice(0, 5)); }; }
addEventListener('error', e => reg('erro_javascript', { msg: e.message, onde: `${e.filename}:${e.lineno}`, pilha: e.error?.stack?.slice(0, 900) }));
addEventListener('unhandledrejection', e => reg('erro_promessa', e.reason?.stack?.slice(0, 900) || String(e.reason)));
document.addEventListener('visibilitychange', () => reg('janela', document.visibilityState)); addEventListener('focus', () => reg('janela', 'em foco')); addEventListener('blur', () => reg('janela', 'sem foco'));
try { new PerformanceObserver(l => { for (const x of l.getEntries()) if (x.duration > 90) reg('tarefa_longa', { ms: Math.round(x.duration) }); }).observe({ type: 'longtask' }); } catch { /* navegador sem medição */ }
