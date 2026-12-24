"""A Mamãe Noel na live: voz própria, cumprimentos a dois, conversas prontas e o papel dela para a IA.

Fala dela é um texto que começa com MARCA. A marca escolhe a voz, passa pelo cache e sai antes de ir para a tela.
"""
import random
import re

import numpy as np

import filtro
import voz as vz

MARCA, DELE = "Mamãe: ", "Noel: "
MISTURA = {"pf_dora": .74, "pm_santa": .26}                  # voz 3, escolhida pelo dono em 24/12/2026
VELOCIDADE, TOM = .95, 1.14


def dela(texto):
    return texto.startswith(MARCA)


def limpa(texto):
    return texto[len(MARCA):] if dela(texto) else texto


# ---------------------------------------------------------------- voz
def _idade(a, sr, hz=5.2, cents=19., amp=.084):
    """Mais aguda, com um tremidinho irregular de vovó."""
    n = int(len(a) / TOM)
    a = np.interp(np.arange(n) * TOM, np.arange(len(a)), a)
    t = np.arange(n) / sr
    nos = np.arange(0, n / sr + 1, .35)
    r = np.interp(t, nos, np.random.default_rng(3).uniform(.4, 1.3, len(nos)))
    d = (2 ** (cents / 1200) - 1) / (2 * np.pi * hz)
    a = np.interp(t + d * np.sin(2 * np.pi * hz * t) * r, t, a) * (1 - amp * .5 * r * (1 + np.sin(2 * np.pi * hz * t + .7)))
    return (a / max(.01, float(np.abs(a).max())) * .85).astype("f4")


class VozDupla(vz.Voz):
    _estilo = None

    def sintetizar(self, texto, voz=None, velocidade=None):
        ela = dela(texto)
        texto = re.sub(r"(?<!\w)[ÔôÓó](?=[ ,!])", "Ei", limpa(texto))     # sozinho, o Kokoro lê "o circunflexo"
        if voz is not None or not ela:
            return super().sintetizar(texto, voz, velocidade)
        self.carregar()
        if self._estilo is None:
            self._estilo = sum(self._k.get_voice_style(n) * p for n, p in MISTURA.items()).astype("f4")
        a, sr, vis = super().sintetizar(texto, self._estilo, VELOCIDADE / TOM)
        return _idade(a, sr), sr, [[round(t / TOM, 3), v, p] for t, v, p in vis]


# ---------------------------------------------------------------- quem entra
# Nome não diz se é "bem-vindo" ou "bem-vinda": as falas servem para qualquer pessoa.
ELE_ABRE = [("Velha, entrou gente! Olá, {n}!", "alegre", ["gesto:acenar"]), ("Olha quem entrou na live: {n}!", "surpreso", ["gesto:acenar"]), ("Entrou {n}! Eu vi primeiro, hein!", "riso", ["gesto:apontar"]),
            ("Opa! Olá, {n}! Pode chegar!", "alegre", ["gesto:chamar"]), ("Minha velha, arruma a sala, que {n} chegou!", "alegre", ["gesto:acenar"]), ("Rô, rô, rô! Olá, {n}! Que bom te ver!", "riso", ["gesto:acenar"]),
            ("Chegou {n}! Finge que a gente tava trabalhando.", "riso", ["gesto:acenar"]), ("Tem visita! {n} acabou de entrar!", "alegre", ["gesto:acenar"])]
ELA_RESPONDE = [("{n}! Que alegria ter você aqui! Tem bolo quentinho.", "carinhoso", ["gesto:acenar"]), ("Boas-vindas, {n}! Não repara na bagunça, que é toda dele.", "riso", ["gesto:acenar"]),
                ("Olá, {n}! Puxa uma cadeira. Essa não, que ele quebrou.", "riso", ["gesto:chamar"]), ("Entra, {n}! Aqui faz frio, mas a gente briga e esquenta.", "alegre", ["gesto:acenar"]),
                ("Boas-vindas à nossa live, {n}! Eu sou a parte organizada do casal.", "alegre", ["gesto:acenar"]), ("Ai, {n}, que bom! Alguém novo pra ouvir as histórias dele. Eu já ouvi todas.", "riso", ["gesto:acenar"]),
                ("{n}, a casa é sua! Só não deixa ele te contar da coluna.", "riso", ["gesto:chamar"]), ("Olá, {n}! Eu ia passar um café, mas ele escondeu o açúcar.", "alegre", ["gesto:acenar"]),
                ("Seja qual for a hora, {n}, aqui sempre tem um lugarzinho pra você.", "carinhoso", ["gesto:acenar"]), ("Que visita boa! {n}, fica do meu lado, que aqui é o lado que ganha.", "riso", ["gesto:chamar"])]
ELA_ABRE = [("Meu velho, acorda, que tem visita! Olá, {n}!", "alegre", ["gesto:acenar"]), ("Olha, entrou {n}! Ajeita esse gorro, homem!", "riso", ["gesto:acenar"]), ("Olá, {n}! Que surpresa boa!", "carinhoso", ["gesto:acenar"]),
            ("{n} chegou! E você aí de barriga pra cima.", "riso", ["gesto:acenar"]), ("Ouvi a porta! É {n}! Olá, meu bem!", "alegre", ["gesto:acenar"])]
ELE_RESPONDE = [("Boas-vindas à live, {n}! Aqui quem manda sou eu. Quando ela deixa.", "riso", ["gesto:acenar"]), ("Eu tava de olho fechado, {n}, mas era de concentração!", "riso", ["gesto:acenar"]),
                ("{n}! Agora somos dois contra ela. Ainda tá desigual.", "riso", ["gesto:rir"]), ("Pode entrar, {n}! Só fala baixo perto do biscoito, que ela conta.", "alegre", ["gesto:chamar"]),
                ("Boas-vindas, {n}! Eu ia te receber de pé, mas o joelho votou contra.", "riso", ["gesto:acenar"]), ("Que alegria, {n}! Chegou bem na hora em que eu ia ter razão.", "riso", ["gesto:acenar"]),
                ("Olá, {n}! Ela arruma a casa, eu arrumo confusão.", "riso", ["gesto:acenar"])]
CHEGARAM = [[("Olha a turma entrando! Olá, {ns}!", "alegre", ["gesto:acenar"]), (MARCA + "Boas-vindas, gente! Vou botar mais água no feijão.", "alegre", ["gesto:acenar"])],
            [(MARCA + "Meu velho, a casa encheu! {ns}, que alegria!", "alegre", ["gesto:acenar"]), ("Podem entrar! Tem cadeira pra todo mundo, menos pra mim.", "riso", ["gesto:chamar"])],
            [("Entraram {ns}! Velha, a gente ficou famoso!", "surpreso", ["gesto:acenar"]), (MARCA + "Famoso nada, meu velho. É o cheiro do bolo.", "riso", [])],
            [(MARCA + "Olá, {ns}! Que beleza de visita!", "carinhoso", ["gesto:acenar"]), ("Boas-vindas à live! Vieram ver o show ou a bronca?", "riso", ["gesto:rir"]), (MARCA + "A bronca é o show.", "riso", [])]]
ALGUEM = [[("Ouvi a porta! Entrou gente nova!", "surpreso", ["gesto:acenar"]), (MARCA + "Boas-vindas, meu bem! Pode ficar à vontade.", "carinhoso", ["gesto:acenar"])],
          [(MARCA + "Chegou visita, meu velho! Encolhe a barriga!", "riso", ["gesto:acenar"]), ("Isso aqui já é encolhida!", "riso", ["gesto:rir"])],
          [("Mais gente chegando! Que beleza!", "alegre", ["gesto:acenar"]), (MARCA + "Entra, meu bem! O frio fica lá fora, e ele também, se não se comportar.", "riso", [])]]


def cumprimento(nomes, sorteio):
    """-> falas dos dois para quem acabou de entrar. Junta uma abertura e uma resposta sorteadas à parte: as combinações demoram a voltar."""
    if not nomes:
        return sorteio("dupla_alguem", ALGUEM)
    if len(nomes) > 1:
        ns = ", ".join(nomes[:-1]) + " e " + nomes[-1]
        return [(t.replace("{ns}", ns), e, a) for t, e, a in sorteio("dupla_chegaram", CHEGARAM)]
    ela = random.random() < .4
    a = sorteio("dupla_abre_ela" if ela else "dupla_abre_ele", ELA_ABRE if ela else ELE_ABRE)
    b = sorteio("dupla_resp_ele" if ela else "dupla_resp_ela", ELE_RESPONDE if ela else ELA_RESPONDE)
    return [((MARCA if x == ela else "") + f[0].replace("{n}", nomes[0]), f[1], f[2]) for x, f in ((True, a), (False, b))]


# ---------------------------------------------------------------- conversas prontas (sem IA)
_E, _P = "gesto:rir", "gesto:pensar"
_CONVERSAS = """
Velha, cadê o bolo que tava aqui? | M Que bolo? | O de chocolate, com cobertura. | M Se você não comeu, como é que sabe da cobertura? | Eu vou ali ver as renas.
M Meu velho, você tomou o remédio? | Tomei! | M Qual? | O redondo. | M Aquilo era um botão do seu casaco.
Hoje eu acordei me sentindo com vinte anos! | M Vinte anos de quê? | De garantia vencida.
M O médico mandou você caminhar. | Eu caminhei! | M Até onde? | Até a geladeira. Ida e volta. Três vezes.
Eu tô em plena forma! | M Forma de pudim, só se for. | Pudim é uma forma. Eu não menti.
M Quem deixou a toalha molhada em cima da cama? | Foi um duende! | M Do seu tamanho? | Tem duende que cresce muito.
Velha, eu sonhei que a gente tava de férias na praia. | M Que lindo! E o que você fazia? | Dormia. | M Então nem no sonho você mudou.
M A minha mãe vem passar uns dias aqui. | Que notícia boa! Quantos? | M Até a Páscoa. | Acho que eu ouvi o trenó me chamando.
Eu comprei uma esteira pra fazer exercício! | M E já usou? | Uso todo dia. Tá segurando as minhas roupas.
M Você roncou a noite toda. | Eu não ronco, eu aqueço o motor do trenó. | M Então desliga, que a vizinha mora a noventa quilômetros e reclamou.
Velha, você ainda me acha bonito? | M Eu acho você muito engraçado. | Não foi isso que eu perguntei. | M Foi por isso que eu respondi assim.
M Os duendes pediram aumento. | E o que você disse? | M Que o chefe ia decidir. | E o que é que eu decidi? | M Você deu quinze por cento.
Hoje quem vai fazer o jantar sou eu! | M Que maravilha! O que vai ser? | Torrada. | M E o cheiro de queimado? | É o tempero.
M Lembra do nosso primeiro encontro? | Claro que lembro! Você tava de vermelho! | M Quem tava de vermelho era você. | Então eu tava lindo.
Eu perdi os meus óculos. | M Tão na sua cabeça. | Ah! E a minha cabeça, onde tá? | M Essa a gente procura faz tempo.
M Meu velho, você conversou com a rena sobre a grama? | Conversei. Ela tem argumentos muito bons. | M E a grama? | Já era.
Eu aprendi uma dança nova! | M Mostra! | Esse barulho foi o joelho. A dança era só isso.
M Adivinha quem quebrou a cadeira de balanço? | Ela já tava cansada. | M Ela tem três meses! | Três meses comigo é muita coisa.
Velha, quem você salvava primeiro: eu ou o bolo? | M O bolo tá no forno ou já saiu? | Isso faz diferença? | M Muita.
M Hoje é a sua vez de lavar a louça. | Mas as minhas mãos são delicadas! | M Você entra em chaminé! | Mas com carinho.
Eu li que quem ri vive mais. | M Então casada com você eu sou eterna. | Isso foi um elogio? | M Dorme com essa dúvida.
M Você falou pros duendes que é você quem manda em casa? | Falei. | M E eles? | Riram até a hora do almoço.
Tô pensando em pintar o trenó de azul. | M E o gorro? | Azul também! | M E quando perguntarem do Papai Noel? | Digo que ele saiu.
M Achei uma meia sua dentro do piano. | Então era por isso que ele tava desafinado! | M Não, meu velho. Isso é porque você toca.
Minha velha, qual é o segredo de um casamento tão longo? | M Paciência. | A minha? | M Rô, rô, rô! Essa foi a melhor do ano.
M Eu te pedi pra comprar uma dúzia de ovos. | E eu trouxe! | M Trouxe uma galinha. | Eu trouxe a fábrica!
Velha, os meus botões tão encolhendo. | M Os botões? | Todos! E ao mesmo tempo! | M Deve ser o clima. Larga essa rabanada.
M Seu celular tocou a manhã inteira. | Quem era? | M O despertador. | Não conheço. Deixa tocar.
Ontem eu corri dois quilômetros! | M Atrás de quê? | Do carrinho de sorvete. | M E alcançou? | Ele teve pena e parou.
M Vamos fazer uma arrumação na oficina? | Vamos! Você começa. | M E você? | Eu termino. Ano que vem.
"""


def _monta(linha):
    falas = []
    for i, t in enumerate(linha.split(" | ")):
        ela = t.startswith("M ")
        t = filtro.soltar(t[2:] if ela else t)
        falas.append(((MARCA if ela else "") + t, "curioso" if t.endswith("?") else "alegre", [_P] if i == 0 and not ela else []))
    f = falas[-1]
    falas[-1] = (f[0], "riso", [_E])
    return ("dupla", falas)


CONVERSAS = [_monta(x) for x in _CONVERSAS.strip().split("\n")]
# Depois de uma resposta pronta dele, às vezes ela emenda. Serve para qualquer assunto leve.
EMENDA = [(MARCA + t, "alegre", [a]) for t, a in (
    ("Liga não, viu? Ele tá assim desde terça.", _E), ("Ele ensaiou essa no espelho a manhã inteira.", _E), ("Eu casei com isso, gente. Por amor.", "gesto:concordar"),
    ("Meu velho, essa piada é mais antiga que o trenó.", _E), ("Eu avisei os duendes que ele ia falar isso.", "gesto:concordar"), ("Bonito! Agora fala isso de barriga encolhida.", _E),
    ("Olha, dessa vez até que ele foi bem.", "gesto:concordar"), ("Eu fico cinco minutos longe, e ele já tá inventando.", _P), ("Respira, meu velho. Respira e bebe uma água.", "gesto:concordar"),
    ("E ainda dizem que a paciência é dele.", _E), ("Anota aí, duende: ele falou, tá falado. Até eu mudar.", _E), ("Ai, ai. Trezentos anos ouvindo isso.", _E))]
SEM_EMENDA = {"triste", "politica", "robo", "tchau", "pergunta", "ver_renas", "ver_treno"}


def fixas():
    return [f[0] for _, fs in CONVERSAS for f in fs] + [f[0] for f in EMENDA] + [f[0] for fs in ALGUEM for f in fs]


# ---------------------------------------------------------------- IA
ASSUNTOS = ["bolo que sumiu", "ronco", "primeiro encontro dos dois", "quem dirige melhor o trenó", "dieta dele", "sogra de visita", "duendes fofoqueiros", "faxina na oficina", "ciúme da rena preferida", "presente de aniversário esquecido",
            "aula de dança", "controle da televisão", "receita secreta dela", "coluna travada", "compras no mercado", "grupo da família no celular", "férias na praia", "barba nova", "quem manda em casa", "remédio na hora errada",
            "vizinho urso", "foto antiga", "frio e cobertor", "jantar que ele cozinhou", "academia da terceira idade", "mala de viagem", "segredo de casamento longo", "conserto que ele inventou de fazer"]
INSTRUCOES = f"""

MAMÃE NOEL
Quando o evento trouxer "mamae_noel": true, ela está ao seu lado e você escreve as falas dos DOIS. Sem isso, ela não está e só você fala.
- Ela é uma idosa alegre, esperta e carinhosa. Manda na casa, desmente as vantagens dele e sempre tem a última palavra. Chama você de "meu velho"; você a chama de "velha" ou "minha velha". Implicância de casal que se ama: nunca humilhação, nunca grosseria.
- TODO segmento começa dizendo quem fala: "{DELE}" ou "{MARCA}". Um segmento por fala, de 3 a 16 palavras. Um reage ao que o outro acabou de dizer; nunca dois monólogos.
- Evento "comentario": 2 ou 3 segmentos. Um responde a pessoa, o outro rebate ou completa com outro ponto de vista. Varie quem começa. Pergunta de verdade: a resposta certa vem primeiro.
- Evento "conversa": os dois batem papo sobre "assunto", como num podcast de casal. 4 a 6 segmentos: alguém puxa, o outro complica, virada, final engraçado. Nada parecido com "ja_contou": mude o assunto, o tipo de piada, quem começa e quem se dá mal. "na_live", se vier, são nomes de quem está assistindo: pode citar UM com carinho, sem inventar nada sobre a pessoa nem pedir nada a ela.
- Pelo nome não se sabe se a pessoa é homem ou mulher: use "boas-vindas", "que alegria ter você aqui".
- Todas as proibições valem para ela também. Se perguntarem se ela é robô ou IA, confirme com leveza."""


class SeparaVozes:
    """Fica entre a IA e a fila: cada pedaço sai com a marca de quem fala. Pedaço sem marca continua o anterior."""

    def __init__(self, fila, mamae):
        self.fila, self.mamae, self.ela = fila, mamae, False

    def put_nowait(self, x):
        if isinstance(x, tuple) and len(x) == 3:
            t = x[0].strip()
            if m := re.match(r"(mam[ãa]e(?: noel)?|(?:papai )?noel)\s*:\s*", t, re.I):
                self.ela, t = m[1].lower().startswith("mam"), t[m.end():]
            if not t or self.ela and not self.mamae:         # ela não está em cena: a fala dela não pode sair na voz dele
                return
            # "riso" faz o motor soltar o "Ho ho ho" dele antes da frase: estragaria a piada dela
            x = (MARCA + t, "alegre" if x[1] == "riso" else x[1], x[2]) if self.ela else (t, *x[1:])
        self.fila.put_nowait(x)
