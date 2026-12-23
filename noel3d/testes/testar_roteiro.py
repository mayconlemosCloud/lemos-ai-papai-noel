"""Conversas no modo sem IA (cota acabou). Roda sem abrir a tela: python testes/testar_roteiro.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
sys.stdout.reconfigure(encoding="utf-8")
import cerebro as cb  # noqa: E402
from acoes import Cena  # noqa: E402

A = cb.ABERTURAS[0]
CONVERSAS = {
    "a sua conversa das 13:34": [("E aí, Papai Noel, tudo bem? E chamo o Maicon.", "ganhar"), ("Pode ser um Playstation 5.", "presente:um playstation 5"), ("Tá bom.", "ir:renas"),
                                 ("Rodolfo", "Rodolfo"), ("Experimentar umas luvas mágicas.", "vestir:luvas"), ("[maos]", "neve:on"), ("Pode ser vermelho.", "gorro:vermelho"),
                                 ("Não, obrigado", "Sem problema"), ("Vamos tirar a foto!", "foto"), ("Legal! Que mais tem aí?", "?"), ("Pode ser um... um cachorrinho.", "presente:um cachorrinho")],
    "tímido": [("Ana", "Que alegria, Ana"), ("Não sei", "presente:trenzinho"), ("não quero", "Sem problema"), ("Quero", "ir:renas"), ("não sei", "Sem problema"), ("Quero", "vestir:luvas"), ("Te levanta!", "neve:on")],
    "pede solto": [("Meu nome é João", "João"), ("Quero ver as renas", "ir:renas"), ("Pipoca", "Pipoca"), ("Eu quero ganhar uma bicicleta azul", "presente:uma bicicleta azul"),
                   ("Toca uma música", "musica:"), ("para a música", "musica:parar"), ("Quantos anos você tem?", "Boa pergunta"), ("Quero uma arma", "trenó"), ("Tchau Papai Noel", "feliz Natal")],
}
ruins = 0
for titulo, passos in CONVERSAS.items():
    r, cena, ultima = cb.Roteiro(cb.Sorteio()), Cena(), A
    print(f"\n== {titulo}\n   NOEL: {A}")
    for dito, espera in passos:
        ev = {"evento": "gesto", "gesto": "maos_para_cima"} if dito == "[maos]" else {"evento": "fala", "texto": dito}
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
