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


def _inter(a, b):
    """área da interseção de dois retângulos (x0, y0, x1, y1)."""
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def _r4(r):
    return (r["x"], r["y"], r["x"] + r["largura"], r["y"] + r["altura"])


def tamanho_png(caminho):
    """(largura, altura) lidos do cabeçalho IHDR de um PNG; None para outros formatos ou arquivo ilegível."""
    try:
        with open(caminho, "rb") as f:
            b = f.read(24)
        if len(b) == 24 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR":
            return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    except OSError:
        pass
    return None


def memoria_estimada_mb(documento, operacoes):
    """P1.3.5 · estimativa por ÁREA (mesma fórmula do ES3, jsx\\ps-validar.jsx), × 2 pelo histórico:
      fundo do documento (RGBA) + Σ camadas de pixels pela área que ocupam + Σ máscaras (1 byte, documento inteiro).
      · luz: retângulo ampliado em 3× o desfoque, ∩ 'recortar_em', ∩ documento;
      · efeito: 'recortar_em' ∩ documento (sem recorte: o documento inteiro);
      · imagem: caixa ∩ documento + a fonte incorporada (pixels do PNG lidos do cabeçalho; outro formato: o documento inteiro).
    Antes (P1.3.3) cada camada contava como o documento inteiro: num carrossel de 5 páginas isso superestimava ~5×
    e recusava peças reais (a R4 tem ~60 camadas de pixels, quase todas confinadas a uma página)."""
    D = (0.0, 0.0, float(documento["largura"]), float(documento["altura"]))
    area_doc = D[2] * D[3]
    px, masc = area_doc, 0.0
    for o in operacoes:                                       # operações RESOLVIDAS (coordenadas absolutas, caminhos absolutos)
        def ret(k):
            return _r4(o[k])
        t = o["op"]
        if t == "luz":
            r, b = ret("retangulo"), 3.0 * o.get("desfoque_px", 0)
            r = (r[0] - b, r[1] - b, r[2] + b, r[3] + b)
            a = _inter(r, ret("recortar_em")) if "recortar_em" in o else None
            px += min(a if a is not None else _inter(r, D), _inter(r, D))
        elif t == "efeito":
            px += _inter(ret("recortar_em"), D) if "recortar_em" in o else area_doc
        elif t == "imagem":
            px += _inter(ret("caixa"), D)
            n = tamanho_png(o["arquivo"]) if isinstance(o.get("arquivo"), str) else None
            px += min(float(n[0] * n[1]), area_doc * 4) if n else area_doc
        if t == "mascara" or (t == "imagem" and o.get("ajuste", "conter") == "cobrir"):
            masc += area_doc
    return (4 * px + masc) * 2 / 1048576
