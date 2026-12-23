"""Cria falas de convidados SINTÉTICAS (Kokoro, outras vozes) para medir escuta. Nada do microfone."""
import sys, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "noel3d" / "motor"))
import numpy as np, voz
D = Path(__file__).parent / "motor_dados"; D.mkdir(exist_ok=True)
F = ["Oi Papai Noel, meu nome é Pedro.", "Sim.", "Eu quero ver as renas!", "Eu gostaria muito de uma televisão.",
     "Quero uma bicicleta azul e uma boneca.", "Não, prefiro as luvas mágicas.", "Quantos anos você tem?",
     "Eu me chamo Valentina e tenho seis anos.", "Tchau Papai Noel, até o ano que vem.", "Coloca o gorro verde em mim.",
     "O que as renas comem?", "Eu queria um carrinho de controle remoto."]
v = voz.Voz(4); v.carregar(); k = v._k
nomes = [n for n in k.voices.keys() if n[0] == "p"]; print(nomes)
rng = np.random.default_rng(1)
def para16(a, fator=1.):
    n = int(len(a) * 16000 / 24000 / fator)
    x = np.linspace(0, len(a) - 1, n)
    return np.interp(x, np.arange(len(a)), np.convolve(a, np.ones(2) / 2, "same")).astype("f4")
def musica(n):
    """Acordes com batida, parecido com música natalina ao fundo."""
    t = np.arange(n) / 16000; y = np.zeros(n)
    for c, base in enumerate([(262, 330, 392), (220, 262, 330), (175, 220, 262), (196, 247, 294)]):
        g = ((t // 1.2).astype(int) % 4) == c
        for f in base:
            for h in (1, 2, 3): y += g * np.sin(2 * np.pi * f * h * t) / h
    y *= .5 + .5 * np.exp(-((t % .6) * 6)); y += rng.normal(0, .3, n) * np.exp(-((t % .3) * 40))
    return (y / np.sqrt(np.mean(y ** 2))).astype("f4")
lista = []
for i, f in enumerate(F):
    quem = "pf_dora" if i % 2 == 0 else "pm_alex"
    a, _ = k.create(f, voice=quem, speed=1.05, lang="pt-br")
    crianca = i % 3 == 0
    a = para16(a, 1.22 if crianca else 1.)           # tom mais agudo, como criança
    eco = np.zeros(len(a) + 4000, "f4"); eco[:len(a)] = a
    for d, g in ((700, .3), (1600, .2), (3100, .12)): eco[d:d + len(a)] += g * a
    a = eco / np.abs(eco).max() * .25                  # distância e sala
    s = np.concatenate([np.zeros(8000, "f4"), a, np.zeros(24000, "f4")])
    limpo = s + rng.normal(0, .0015, len(s)).astype("f4")
    rms = np.sqrt(np.mean(a ** 2))
    comm = s + musica(len(s)) * rms * .3               # música ~10 dB abaixo da voz
    for nome, x in (("limpo", limpo), ("musica", comm)):
        (D / f"{i:02d}_{nome}.wav").write_bytes(voz.para_wav(x, 16000))
    lista.append(dict(i=i, texto=f, voz=quem, crianca=crianca, fim_fala=(8000 + len(a)) / 16000))
(D / "musica.wav").write_bytes(voz.para_wav(musica(16000 * 30) * .03, 16000))
(D / "frases.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(lista), "frases")
