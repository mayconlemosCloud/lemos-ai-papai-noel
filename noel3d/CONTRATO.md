# Contrato entre as partes (noel3d)

Palco: página Three.js servida em http://127.0.0.1:8790 (pasta web/), aberta em janela de app do navegador.
Motor: Python 3.12, motor/servidor.py. Serve web/ por HTTP e WebSocket em /ws. Só escuta em 127.0.0.1.

## Donos dos arquivos
- motor/**            agente de IA e áudio
- web/js/camera.js, web/js/ar.js, web/vendor/mediapipe/**   agente de câmera/RA
- web/index.html, web/js/palco*.js, web/js/noel*.js, web/assets/**   coordenador (3D)

## Motor -> palco (JSON, campo "tipo")
- estado {valor: ocioso|carregando|ouvindo|pensando|falando|pausado|erro, texto?}
- ouvido {texto}
- fala   {id, texto, audio: "/audio/<id>.wav", dur, visemas:[[t, "A|E|I|O|U|M|F|L|S|sil", peso]], emocao: neutro|alegre|riso|surpreso|curioso|carinhoso, acoes:[...]}
- nivel  {valor 0..1}   microfone

O PALCO toca o áudio (WebAudio) e devolve fala_fim. Assim a boca segue o relógio do áudio.

## Acoes (validadas no motor e de novo no palco)
- {nome:"ir", lugar:"poltrona|centro|renas|arvore|bancada|lareira"}
- {nome:"gesto", qual:"acenar|apontar|comemorar|pensar|rir|dancar|chamar|concordar"}
- {nome:"presente", item:"<palavra-chave curta>", rotulo:"texto livre curto"}
- {nome:"vestir", peca:"gorro|luvas|chifres|nariz|barba|nenhuma", cor?:"vermelho|verde"}
- {nome:"espelho", ligado:true|false}
- {nome:"neve", ligado:true|false}
- {nome:"foto"}
- {nome:"mamae", vem?:true, sai?:true, prepara?:true}   ela entra (toda fala do teatrinho leva vem), sai depois da fala, ou só é baixada
- {nome:"cena", faz:"comeca|poe|leva|vai|corpo|camera|pausa|respiro|fim|...", ...}   roteiro das ceninhas, só do motor (teatro_cenas.py)
Fala da Mamãe Noel: a mensagem fala vem com quem:"mamae".

## Palco -> motor
- iniciar {}, pausar {}, reiniciar {}
- fala_inicio {id}, fala_fim {id}
- presenca {pessoas:n}
- gesto_convidado {qual:"maos_para_cima|acenou|joinha"}
- cena_viva {}       a cada 3 s enquanto ela chega ou a ceninha anda; mamae_falhou {}
- texto {texto}     entrada simulada para testes, equivale a fala transcrita

## camera.js / ar.js (módulos ES)
export class Espelho { constructor({video, canvas, aoEvento}); async ligar(); desligar(); vestir(peca, cor); async foto() -> Blob }
aoEvento recebe as mensagens presenca e gesto_convidado acima.
