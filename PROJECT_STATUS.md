# Papai Noel interativo: estado do projeto (23/12/2026)

Abrir: `outputs/Noel3D.cmd` (fechar a janela desliga tudo). Versão antiga: `outputs/Conversar.cmd`.
Backup da versão antiga: `C:\Users\mayco\Documents\Codex\2026-12-23\me-ajude-a-BACKUP-funcional`.

## Arquitetura (`outputs/noel3d`)
- `iniciar.py`: liga o motor, abre o Chrome em modo app com perfil próprio (`.perfil`) e desliga tudo ao fechar.
- `motor/`: Python em 127.0.0.1:8790. Escuta, Luna, voz e visemas. Detalhes e latências em `motor/LEIA.md`.
- `web/js/noel.js`: personagem (clipes, olhar, mãos, rosto por shader em espaço 3D).
- `web/js/palco-cena.js`: cenário. `palco-presentes.js`: catálogo de presentes. `palco.js`: câmera, ações, fala, espelho.
- `web/js/camera.js` e `ar.js`: espelho, gestos e fantasias (MediaPipe local).
- `CONTRATO.md`: mensagens entre as partes. `CREDITOS.md`: licenças.

## Decisões
- Personagem 3D com esqueleto no lugar da foto. LivePortrait, MuseTalk e SadTalker foram descartados sem teste: animam o rosto, não o corpo andando.
- Mantidos: voz Kokoro pm_santa, gpt-5.6-luna com raciocínio low, limite de 95% da cota, nada pago.
- Kokoro roda na placa de vídeo; `--voz cpu` volta ao áudio idêntico ao aprovado, mais lento.

## Pendências
- Testar com microfone, câmera e TV reais, crianças e várias pessoas.
- Baixar a música do YouTube durante a conversa (não iniciado). Música cantada pode ser confundida com fala.
- Não dá para interromper o Noel enquanto ele fala. Uso por horas não testado.
- RAM livre baixa neste notebook: fechar outros programas antes da festa.

## Testes úteis
- `Noel3D.cmd --simulado`: conversa roteirizada, sem gastar cota.
- `?solo` no endereço: palco sem motor, com botões de ação.

## Registro das sessões (diário)
- Cada abertura grava `noel3d/logs/sessao-DATA_HORA.jsonl`: o que foi ouvido e falado, ações, som, câmera, fluidez, computador e erros. As 40 últimas ficam guardadas.
- Fica só neste computador, fora do git. Contém textos das conversas; nunca áudio ou imagem.
- Ler: `outputs/Ver-Registro.cmd` (resumo da última sessão).
- Travamentos já corrigidos com ele: carga da câmera e primeiro desenho passaram para a capa; a luz do presente fica sempre acesa com brilho zero (esconder luz refaz todos os materiais).

## Gravação de vídeo (23/12/2026)
- Tecla **G** (ou botão "Gravar ou parar", que aparece ao mexer o mouse) grava o palco + voz do Noel + microfone em MP4, em `Vídeos\Papai Noel`. Código: `noel3d/web/js/gravador.js` e rota `/gravacao` em `servidor.py`.
- Motivo: a Barra de Jogos (Win+G) não captou o microfone nas gravações do usuário.
- Medido em teste: 1920x1080, ~26 quadros/s no vídeo, palco a 60 qps (modo simulado, sem câmera); microfone real com sinal. Falta conferir a voz do usuário e com a câmera ligada.
- Confirmado no vídeo do usuário (13:16): a voz dele e a do Noel estão gravadas (som transcrito).
- Botão redondo de gravar no canto inferior direito. A gravação pega o som da página (Noel + música) e o microfone.
- Tela cheia: o aviso do Chrome sobre opções de linha de comando tirava uma faixa; resolvido com `--test-type` em `iniciar.py`.

## Música do YouTube (23/12/2026)
- Ação `musica:<nome>` / `musica:parar`. Código: `motor/musica.py`, `motor/musicas.json` (11 músicas testadas uma a uma), `web/js/musica.js`.
- Gravadoras bloqueiam vários vídeos fora do YouTube (erro 150): o palco pula e, no fim, toca outra de Natal.
- Volume abaixa quando o Noel fala ou alguém começa a falar. Com música, ele só responde se ouvir "Noel" ou um pedido sobre a música.
- Falta conferir: chamar o Noel por voz com a música alta e as caixas da TV.

## Menu, aviso de cota e som da gravação (23/12/2026)
- Botão da casinha (ou tecla M) volta à tela inicial, salva a gravação em curso, desliga câmera e música e zera a conversa.
- O aviso "Falas fixas, sem IA" não aparece mais na tela; fica no registro (`sem_ia`).
- Som do vídeo: voz do Noel direto do sistema (99,8% igual ao original), microfone fechado enquanto ele fala e nivelado; som da página só com música.

## Modo sem IA refeito (23/12/2026)
- Causa da conversa embolada das 13:34: cota em 95%, então as 11 respostas vieram do roteiro fixo, que sorteava perguntas e ignorava respostas ("PlayStation 5" virou "renas ou luvas?").
- `Roteiro` em `motor/cerebro.py` agora lê a última pergunta do Noel, entende nome, presente (qualquer objeto), sim e não, e segue uma ordem de convites sem repetir o que já foi feito.
- Teste sem abrir a tela: `python noel3d/testes/testar_roteiro.py`.

## Entrar com o ChatGPT, Pausar e Reiniciar (23/12/2026)
- Tela inicial: "Entrar com o ChatGPT" usa o login oficial do `codex app-server` (`account/login/start`, marca ChatGPT) e abre a página da OpenAI no navegador. A cota usada é a do plano dessa conta.
- O login fica em `noel3d/.conta/` (fora do git), separado do Codex do notebook, que não é alterado. Sem login pela tela, vale o do Codex. O código não lê o arquivo de credencial.
- Pausar responde na hora, para fala e música; ao continuar, repete a frase cortada. Reiniciar (e a casinha) volta à tela inicial e abre uma conversa vazia na IA.
- Falta conferir: login completo com uma conta real e se o modelo Luna está liberado no plano dela.

## Janelinha de entrada com check-up (23/12/2026)
- Um botão só, "Entrar na oficina". Abre a janelinha (`web/js/entrada.js`): login do ChatGPT e conferência da conta, da IA, da voz e do microfone (`Motor.checkup`).
- O teste da IA manda uma pergunta mínima de verdade e mede a resposta. Com a cota em 95% ou mais, não manda e mostra a hora em que renova.
- Aprovado, não repete por 15 minutos, para não atrasar cada convidado. `?direto` pula a janelinha (testes).
- Falta conferir: login real completo e o sinal real com cota disponível.

## Só vale a conta que entrou pela tela (23/12/2026)
- O login do Codex já existente no computador nunca é usado: sem login pela tela, "Entrar sem IA" usa só frases prontas. Testado com pasta de login vazia (IA recusou, 401) e navegador limpo (página normal da OpenAI).
- Computador sem Codex: aviso claro na janelinha. Para distribuir, incluir o componente em `noel3d/motor/codex/codex.exe`.
- Este login só serve para o programa no computador da pessoa (a OpenAI devolve para 127.0.0.1). Num site, depende de cadastro e aprovação da OpenAI.

## Ficar no assunto até ele terminar (23/12/2026)
- Causa (sessão 13:53): sem IA, cada resposta vinha com um convite novo colado; "esse não é o PlayStation que eu conheço" era lido como recusa.
- Prompt da IA (`cerebro.py`, COMO CONDUZIR): um assunto por vez, sinais de assunto vivo ou terminado, só convida para outra coisa depois de fechar.
- Modo sem IA: `Roteiro.assunto` guarda o assunto aberto, com perguntas próprias (`CONVERSA`), e fecha antes do próximo convite.
- Escuta: frase completa espera 0,80 s (era 0,61 s). Joinha e mãos para cima não cortam mais o assunto.
- Testado: `testes/testar_roteiro.py` e pelo motor sem IA. Falta: o prompt novo com a IA real, por causa da cota.

## Registros completos e tela de conversas (23/12/2026)
- `Conversas.cmd` abre a tela (feita dos arquivos em `noel3d/logs`): o que cada um disse, por que mudou de assunto, IA ou frase pronta, tempo, erros, presentes pedidos, busca. Com o sistema ligado, também em `/conversas`.
- Cada linha tem data UTC (`t`) e código da conversa (`c`). Novos registros: pedido e resposta brutos da IA, consumo, certeza da transcrição, decisão do roteiro, tempo da voz, erros com o caminho no código, versão e prompt em uso.
- Guardados por 90 dias (`NOEL_LOG_DIAS`). No servidor, `NOEL_LOG_SAIDA=1` repete tudo na saída padrão, para Docker coletar.
- Produção: `/conversas` só responde a 127.0.0.1 e não tem senha; pôr senha antes de publicar. Falta aviso e consentimento (LGPD; crianças) antes de guardar conversas do público.
- Langfuse no próprio servidor pede cerca de 21 GB de memória somando os serviços; por isso ficou de fora por enquanto.

## Fala, cores, presentes e música (23/12/2026, tarde)
- Sessão 14:08: 24 respostas, nenhuma da IA (cota em 95%). As repetições vinham das frases prontas, não do prompt.
- Frases prontas: várias versões de cada fala, sem repetir; não repete a apresentação das renas; aceita correção ("não, é um PlayStation 4"); "chega" para a música.
- Prompt: seção SOAR COMO GENTE (detalhe exato, sem frases de atendente). Falta ouvir com a IA real.
- Lista de até cinco presentes; depois escolhe um que exista em 3D (`web/js/catalogo.json`, lido pelo palco e pelo motor). Se nenhum existir, mostra outro que combine. Sempre como sonho, sem prometer.
- Presentes: 76 modelos prontos, mais PS5, PS4, Xbox e Switch montados por código (`palco-consoles.js`). Imagem: `Catalogo-de-presentes.png`.
- Gorro e luvas em qualquer cor (`acoes.CORES`, com claro/escuro, ou #rrggbb).
- Música: pesquisa o que foi pedido; bloqueada pela gravadora, tenta letra, ao vivo e cover; só usa Natal se o pedido for de Natal. Medido: 4 a 8 s até tocar.
- Escuta: dica com nomes de videogames e segunda tentativa quando não entende nada. Conferida em 14 falas gravadas.

## Versão TikTok: SAC do Papai Noel (23/12/2026, branch `tiktok-live`)
- Abrir: `NoelTikTok.cmd` (porta 8801, perfil de Chrome próprio). Abre o palco em pé e o painel. Não se conecta ao TikTok: o público vem do simulador ou do teste no painel.
- Código em `noel3d/live/`, `web/js/live.js`, `web/css/live.css`, `web/painel.html`. Herda o motor da festa; câmera, microfone e música ficam desligados, não apagados, para trazer a `main` sem conflito.
- Comentário sorteado (a cada 3 min, muda no painel) sempre gera um presente 3D na tela (`live/brinde.py`): pela palavra, pelo assunto ou surpresa.
- Pergunta de quem mandou presente vai sempre para a IA (sem o limite por minuto; para em 95% da cota). Pergunta sobre política só com presente: fato neutro com IA, piada sem IA.
- NUNCA pedir comentário, curtida ou seguidor, nem na tela nem na voz: o TikTok avisou em 23/12/2026 que pedir repetidamente suspende os presentes e tira a live do Para você. Só a placa fixa diz o que ele faz. Sem convite: quem pede um presente de Natal vê o objeto 3D sair (pedidos a cada 20 s, no mínimo); quem escreve a cidade ganha um passeio de trenó, sem presente, um por pessoa. Sorteio de comentário a cada 1 min.
- Passeio de trenó (`live/voo.py`, da main): presente coração com o dedo. Usa a cidade que a pessoa já escreveu ou pergunta e espera 35 s; sem resposta, sorteia capital. Voo de 40 s, 1 min entre voos, até 4 na espera; passou disso, ele só derrete. Só cidade (lista do IBGE no computador), nunca bairro. As fotos de satélite vêm da internet (EOX, CC BY 4.0, crédito na tela).
- Trazidos da main em 23/12: vidro do lustre e malhas leves. Não trazidos: servidor, TV, celular, câmera, voz, música e conversa por microfone.
- A nossa lista de presentes vem DESLIGADA: em 23/12/2026 o TikTok suspendeu os presentes e escondeu a live por "engajamento artificial" (causa exata não informada). Usar a do LIVE Studio (Desejos dos espectadores).
- Lista na tela: `MENU` em `live/presentes.py` diz o que cada presente causa e `_FAZ` é o que ele faz (`corpo` em `live.js`: engorda, derrete, duende...). O teste confere que uma bate com a outra. Texto só informa, nunca pede; desliga no painel, porque o TikTok restringe ação em troca de presente. Sem legenda da fala, a pedido do dono.
- Memória: se a voz falhar, a graça acontece sem fala. Se o 3D cair, inclusive no carregamento, a página recarrega e volta (até 4 vezes em 10 min).
- Regra: ele conta causos o tempo todo. Responde quem manda qualquer presente (o que já escreveu e até 3 comentários em 4 min). Dos outros, sorteia um a cada 3 min (muda no painel). Nunca pede presente nem diz que só responde quem manda.
- Fica no balcão. Renas ou trenó só com 2min30 sem ninguém, ou quando um comentário atendido pede.
- Presente aparece na tela assim que chega (rosa, planeta do Universo, galáxia, confete; os outros, corações). O agradecimento falado espera ele terminar a frase. O TikTok mostra a animação dele por cima: a combinação só dá para ver numa live real.
- Gorro e luvas do próprio Noel mudam para a cor pedida no comentário e voltam ao normal em 4 min (`uGorro` e `uLuvas` em `noel.js`; ação `cor:gorro:azul`). Na festa a cor é na pessoa, pela câmera.
- Falta de memória derruba o 3D (tela branca; aconteceu em 23/12 às 16:40, com o servidor da festa aberto junto). `live.js` recarrega a página sozinho e volta ao ar, até 4 vezes em 10 minutos. Antes da live, feche o que pesa: festa, NVIDIA Broadcast.
- Música de fundo: cinco faixas tradicionais instrumentais (Kevin MacLeod, CC BY 4.0, em `web/assets/musica`), em ordem sorteada, volume e liga/desliga no painel. Baixa quando ele fala e nunca passa da voz. O crédito é obrigatório: aparece no palco a cada música e deve ir na descrição da live. Pedido de música do público continua fora.
- Lista de presentes: comenta a lista e mostra um que exista em 3D; o que não existe vira caixa com piada. Pergunta sobre o presente e segue o assunto.
- Jeito de falar: a seção SOAR COMO GENTE é lida de `cerebro.py`; melhoria na `main` vale aqui depois do merge. Falas prontas usam "tá", "pra", "tô".
- Modo servidor e tela de TV (`10a561e`, `4032da1`, `c18fb05` da `main`) não vem para cá, por decisão do usuário: a live roda no computador dele. Próximas novidades da `main`: trazer commit por commit (`git cherry-pick`), pulando esses.
- Foto da internet (novidade da `main`) fica desligada na live, por risco de imagem imprópria.
- Filtro: ofensa, link, contato, política e ordem para a IA não entram; duvidosos e sinais de perigo esperam o painel. Toda fala, inclusive da IA, é conferida antes da voz.
- IA: no máximo 1 resposta por minuto, para em 95% da cota; o resto são falas prontas. Falta testar com a IA real: precisa entrar com o ChatGPT pelo painel.
- Risada: feita na voz do Noel; a gravação da festa não permite uso comercial.
- Testes: `testes/testar_live.py` (regras) e `testes/live_navegador.py` (palco invisível, com fotos).
- Leitor do TikTok (TikTokLive 7.0.1, não oficial) instalado em `noel3d/live/.leitor`, versões em `leitor-requisitos.txt`. Ligado pelo quadro "Live do TikTok" do painel: `tiktok.py` abre `leitor.py` em outro processo e reconecta sozinho; conectado, os testes ficam travados. Testado com mensagens montadas pela própria biblioteca (`leitor.py --ensaio`); **nunca testado numa live real**. Falta também: gasto real da IA, uma sessão longa.
## Presentes fora do catálogo: foto recortada na hora (23/12/2026)
- `motor/imagens.py`: busca foto pronta (Wikipédia/Wikimedia; reforço: busca do Bing com filtro estrito), só aceita título com todas as palavras do pedido, recorta com o modelo ISNet local (`~/.rembg`, CPU, cerca de 200 MB). Não usa IA de conversa nem gera imagem.
- Tela: `/foto-presente?q=`; objeto exato em 3D tem preferência; sem foto boa, modelo parecido ou caixa fechada.
- As fotos da lista são preparadas enquanto a pessoa ainda fala. Ficam só na memória.
- Medido: típico 3 a 4 s, pior perto de 10 s. Sem foto: personagem (Homem-Aranha), piscina e raquete de tênis nos testes. O acervo recusa muitos pedidos seguidos (429).
- Antes de site público: tirar o Bing (não é um serviço oficial para programas) e mostrar o crédito das fotos.

## Estudo de publicação (23/12/2026)
- Login do ChatGPT em site hospedado: a OpenAI libera por conta própria só apps locais ou de código aberto; site hospedado exige formulário de interesse (developers.openai.com/siwc/token-sharing-open-source). Planos citados: Go, Plus, Pro, Business.
- Vercel: aceita Python (500 MB) e WebSocket; conexão até 5 min no grátis, 1 vCPU e 2 GB; grátis só para uso não comercial; docs não citam GPU.
- Medido sem placa de vídeo (4 threads, neste notebook): voz pm_santa 1,1 a 1,9 s por frase; Whisper small 3 a 8 s e base com erros: escuta teria de usar o reconhecimento do próprio navegador (não testado).
- Celular: a tela se ajusta em pé (390x844, simulado no computador). Falta: "neste notebook" no texto, legenda atrás dos botões, desempenho, câmera e microfone em aparelho real.
- Antes de publicar: o motor atende uma conversa por vez; separar por visitante, senha em /conversas, LGPD.
