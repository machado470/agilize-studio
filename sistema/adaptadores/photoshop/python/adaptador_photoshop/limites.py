"""Limites operacionais (arquivo fixo ..\\..\\limites.json) e estimativa de memória.
Os mesmos valores são relidos pelo ES3 (jsx\\ps-validar.jsx), que ainda aplica tetos absolutos próprios."""
import os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ADAPTADOR = os.path.normpath(os.path.join(AQUI, "..", ".."))
RAIZ = os.path.normpath(os.path.join(ADAPTADOR, "..", "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo", "python"))
from nucleo import config  # noqa: E402

ARQUIVO = os.path.join(ADAPTADOR, "limites.json")
# tetos absolutos (iguais aos de jsx\ps-validar.jsx): limites.json nunca pode passar disto
TETO = {"lado_max_px": 30000, "area_max_px": 300000000, "paginas_max": 100, "resolucao_max": 3000,
        "memoria_estimada_max_mb": 4096, "operacoes_max": 2000, "texto_tamanho_max_px": 1296}


def carregar():
    L = config.ler_json(ARQUIVO)
    for k, teto in TETO.items():
        if L[k] > teto:
            raise ValueError("limites.json: %s=%s passa do teto absoluto %s" % (k, L[k], teto))
    return L


def memoria_estimada_mb(documento, operacoes):
    """camadas de pixels (fundo + luz + efeito + imagem) × RGBA + máscaras, × 2 pelo histórico. Mesma fórmula do ES3."""
    n_px = sum(1 for o in operacoes if o["op"] in ("luz", "efeito", "imagem"))
    n_masc = sum(1 for o in operacoes if o["op"] == "mascara" or (o["op"] == "imagem" and o.get("ajuste", "conter") == "cobrir"))
    return documento["largura"] * documento["altura"] * (4 * (1 + n_px) + n_masc) * 2 / 1048576
