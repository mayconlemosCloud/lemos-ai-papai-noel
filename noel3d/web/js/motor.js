// Endereço da conversa. Site e motor no mesmo lugar: usa o próprio endereço. Site separado (data-motor): pede um passe, que vale uma vez, e liga direto no motor.
export async function ligacao(tv) {
  const motor = document.documentElement.dataset.motor;
  if (!motor) return `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws${tv ? '?tv=1' : ''}`;
  const r = await fetch('/bilhete' + (tv ? '?tv=1' : ''), { method: 'POST', signal: AbortSignal.timeout(12000) }); if (r.status === 401) { location.reload(); throw new Error('visita vencida'); } if (!r.ok) throw new Error('motor ' + r.status);
  return `${/^(127\.0\.0\.1|localhost)(:|$)/.test(motor) ? 'ws' : 'wss'}://${motor}/ws?${tv ? 'tv=1&' : ''}b=${(await r.json()).bilhete}`;
}
