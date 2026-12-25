"""Ceninhas do Noel com a Mamãe Noel: roteiro aqui; objetos, luz e câmera em web/js/cenas.js. Quem chama é teatro.py.

Cada cena: chave, nome, objetos para carregar antes, o que a pessoa diz para pedir, e as falas.
Uma fala com várias versões sorteia uma: a cena volta diferente.
"""
import random
import re

MARCA = "Mamãe: "                                            # igual a voz.DELA: a fala é dela



def soltar(x):
    """'está' -> 'tá', 'para o' -> 'pro': as falas ficam faladas, não escritas."""
    for a, b in ((r"para o(s?)\b", r"pro\1"), (r"para a(s?)\b", r"pra\1"), (r"para\b(?! de)", "pra"), (r"está\b", "tá"), (r"estou\b", "tô"), (r"estava\b", "tava")):
        x = re.sub(r"\b" + a, b, x)
        x = re.sub(r"\b" + a[0].upper() + a[1:], b[0].upper() + b[1:], x)
    return x


def _a(faz, **k):
    return {"nome": "cena", "faz": faz, **k}


def poe(id, item, em, **k): return _a("poe", id=id, item=item, em=list(em), **k)
def leva(id, para, seg=2., **k): return _a("leva", id=id, para=list(para), seg=seg, **k)
def some(id, **k): return _a("some", id=id, **k)
def jeito(id, j): return _a("jeito", id=id, jeito=j)
def segura(id, quem="noel"): return _a("segura", id=id, quem=quem)
def clipe(quem, c, seg, escala=1.): return _a("clipe", quem=quem, clipe=c, seg=seg, escala=escala)
def gesto(quem, q, seg=2.6): return _a("gesto", quem=quem, qual=q, seg=seg)
def vai(quem, para, giro=0.): return _a("vai", quem=quem, para=list(para), giro=giro)
def vira(quem, giro): return _a("vira", quem=quem, giro=giro)
def olha(quem, para, seg=3.): return _a("olha", quem=quem, para=para, seg=seg)
def corpo(j, seg=5.): return _a("corpo", jeito=j, seg=seg)
def camera(p, o, f=31, corte=False): return _a("camera", p=list(p), o=list(o), f=f, corte=corte)
def som(q): return _a("som", qual=q)
def pausa(s): return _a("pausa", seg=s)                      # o que está na fala acontece primeiro; ela sai depois
def respiro(s): return _a("respiro", seg=s)                  # silêncio depois da fala, para a graça assentar


ESCURO, CLARO, DISCO, SEM_DISCO, CONFETE, FLASH, PIADA = _a("escuro"), _a("claro"), _a("disco"), _a("disco", sim=False), _a("confete"), _a("flash"), som("piada")
LARGA, PERTO_ELE, PERTO_ELA = camera((-.04, 1.6, 9.1), (-.04, .85, .6)), camera((.5, 1.45, 6.0), (.42, .95, .9), 30), camera((-.6, 1.4, 5.0), (-.8, 1.0, .6), 30)
OCULOS, SEM_OCULOS = _a("oculos"), _a("oculos", sim=False)


def N(t, *acoes, e="alegre"): return (tuple(t) if isinstance(t, (list, tuple)) else (t,), e, list(acoes))
def M(t, *acoes, e="alegre"): return (tuple(MARCA + x for x in ([t] if isinstance(t, str) else t)), e, list(acoes))


CENAS = [
    ("bolo", "O bolo escondido", ["birthday-cake", "wooden_stool_01"], r"\bbolo\b", [
        M(["Meu velho, vou ali buscar um café. Nem olha pro bolo!", "Esse bolo é pra mais tarde, ouviu? Já volto."], poe("banco", "wooden_stool_01", (.95, 0, 1.25), alt=.52, seco=True), poe("bolo", "birthday-cake", (.95, .52, 1.25), alt=.3)),
        N(["Eu? Nem gosto de bolo.", "Pode confiar em mim!"], vai("mamae", (-2.3, 1.0), -1.4), olha("noel", "mamae", 4), pausa(1.2)),
        N(["Só uma lasquinha. Ela nem vai notar.", "Vou só conferir se tá fresco. É controle de qualidade."], vai("noel", (.5, 1.0), .7), olha("noel", "bolo", 5), PERTO_ELE, pausa(1.4), e="curioso"),
        N(["Hum! Tá fresquíssimo!", "Hum! Esse fermento é bom demais!"], clipe("noel", "Consume", 2.4), some("bolo", seco=True), pausa(1.6), e="surpreso"),
        M(["Rá! Peguei!", "Eu sabia!"], vai("mamae", (-.75, .9), .7), LARGA, som("tcharam"), pausa(1.7), e="surpreso"),
        N(["Foi a rena!", "O bolo pulou! Pulou na minha boca!"], vira("noel", -.5), gesto("noel", "apontar"), e="surpreso"),
        M(["A rena tem barba com cobertura, por acaso?", "E a rena usa gorro vermelho, meu velho?"], clipe("mamae", "Idle_FoldArms", 4), PIADA, respiro(1.2))]),
    ("ceia", "Preparando a ceia de Natal", ["mesa", "candle-cluster", "realistic-gingerbread-house", "birthday-cake"], r"\b(ceia|jantar|peru|rabanada|panetone|comida)\b", [
        M(["Meu velho, vamos montar a ceia! Traz a mesa!", "Hora da ceia! Mesa no lugar, homem!"], som("sininhos")),
        N(["Mesa saindo! Cuidado com o pé!", "Lá vai a mesa! Se cair no pé, é o meu."], poe("mesa", "mesa", (-.3, 0, 1.75), alt=.62, cai=True), pausa(1.3)),
        M(["Agora as velas. Com jeitinho!", "Põe as velas, que fica chique."], poe("vela", "candle-cluster", (-.8, .62, 1.75), alt=.3), pausa(.5)),
        N(["E a casinha de biscoito! Tá sem telhado porque eu testei.", "Casinha de biscoito! O portão eu comi, mas ela continua segura."], poe("casa", "realistic-gingerbread-house", (-.3, .62, 1.75), alt=.42), pausa(.5)),
        M(["Esse bolo fica do meu lado. Longe de você.", "O bolo é aqui, bem na minha vista."], poe("doce", "birthday-cake", (.22, .62, 1.75), alt=.26), pausa(.5)),
        M(["E o peru, meu velho? Cadê o peru?", "Falta o principal. Cadê o peru?"], olha("mamae", "noel", 4), e="curioso"),
        N(["A gente conversou. Ele tem família. Eu soltei.", "Ele me olhou nos olhos, velha. Agora ele trabalha na oficina."], gesto("noel", "pensar"), e="carinhoso"),
        M(["Então a ceia vai ser farofa com vergonha.", "Tá bom. Bota mais água no feijão."], PIADA, respiro(1.3))]),
    ("apagao", "O apagão", ["teddy-bear"], r"\b(apag(a|ou|ao|ue)\w*|luz|escuro|susto)\b", [
        M(["Você pagou a conta de luz, meu velho?", "Meu velho, chegou aviso da companhia de luz?"], olha("mamae", "noel"), e="curioso"),
        N(["Claro que paguei! Com biscoito.", "Paguei! Só não lembro em que ano."], respiro(.4)),
        N(["Quem apagou? Velha? Segura a minha mão!", "Eita! Velha! Não solta a minha mão!"], ESCURO, pausa(1.4), e="surpreso"),
        M(["Meu velho, eu tô do outro lado da sala.", "Eu não tô segurando mão nenhuma, meu velho."], respiro(.7), e="curioso"),
        N(["Então de quem é essa mão?", "Então quem é que tá aqui comigo?"], poe("urso", "teddy-bear", (.62, 0, 1.35), alt=.75, seco=True), e="surpreso"),
        M(["Pronto, liguei. Olha aí o seu fantasma!", "Achei o disjuntor. Que coragem, hein?"], CLARO, som("plim"), olha("noel", "urso", 4), pausa(1.0), e="riso"),
        N(["Eu sabia que era o urso. Só não quis assustar ele.", "Ele tava com medo. Eu só fiquei junto."], gesto("noel", "barriga"), PIADA, respiro(1.2))]),
    ("nevasca", "Nevou dentro de casa", ["realistic-snowman"], r"\b(boneco de neve|nevando|nevasca|frio)\b", [
        N(["Tá um calor aqui! Vou abrir a janela.", "Vou abrir só uma frestinha, pra entrar um ar."], gesto("noel", "apontar")),
        M(["Uma frestinha? Tá nevando no meu tapete!", "Meu velho! Entrou o inverno inteiro!"], "neve:on", som("sininhos"), pausa(1.4), e="surpreso"),
        N(["Olha pelo lado bom: ganhamos visita!", "Calma, velha! Olha quem veio junto!"], poe("boneco", "realistic-snowman", (.95, 0, 1.0), alt=1.15), pausa(1.0), e="surpreso"),
        M(["Boa noite, seu boneco. O senhor aceita um chá quente?", "Coitado! Chega pra perto da lareira, seu boneco."], gesto("mamae", "acenar"), e="carinhoso"),
        N(["Quente não, velha! Olha o que você fez!", "Perto do fogo não! Ele tá ficando baixinho!"], jeito("boneco", "derrete"), pausa(2.2), e="surpreso"),
        M(["Pelo menos esse ajuda a passar pano.", "Pronto. Agora é um copo d'água de cachecol."], "neve:off", PIADA, respiro(1.3))]),
    ("rena", "A rena entrou na sala", ["reindeer"], r"\b(rena|renas|rodolfo|animal|bicho)\b.*\b(entr\w+|sala|dentro|casa|aqui)\b", [
        N(["Velha, você ouviu uns passos?", "Que barulho é esse no corredor?"], olha("noel", [2.5, 1.2, 1.5], 3), e="curioso"),
        M(["Meu velho, você deixou a porteira aberta!", "Não me diz que você esqueceu a porteira!"], poe("rena", "reindeer", (3.0, 0, 1.2), alt=1.5, giro=-1.57, seco=True), leva("rena", (.88, 0, 1.3), 3.2, giro=-.6), som("sininhos"), pausa(3.0), e="surpreso"),
        N(["Ela só veio ver televisão. Senta, menina!", "Ela veio pedir aumento. De novo."], olha("noel", "rena", 5), gesto("noel", "acenar"), e="riso"),
        M(["Ela tá mastigando a minha cortina!", "Ela tá olhando pro meu bolo, meu velho!"], jeito("rena", "balanca"), olha("mamae", "rena", 4), e="surpreso"),
        N(["Vai, menina! Tem capim fresquinho lá fora!", "Bora, bora! Lá fora tem cenoura!"], jeito("rena", ""), leva("rena", (3.2, 0, 1.2), 3.), gesto("noel", "apontar"), pausa(.6)),
        M(["Come mais que você e reclama menos. Vou trocar.", "Educada! Limpou as patas. Você nunca limpou."], olha("mamae", "noel"), PIADA, respiro(1.3))]),
    ("duelo", "Duelo de dança", [], r"\b(duelo|batalha|discoteca|balada)\b", [
        N(["Velha, eu te desafio! Duelo de dança!", "Hoje tem duelo! Quero ver me acompanhar!"], gesto("noel", "apontar"), OCULOS, som("tcharam")),
        M(["Segura a dentadura, meu velho!", "Afasta a poltrona, que eu vou precisar de espaço!"], DISCO, pausa(.6), e="riso"),
        N(["Olha o passo da rena manca!", "Esse é o passo do trenó sem freio!"], PERTO_ELE, clipe("noel", "Dance", 5.5), pausa(3.6), e="riso"),
        M(["Isso é dança ou é cãibra? Agora é a minha vez!", "Bonito! Agora aprende com quem sabe!"], PERTO_ELA, clipe("mamae", "Dance", 6), pausa(1.2), e="riso"),
        N(["Minha nossa! Quem é essa mulher?", "Assim eu me apaixono de novo!"], LARGA, clipe("mamae", "Dance", 5), pausa(1.6), e="surpreso"),
        M(["Os dois juntos agora! Vai!", "Vem cá, meu velho! Juntinho!"], clipe("noel", "Dance", 6), clipe("mamae", "Dance", 6), CONFETE, respiro(3.4)),
        N(["Empate técnico!", "Ganhei por simpatia!"], SEM_DISCO, SEM_OCULOS, corpo("tonto", 3)),
        M(["Empate? A sua coluna perdeu de lavada.", "Você perdeu até o fôlego, meu velho."], PIADA, respiro(1.2))]),
    ("teto", "O presente que caiu do teto", ["gift-box", "rabbit"], r"\b(caixa|surpresa|teto|coelh\w+)\b", [
        N(["Hoje a oficina tá calma. Tá até estranho.", "Que paz! Não tem como dar nada errado."], gesto("noel", "barriga")),
        M(["Meu velho, sai daí!", "Olha a cabeça, meu velho!"], poe("caixa", "gift-box", (.85, 0, 1.45), alt=.62, cai=True), pausa(1.3), e="surpreso"),
        N(["Tem etiqueta: frágil. Agora não é mais.", "Entrega expressa! Expressa até demais!"], olha("noel", "caixa", 4), jeito("caixa", "treme"), e="curioso"),
        M(["Tá se mexendo! Abre você, que é o corajoso.", "Isso tá vivo! Pode ir, eu cuido daqui de trás."], vai("mamae", (-1.0, .6), .4), e="surpreso"),
        N(["Um coelho! O carteiro errou de feriado!", "Um coelho? A Páscoa é só daqui a uns meses!"], some("caixa"), poe("bicho", "rabbit", (.85, 0, 1.45), alt=.45, jeito="pula"), pausa(.8), e="surpreso"),
        M(["Deixa ficar. Já tem um que só come e dorme.", "Que lindo! E esse não ronca."], olha("mamae", "bicho", 3), PIADA, respiro(1.3), e="carinhoso")]),
    ("retrato", "Foto de família", ["camera"], r"\b(foto|retrato|selfie|pose)\b", [
        M(["Foto de família! Ajeita esse gorro!", "Hora do retrato! Encolhe a barriga!"], poe("cam", "camera", (.95, .9, 2.0), alt=.26, giro=3.3), som("plim")),
        N(["Já tá encolhida faz dez minutos!", "Esse é o meu melhor ângulo. Os outros tão em obra."], gesto("noel", "barriga"), e="riso"),
        M(["Diz xis!", "Um, dois, três, sorri!"], vai("mamae", (-.55, .85), .1), vai("noel", (.1, 1.0), -.1), respiro(.3)),
        N(["Pisquei! Outra, outra!", "Eu espirrei bem na hora! De novo!"], FLASH, corpo("espirra", 3), pausa(1.2), e="surpreso"),
        M(["Agora com graça! Um, dois, e já!", "Última chance! Faz pose!"], OCULOS, gesto("mamae", "comemorar", 2.4), gesto("noel", "comemorar", 2.4), respiro(.2)),
        N(["Essa vai pra parede!", "Ficou linda! Eu pareço até alto!"], FLASH, CONFETE, pausa(.5)),
        M(["Cortou a sua cabeça. Tá perfeita.", "Só apareceu a barriga. Dela não tinha como fugir."], SEM_OCULOS, PIADA, respiro(1.3), e="riso")]),
    ("conserto", "O robô maluco", ["toy-robot"], r"\b(robozinho|consert\w+|brinquedo quebrado|quebrou)\b", [
        N(["Esse robozinho parou. Deixa que eu conserto!", "Vou arrumar esse robô num minuto!"], poe("robo", "toy-robot", (.72, 0, 1.55), alt=.55), pausa(.4)),
        M(["Da última vez, a torradeira começou a cantar.", "Você consertou o relógio e agora ele anda pra trás."], olha("mamae", "robo", 3), clipe("noel", "Fixing_Kneeling", 7), vira("noel", .7), e="curioso"),
        N(["Sobrou um parafuso. Deve ser enfeite.", "Sobraram três peças. Economia!"], pausa(2.2), e="curioso"),
        N(["Ligou! Ligou demais! Desliga!", "Funcionou! Ai, funcionou muito!"], jeito("robo", "doido"), vai("noel", (.0, .75), .5), pausa(1.2), e="surpreso"),
        M(["Pisa no fio, meu velho!", "Tira a pilha, homem!"], leva("robo", (-.35, 0, 1.75), 1.6, pulo=.1), gesto("mamae", "apontar"), e="surpreso"),
        N(["Ele não tem pilha, velha. Nunca teve!", "Eu não pus pilha nenhuma nisso!"], jeito("robo", "doido"), respiro(.4), e="surpreso"),
        M(["Então é parente seu. Funciona só pra bagunça.", "Contrata! Já rende mais que os duendes."], jeito("robo", ""), PIADA, respiro(1.2), e="riso")]),
    ("academia", "Aula de ginástica", ["basketball"], r"\b(academia|ginastica|exercicio|treino|malhar|dieta)\b", [
        M(["Aula de ginástica, meu velho! Bora mexer!", "O médico mandou, eu cobro. Ginástica!"], som("sininhos"), clipe("mamae", "Yes", 2)),
        N(["Eu já nasci alongado!", "Pode vir! Eu tô voando!"], corpo("pula", 6), pausa(1.2)),
        M(["E um, e dois! Isso era pra ser polichinelo?", "E um, e dois! Dobra esse joelho!"], clipe("mamae", "Dance", 4), pausa(.8), e="riso"),
        N(["O joelho não dobra, ele negocia.", "O joelho pediu demissão."], gesto("noel", "barriga"), e="riso"),
        M(["Agora com a bola! Pega!", "Hora da bola! Atenção!"], poe("bola", "basketball", (.9, 0, 1.6), alt=.3, cai=True), pausa(1.2)),
        N(["Quanto falta?", "Já deu uma hora?"], corpo("tonto", 4), pausa(1.6), e="curioso"),
        M(["Falta começar, meu velho.", "Deu quarenta segundos."], PIADA, respiro(1.3))]),
    ("dino", "Atrás de você!", ["t-rex"], r"\b(dino\w*|monstro|tiranossauro|rex)\b", [
        N(["Chegou uma encomenda: um dinossauro. Mas é pequenininho.", "Os duendes fizeram um dinossauro. Coisinha à toa."], poe("dino", "t-rex", (.92, 0, .55), alt=.5), pausa(.6)),
        M(["Meu velho, ele tá do mesmo tamanho?", "Meu velho, você leu o manual? Diz: não molhar."], olha("mamae", "dino", 5), e="curioso"),
        N(["Claro que tá! Olha só pra mim, tranquilo.", "Besteira! Eu derrubei só um pouco de chá nele."], jeito("dino", "cresce"), pausa(1.4)),
        M(["Então não olha pra trás. Devagar.", "Meu velho, atrás de você. Bem atrás."], som("tum"), respiro(.5), e="surpreso"),
        N(["Mamãe!", "Socorro! Tem dente!"], olha("noel", "dino", 2), corpo("treme", 3), pausa(.9), e="surpreso"),
        M(["Xô! Já pra caixa! Isso, bonzinho.", "Senta! Muito bem. Agora encolhe!"], gesto("mamae", "apontar"), some("dino"), pausa(.7)),
        N(["Eu tava só testando você.", "Eu já ia resolver. Tava criando suspense."], vira("noel", -.4), e="riso"),
        M(["Gritou mamãe, mas a sua mãe mora longe.", "O bairro inteiro ouviu o seu suspense."], PIADA, respiro(1.2), e="riso")]),
    ("gato", "O gatinho", ["cat"], r"\b(gat(o|a|inho|inha)s?|pet)\b", [
        M(["Olha o que apareceu na porta!", "Meu velho, ganhamos um inquilino!"], poe("gato", "cat", (1.6, 0, 1.5), alt=.42, giro=-1.5, seco=True), leva("gato", (.75, 0, 1.6), 1.8, pulo=.06, giro=-.3), pausa(1.2), e="carinhoso"),
        N(["Nada de gato! Eu sou firme!", "Não vai ficar! Já falei! Eu não mudo de ideia!"], clipe("noel", "Idle_No", 2.6)),
        M(["Então fala isso olhando pra ele.", "Diz na cara dele, vai."], olha("noel", "gato", 6), e="riso"),
        N(["Ai, que fofo! Ele vai dormir na minha poltrona.", "Olha esse narizinho! Já escolhi o nome: Panetone."], corpo("derrete", 4), pausa(.8), e="carinhoso"),
        M(["Firme feito pudim.", "Durou quatro segundos. Recorde!"], leva("gato", (-.3, 0, 1.7), 2., pulo=.06, giro=.2), PIADA, respiro(1.4), e="riso")]),
    ("foguete", "O foguete de brinquedo", ["toy-rocket"], r"\b(foguete|espaco|lua|astronauta)\b", [
        N(["Aposentei o trenó! Agora é foguete!", "Entrega em quatro minutos! Olha a novidade!"], poe("fog", "toy-rocket", (.85, 0, 1.45), alt=.75), pausa(.5)),
        M(["E você já testou isso, meu velho?", "Isso aí tem freio?"], olha("mamae", "fog", 4), e="curioso"),
        N(["Vou testar agora! Três, dois, um!", "Teste é coisa de quem tem dúvida! Três, dois, um!"], jeito("fog", "treme"), gesto("noel", "comemorar")),
        M(["Meu telhado!", "O teto, meu velho! O teto!"], jeito("fog", "sobe"), som("foguete"), olha("mamae", [.85, 3.5, 1.4], 3), olha("noel", [.85, 3.5, 1.4], 3), pausa(1.8), e="surpreso"),
        N(["Já chegou em Júpiter! Entrega feita!", "Subiu lindo! Só não sei pra onde."], some("fog", seco=True), som("tum"), pausa(.5)),
        M(["Ótimo. Vai lá buscar.", "E o presente que tava dentro, vai quem buscar?"], olha("mamae", "noel"), PIADA, respiro(1.3))]),
    ("magica", "Show de mágica", ["gift-box", "parrot"], r"\b(magica|magico|truque)\b", [
        N(["Senhoras e senhores, o grande Noelini!", "Silêncio no Polo Norte! Vai começar a mágica!"], som("tcharam"), gesto("noel", "comemorar")),
        M(["Da última vez, você sumiu com a minha chave.", "Lá vem. Eu vou chamar os bombeiros."], clipe("mamae", "Idle_FoldArms", 3), e="riso"),
        N(["Uma caixa comum! Dentro, absolutamente nada!", "Nada na mão, nada na barba!"], poe("caixa", "gift-box", (.8, 0, 1.5), alt=.6), pausa(.4)),
        N(["Abracadabra, pé de rena!", "Sim salabim, rabanada pra mim!"], gesto("noel", "magia", 2.4), jeito("caixa", "treme"), respiro(.5)),
        M(["Um papagaio? E cadê a minha chave?", "Ai, que lindo! Mas eu queria a chave."], some("caixa"), poe("ave", "parrot", (.8, .55, 1.5), alt=.45, jeito="pula"), CONFETE, pausa(.8), e="surpreso"),
        N(["A chave tá com ele. Só que ele quer negociar.", "Um truque de cada vez, velha!"], olha("noel", "ave", 3), PIADA, respiro(1.3), e="riso")]),
    ("show", "O karaokê", ["microphone", "speaker"], r"\b(karaoke|cant(a|ar|em)|show|banda|guitarra|rock)\b", [
        N(["Som na caixa! Hoje eu sou cantor!", "Montei uma banda! Só falta quem toque."], poe("caixa", "speaker", (.95, 0, .7), alt=.95), poe("mic", "microphone", (.45, 0, 1.6), alt=1.05), pausa(.7)),
        M(["Avisa os vizinhos! Os do outro continente.", "Eu vou pegar o algodão. Pros ouvidos."], clipe("mamae", "Idle_No", 2.4), e="riso"),
        N(["Alô, alô! Testando a barriga!", "Um, dois, três, rabanada!"], DISCO, OCULOS, PERTO_ELE, vai("noel", (.2, 1.15), .1), pausa(.8)),
        N(["Eu sou o rei do Polo! Do Polo Norte ao polo sul!", "Desci pela chaminé, e entalei no refrão!"], corpo("discoteca", 6), jeito("caixa", "pula"), pausa(.6), e="riso"),
        M(["Trincou a janela!", "O relógio parou de vergonha!"], LARGA, som("tum"), e="surpreso"),
        N(["Isso é que é potência!", "É o que chamam de sucesso estrondoso!"], CONFETE, clipe("noel", "Dance", 4), e="riso"),
        M(["Desliga, que a rena desmaiou.", "Bis! Mas lá fora, com a porta fechada."], SEM_DISCO, SEM_OCULOS, jeito("caixa", ""), PIADA, respiro(1.3))]),
    ("danca", "A dança de óculos escuros", [], r"\b(danc\w+|oculos)\b", [
        N(["Velha, cadê os óculos? É a nossa música!", "Minha velha, me concede esta dança?"], gesto("noel", "chamar"), pausa(.3)),
        M(["Só se você não pisar no meu pé!", "Ajeita a coluna e me acompanha, meu velho!"], OCULOS, som("tcharam"), DISCO, e="riso"),
        N(["Olha o balanço da barriga!", "Um pra lá, dois pra cá, e a barriga vai sozinha!"], clipe("noel", "Dance", 10), clipe("mamae", "Dance", 10), pausa(3.2), respiro(3.4), e="riso"),
        M(["Trezentos anos, e ainda dança igual a um pinguim. Lindo!", "Pisou no meu pé duas vezes. Mas foi no ritmo!"], CONFETE, SEM_DISCO, SEM_OCULOS, PIADA, respiro(1.), e="riso")]),
    ("neve", "Guerra de bolinha de neve", ["neve"], r"\b(guerra|bol(a|as|inha|inhas) de neve|brincar na neve|la fora|(?<!boneco de )neve)\b", [
        N(["Velha, bora brincar lá fora, na neve!", "Tá nevando bonito! Vamos lá fora, minha velha!"], vai("noel", (7.75, 1.0), -.75)),
        M(["Bota o cachecol! Você já não tem dezoito anos.", "Vamos, mas quem espirrar lava a louça!"], vai("mamae", (5.95, 1.05), .75), som("sininhos")),
        N(["Que vista, hein? Olha as renas ali!", "Ar puro! Congela até o pensamento!"], pausa(4.6), {**camera((6.85, 1.6, 9.0), (6.85, .95, .9)), "apos": 3.2}),
        M(["Falando em pensamento, pensa rápido!", "Meu velho, olha aqui!"], _a("atira", quem="mamae"), pausa(1.5), e="riso"),
        N(["Traição! No gorro não vale!", "Ah, é assim? Então é guerra!"], _a("atira", quem="noel", erra=True), pausa(1.7), e="surpreso"),
        M(["Errou! Mira de quem erra chaminé!", "Passou longe! Quer uma placa?"], _a("atira", quem="mamae"), pausa(1.4), e="riso"),
        N(["Agora você vai ver! Olha o tamanho desta!", "Chega! Vou usar a artilharia pesada!"], poe("bolao", "neve", (7.0, 0, 1.35), alt=.8), pausa(.6)),
        M(["Bonita! Devolvo com um empurrãozinho.", "Grande, né? Pena que o chão é inclinado pro seu lado."], gesto("mamae", "chamar"), leva("bolao", (7.7, 0, 1.4), 1.1), respiro(.4), e="riso"),
        N(["Velha, me rendo! Tem neve até na ceroula!", "Bandeira branca! Tudo aqui já é branco!"], some("bolao"), _a("estoura", quem="noel"), corpo("treme", 3), pausa(.5), e="surpreso"),
        M(["Ganhei! Quem perdeu faz o chocolate quente.", "Vitória! A louça é sua até o Carnaval."], gesto("mamae", "comemorar", 2), PIADA, respiro(1.)),
        N(["Vamos entrar, que a barba virou picolé.", "Bora pra lareira, antes que eu vire estátua."], _a("camera"), respiro(.3))]),
]

# Passeio dos dois: é o voo de verdade; quem olha pela câmera é ela, no banco do carona.
VOO = [N(["Velha, vamos dar uma volta de trenó? Destino: {c}!", "Hoje eu te levo pra passear! {c}, aí vamos nós!"], gesto("noel", "chamar")),
       M(["Vamos! Mas quem lê o mapa sou eu.", "Vamos! E sem correr, que eu acabei de arrumar o cabelo."], e="riso")]
VOO_CHEGA = ["Olha {c}, que beleza! Viu? Era só virar na outra nuvem.", "Chegamos em {c}! Você passou da entrada duas vezes, meu velho."]

# Conversinhas de casal, sem objeto nem truque: uma por linha, "M" é ela.
_PAPOS = """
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


def _papo(linha):
    falas = []
    for i, t in enumerate(linha.split(" | ")):
        ela = t.startswith("M ")
        t = soltar(t[2:] if ela else t)
        falas.append(((MARCA if ela else "") + t, "curioso" if t.endswith("?") else "alegre", ["gesto:pensar"] if i == 0 and not ela else []))
    f = falas[-1]
    falas[-1] = (f[0], "riso", ["gesto:rir", respiro(.8)])
    return falas


PAPOS = [_papo(x) for x in _PAPOS.strip().split("\n")]
PRONTAS = {"bolo", "danca", "duelo"}                                           # as que já rodaram com voz aqui


def monta(chave):
    """-> (objetos, falas) com uma versão sorteada de cada fala."""
    if chave.startswith("papo"):
        return None, [(t, e, [dict(a) if isinstance(a, dict) else a for a in ac]) for t, e, ac in PAPOS[int(chave[4:])]]
    c = next(x for x in CENAS if x[0] == chave)
    return c[2], [(random.choice(t), e, [dict(a) if isinstance(a, dict) else a for a in ac]) for t, e, ac in c[4]]


def fixas():
    return [t for c in CENAS if c[0] in PRONTAS for f in c[4] for t in f[0]] + [f[0] for p in PAPOS for f in p]


for _c in CENAS:                                             # falado, não escrito
    _c[4][:] = [(tuple(soltar(t) for t in ts), e, a) for ts, e, a in _c[4]]
