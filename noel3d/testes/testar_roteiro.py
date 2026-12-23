"""Conversas no modo sem IA (cota acabou). Roda sem abrir a tela: python testes/testar_roteiro.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
sys.stdout.reconfigure(encoding="utf-8")
import cerebro as cb  # noqa: E402
from acoes import Cena  # noqa: E402

A = cb.ABERTURAS[0]
PULA = "*"                                       # qualquer resposta serve: o que importa é a próxima
CONVERSAS = {
    "cinco presentes": [("E aí Noel, me chamo Michael.", "Michael"), ("Eu gostaria de ganhar um Playstation 5.", "segundo"), ("Uma viagem para a Disney", "terceiro"), ("Uma bicicleta", "quarto"), ("um tênis e uma TV", "presente:"), (PULA, "?"),
                        ("Quero ver as renas", "ir:renas"), ("As renas parecem ser iguais.", "primas"), ("Pode ser Renão.", "Renão"), ("Não sei.", "?"), ("Quero uma luva azul claro", "vestir:luvas:azul claro"), ("[maos]", "neve de verdade"), ("Não.", "?"),
                        ("Quero um gorro dourado", "vestir:gorro:dourado"), ("Agora roxo", "vestir:gorro:roxo"), ("Sim!", PULA), ("Toca uma música do Charlie Brown Jr.", "musica:Charlie Brown Jr"), ("Tá bom, chega!", "musica:parar"),
                        ("Quero um Playstation 4.", "presente:um playstation 4"), ("Tchau", "feliz Natal")],
    "corrige e pede para ver": [("Michael", "Michael"), ("um preste churr 5.", "segundo"), ("Não, é na verdade um Playstation 5.", "segundo"), ("Me mostra o Playstation 5!", "presente:"), ("Não, eu falei Playstation 4", "presente:playstation 4")],
    "nada no catálogo": [("Bia", "Bia"), ("Uma viagem", "segundo"), ("Só isso", "presente:uma viagem"), ("Que lindo!", "?")],
    "nada mesmo": [("Bia", "Bia"), ("Uma mesa", "segundo"), ("Um peixe", "terceiro"), ("Nada mais", "presente:um filhote")],
    "tudo de uma vez": [("Caio", "Caio"), ("Um celular, uma bola, um skate, uma casa e um cavalo", "presente:"), (PULA, "?")],
    "fica em silêncio": [("Lia", "Lia"), ("Uma boneca", "segundo"), ("[silencio]", "presente:uma boneca"), ("[silencio]", "?")],
    "não quer presente": [("Rui", "Rui"), ("Não, obrigado", "?"), ("Quero um gorro", "cor"), ("rosa choque", "vestir:gorro:rosa choque")],
    "não entendeu a cor da luva": [("Leo", "Leo"), ("Não", "?"), ("Quero uma luva", "cor"), ("Pause!", "cor das luvas"), ("azul", "vestir:luvas:azul"), ("Quero um gorro", "cor"), ("Pantera", "cor do gorro"), ("Hum, sei lá", "vestir:gorro:vermelho")],
    "muda por conta própria": [("Meu nome é João", "João"), ("Quero ver as renas", "ir:renas"), ("Pipoca", "Pipoca"), ("Eu também quero ganhar uma bola", "segundo"), ("Quantos anos você tem?", "Voltando para a lista"), ("Quero uma arma", "trenó"), ("Toca uma música", "musica:natal"), ("para a música", "musica:parar")],
    # conversas reais de 23/12/2026 que saíram erradas
    "real: frase que não é presente": [("[silencio]", "?"), ("Mas pelo celular tem algumas coisas cortando.", "não peguei"), ("Da TV.", "?"), ("É... Me bota um gorro.", "cor"), ("Pode ser rosa.", "vestir:gorro:rosa")],
    "real: cor mal ouvida": [("Rui", "Rui"), ("Não", "?"), ("Bota uma luva", "cor"), ("Voxi!", "vestir:luvas:roxo"), ("Quero um gorro", "cor"), ("Pode ser amagá-los.", "vestir:gorro:amarelo")],
    "real: corrigiu o pedido": [("Rui", "Rui"), ("Não", "?"), ("Não, olha só, bota um gorro pra mim. Gorro não, bota uma luva de rocha.", "vestir:luvas:roxo")],
    "real: não, eu quero": [("Me chamo Maicon.", "Maicon"), ("Não", "?"), ("Não, eu quero que você toque Charlie Brown Jr.", "musica:Charlie Brown Jr"), ("Não, chega!", PULA), ("Você pode tocar o Charlie Brown Jr.?", "musica:Charlie Brown Jr"), ("Eu quero que você toque uma música Charlie Brown Juno.", "musica:Charlie Brown Juno")],
    "real: hesitou": [("Rui", "Rui"), ("um carro, uma casa, uma bicicleta, um peixe e um barco", "?"), ("Ahn...", "Sem pressa"), ("Vermelho", "?")],
    "real: nome da rena": [("Rui", "Rui"), ("Não", "?"), ("Quero ver as renas", "ir:renas"), ("Bom, ela pode se chamar de beterraba.", "Beterraba!")],
    "real: não peguei o nome": [("Ele não é o beleza.", "visita"), ("Uma bola", "segundo")],
    "pedidos do jeito que as pessoas falam": [("Ana", "Ana"), ("Não", "?"), ("Eu quero um presente", "que presente você quer"), ("Eu queria muito um cachorro", "Um cachorro"), ("Coloca um forró aí", "musica:forró"), ("Quero ouvir Roberto Carlos", "musica:Roberto Carlos"), ("Faz nevar", "neve:on"),
                        ("Quero uma barba igual a sua", "vestir:barba"), ("Me coloca chifre de rena", "vestir:chifres"), ("Tira o gorro", "vestir:nenhuma"), ("Senta na poltrona", "ir:poltrona"), ("Vai na árvore", "ir:arvore"), ("Conta uma piada", PULA), ("Me mostra uma boneca", "presente:uma boneca"), ("Tira uma foto minha", "foto")],
}
ruins = 0
for titulo, passos in CONVERSAS.items():
    r, cena, ultima, usadas, ditas = cb.Roteiro(cb.Sorteio()), Cena(), A, [], []
    print(f"\n== {titulo}\n   NOEL: {A}")
    for dito, espera in passos:
        ev = {"evento": "gesto", "gesto": "maos_para_cima"} if dito == "[maos]" else {"evento": "silencio"} if dito == "[silencio]" else {"evento": "fala", "texto": dito}
        r.tocando = "musica:" in usadas[-1] and "parar" not in usadas[-1] if usadas else False
        falas, _, _ = r.responder(ev, ultima)
        acoes = [a for f in falas for a in f[2]]
        aceitas = [x for f in falas for x in cena.filtrar(f[2])]
        ultima = falas[-1][0]
        tudo = " ".join(f[0] for f in falas) + " " + " ".join(acoes)
        usadas.append(tudo)
        ditas += [f[0] for f in falas]
        ok = espera == PULA or espera in tudo
        ruins += not ok
        print(f"   VOCÊ: {dito}\n   NOEL: {' '.join(f[0] for f in falas)}   {[a['nome'] for a in aceitas]}{'' if ok else '   <<< ERRADO, esperava ' + espera}")
    rep = {x for x in ditas if ditas.count(x) > 1}
    print("   frases repetidas nesta conversa:", rep or "nenhuma")
print("\nTudo certo." if not ruins else f"\n{ruins} resposta(s) errada(s).")
sys.exit(bool(ruins))
