"""O Papai Noel entende, pela voz, onde a pessoa mora. python testes/testar_passeio.py [--mapa] (com --mapa consulta o mapa de verdade)"""
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "motor"))
import passeio as ps  # noqa: E402


def lugar(nome, regiao, cidade, estado, lat, lon, br=True):
    return {"nome": nome, "regiao": regiao, "cidade": cidade, "estado": estado, "lat": lat, "lon": lon, "br": br, "n": ps.plano(nome), "osm": True}


FALSO = {"copacabana": [lugar("Copacabana", "Rio de Janeiro", "rio de janeiro", "rio de janeiro", -22.97, -43.18)],
         "ipanema": [lugar("Ipanema", "Rio de Janeiro", "rio de janeiro", "rio de janeiro", -22.98, -43.2), lugar("Ipanema", "Porto Alegre", "porto alegre", "rio grande do sul", -30.1, -51.2)],
         "madureira": [lugar("Madureira", "Rio de Janeiro", "rio de janeiro", "rio de janeiro", -22.87, -43.34), lugar("Madureira", "Caxias do Sul", "caxias do sul", "rio grande do sul", -29.1, -51.1)],
         "campo grande rio de janeiro": [lugar("Campo Grande", "Rio de Janeiro", "rio de janeiro", "rio de janeiro", -22.9, -43.56)],
         "centro": [lugar("Centro", c, ps.plano(c), "", -20 - i, -43) for i, c in enumerate(["Niterói", "Maricá", "Itu", "Bauru"])],
         "centro niteroi": [lugar("Centro", "Niterói", "niteroi", "rio de janeiro", -22.89, -43.12)],
         "lisboa": [lugar("Lisboa", "Portugal", "", "lisboa", 38.7, -9.1, False)]}
mapa = ps.no_mapa if "--mapa" in sys.argv else lambda b, brasil=True: [x for x in FALSO.get(b, []) if x["br"] or not brasil]
CASOS = [  # o que a pessoa diz, em ordem -> o que tem de acontecer
    (["Eu moro em Niterói."], "ir Niterói/Rio de Janeiro"), (["Copacabana!"], "ir Copacabana"), (["Moro lá em Copacabana, Papai Noel."], "ir Copacabana"), (["São Paulo, né?"], "ir São Paulo/São Paulo"), (["No Rio."], "ir Rio de Janeiro"),
    (["Moro no bairro de Madureira"], "ir Madureira/Rio de Janeiro"), (["Campo Grande, no Rio"], "ir Campo Grande/Rio de Janeiro"), (["Campo Grande"], "ir Campo Grande/Mato Grosso do Sul"), (["Bom Jesus"], "perguntar"), (["Bom Jesus", "Piauí"], "ir Bom Jesus/Piauí"),
    (["Ipanema"], "perguntar"), (["Ipanema", "O do Rio de Janeiro"], "ir Ipanema/Rio de Janeiro"), (["Ipanema", "o segundo"], "ir Ipanema/Porto Alegre"), (["Ipanema", "Minas"], "ir Ipanema/Minas Gerais"), (["Centro", "Niterói"], "ir Centro/Niterói"),
    (["Eu moro em Nitéroi, no estado do Rio de Janeiro"], "ir Niterói/Rio de Janeiro"), (["Nova Iguassu"], "ir Nova Iguaçu"), (["Lisboa"], "ir Lisboa/Portugal"), (["Não quero falar"], "desistir"), (["Não"], "desistir"), (["Toca uma música"], "outro"),
    (["blá blá xpto"], "perguntar"), (["xpto", "zzzz", "qqqq"], "desistir"), (["Belo Horizonte, Minas Gerais"], "ir Belo Horizonte/Minas"), (["A gente mora em São Gonçalo, no Rio"], "ir São Gonçalo/Rio de Janeiro"),
]
ruins = 0
for falas, espera in CASOS:
    v = ps.Viagem()
    for f in falas:
        q, r = v.ouvir(f, mapa)
    deu = f"{q} {r['nome']}/{r['regiao']}" if q == "ir" else f"{q} {r}"
    ok = deu.startswith(espera)
    ruins += not ok
    print(("ok   " if ok else "ERRO ") + " | ".join(falas) + "  ->  " + deu)
print("\nTudo certo." if not ruins else f"\n{ruins} errado(s).")
sys.exit(bool(ruins))
