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

## Modo servidor (23/12/2026, 15:20)
- `python noel3d/motor/servidor.py --servidor --endereco NOME`: cada pessoa tem a sua sessão (cookie), com conversa, login, microfone e registros próprios (`motor/visitas.py`). Sem a opção, continua a versão da festa.
- No navegador da pessoa: microfone (`web/js/microfone.js`), câmera, som, foto e vídeo baixado. Ao sair, a sessão e o login são apagados (5 min de espera).
- Login do ChatGPT por código (`chatgptDeviceCode`, do próprio Codex). Testado até a página da OpenAI, que pede confirmação humana; falta uma pessoa concluir. O uso em site público depende das regras da OpenAI.
- TV: botão no celular gera código de 6 números; a TV abre `/tv`. Voz e imagem na TV, microfone e espelho no celular. Testado com dois navegadores; falta TV real e Chromecast.
- Testado simulando acesso de fora (dois navegadores limpos, nome `noel.teste`): duas conversas ao mesmo tempo, sem mistura. Falha vista: "Ana" virou "Renas" na escuta.
- Sem placa de vídeo, aquecido, neste notebook: escuta small 2,0 a 2,5 s, base 0,65 a 0,8 s (erra mais); voz cerca de 1,25 s. Não precisa de placa para começar. A medição anterior (3 a 8 s) foi feita com o computador ocupado.
- `/conversas` fica fechado no modo servidor. Falta: aviso de privacidade, limite de uso, empacotar para Linux.

## Mais leve, sem piorar (23/12/2026)
- Regra do usuário: otimizar não pode reduzir qualidade; preferir o aparelho da pessoa.
- `--leve`: sem placa de vídeo, mesma voz e mesma escuta (small); o recortador de fotos sai da memória após 2 min sem uso.
- Recusados por medição: escuta base (erra mais), voz int8 (mais lenta, quase o mesmo tamanho), janela de 15 s (sem ganho).
- Dica da escuta com nomes: "Ana" deixou de virar "Renas"; 12 de 14 frases certas contra 11 antes; ruído continua sem gerar texto.
- Reconhecimento de fala do próprio navegador: não deu texto no Chrome/Edge automáticos; falta testar em celular real.
- **Limite medido do `--leve`:** com duas pessoas falando ao mesmo tempo, a escuta levou 6,9 e 7,8 s (notebook também desenhando as duas telas). A segunda frase de cada uma se perdeu porque o Noel ainda respondia. Memória do servidor: 817 MB no pico, sem o Codex conectado. Uma pessoa: 2 a 2,5 s. Conclusão: a escuta precisa ir para o navegador da pessoa (com a atual de reserva) antes de publicar em servidor sem placa.

## Aparelho fraco e entrada sem login (23/12/2026, 16:10)
- Teste do usuário pelo link: 8 qps e 50 s para abrir, no chip AMD embutido (o atalho da festa força a NVIDIA; um site não consegue).
- `palco.js`: 4 níveis de qualidade. Chip embutido e celular começam no nível 1 e não esperam a câmera; o nível muda sozinho conforme a fluidez. As luzes de ponto eram o maior peso (ficam só lareira e renas).
- Medido no mesmo chip AMD: abre em 7 s; 12 a 33 qps nos primeiros ~30 s, com trancos, enquanto a câmera se prepara; depois 50 a 58. NVIDIA continua no nível cheio.
- Site entra direto, sem ChatGPT, com frases prontas. O login por código ficou só em `?conta`, para teste (exige ativar opção de segurança na conta).
- Login oficial em site: a OpenAI só libera para parceiros selecionados; lista de espera em https://openai.com/form/sign-in-with-chatgpt-interest/ (developers.openai.com/siwc/request-client-id).

## Correções do teste do usuário (23/12/2026, 16:25)
- Luva: a cor foi ouvida como "Pause!" e o roteiro pulou para o gorro. Agora pergunta de novo uma vez e depois escolhe vermelho; a escuta usa uma dica de cores quando ele acabou de perguntar a cor (16 de 24 falas certas contra 9).
- Música: "Ok, pode acabar" era ignorado. `acoes.mandou_parar` aceita várias formas de parar, sem IA; botão "Parar a música" no quadro do vídeo.
- TV: a lista do Chrome não aparecia (provável causa: tela cheia e janela modal). Agora sai da tela cheia antes, avisa e não trava no segundo clique; aberta pela lista, a TV começa sozinha. Só testado com uma lista simulada; falta TV real.
- Login: cada visita começa sem conta. Teste em `/?conta`, por código.

## TV só mostra; quem desenha é o aparelho (23/12/2026, 16:55)
- Antes: pela lista do Chrome, uma segunda cópia do 3D rodava no próprio notebook (cerca de 15 qps); pelo código, a TV desenhava tudo.
- Agora: `web/js/tv.js` (`ParaTV`) manda o desenho (30 qps, formato 16:9) e a voz por WebRTC, direto pela rede da casa, sem passar pelo servidor. `web/tela.html` + `web/js/tela.js` só tocam o vídeo e escrevem as legendas.
- A música do YouTube toca na página da TV (o navegador não deixa repassar o som dela); o botão de parar fica no aparelho.
- Se a imagem não chegar, o Papai Noel continua no aparelho. Os dois precisam estar na mesma rede e a tela do aparelho precisa ficar aberta.
- Medidas no diário: `tv_envio` (aparelho) e `tv_imagem` (TV). Testado entre dois navegadores neste computador; falta a TV real.

## Nitidez na TV (23/12/2026)
- Causa no teste do usuário: o aparelho mandava 920x518 para uma TV 4K. Agora manda de 1344x756 a 1920x1080, a 30 qps (`NITIDEZ_TV` em `palco.js`).
- Segundo defeito, intermitente (visto no chip AMD): o compressor trava em ~0,5 Mbps e a imagem vira blocos. Usa H.264 perfil alto e `ParaTV.confereImagem` troca de compressor sozinho, em qualquer aparelho (`tv_troca` no diário).
- Limites: pela lista do Chrome, no máximo 1920x1080 (código do Chromium). Transmitir a própria aba por botão (`cast:0F5096E8`) só é liberado para Google Docs, Meet e YouTube Music.
- 4K de verdade: só pela página da TV (código), com aparelho forte; não feito. Celular e TV reais ainda não medidos.

## Vidro do lustre leve (23/12/2026)
- O vidro usava `transmission`, que faz o three.js desenhar a cena inteira outra vez a cada quadro. Trocado por `vidroLeve()` em `noel3d/web/js/palco-cena.js`: mesma textura, cor e máscara, sem o segundo desenho.
- Medido (1280x720, nível 1): plano aberto de 3,29 para 2,14 milhões de triângulos e de 407 para 272 desenhos; médio de 2,37 para 1,67 milhão. Fotos antes/depois em 6 enquadramentos: só muda um brilho fraco da lâmpada atrás do vidro.
- Celular: ganho ainda não medido.
- Próximos, um por vez: webcam no tamanho exibido, cortes na tela do celular, webcam na TV, sombra com malha leve, malhas mais leves, devolver nitidez.

## Nível de detalhe pelo tamanho na tela (23/12/2026)
- Solução geral para todos os modelos: `noel3d/ferramentas/malhas.mjs` gera `<modelo>.glb.malhas` (versões mais leves da mesma malha, com o erro de cada uma); `web/js/malhas.js` escolhe por quadro a mais leve cuja diferença fica abaixo de um ponto da imagem. Vale também para a sombra. O .glb e a pintura não mudam. Modelo novo: rodar a ferramenta. `?inteiras` desliga, para comparar.
- Medido a 1280x720: sala inteira de 1.162 para 408 mil triângulos, sombra de 974 para 199 mil. Fotos em 7 enquadramentos: semelhança (SSIM) de 0,992 ou mais.
- Tela de celular (384x694 a 2,81) no chip AMD, nível 1, plano aberto: 25,0 -> 21,5 ms com sombra refeita. No celular real ainda não foi medido.
- O que sobra nesse teste (18,9 ms sem refazer a sombra): sem luzes pontuais 13,7; sem cálculo de luz 7,6; sem transparentes 13,7; sem filtro anisotrópico 12,2; só efeitos finais 1,7. Próximo: luz do cenário parado já pronta na pintura, filtro das texturas e transparentes.

## Celular: cortes, webcam, TV e regra de qualidade (23/12/2026, noite)
- Webcam segue o formato real da câmera (em pé, deitada, quadrada), maior no celular, desenhada só no tamanho exibido; a foto continua em 1600. Conferido com câmera simulada; falta o celular real.
- TV: a webcam vai dentro da imagem enviada (`webcamNaTv` em `palco.js`). Painel da TV no celular explica como espelhar a tela; o Chrome do Android não oferece lista de TVs a sites comuns. Falta TV real.
- **Correção de medida anterior:** as luzes pontuais NÃO são o maior peso. Medindo com liga/desliga alternado, tirá-las por completo rende no máximo 0,4 ms. `luzes.js` não deu ganho e foi apagado. O custo do desenho está espalhado (tudo cinza 14,4 -> 6,2 ms), sem um vilão único. Não vale assar luz.
- Registro do celular real (Mali-G68): na nitidez mínima (48%) continuou em 20 a 22 qps com a câmera ligada; os modelos de rosto e mãos levaram 14 a 31 s para carregar e 120 a 300 ms por análise. Baixar a nitidez não resolvia.
- `vigia()`: cada troca de nível virou teste. Baixar só fica se acelerar 12% ou mais; senão a nitidez volta. Aparelho fraco fica em 30 qps firmes antes de perder nitidez. Diário: `nivel_prova`, `trinta`.

## Celular: lista de TVs, gravar e botões (23/12/2026, 18h)
- Lista de TVs com um toque no Chrome do Android: peça oficial do Google (`cast_sender.js`) + receptor público gratuito DashCast (84912283, de terceiros), que abre `/tv?c=CODIGO#cast` na TV; daí em diante é o WebRTC de sempre. Só TV com Google Cast/Chromecast. Testado com peça simulada; falta TV real. Reserva: espelhar a tela ou código. Receptor próprio custaria US$ 5 (só com aval).
- Gravar no celular: o Chrome do Android não grava a tela e o botão ficava escondido; agora grava o próprio desenho com a webcam dentro (sem legendas nem som do YouTube).
- Botões centralizados no celular e acima da barra do navegador (`--sobra`); diário `enquadre`.
- Reconhecimento em aparelho fraco: começa no processador, carrega um por vez, mãos por último, só trabalha quando precisa. `?visao=gpu|cpu` compara. Ganho no celular real ainda não medido.

## Conversa sem IA, login e publicação (23/12/2026, 18h20)
- Pelo link não há IA (ninguém entra com conta): as respostas são do `Roteiro` em `cerebro.py`, não do prompt. Corrigido com as conversas reais do dia: "não, eu quero...", cor mal ouvida (`cor_ouvida`), hesitação, frase que não é presente, nome da rena, pedidos diretos (neve, barba, chifres, nariz, tirar, sentar, árvore, lareira, piada, estilo de música). `testes/testar_roteiro.py` cobre tudo. Prompt da IA ganhou 3 regras iguais; ainda não testado com IA real.
- Login: botão "Entrar com o ChatGPT" de volta (`#com-conta`), opcional, por código. Documentação oficial conferida hoje: login de um clique só volta para `127.0.0.1` (mesmo computador) ou para site aprovado (formulário da OpenAI). Falta concluir um login real por esse botão.
- Publicação: `vercel.json` + `publicar/montar.mjs` (site estático; pedidos repassados ao motor; conversa por passe de uso único, `/bilhete`). GitHub Actions confere código e conversas; a Vercel ligada ao repositório publica no mesmo commit (evita o limite de 100 MB do envio por linha de comando). Motor precisa de `NOEL_SITE=<dominio da Vercel>` e a Vercel de `MOTOR=<endereço do motor>`. Testado imitando a Vercel; falta criar repositório e projeto.
- TV pelo notebook: agora também pelo receptor direto; antes o Chrome comprimia de novo (16 a 20 qps, 1342 de largura). Falta TV real.

## Passeio de trenó, login de um clique e peso (23/12/2026, 18h30)
- Protótipo em `/passeio.html` (`web/js/passeio.js`): agenda, embarque, voo, globo e descida até a cidade ou bairro. Ainda NÃO entra na conversa do Papai Noel; espera aprovação. Falas gravadas com a mesma voz (`assets/passeio`).
- Mapas grátis: NASA Blue Marble (globo), Sentinel-2 cloudless 2016 (CC BY 4.0, crédito na tela), busca de bairro no Photon/OpenStreetMap (recebe só o texto digitado); cidades vêm de lista local (IBGE). A imagem chega até o bairro, não até o telhado.
- Peso, 1280x720: placa NVIDIA, passeio 829 a 1950 qps contra 97 da oficina. Cópias de renas e pinheiros agora usam a malha leve.
- Oficina no celular simulado: 121 pinturas ocupam 723 MB de memória. Próximo passo: KTX2 (precisa baixar o KTX-Software da Khronos, 6,4 MB, com aval).
- Login por código removido da tela. Login de um clique só em `http://127.0.0.1:8900` (a OpenAI devolve para o próprio computador). Testado até a página da OpenAI; falta concluir com a conta do usuário.

## Login ao entrar (23/12/2026, 18h36)
- Sem botão separado: "Entrar na oficina" abre sempre a janela, confere a conta e, se o login se perdeu, pede de novo.
- Em `http://127.0.0.1:8900` a visita usa o login guardado em `noel3d/.conta`; ele nunca é apagado nem desconectado no fim da visita. Quem vem pelo link não alcança essa conta (testado). IA respondeu em 1,3 s, plano Plus.
- Pelo link o login ainda não se completa; a pessoa pode entrar sem a IA.
- Passeio de trenó por voz: entendimento do lugar pronto (`motor/passeio.py`, `testes/testar_passeio.py`), desligado até o voo entrar no palco (`NOEL_PASSEIO=1` liga). Falta também: webcam ligada e botão de gravar na tela inicial.

## Passeio de trenó na conversa (23/12/2026, 19h05)
- Ligado, todo por voz: a IA sugere (nas renas ou depois de 3 respostas) ou a pessoa pede; ele pergunta "onde você mora?", voa (~65 s) e volta para o lado das renas. Sem IA, o convite vem logo depois das renas. Protótipo digitado removido.
- Mesma lente da oficina; nome, km e crédito dos mapas ficam dentro da imagem (TV e gravação). Pausar congela o voo; Início encerra.
- Renas, trenó, casinha e pinheiro agora são um só na memória.
- Webcam liga na janela de entrada (desliga se a pessoa desistir) e o botão de gravar aparece na tela inicial.
- Testado: voo completo pelo link; IA real sugerindo e decolando; celular simulado; AMD 1280x720: 68 a 268 qps. Falta: microfone real, celular real e TV real.

## Gravação e GitHub (23/12/2026, 19h35)
- Vídeo parava em ~5 s: o navegador deixava a duração em zero (corrigido em `web/js/mp4.js`, sem recodificar) e, ao entrar em tela cheia, a imagem mudava de tamanho e perdia a parte de baixo (corrigido em `gravador.js`, quadro fixo). Testado numa página leve; falta gravar uma sessão inteira. No modo festa (porta 8790) o índice ainda não é refeito.
- Repositório privado: https://github.com/mayconlemosCloud/lemos-ai-papai-noel (só a `main`).

## Site sem o motor (23/12/2026, noite)
- `publicar/montar.mjs` sem `MOTOR`: monta a vitrine (oficina 3D e "Em breve"), sem tentar conversar. Com `MOTOR`, monta o site completo, como antes. Vitrine testada no computador, sem erros.
- Login com ChatGPT pelo link: depende do formulário da OpenAI, a enviar depois que o site tiver endereço.

## Hospedagem decidida: tudo na Vercel grátis (24/12/2026)
- Regra do usuário: nenhum centavo e nenhum cartão. Página, voz e login na Vercel; escuta no navegador da pessoa; IA pelo ChatGPT de cada um (depende da aprovação da OpenAI, pedido não enviado).
- Voz já roda lá: `publicar/voz` é um projeto separado na Vercel (`noel-teste-voz.vercel.app`, São Paulo). `/api/falar?t=` devolve WAV com o mesmo `motor/voz.py`. Ainda sem os movimentos da boca.
- O modelo é baixado e conferido na montagem. O pacote tem 456 MB e só passa com `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` (opção em testes da Vercel).
- Medido: 1,3 a 3,6 s por frase; 5,4 s na primeira; 0,09 s em frase repetida (fica guardada). Duas pessoas ao mesmo tempo: 3,2 e 6,1 s (a segunda esperou). Som 99,7% a 99,9% igual ao do notebook.
- Grátis: 4 h de processamento por mês, cerca de 5 mil frases novas (estimativa). Passou, a conta inteira pausa, inclusive o site.
- Falta: usuário aprovar a voz no celular; testar a escuta em Android e iPhone; levar `Roteiro` para JavaScript; proteger `/api/falar` contra abuso antes de divulgar.

## Conversa completa sem servidor (24/12/2026)
- No ar para teste: https://noelaovivo.vercel.app (ainda sem IA; projeto `noel-teste-voz` na Vercel). `escuta.html` e `voz.html` são os testes separados. O site principal continua "Em breve".
- `noel3d/web/js/motor-local.js`: faz o papel do servidor dentro do navegador, com as mesmas mensagens do CONTRATO. Só liga com `data-local` na página, que `publicar/voz/preparar.py` coloca; a versão da festa não muda.
- `publicar/voz/api/conversa.py`: usa os mesmos `cerebro.py`, `acoes.py` e `passeio.py` da festa. Não guarda nada: a memória da visita vai e volta com o navegador e acaba ao fechar a página. `api/musica.py`: busca no YouTube. `api/falar.py` agora manda também os movimentos da boca.
- As 152 falas fixas já gravadas saem prontas, sem gastar processamento. Só frases com nome, presente ou cidade são criadas na hora.
- Escuta do navegador testada pelo usuário no Chrome do computador: 3 de 3. O resto foi testado com escuta simulada: conversa, presente, música (tocar e parar por voz) e decolagem do trenó.
- Falta: Android e iPhone reais; foto de presente sem modelo 3D (aqui cai no plano B); frase nova demora de 2 a 7 s; proteger `/api/falar` antes de divulgar; IA (depende da OpenAI).
- Botão da TV no link: abre a lista de TVs (Google Cast, como na festa) e a pessoa escolhe, sem código. `apresenta.js` usa o PeerJS (serviço público e grátis) só para apresentar a TV ao aparelho; imagem e voz vão direto de um ao outro. iPhone não tem a lista: mostra como espelhar. Testado com TV simulada no mesmo computador; falta uma TV real.

## Acompanhamento e música de fundo do link (24/12/2026)
- Google Analytics "Noel ao vivo" (conta do dono, gratuito), código `G-N0EVR128WE`. Só liga na publicação de produção da Vercel (`data-medir`, posto por `publicar/voz/preparar.py`); a festa no computador não mede nada.
- `noel3d/web/js/medir.js` traduz os eventos de `reg()` por uma lista permitida. Nunca mandar fala, nome, cidade dita nem texto de busca. Indicadores do Google e coleta automática extra: desligados. Aviso em `/privacidade.html`.
- Para saber de onde veio a visita, divulgar com `?utm_source=whatsapp` (ou instagram, tiktok) no fim do link.
- `noel3d/web/js/trilha.js`: cinco músicas de Kevin MacLeod (CC BY 4.0, crédito obrigatório na tela), copiadas da live. Só no link. Baixa quando ele fala e some enquanto toca vídeo do YouTube.

## Roda da família (24/12/2026, só no link)
- `noel3d/motor/roda.py` (regras) + `noel3d/web/js/roda.js` (painel). Junta os nomes, chama um por um, mostra o presente de cada um e termina com a foto. Começa pelo botão, pela voz ("roda da família") ou por convite dele, quando a câmera vê duas pessoas ou mais.
- Não reconhece vozes: a próxima fala vale para quem foi chamado. Os nomes ficam só na página; ao Google Analytics vai apenas a quantidade de pessoas.
- Pedido de "Entrar com ChatGPT" para o site enviado à OpenAI em 24/12/2026, com o ok do dono. Aguardando contato por e-mail.

## IA do dono no link (24/12/2026)
- `IA do Noel.cmd` abre `noel3d/ponte.py`: este computador responde com o ChatGPT do dono (login da festa, `.conta`), por um link temporário do Cloudflare. 3D e voz seguem na Vercel.
- Só para o dono: link pessoal `#ia=endereço~senha`, novo a cada vez, até 3 aparelhos. O site público segue com falas prontas. Não abrir para o público: a conta do ChatGPT é pessoal.
- `web/js/ponte.js` guarda o link só na aba e volta às falas prontas se o computador não responder. `Visita.ia` em `api/conversa.py` é o encaixe.
- O `cloudflared.exe` fica em `noel3d/ferramentas/`, fora do git.

## Teatrinho com a Mamãe Noel (25/12/2026)
- "Chama a Mamãe Noel" (voz, ou botão no link): ela entra andando, faz uma ceninha com ele e ele pergunta "Quer ver outra da gente?". Qualquer outro assunto e ela vai embora. Sem IA. Vale na festa e no link.
- `noel3d/motor/teatro.py` reconhece o pedido; `teatro_cenas.py` tem os roteiros. Só entra no ar a cena que está em `PRONTAS`. No palco: `web/js/dupla.js` (ela), `cenas.js` (objetos, luz, câmera), `graca.js` (palhaçadas), baixados só quando alguém pede.
- Fala dela começa com "Mamãe: " e usa a voz 3 (74% pf_dora, 26% pm_santa), em `motor/voz.py`. No site a mistura vai pronta em `publicar/voz/santa.npz` ("mamae").
- Texto novo ou mudado: rodar `noel3d/ferramentas/gravar_teatro.py`, que grava em FLAC no `motor/cache`. `testes/testar_teatro.py` acusa fala sem gravação.
- Veio da versão da live (branch `tiktok-live`), que continua separada.
