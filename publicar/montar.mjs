// Monta o site para a Vercel: só o que roda no aparelho da pessoa. Os pedidos pequenos são repassados ao motor; a conversa liga direto nele.
// Uso: MOTOR=endereco.do.motor node publicar/montar.mjs <pasta de saída>
import fs from 'node:fs'; import path from 'node:path';
const motor = (process.env.MOTOR || '').trim().replace(/^https?:\/\//, '').replace(/\/+$/, ''), sai = process.argv[2];
if (!sai) throw new Error('falta a pasta de saída'); if (!/^[a-z0-9.-]+(:\d+)?$/i.test(motor)) throw new Error('falta MOTOR: o endereço do motor, sem https://');
const web = path.join(import.meta.dirname, '../noel3d/web'); fs.cpSync(web, sai, { recursive: true });
for (const f of ['tela.html', 'tv.html']) fs.rmSync(path.join(sai, f), { force: true }); // páginas da TV: quem entrega é o motor
const i = path.join(sai, 'index.html'), h = fs.readFileSync(i, 'utf8'); if (!h.includes('<html ')) throw new Error('index.html mudou'); fs.writeFileSync(i, h.replace('<html ', `<html data-servidor data-motor="${motor}" `));
const origem = (/^(127\.|localhost)/.test(motor) ? 'http://' : 'https://') + motor, passa = x => ({ source: x, destination: origem + x });
fs.writeFileSync(path.join(sai, 'vercel.json'), JSON.stringify({ rewrites: ['/bilhete', '/tv', '/tv/codigo', '/saude', '/conta', '/conta/:fazer', '/musica', '/foto-presente', '/audio/:arquivo'].map(passa), headers: [{ source: '/(assets|vendor)/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=86400, stale-while-revalidate=604800' }] }, { source: '/(.*)', headers: [{ key: 'X-Content-Type-Options', value: 'nosniff' }] }] }, null, 1));
console.log('site pronto em', sai, '| motor', motor);
