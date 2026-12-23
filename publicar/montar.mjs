// Monta o site para a Vercel: só o que roda no aparelho da pessoa. Os pedidos pequenos são repassados ao motor; a conversa liga direto nele.
// A Vercel roda isto sozinha a cada commit (vercel.json). MOTOR = endereço do motor, sem https://, nas variáveis do projeto na Vercel.
import fs from 'node:fs'; import path from 'node:path';
const motor = (process.env.MOTOR || '').trim().replace(/^https?:\/\//, '').replace(/\/+$/, ''), raiz = path.join(import.meta.dirname, '..'), sai = path.resolve(process.argv[2] || path.join(raiz, '.vercel/output')), site = path.join(sai, 'static');
if (motor && !/^[a-z0-9.-]+(:\d+)?$/i.test(motor)) throw new Error('MOTOR errado: é só o endereço, sem https://');
fs.rmSync(site, { recursive: true, force: true }); fs.cpSync(path.join(raiz, 'noel3d/web'), site, { recursive: true });
for (const f of ['tela.html', 'tv.html']) fs.rmSync(path.join(site, f), { force: true }); // páginas da TV: quem entrega é o motor
const i = path.join(site, 'index.html'), h = fs.readFileSync(i, 'utf8'); if (!h.includes('<html ')) throw new Error('index.html mudou'); // sem MOTOR ainda: a oficina abre como vitrine e avisa que a conversa vem em breve
let pagina = h.replace('<html ', motor ? `<html data-servidor data-motor="${motor}" ` : '<html data-servidor data-breve ');
if (!motor) for (const [de, para] of [[/<p>Chegue perto[^<]*<\/p>/, '<p>Ele está arrumando a oficina. Em breve você vai poder conversar com ele por aqui.</p>'], ['<button id="comecar">Entrar na oficina</button>', '<button id="comecar" disabled style="cursor:default">Em breve</button>'], ['</head>', '<style>#gravar,#botoes,.controles{display:none!important}</style></head>']]) { const n = pagina.replace(de, para); if (n === pagina) throw new Error('index.html mudou: ' + de); pagina = n; }
fs.writeFileSync(i, pagina);
const origem = (/^(127\.|localhost)/.test(motor) ? 'http://' : 'https://') + motor;
fs.writeFileSync(path.join(sai, 'config.json'), JSON.stringify({ version: 3, routes: [
  { src: '^/(?:assets|vendor)/.*$', headers: { 'cache-control': 'public, max-age=86400, stale-while-revalidate=604800' }, continue: true }, { src: '^/.*$', headers: { 'x-content-type-options': 'nosniff' }, continue: true }, { handle: 'filesystem' }, ...(motor ? [
  { src: '^/(bilhete|tv|tv/codigo|saude|conta|conta/[a-z]+|musica|foto-presente|audio/[^/]+)$', dest: origem + '/$1' }] : [])] }, null, 1));
console.log('site pronto em', sai, '| motor', motor || 'ainda não (vitrine)');
