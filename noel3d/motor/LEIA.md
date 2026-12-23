# Motor do Papai Noel 3D

Escuta, conversa e voz. Serve o palco (`../web`) e fala com ele pelo WebSocket do `../CONTRATO.md`. Só aceita conexões de 127.0.0.1.

## Rodar

```
%LocalAppData%\Programs\Python\Python312\python.exe noel3d\motor\servidor.py
```

Depois abra http://127.0.0.1:8790. Opções:

| Opção | Para que serve |
|---|---|
| `--simulado` | Respostas roteirizadas de teste. Sem IA e sem cota. O texto leva `[SIMULADO]`, a mensagem leva `simulado:true` e o estado avisa. |
| `--sem-microfone` | Não abre o microfone nem carrega o Whisper. Use a mensagem `texto`. |
| `--porta N` | Outra porta (os testes usam 8791). |
| `--whisper cpu\|cuda`, `--voz cpu\|cuda` | Força onde cada modelo roda. Sem a opção, tenta a placa de vídeo e cai para a CPU. |

`http://127.0.0.1:8790/saude` mostra modo, cota lida, turnos de IA e as últimas medidas. O console mostra uma linha `[tempo]` por resposta. As linhas de tempo só têm números.

## Arquivos

- `servidor.py`: HTTP, WebSocket, turnos de fala, silêncio, presença, gestos, cache de áudio.
- `escuta.py`: Silero VAD + Faster Whisper small, com fim de fala adaptativo.
- `cerebro.py`: instruções do Noel, esquema da resposta, leitura em streaming e falas fixas.
- `codex.py`: um `codex app-server` persistente para turnos e cota. Usa o login do próprio Codex e não abre arquivos de credencial.
- `voz.py`: Kokoro `pm_santa`, 0.88, `pt-br`, e visemas.
- `acoes.py`: validação das ações do contrato.
- `gerar_cache.py`: rode depois de mudar uma fala fixa em `cerebro.py`.
- `cache/`: falas fixas prontas. `lib/`: cópia do modelo Kokoro com a saída de duração e onnxruntime-gpu (cerca de 1 GB; pode ser apagada, e o motor recria a cópia do modelo e usa a CPU).

## Como funciona

1. Aos 0,42 s de pausa a transcrição começa em paralelo. O turno fecha em 0,61 s (frase completa), 0,80 s (uma ou duas palavras) ou 1,60 s (frase interrompida, como "eu quero um..."). Se a pessoa retoma, o rascunho é descartado.
2. A cota é consultada enquanto a pessoa ainda fala, com cache de 60 s.
3. O Luna devolve `segmentos` com ações, emoção e texto. A primeira frase pronta já vai para a voz; as outras entram em fila.
4. O microfone fecha de antes da primeira fala até 0,35 s depois do último `fala_fim`. Se o palco não confirmar, o motor destrava sozinho após a duração mais 7 s.
5. Se a IA passar de 2,6 s, toca uma fala curta em cache ("Deixa eu pensar...").
6. Silêncio: 13 s, iniciativa da IA; mais 22 s, iniciativa fixa; mais 32 s, despede-se e fica ocioso. Ocioso, só volta com alguém chegando (presença de 0 para 1 ou mais), aceno, ou frase com "Noel", "oi", "olá" e parecidas.
7. A cada 40 turnos, ou após falha, a conversa do Codex é reaberta com os nomes e as 8 últimas trocas.

### Cota
- Vale o maior percentual entre as janelas de 5 horas e semanal. Em 95% a IA para, e o estado diz que são falas fixas.
- Se a consulta falhar, não há percentual inventado: também usa falas fixas e avisa.
- O `config.toml` do usuário pede o nível `priority`, que gasta mais cota. O motor força `default` e recusa a conversa se vier outro.

### Voz na placa de vídeo
Mesmos pesos, voz e velocidade. Na CPU o áudio é idêntico ao da versão anterior, amostra por amostra. Na placa há diferença numérica: mesma duração e 0,40 dB de diferença espectral média em uma frase. Ninguém comparou de ouvido. `--voz cpu` volta ao cálculo idêntico.

## Latência medida (23/12/2026)

Do fim real da voz até a resposta estar pronta para tocar. "Antes" roda as funções da versão anterior (`motor_antes.py`). "Depois" é ponta a ponta com voz sintética e música de fundo (`motor_ponta_a_ponta.py --real --musica`). O notebook tinha outros programas abertos, então os números variam.

| Etapa | Antes | Depois |
|---|---|---|
| Esperar o fim da fala | 0,74 s | 0,61 a 0,64 s |
| Transcrição | 3,6 s (CPU) | 0,17 a 0,20 s, dentro da espera |
| Consulta de cota | 0,87 s | 0 s (feita durante a fala) |
| Inicialização do Codex | junto da resposta | 1,4 s uma vez, ao abrir |
| Resposta da IA | 4,94 s (completa, com inicialização) | 1,07 a 1,27 s até a 1ª frase; 1,3 a 1,7 s completa |
| Síntese | 2,29 s (resposta inteira) | 0,25 a 0,32 s (1ª frase) |
| **Total** | **12,4 s** (soma das etapas) | **1,97 a 2,22 s** (medido) |

"Antes" é 1 turno; "depois" são 4. Três deles rodaram em `priority` (1,97 a 2,05 s) e um em `default`, que é o nível que ficou (2,22 s).

Com a voz ainda na CPU, 7 turnos por texto deram de 1,9 a 6,3 s, com a síntese da 1ª frase entre 0,7 e 3,1 s. Foi o motivo de levar o Kokoro para a placa.

### Whisper, 12 frases sintéticas em português

| Modelo | Mediana | Erro por palavra, limpo / com música | VRAM |
|---|---|---|---|
| small CPU int8 | 2,4 a 2,5 s | 1% / 4% | 0 |
| base CPU int8 + dica | 0,67 s | 6% / 22% | 0 |
| **small CUDA int8_float16 + dica** | **0,2 s** | **1% / 0%** | cerca de 400 MB |
| large-v3-turbo CUDA | 0,52 s | 3% / 4% | cerca de 1,2 GB |

A "dica" (texto inicial do Whisper) usada nesta tabela tinha palavras presentes nas frases, o que favorece os dois modelos com dica. A versão final da dica é outra e foi conferida em `motor_escuta.py`. As DLLs cuBLAS e cuDNN já estavam no Python.

VRAM com Whisper e Kokoro carregados: perto de 1 GB em uso e 3 GB livres, sem o palco aberto.
RAM do motor completo: 1,3 GB em uso e 3,3 GB reservados (sobraram 0,8 GB livres no notebook). Se faltar memória, feche outros programas antes da festa.

## Testes (`../testes`)

| Arquivo | O que confere | Gasta cota |
|---|---|---|
| `motor_simulado.py` | protocolo, ações, pausa, silêncio, presença, despedida, segurança | não |
| `motor_escuta.py` | fim de fala, pausas, música instrumental | não |
| `motor_falhas.py` | cota em 95%, cota sem resposta, IA fora do ar, Codex encerrado | não |
| `motor_voz.py cpu\|cuda --comparar` | áudio contra o original, visemas | não |
| `motor_ponta_a_ponta.py [--real] 0 2 3` | caminho inteiro em tempo real | só com `--real` |
| `motor_luna.py "frase"` | conversa real por texto | sim, 1 por frase |
| `motor_antes.py [--real]` | tempos da versão anterior | só com `--real` |

`motor_frases.py` recria os WAVs sintéticos de `motor_dados/`.

## Não testado

- Microfone real, vozes de crianças de verdade, várias pessoas falando juntas e o som da TV na sala. O "tom infantil" dos testes é voz sintética acelerada.
- Música cantada. O VAD pode tomar canto por fala; há filtro por volume, mas sem medição.
- Placa de vídeo com palco, câmera, Whisper e Kokoro ao mesmo tempo, e se a síntese causa engasgos na imagem.
- Festa longa: a renovação da conversa aos 40 turnos não foi exercitada.
- O modo com IA depois do limite real de 95% (foi simulado no teste).

## Problemas conhecidos

- Não dá para interromper o Noel falando por cima; o microfone fica fechado enquanto ele fala.
- Respostas de "sim" muito baixas ou longe podem ser transcritas errado.
- Na primeira síntese o console mostra um aviso do onnxruntime sobre `ScatterND`. O áudio saiu correto.
- A risada (`voz/riso.wav`) é CC BY-NC: só uso não comercial.
