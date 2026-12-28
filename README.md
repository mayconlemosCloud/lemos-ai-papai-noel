<div align="center">

# 🎅 SAC do Papai Noel

**A versão do Papai Noel 3D feita para atender o público de uma live, em pé e ao vivo.**

[← Projeto principal](../../tree/main) · [Abrir o site](https://noelaovivo.vercel.app/)

![Rosa, dança, karaokê e confete na live](docs/imagens/live.jpg)

</div>

O Papai Noel conta causos, lê comentários, reage aos presentes da live e conversa com a Mamãe Noel. Quem apresenta acompanha tudo por um painel e pode cortar uma fala ou bloquear alguém na hora.

*As imagens são capturas dos testes, com público simulado.*

## O que tem aqui

### 🤶 Mamãe Noel
Personagem com corpo e voz próprios. Os dois conversam, dançam de óculos escuros e fazem 16 ceninhas: bolo escondido, ceia, nevasca, apagão, karaokê, robô maluco, guerra de neve e outras.

![Cenas da Mamãe Noel](docs/imagens/mamae-noel.jpg)

### 🤪 Reações e palhaçadas
Ele engorda, derrete, vira duende e cresce. Rosas, corações, confete e planetas aparecem no palco.

![Palhaçadas do Papai Noel](docs/imagens/palhacadas.jpg)

### 🎛️ Painel de quem apresenta
Fila de comentários, itens que esperam aprovação, frases para ele falar, gestos, músicas, consumo da IA e o botão **Calar agora**.

## Como funciona

```mermaid
flowchart LR
    T[Live do TikTok] --> L[Leitor de comentários]
    S[Simulador de público] --> F
    L --> F[Filtro]
    F -->|liberado| Q[Fila e sorteio]
    F -->|duvidoso| D[Painel]
    D -->|aprovado| Q
    Q --> C[IA ou falas prontas]
    C --> G[Conferência da fala]
    G --> V[Voz Kokoro]
    V --> P[Palco 3D em pé]
```

- **Filtro nos dois lados:** o comentário é conferido ao entrar, e toda fala, inclusive da IA, é conferida antes da voz.
- **IA com limite:** consumo controlado, com parada em 95% da cota. O resto usa falas prontas.
- **Recuperação sozinha:** se o 3D cair por falta de memória, a página recarrega e volta, até 4 vezes em 10 minutos.
- **Simulador:** permite testar comentários e presentes sem abrir uma live.

| Arquivo | Função |
|---|---|
| [`noel3d/live/servidor_live.py`](noel3d/live/servidor_live.py) | Servidor da live |
| [`noel3d/live/filtro.py`](noel3d/live/filtro.py) | Filtro de comentários e falas |
| [`noel3d/live/fila.py`](noel3d/live/fila.py) | Fila de atendimento |
| [`noel3d/live/cenas.py`](noel3d/live/cenas.py) | Ceninhas dos dois |
| [`noel3d/live/simulador.py`](noel3d/live/simulador.py) | Público de teste |
| [`noel3d/web/painel.html`](noel3d/web/painel.html) | Painel de controle |

## Rodar

Feito para **Windows** com Python 3.12 e Google Chrome. `NoelTikTok.cmd` abre o palco e o painel. Os modelos de voz e as bibliotecas pesadas não estão no repositório, então clonar não basta para ligar tudo.

```bash
python noel3d/testes/testar_live.py
```

## Avisos

- A leitura dos comentários usa a biblioteca **não oficial** TikTokLive. O TikTok pode mudar ou restringir esse acesso.
- Durante o projeto, o TikTok suspendeu os presentes e escondeu uma live por "engajamento artificial", sem dizer a causa exata. Depois disso, os convites para o público interagir foram retirados.
- Nem todas as ceninhas foram testadas com voz do começo ao fim.

## Créditos

Modelos 3D da Grab3D, animações da Quaternius e cenário da Poly Haven (CC0). Voz Kokoro-82M (Apache 2.0). Músicas de Kevin MacLeod (CC BY 4.0). Lista completa em [`noel3d/CREDITOS.md`](noel3d/CREDITOS.md).

Projeto independente, sem ligação com o TikTok.
