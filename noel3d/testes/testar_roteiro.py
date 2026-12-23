"""Conversas no modo sem IA (cota acabou). Roda sem abrir a tela: python testes/testar_roteiro.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
sys.stdout.reconfigure(encoding="utf-8")
import cerebro as cb  # noqa: E402
from acoes import Cena  # noqa: E402

A = cb.ABERTURAS[0]
CONVERSAS = {
    "a sua conversa das 13:54": [("E aí Noel, tudo bem? Meu nome é Maicon.", "ganhar"), ("De repente um Playstation 5.", "Que jogo"),
                                 ("Olha, esse aí não é um Playstation 5 que eu conheço, mas está parecido.", "duendes"), ("O meu é branco e bem maior, fica em pé do lado da televisão", "quem vai jogar"),
                                 ("Meu irmão", "sabe o que mais"), ("Sim!", "ir:renas"), ("Rodolfo", "puxar o trenó"), ("Aguenta sim!", "sabe o que mais"), ("Quero", "vestir:luvas"),
                                 ("[maos]", "neve de verdade"), ("Não", "Ah, entendi"), ("Vermelho", "Gostou"), ("Gostei muito", "sabe o que mais")],
    "conta muita coisa": [("Pedro", "Que alegria, Pedro"), ("Quero uma bicicleta", "Qual cor"), ("Vermelho", "Vermelho! Boa escolha"), ("Eu vou na praça com meu avô todo domingo de manhã", "Me conta mais"),
                          ("Lá tem um lago", "sabe o que mais")],
    "fecha rápido": [("Ana", "Que alegria, Ana"), ("Uma boneca", "Que nome"), ("Só isso, obrigada", "lista de desejos"), ("não quero", "Sem problema"), ("[silencio]", "?")],
    "muda por conta própria": [("Meu nome é João", "João"), ("Um cachorrinho", "Que nome"), ("Rex", "Rex! Que nome lindo"), ("Quero ver as renas", "ir:renas"), ("Pipoca", "Pipoca"), ("Eu também quero ganhar uma bola", "presente:uma bola"),
                               ("[silencio]", "torce para qual time"), ("[silencio]", "sabe o que mais"), ("Toca uma música", "musica:"), ("para a música", "musica:parar"), ("Quantos anos você tem?", "Boa pergunta"), ("Quero uma arma", "trenó"), ("Tchau Papai Noel", "feliz Natal")],
}
ruins = 0
for titulo, passos in CONVERSAS.items():
    r, cena, ultima = cb.Roteiro(cb.Sorteio()), Cena(), A
    print(f"\n== {titulo}\n   NOEL: {A}")
    for dito, espera in passos:
        ev = {"evento": "gesto", "gesto": "maos_para_cima"} if dito == "[maos]" else {"evento": "silencio"} if dito == "[silencio]" else {"evento": "fala", "texto": dito}
        falas, _, _ = r.responder(ev, ultima)
        acoes = [a for f in falas for a in f[2]]
        aceitas = [x for f in falas for x in cena.filtrar(f[2])]
        ultima = falas[-1][0]
        tudo = " ".join(f[0] for f in falas) + " " + " ".join(acoes)
        ok = espera in tudo
        ruins += not ok
        print(f"   VOCÊ: {dito}\n   NOEL: {' '.join(f[0] for f in falas)}   {[a['nome'] for a in aceitas]}{'' if ok else '   <<< ERRADO, esperava ' + espera}")
print("\nTudo certo." if not ruins else f"\n{ruins} resposta(s) errada(s).")
sys.exit(bool(ruins))
