<div align="center">

# 🎅 Papai Noel ao vivo

**Um Papai Noel 3D que ouve, conversa por voz, mostra presentes e leva você para passear de trenó, direto no navegador.**

[Como funciona](#como-funciona) · [Desempenho medido](#desempenho-medido) · [Versão para live](#versão-para-live-do-tiktok)

![Three.js](https://img.shields.io/badge/Three.js-000?logo=threedotjs)
![JavaScript](https://img.shields.io/badge/JavaScript-222?logo=javascript)
![Python](https://img.shields.io/badge/Python_3.12-14354C?logo=python&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper-escuta-b3202a)
![Kokoro](https://img.shields.io/badge/Kokoro--82M-voz-b3202a)
![Vercel](https://img.shields.io/badge/Vercel-000?logo=vercel)

![Tela inicial: Papai Noel está em casa](docs/imagens/capa.jpg)

</div>

Projeto de Natal de 2026. O site ficou no ar durante o Natal e já foi encerrado; aqui ficam o código e as imagens. A pessoa entra na oficina, fala com o Papai Noel pelo microfone e ele responde com voz, movimento de boca, gestos e ações na cena. A imagem da câmera é processada no próprio aparelho.

*As imagens são capturas dos testes do projeto.*

## O que ele faz

### 🎁 Tira presentes da mágica
A pessoa pede e o presente aparece na oficina: são 80 no catálogo, 76 modelos prontos e 4 videogames montados por código. Quando não existe em 3D, o sistema procura uma foto e recorta o objeto.

![Presentes aparecendo na oficina](docs/imagens/presentes.jpg)

<details>
<summary><b>Ver o catálogo completo</b></summary>

![Catálogo com os 80 presentes](Catalogo-de-presentes.png)

</details>

### 🛷 Leva para um passeio de trenó
Ele anota a cidade na agenda, chama as renas, decola do Polo Norte, atravessa o globo e pousa sobre a cidade da pessoa, com imagens de satélite.

![Agenda, embarque, voo, globo e chegada](docs/imagens/passeio.jpg)

### 🔮 Mostra o que dá para fazer
Globos de neve servem de menu, por toque ou por voz: presentes, renas, música, gorro, luvas mágicas, foto e neve. Com a câmera ligada, gorro, barba e luvas acompanham a pessoa.

![Menu de globos de neve](docs/imagens/globos.jpg)

### 📱 Funciona em pé, deitado e na TV
O enquadramento, a câmera e os botões se adaptam à tela.

![Telas no formato de celular](docs/imagens/celular.jpg)

## Versão para live do TikTok

O branch [`tiktok-live`](../../tree/tiktok-live) é uma versão separada, em pé, em que o Papai Noel atende o público de uma live. Tem painel de controle, filtro de comentários, fila e simulador de público.

![Cenas da versão para live](docs/imagens/live.jpg)

Foi lá que a **Mamãe Noel** nasceu, com voz própria e ceninhas a dois. Parte delas já veio para o projeto principal:

![Cenas da Mamãe Noel: bolo, dança, ceia e boneco de neve](docs/imagens/mamae-noel.jpg)

E onde ele faz palhaçadas: engorda, derrete, vira duende, cresce, solta corações e planetas.

![Palhaçadas do Papai Noel](docs/imagens/palhacadas.jpg)

## Como funciona

```mermaid
flowchart LR
    P([Pessoa]) -->|voz| E[Escuta]
    P -->|câmera| V[MediaPipe<br/>no aparelho]
    E --> C{Cérebro}
    C -->|com IA| I[GPT-5.6 Luna]
    C -->|sem IA| R[Roteiro de conversa]
    I --> A[Falas + ações validadas]
    R --> A
    A --> K[Kokoro-82M<br/>voz e movimento da boca]
    A --> T[Palco Three.js]
    K --> T
    V --> T
    T -->|imagem e som| P
```

O mesmo palco 3D foi feito para rodar de dois jeitos:

| | No computador | No site |
|---|---|---|
| **Escuta** | Silero VAD + Whisper small | Reconhecimento de voz do navegador |
| **Conversa** | IA, com roteiro de reserva | Roteiro, sem IA para o público |
| **Voz** | Kokoro na placa de vídeo | Falas gravadas + Kokoro em função da Vercel |
| **Servidor** | Python, aiohttp e WebSocket | Site estático e funções Python |

### Decisões que valem destacar

- **Conversa mesmo sem IA.** O roteiro entende nome, presente, cor, cidade, sim, não e correções. Se a IA falhar ou chegar a 95% da cota, a conversa continua.
- **Ações validadas.** A IA não controla a cena livremente: cada ação passa por um [contrato](noel3d/CONTRATO.md) antes de chegar ao palco.
- **Resposta em pedaços.** A primeira frase vira voz enquanto o resto ainda está sendo escrito.
- **Malhas e vidro leves.** Versões reduzidas dos modelos e um vidro sem redesenho da cena poupam a placa de vídeo.

## Desempenho medido

Do fim da fala da pessoa até a resposta estar pronta para tocar, no notebook de desenvolvimento:

| Etapa | Primeira versão | Depois |
|---|---:|---:|
| Transcrição | 3,6 s | 0,17 a 0,20 s |
| Resposta da IA | 4,94 s | 1,07 a 1,27 s até a 1ª frase |
| Voz | 2,29 s | 0,25 a 0,32 s na 1ª frase |
| **Total** | **12,4 s** | **1,97 a 2,22 s** |

Amostra pequena, com voz sintética: 1 conversa antes (soma das etapas) e 4 depois (ponta a ponta). O método e os limites estão em [`noel3d/motor/LEIA.md`](noel3d/motor/LEIA.md).

## Rodar no computador

A versão completa foi feita para **Windows** com Python 3.12 e Google Chrome. Os modelos de voz e as bibliotecas pesadas não estão no repositório, então clonar não basta para ligar o motor.

```text
Noel3D.cmd               abre o Papai Noel
Noel3D.cmd --simulado    conversa de teste, sem usar IA
```

Os testes da conversa não precisam de IA nem dos modelos:

```bash
python noel3d/testes/testar_roteiro.py
python noel3d/testes/testar_passeio.py
```

## Organização

| Pasta | Conteúdo |
|---|---|
| [`noel3d/web`](noel3d/web) | Palco 3D, câmera, passeio, música e gravação |
| [`noel3d/motor`](noel3d/motor) | Escuta, conversa, voz e regras |
| [`noel3d/testes`](noel3d/testes) | Testes de conversa, áudio e falhas |
| [`publicar`](publicar) | Montagem do site e funções da Vercel |
| [`PROJECT_STATUS.md`](PROJECT_STATUS.md) | Diário de decisões, medições e pendências |

## Limites conhecidos

- Não dá para interromper o Papai Noel enquanto ele fala.
- O site público respondia com o roteiro, sem IA. Ele não está mais no ar.
- Faltam medições em celulares e TVs reais.

## Créditos

Modelos 3D da Grab3D, animações da Quaternius e cenário da Poly Haven (CC0). Voz Kokoro-82M (Apache 2.0), Three.js (MIT) e MediaPipe (Apache 2.0). Músicas de Kevin MacLeod (CC BY 4.0). Mapas da NASA e Sentinel-2 cloudless, da EOX (CC BY 4.0). A risada de Alexander, da Orange Free Sounds, é CC BY-NC 4.0: **só uso não comercial**. Lista completa em [`noel3d/CREDITOS.md`](noel3d/CREDITOS.md).

PlayStation, Xbox, Nintendo Switch, TikTok e as demais marcas pertencem aos seus donos. Este projeto não tem ligação com elas.
