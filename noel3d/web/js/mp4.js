// O navegador grava o MP4 em pedaços e deixa a duração em zero: o player do Windows para nos primeiros segundos e vários sites recusam.
// Aqui o arquivo é fechado como um MP4 comum, só refazendo o índice: a imagem e o som não são tocados, então não perde qualidade.
const u32 = (...v) => { const b = new Uint8Array(v.length * 4), d = new DataView(b.buffer); v.forEach((x, i) => d.setUint32(i * 4, x)); return b; };
const junta = p => { const b = new Uint8Array(p.reduce((s, x) => s + x.length, 0)); let i = 0; for (const x of p) { b.set(x, i); i += x.length; } return b; };
const caixa = (t, ...p) => { const c = junta(p); return junta([u32(c.length + 8), new TextEncoder().encode(t), c]); };
const ver = b => new DataView(b.buffer, b.byteOffset, b.byteLength);
function* filhos(b, i = 0) { while (i + 8 <= b.length) { const n = ver(b).getUint32(i), t = String.fromCharCode(...b.subarray(i + 4, i + 8)); if (n < 8) return; yield [t, b.subarray(i + 8, i + n), b.subarray(i, i + n)]; i += n; } }
const acha = (b, t) => { for (const [k, c] of filhos(b)) if (k === t) return c; return null; };
function dura(b, onde, v) { const c = b.slice(), d = ver(c); c[8] ? d.setBigUint64(8 + onde[1], BigInt(Math.round(v))) : d.setUint32(8 + onde[0], Math.round(v)); return c; } // b com cabeçalho

export async function fecharMp4(blob) {
  const le = async (i, n) => new Uint8Array(await blob.slice(i, i + n).arrayBuffer()), topo = []; let ftyp, moov;
  for (let i = 0; i + 8 <= blob.size;) { const h = ver(await le(i, 16)), t = String.fromCharCode(...new Uint8Array(h.buffer, 4, 4)); let n = h.getUint32(0), c = 8; if (n === 1) { n = Number(h.getBigUint64(8)); c = 16; } if (!n || i + n > blob.size) n = blob.size - i; topo.push({ t, i, n, c }); if (t === 'ftyp') ftyp = await le(i, n); if (t === 'moov') moov = (await le(i, n)).subarray(8); i += n; }
  if (!ftyp || !moov || !topo.some(x => x.t === 'moof')) return blob; // já é um arquivo comum
  const traks = [...filhos(moov)].filter(x => x[0] === 'trak').map(([, c]) => { const m = acha(c, 'mdia'), h = acha(c, 'tkhd'), e = acha(m, 'mdhd'); return { c, m, id: ver(h).getUint32(h[0] ? 20 : 12), escala: ver(e).getUint32(e[0] ? 20 : 12), dur: [], tam: [], cto: [], chave: [], blocos: [], ini: null, fim: 0 }; });
  const padrao = {}; for (const [t, c] of filhos(acha(moov, 'mvex') || new Uint8Array())) if (t === 'trex') { const d = ver(c); padrao[d.getUint32(4)] = { dur: d.getUint32(12), tam: d.getUint32(16), fl: d.getUint32(20) }; }
  const dados = []; let soma = 0; // tudo o que é imagem e som vai para um bloco só
  for (const x of topo) if (x.t === 'mdat') { dados.push({ de: x.i + x.c, ate: x.i + x.n, para: soma }); soma += x.n - x.c; }
  const onde = p => { const d = dados.find(d => p >= d.de && p < d.ate); return d.para + p - d.de; };
  for (const x of topo) if (x.t === 'moof') for (const [k, traf] of filhos((await le(x.i, x.n)).subarray(8))) {
    if (k !== 'traf') continue; const h = acha(traf, 'tfhd'), d = ver(h), f = d.getUint32(0) & 0xffffff, tr = traks.find(t => t.id === d.getUint32(4)), P = padrao[tr.id] || {}; let i = 8, base = x.i, { dur, tam, fl } = P;
    if (f & 1) { base = Number(d.getBigUint64(i)); i += 8; } if (f & 2) i += 4; if (f & 8) { dur = d.getUint32(i); i += 4; } if (f & 16) { tam = d.getUint32(i); i += 4; } if (f & 32) fl = d.getUint32(i);
    const q = acha(traf, 'tfdt'); if (q) { const t = q[0] ? Number(ver(q).getBigUint64(4)) : ver(q).getUint32(4); if (tr.ini === null) tr.ini = tr.fim = t; else if (tr.dur.length) { const l = tr.dur.length - 1, novo = tr.dur[l] + t - tr.fim; if (novo > 0) { tr.dur[l] = novo; tr.fim = t; } } } tr.ini ??= 0;
    let segue = base; for (const [t, c] of filhos(traf)) if (t === 'trun') {
      const r = ver(c), g = r.getUint32(0) & 0xffffff, n = r.getUint32(4), v1 = c[0]; let j = 8, prim = null; if (g & 1) { segue = base + r.getInt32(j); j += 4; } if (g & 4) { prim = r.getUint32(j); j += 4; } if (!n) continue; tr.blocos.push([onde(segue), n]);
      for (let a = 0; a < n; a++) { let D = dur, S = tam, F = a === 0 && prim !== null ? prim : fl, C = 0; if (g & 0x100) { D = r.getUint32(j); j += 4; } if (g & 0x200) { S = r.getUint32(j); j += 4; } if (g & 0x400) { F = r.getUint32(j); j += 4; } if (g & 0x800) { C = v1 ? r.getInt32(j) : r.getUint32(j); j += 4; } tr.dur.push(D); tr.tam.push(S); tr.cto.push(C); if (!(F & 0x10000)) tr.chave.push(tr.tam.length); tr.fim += D; segue += S; }
    }
  }
  const corre = v => { const o = []; for (const x of v) o.length && o[o.length - 1] === x ? o[o.length - 2]++ : o.push(1, x); return junta([u32(0, o.length / 2), lista(o)]); }, lista = v => { const b = new Uint8Array(v.length * 4), d = new DataView(b.buffer); for (let i = 0; i < v.length; i++) d.setInt32(i * 4, v[i]); return b; };
  const mv = acha(moov, 'mvhd'), escala = ver(mv).getUint32(mv[0] ? 20 : 12), total = Math.max(...traks.map(t => (t.fim - t.ini) / t.escala));
  const monta = pos => caixa('moov', ...[...filhos(moov)].flatMap(([t, c, b]) => {
    if (t === 'mvex') return []; if (t === 'mvhd') return [dura(b, [16, 24], total * escala)]; if (t !== 'trak') return [b]; const tr = traks.find(x => x.c.byteOffset === c.byteOffset), s = (tr.fim - tr.ini) / tr.escala;
    const stbl = b2 => { const e = [caixa('stts', corre(tr.dur))]; if (tr.cto.some(x => x)) { const q = caixa('ctts', corre(tr.cto)); q[8] = 1; e.push(q); } if (tr.chave.length < tr.tam.length) e.push(caixa('stss', u32(0, tr.chave.length), lista(tr.chave)));
      const sc = []; tr.blocos.forEach(([, n], i) => { if (!i || n !== tr.blocos[i - 1][1]) sc.push(i + 1, n, 1); }); const co = new Uint8Array(tr.blocos.length * 8), cd = new DataView(co.buffer); tr.blocos.forEach(([p], i) => cd.setBigUint64(i * 8, BigInt(pos + p)));
      return caixa('stbl', [...filhos(b2)].find(x => x[0] === 'stsd')[2], ...e, caixa('stsc', u32(0, sc.length / 3), lista(sc)), caixa('stsz', u32(0, 0, tr.tam.length), lista(tr.tam)), caixa('co64', u32(0, tr.blocos.length), co)); };
    return [caixa('trak', ...[...filhos(c)].map(([k, , q]) => k === 'tkhd' ? dura(q, [20, 28], s * escala) : k !== 'mdia' ? q : caixa('mdia', ...[...filhos(tr.m)].map(([k, y, q]) => k === 'mdhd' ? dura(q, [16, 24], tr.fim - tr.ini) : k !== 'minf' ? q : caixa('minf', ...[...filhos(y)].map(([k, y, q]) => k === 'stbl' ? stbl(y) : q))))))];
  }));
  const cab = new Uint8Array(16), cd = new DataView(cab.buffer); cd.setUint32(0, 1); cab.set(new TextEncoder().encode('mdat'), 4); cd.setBigUint64(8, BigInt(soma + 16));
  const m = monta(ftyp.length + monta(0).length + 16); return new Blob([ftyp, m, cab, ...dados.map(d => blob.slice(d.de, d.ate))], { type: blob.type });
}
