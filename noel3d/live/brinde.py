"""Comentário sorteado sempre vira um presente na tela: escolhe um objeto 3D que combine com o que a pessoa escreveu.
É brincadeira: aparece na tela, ninguém ganha nada de verdade, e as falas não prometem."""
import re

import filtro
from cerebro import CATALOGO

_VAGAS = set("sol som escuro caixa smart lavar maquina air virtual baixo neve cama elastica fotografica agua casa conta pc".split())
_POR_PALAVRA = {}
for _v in CATALOGO.values():
    for _w in _v.split():
        if _w not in _VAGAS:
            _POR_PALAVRA.setdefault(re.sub(r"s$", "", _w), _w)

# (o que a pessoa escreveu, objeto 3D, etiqueta, falas)
TEMAS = [
    (r"\b(triste|sozinh[oa]|chorando|chorei|saudades?|faleceu|perdi|doente|hospital|luto|morreu|depress\w+|ansiedade)\b", "ursinho", "Um abraço",
     ["{n}, segura este ursinho um pouquinho. Abraço não resolve tudo, mas ajuda."]),
    (r"\b(fome|comida|comer|almoco|janta\w*|lanche|pizza|churrasco|dieta|regime|barriga)\b", "bolo", "Dieta do Noel", ["{n}, eu li fome e trouxe um bolo! Na tela não engorda. Eu testei e engordei."]),
    (r"\b(calor|praia|verao|piscina|ferias)\b", "prancha", "Modo praia", ["{n}, com esse calor eu trouxe uma prancha! Só falta o mar, a coragem e a minha sunga."]),
    (r"\b(sono|dormir|cansad[oa]|canseira|insonia|preguica|acordei|madrugada|boa noite)\b", "cama", "Melhor presente", ["{n}, para você, uma cama! Depois dos trinta, é o melhor presente que existe."]),
    (r"\b(trabalh\w+|emprego|patrao|chefe|segunda|cafe|bom dia|cedo)\b", "cafeteira", "Kit sobrevivência", ["{n}, trouxe uma cafeteira! Sem café, nem duende bate ponto."]),
    (r"\b(boletos?|contas?|salario|pobre|liso|duro|divida\w*|rico|rica|milion\w+|dinheiro|pix|grana)\b", "dinheiro", "Só na tela", ["{n}, olha quanto dinheiro! Pena que é de mentirinha. O meu também é."]),
    (r"\b(namorad[oa]|solteir[oa]|casar|casamento|crush|amor|apaixonad[oa]|marido|esposa|encalhad[oa])\b", "anel", "Sem pressão", ["{n}, trouxe um anel! O par você arruma, que eu não entrego gente."]),
    (r"\b(escola|prova|estud\w+|faculdade|enem|professor[a]?|matematica)\b", "livros", "Férias canceladas", ["{n}, trouxe uma pilha de livros! Não me olha assim, foi a Mamãe Noel que escolheu."]),
    (r"\b(music\w+|cant\w+|danc\w+|show|festa|funk|pagode|sertanejo)\b", "microfone", "Vizinhos, desculpem", ["{n}, toma um microfone! Os vizinhos que me perdoem."]),
    (r"\b(jogo|jogar|gol|flamengo|corinthians|vasco|palmeiras|gremio|cruzeiro|time)\b", "bola", "Craque", ["{n}, uma bola para você! Eu jogo no gol: ocupo ele inteiro."]),
    (r"\b(transito|onibus|metro|atrasad[oa]|uber|carona|dirig\w+)\b", "carro", "Saiu na frente", ["{n}, trouxe um carro! Gasolina não acompanha. Nem garagem. Nem o carro."]),
    (r"\b(viaj\w+|viagem|aviao|passear|passeio|longe)\b", "mala", "Bagagem extra", ["{n}, já trouxe a mala! Se couber, eu vou dentro."]),
    (r"\b(louca|faxina|limpar|limpeza|arrumar|roupas?)\b", "maquina de lavar roupa", "Romântico, né?", ["{n}, trouxe uma máquina de lavar! Eu sei, sou muito romântico."]),
    (r"\b(sogr[oa]|cunhad[oa]|sobrinh[oa]|vizinh[oa]|tio|tia|prim[oa])\b", "bateria", "Para a família", ["{n}, uma bateria! Dá para o parente que você mais ama. Ou para o vizinho dele."]),
    (r"\b(feliz natal|natal|ano novo|papai noel)\b", "globo de neve", "Natal portátil", ["{n}, um globo de neve! É o Polo Norte em tamanho de apartamento."]),
]
ACHOU = ["{n}, eu li {w} e corri no estoque! Olha o que saiu do saco.", "{n}, você falou em {w}, eu levei a sério! Tá na mão. Quer dizer, na tela."]
SURPRESA = [("papagaio", "Fala mais que eu", "{n}, não entendi nada, então trouxe um papagaio! Ele também não entendeu."), ("patins", "Boa sorte", "{n}, para o seu caso eu receito patins! Não resolve, mas distrai."),
            ("dinossauro", "Vegetariano, eu acho", "{n}, enfiei a mão no saco e veio um dinossauro! Não tem troca."), ("unicornio", "Rena de luxo", "{n}, saiu um unicórnio! As renas ficaram com ciúme do chifre."),
            ("pula pula", "Coluna em risco", "{n}, um pula-pula! Eu usei uma vez. O teto ainda lembra."), ("robo", "Novo estagiário", "{n}, um robô! Os duendes já chamaram o sindicato."),
            ("bau do tesouro", "Não abra", "{n}, um baú do tesouro! Dentro tem meia. Sempre tem meia."), ("quebra nozes soldadinho", "Segurança", "{n}, um soldadinho para vigiar a sua geladeira de madrugada!")]
TEMAS = [(re.compile(r), i, e, [filtro.soltar(x) for x in f]) for r, i, e, f in TEMAS]
ACHOU, SURPRESA = [filtro.soltar(x) for x in ACHOU], [(i, e, filtro.soltar(x)) for i, e, x in SURPRESA]


def pediu(texto):
    """Escreveu o que quer ganhar: "queria um violão" ou só "bicicleta"."""
    t = filtro.plano(texto)
    return bool(re.search(r"\b(quero|queria|gostaria|pedi|peco|desejo|me da)\b", t)) or len(t.split()) <= 6 and any(re.sub(r"s$", "", p) in _POR_PALAVRA for p in re.findall(r"\w+", t))


def escolher(texto, nome, sorteio):
    """-> (fala, emoção, ações) com um presente que aparece em 3D."""
    t = filtro.plano(texto)
    triste = TEMAS[0][0].search(t)
    w = None if triste else next((_POR_PALAVRA[k] for k in (re.sub(r"s$", "", p) for p in re.findall(r"\w+", t)) if k in _POR_PALAVRA), None)
    if w:
        dita = next(p for p in re.findall(r"\w+", texto) if re.sub(r"s$", "", filtro.plano(p)) == re.sub(r"s$", "", w)).lower()
        item, etiqueta, fala = w, "Direto do saco", filtro.frase(sorteio("brinde_achou", ACHOU), nome, w=dita)
    elif x := next((x for x in TEMAS if x[0].search(t)), None):
        item, etiqueta, fala = x[1], x[2], filtro.frase(sorteio("brinde_" + x[1], x[3]), nome)
    else:
        item, etiqueta, fala = sorteio("brinde_surpresa", SURPRESA)
        fala = filtro.frase(fala, nome)
    return fala, "carinhoso" if triste else "alegre", [f"presente:{item}:{etiqueta}"]


class ComBrinde:
    """Fila de falas que garante um presente: se a resposta não trouxe nenhum, põe o do comentário antes do fim."""
    def __init__(self, fila, brinde):
        self.fila, self.brinde = fila, brinde

    def put_nowait(self, x):
        if isinstance(x, tuple) and len(x) == 3:
            if any(str(a.get("nome") if isinstance(a, dict) else a).startswith("presente") for a in x[2] or []):
                self.brinde = None
        elif self.brinde and not isinstance(x, str):         # (nome, tchau) ou None: acabou a resposta
            self.fila.put_nowait(self.brinde)
            self.brinde = None
        self.fila.put_nowait(x)

    def __getattr__(self, n):
        return getattr(self.fila, n)
