"""Geometria e unidades. Retângulo = {x, y, largura, altura} em px, origem no canto superior esquerdo.
Arredondamento meio-para-longe-do-zero, idêntico no ES3 (o round() do Python é bancário e o Math.round
do JS arredonda -2.5 para -2 — nenhum dos dois serve para resultados iguais nas duas linguagens)."""
import math
from .erros import erro
from . import validacao as v

UNIDADES = ["px", "pt", "mm", "cm", "in"]
_POR_POLEGADA = {"pt": 72.0, "mm": 25.4, "cm": 2.54, "in": 1.0}


def arredondar(x, casas=0):
    if casas is None:
        casas = 0
    v.numero(x, "valor")
    v.inteiro(casas, "casas", 0, 10)
    f = math.pow(10, casas)
    s = -1 if x < 0 else 1
    return s * math.floor(abs(x) * f + 0.5) / f


def converter(valor, de, para, ppi=72):
    if ppi is None:
        ppi = 72
    v.numero(valor, "valor")
    for nome, u in (("de", de), ("para", para)):
        v.texto(u, nome)
        if u not in UNIDADES:
            raise erro("UNIDADE_INVALIDA", "unidade '%s' desconhecida" % u, {"campo": nome, "valor": u, "opcoes": UNIDADES})
    v.numero(ppi, "ppi", 1)
    if de == para:
        return valor
    pol = valor / ppi if de == "px" else valor / _POR_POLEGADA[de]
    return pol * ppi if para == "px" else pol * _POR_POLEGADA[para]


def retangulo(x, y, largura, altura):
    v.numero(x, "x"); v.numero(y, "y"); v.numero(largura, "largura"); v.numero(altura, "altura")
    if largura < 0 or altura < 0:
        raise erro("GEOMETRIA_INVALIDA", "largura e altura não podem ser negativas", {"largura": largura, "altura": altura})
    return {"x": x, "y": y, "largura": largura, "altura": altura}


def validar_retangulo(r, nome="retangulo"):
    v.objeto(r, nome, ["x", "y", "largura", "altura"])
    return retangulo(r["x"], r["y"], r["largura"], r["altura"])


def de_limites(esquerda, topo, direita, base):
    v.numero(esquerda, "esquerda"); v.numero(topo, "topo"); v.numero(direita, "direita"); v.numero(base, "base")
    if direita < esquerda or base < topo:
        raise erro("GEOMETRIA_INVALIDA", "limites invertidos", {"esquerda": esquerda, "topo": topo, "direita": direita, "base": base})
    return {"x": esquerda, "y": topo, "largura": direita - esquerda, "altura": base - topo}


def limites(r):
    r = validar_retangulo(r)
    return {"esquerda": r["x"], "topo": r["y"], "direita": r["x"] + r["largura"], "base": r["y"] + r["altura"]}


def centro(r):
    r = validar_retangulo(r)
    return {"x": r["x"] + r["largura"] / 2.0, "y": r["y"] + r["altura"] / 2.0}


def deslocar(r, dx, dy):
    r = validar_retangulo(r); v.numero(dx, "dx"); v.numero(dy, "dy")
    return {"x": r["x"] + dx, "y": r["y"] + dy, "largura": r["largura"], "altura": r["altura"]}


def uniao(rets):
    v.lista(rets, "retangulos", 1)
    ls = [limites(r) for r in rets]
    return de_limites(min(l["esquerda"] for l in ls), min(l["topo"] for l in ls),
                      max(l["direita"] for l in ls), max(l["base"] for l in ls))


def intersecao(a, b):
    la, lb = limites(a), limites(b)
    e, t = max(la["esquerda"], lb["esquerda"]), max(la["topo"], lb["topo"])
    d, ba = min(la["direita"], lb["direita"]), min(la["base"], lb["base"])
    if d <= e or ba <= t:
        return None
    return de_limites(e, t, d, ba)


def contem(externo, interno):
    le, li = limites(externo), limites(interno)
    return (li["esquerda"] >= le["esquerda"] and li["topo"] >= le["topo"]
            and li["direita"] <= le["direita"] and li["base"] <= le["base"])


def escala_para_caber(largura, altura, max_largura, max_altura, ampliacao_max_pct=100):
    """fator para caber em max_largura × max_altura; nunca passa de ampliacao_max_pct/100
    (com o token 'ampliacao-max-pct' = 100, um elemento nunca é ampliado)."""
    if ampliacao_max_pct is None:
        ampliacao_max_pct = 100
    v.numero(largura, "largura"); v.numero(altura, "altura")
    if largura <= 0 or altura <= 0:
        raise erro("GEOMETRIA_INVALIDA", "tamanho original deve ser positivo", {"largura": largura, "altura": altura})
    v.numero(max_largura, "max_largura", 0); v.numero(max_altura, "max_altura", 0)
    v.numero(ampliacao_max_pct, "ampliacao_max_pct", 0)
    return min(max_largura / largura, max_altura / altura, ampliacao_max_pct / 100.0)
