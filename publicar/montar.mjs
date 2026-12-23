// Monta o site para a Vercel: só o que roda no aparelho da pessoa. Os pedidos pequenos são repassados ao motor; a conversa liga direto nele.
// A Vercel roda isto sozinha a cada commit (vercel.json). MOTOR = endereço do motor, sem https://, nas variáveis do projeto na Vercel.
import fs from 'node:fs'; import path from 'node:path';
const motor = (process.env.MOTOR || '').trim().replace(/^https?:\/\//, '').replace(/\/+$/, ''), raiz = path.join(import.meta.dirname, '..'), sai = path.resolve(process.argv[2] || path.join(raiz, '.vercel/output')), site = path.join(sai, 'static');
if (!/^[a-z0-9.-]+(:\d+)?$/i.test(motor)) throw new Error('falta MOTOR: o endereço do motor, sem https://');
fs.rmSync(site, { recursive: true, force: true }); fs.cpSync(path.join(raiz, 'noel3d/web'), site, { recursive: true });
for (const f of ['tela.html', 'tv.html']) fs.rmSync(path.join(site, f), { force: true }); // páginas da TV: quem entrega é o motor
const i = path.join(site, 'index.html'), h = fs.readFileSync(i, 'utf8'); if (!h.includes('<html ')) throw new Error('index.html mudou'); fs.writeFileSync(i, h.replace('<html ', `<html data-servidor data-motor="${motor}" `));
const origem = (/^(127\.|localhost)/.test(motor) ? 'http://' : 'https://') + motor;
fs.writeFileSync(path.join(sai, 'config.json'), JSON.stringify({ version: 3, routes: [
  { src: '^/(?:assets|vendor)/.*$', headers: { 'cache-control': 'public, max-age=86400, stale-while-revalidate=604800' }, continue: true }, { src: '^/.*$', headers: { 'x-content-type-options': 'nosniff' }, continue: true }, { handle: 'filesystem' },
  { src: '^/(bilhete|tv|tv/codigo|saude|conta|conta/[a-z]+|musica|foto-presente|audio/[^/]+)$', dest: origem + '/$1' }] }, null, 1));
console.log('site pronto em', sai, '| motor', motor);
