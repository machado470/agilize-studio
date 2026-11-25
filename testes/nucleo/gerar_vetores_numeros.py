"""Gera testes\\nucleo\\vetores\\05-numeros.json (formatação de números isolada da leitura de texto).
Reproduzível: semente fixa. O esperado é o repr do Python (shortest round-trip de David Gay).
Uso: py testes\\nucleo\\gerar_vetores_numeros.py   (recusa sobrescrever; apague o arquivo antes, se for o caso)"""
import json, math, os, random, sys

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo", "python"))
from nucleo import jsonc  # noqa: E402

DESTINO = os.path.join(RAIZ, "testes", "nucleo", "vetores", "05-numeros.json")
INTERESSE = ["0.95", "1.44", "0.1", "0.2", "0.3", "4.35", "19.682627652657427", "2.86", "1e-7", "1234.5678901234567",
             "123456789.12345679", "0.000001234567890123456", "8.881784197001252e-16", "1.7976931348623157e308",
             "2.2250738585072014e-308", "5e-300", "33.333333333333336", "88.993", "106.56", "0.0722", "0.7152", "0.2126",
             "1048576.5", "4503599627370497", "9007199254740991.5", "1e22", "1e23"]


def decompor(x):
    m, e = math.frexp(abs(x)); mant = int(m * 2 ** 53)
    return mant >> 26, mant & (2 ** 26 - 1), e - 53


def main():
    if os.path.exists(DESTINO):
        sys.exit("já existe (não sobrescrevo): " + DESTINO)
    rnd = random.Random(20261125)
    amostras = [(1 if rnd.random() < 0.5 else -1, rnd.randrange(2 ** 26, 2 ** 27), rnd.randrange(0, 2 ** 26), rnd.randrange(-1000, 960))
                for _ in range(300)]
    amostras += [(1,) + decompor(float(t)) for t in INTERESSE]
    linhas = []
    for n, (sg, hi, lo, e) in enumerate(amostras):
        x = sg * math.ldexp(hi * 2 ** 26 + lo, e)
        linhas.append(json.dumps({"id": "num-%03d" % (n + 1), "f": "json.numero_texto", "a": [{"$double": [sg, hi, lo, e]}],
                                  "r": jsonc.numero_texto(x)}))
    sobre = ("Formatação de números isolada da leitura de texto: cada número é montado EXATAMENTE a partir de sinal, "
             "mantissa (hi*2^26+lo) e expoente; o esperado é o repr do Python. 300 aleatórios (semente 20261125) + "
             "%d valores de interesse. Gerado por testes/nucleo/gerar_vetores_numeros.py." % len(INTERESSE))
    with open(DESTINO, "w", encoding="utf-8", newline="\n") as f:
        f.write('{\n "_sobre": %s,\n "vetores": [\n  ' % json.dumps(sobre, ensure_ascii=False) + ",\n  ".join(linhas) + "\n ]\n}\n")
    print("%d vetores em %s" % (len(linhas), DESTINO))


if __name__ == "__main__":
    main()
