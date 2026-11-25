"""Páginas, margens, zonas seguras e grade de colunas. Sem valores fixos: dimensões e margens vêm
do formato e dos tokens da marca; colunas e medianiz são escolha de composição (vêm do chamador)."""
import math
from .erros import erro
from . import validacao as v
from . import geometria as g

LADOS = ["esquerda", "topo", "direita", "base"]


def margens(m):
    """número único (os 4 lados) ou {topo, direita, base, esquerda}."""
    if isinstance(m, (int, float)) and not isinstance(m, bool):
        v.numero(m, "margens", 0)
        return {"esquerda": m, "topo": m, "direita": m, "base": m}
    v.objeto(m, "margens", LADOS)
    return {l: v.numero(m[l], "margens." + l, 0) for l in LADOS}


def pagina(numero, largura, altura):
    """retângulo da página 'numero' (1, 2, ...) num documento com as páginas lado a lado."""
    v.inteiro(numero, "numero", 1); v.numero(largura, "largura", 1); v.numero(altura, "altura", 1)
    return g.retangulo((numero - 1) * largura, 0, largura, altura)


def area_util(pag, m):
    p = g.validar_retangulo(pag, "pagina"); mm = margens(m)
    lg = p["largura"] - mm["esquerda"] - mm["direita"]; al = p["altura"] - mm["topo"] - mm["base"]
    if lg <= 0 or al <= 0:
        raise erro("GEOMETRIA_INVALIDA", "margens maiores que a página", {"pagina": p, "margens": mm})
    return g.retangulo(p["x"] + mm["esquerda"], p["y"] + mm["topo"], lg, al)


def colunas(area, quantidade, medianiz):
    a = g.validar_retangulo(area, "area"); v.inteiro(quantidade, "quantidade", 1); v.numero(medianiz, "medianiz", 0)
    lg = (a["largura"] - medianiz * (quantidade - 1)) / quantidade
    if lg <= 0:
        raise erro("GEOMETRIA_INVALIDA", "colunas não cabem na área", {"quantidade": quantidade, "medianiz": medianiz})
    return [g.retangulo(a["x"] + i * (lg + medianiz), a["y"], lg, a["altura"]) for i in range(quantidade)]


def vao(cols, inicio, quantidade):
    """retângulo que cobre 'quantidade' colunas a partir da coluna 'inicio' (1, 2, ...)."""
    v.lista(cols, "colunas", 1); v.inteiro(inicio, "inicio", 1); v.inteiro(quantidade, "quantidade", 1)
    fim = inicio + quantidade - 1
    if fim > len(cols):
        raise erro("FORA_DO_LIMITE", "vão passa da última coluna", {"inicio": inicio, "quantidade": quantidade, "colunas": len(cols)})
    a, b = g.validar_retangulo(cols[inicio - 1]), g.validar_retangulo(cols[fim - 1])
    return g.de_limites(a["x"], a["y"], b["x"] + b["largura"], b["y"] + b["altura"])


def verificar_dentro(r, zona):
    """lista de violações [{lado, excesso}] na ordem esquerda, topo, direita, base; vazia = dentro."""
    lr, lz = g.limites(r), g.limites(zona)
    exc = {"esquerda": lz["esquerda"] - lr["esquerda"], "topo": lz["topo"] - lr["topo"],
           "direita": lr["direita"] - lz["direita"], "base": lr["base"] - lz["base"]}
    return [{"lado": l, "excesso": exc[l]} for l in LADOS if exc[l] > 0]


def paginas_tocadas(r, largura_pagina):
    """números das páginas que o retângulo ocupa; mais de um = cruza a divisa entre slides."""
    rr = g.validar_retangulo(r); v.numero(largura_pagina, "largura_pagina", 1)
    # math.floor(a / b), não a // b: é a mesma conta do Math.floor do ES3
    p1 = int(math.floor(rr["x"] / largura_pagina)) + 1
    fim = rr["x"] + rr["largura"]
    p2 = p1 if rr["largura"] == 0 else int(math.ceil(fim / largura_pagina))
    return list(range(p1, max(p1, p2) + 1))


def montar_formato(config, resolvedor):
    """config 'agilize-studio/formato-producao@1' já validada + resolvedor de tokens da marca →
    páginas com zona segura e colunas. Largura/altura/margem vêm SEMPRE dos tokens da marca."""
    v.objeto(config, "formato", ["id", "formato_marca", "paginas"])
    fm = v.texto(config["formato_marca"], "formato.formato_marca", True)
    n = v.inteiro(config["paginas"], "formato.paginas", 1)
    lg = v.numero(resolvedor.valor("formato-%s-largura" % fm), "largura", 1)
    al = v.numero(resolvedor.valor("formato-%s-altura" % fm), "altura", 1)
    mg = resolvedor.valor(config.get("margem_token") or "margem-segura")
    gr = config.get("grade") or {"colunas": 1, "medianiz_px": 0}
    v.objeto(gr, "formato.grade", ["colunas", "medianiz_px"])
    pags = []
    for i in range(1, n + 1):
        p = pagina(i, lg, al); z = area_util(p, mg)
        pags.append({"numero": i, "pagina": p, "zona_segura": z, "colunas": colunas(z, gr["colunas"], gr["medianiz_px"])})
    return {"id": config["id"], "marca": resolvedor.marca(), "largura": lg, "altura": al,
            "documento": g.retangulo(0, 0, lg * n, al), "paginas": pags}
