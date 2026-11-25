"""Alinhamento, distribuição e empilhamento. Só calcula posições; quem move camadas é o adaptador."""
from .erros import erro
from . import validacao as v
from . import geometria as g

HORIZONTAL = ["esquerda", "centro", "direita"]
VERTICAL = ["topo", "meio", "base"]


def alinhar(r, referencia, horizontal=None, vertical=None):
    a, ref = g.validar_retangulo(r), g.validar_retangulo(referencia, "referencia")
    x, y = a["x"], a["y"]
    if horizontal is not None:
        v.um_de(horizontal, "horizontal", HORIZONTAL)
        x = {"esquerda": ref["x"], "centro": ref["x"] + (ref["largura"] - a["largura"]) / 2.0,
             "direita": ref["x"] + ref["largura"] - a["largura"]}[horizontal]
    if vertical is not None:
        v.um_de(vertical, "vertical", VERTICAL)
        y = {"topo": ref["y"], "meio": ref["y"] + (ref["altura"] - a["altura"]) / 2.0,
             "base": ref["y"] + ref["altura"] - a["altura"]}[vertical]
    return g.retangulo(x, y, a["largura"], a["altura"])


def distribuir(rets, eixo, inicio, fim, modo="espaco"):
    """'espaco': espaços iguais entre os elementos, do início ao fim (1 elemento = centralizado);
    'centros': centros em intervalos iguais. A ordem da lista é preservada."""
    if modo is None:
        modo = "espaco"
    v.lista(rets, "retangulos", 1); v.um_de(eixo, "eixo", ["x", "y"])
    v.numero(inicio, "inicio"); v.numero(fim, "fim"); v.um_de(modo, "modo", ["espaco", "centros"])
    if fim < inicio:
        raise erro("GEOMETRIA_INVALIDA", "fim antes do início", {"inicio": inicio, "fim": fim})
    rs = [g.validar_retangulo(r) for r in rets]
    tam = "largura" if eixo == "x" else "altura"
    n, saida = len(rs), []
    if modo == "espaco":
        total = sum(r[tam] for r in rs)
        if total > fim - inicio:
            raise erro("GEOMETRIA_INVALIDA", "os elementos não cabem no intervalo", {"total": total, "intervalo": fim - inicio})
        if n == 1:
            pos = [inicio + (fim - inicio - total) / 2.0]
        else:
            esp = (fim - inicio - total) / (n - 1); pos, p = [], inicio
            for r in rs:
                pos.append(p); p = p + r[tam] + esp
    else:
        pos = [inicio + (fim - inicio) * (2 * i + 1) / (2.0 * n) - rs[i][tam] / 2.0 for i in range(n)]
    for r, p in zip(rs, pos):
        q = dict(r); q[eixo] = p; saida.append(q)
    return saida


def empilhar(alturas, topo, espacamento):
    """posições y de blocos empilhados de cima para baixo."""
    v.lista(alturas, "alturas", 1); v.numero(topo, "topo"); v.numero(espacamento, "espacamento", 0)
    ys, y = [], topo
    for i, a in enumerate(alturas):
        v.numero(a, "alturas[%d]" % i, 0); ys.append(y); y = y + a + espacamento
    return ys
