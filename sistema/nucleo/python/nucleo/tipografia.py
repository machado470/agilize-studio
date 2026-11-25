"""Regras tipográficas independentes do programa. Os limites vêm dos tokens 'tipo-<papel>-<limite>'
da marca (camada padrão, protegida contra a campanha); a medição do texto é feita pelo adaptador.
Verificações devolvem ACHADOS (lista, para o QA); só o ajuste impossível lança erro."""
import math
from .erros import erro
from . import validacao as v
from .geometria import arredondar

_SUFIXOS = ["ideal-max", "max-linhas", "min", "max", "ideal"]   # mais longos primeiro


def regras_de_tokens(resolvedor):
    regras = {}
    for nome in resolvedor.nomes():
        if not nome.startswith("tipo-"):
            continue
        for suf in _SUFIXOS:
            if nome.endswith("-" + suf) and len(nome) > len("tipo-") + len(suf) + 1:
                papel = nome[len("tipo-"):-(len(suf) + 1)]
                regras.setdefault(papel, {})[suf.replace("-", "_")] = resolvedor.valor(nome)
                break
    return regras


def _regra(regras, papel):
    v.objeto(regras, "regras"); v.texto(papel, "papel", True)
    if papel not in regras:
        raise erro("VALOR_INVALIDO", "papel tipográfico sem regra na marca: %s" % papel, {"papel": papel, "papeis": sorted(regras)})
    return regras[papel]


def verificar_tamanho(regras, papel, tamanho_px):
    r = _regra(regras, papel); v.numero(tamanho_px, "tamanho_px", 0)
    achados = []
    def ach(nivel, codigo, limite):
        achados.append({"nivel": nivel, "codigo": codigo, "papel": papel, "valor": tamanho_px, "limite": limite})
    if "min" in r and tamanho_px < r["min"]:
        ach("erro", "ABAIXO_DO_MINIMO", r["min"])
    if "max" in r and tamanho_px > r["max"]:
        ach("erro", "ACIMA_DO_MAXIMO", r["max"])
    elif "ideal_max" in r and tamanho_px > r["ideal_max"]:
        ach("aviso", "ACIMA_DO_IDEAL", r["ideal_max"])
    return achados


def verificar_linhas(regras, papel, linhas):
    r = _regra(regras, papel); v.inteiro(linhas, "linhas", 0)
    if "max_linhas" in r and linhas > r["max_linhas"]:
        return [{"nivel": "erro", "codigo": "LINHAS_DEMAIS", "papel": papel, "valor": linhas, "limite": r["max_linhas"]}]
    return []


def ajustar_ao_espaco(tamanho, largura_medida, largura_disponivel, minimo, passo=1):
    """maior tamanho ≤ 'tamanho', múltiplo de 'passo', cuja largura cabe (escala linear da medida).
    Nunca amplia. Abaixo do mínimo → TEXTO_NAO_CABE (o texto reprova; não encolhe além da regra)."""
    if passo is None:
        passo = 1
    v.numero(tamanho, "tamanho"); v.numero(largura_medida, "largura_medida"); v.numero(largura_disponivel, "largura_disponivel")
    v.numero(minimo, "minimo", 0); v.numero(passo, "passo")
    for nome, x in (("tamanho", tamanho), ("largura_medida", largura_medida), ("largura_disponivel", largura_disponivel), ("passo", passo)):
        if x <= 0:
            raise erro("FORA_DO_LIMITE", "'%s' deve ser positivo" % nome, {"campo": nome, "valor": x})
    if largura_medida <= largura_disponivel:
        return tamanho
    alvo = tamanho * largura_disponivel / largura_medida
    ajustado = arredondar(math.floor(alvo / passo) * passo, 4)
    if ajustado < minimo:
        raise erro("TEXTO_NAO_CABE", "o texto precisaria de %s px (mínimo %s)" % (arredondar(alvo, 2), minimo),
                   {"necessario": arredondar(alvo, 4), "minimo": minimo})
    return ajustado


def rastreamento_px(milesimos_em, tamanho_px):
    """rastreamento do Photoshop/Illustrator (milésimos de eme) → px."""
    v.numero(milesimos_em, "milesimos_em"); v.numero(tamanho_px, "tamanho_px", 0)
    return milesimos_em * tamanho_px / 1000.0


def entrelinha_px(tamanho_px, fator):
    v.numero(tamanho_px, "tamanho_px", 0); v.numero(fator, "fator", 0)
    return arredondar(tamanho_px * fator, 2)
