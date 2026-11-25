"""Validação de parâmetros. Cada função devolve o próprio valor ou lança NucleoErro.
None (Python) e null/undefined (ES3) contam como ausente. Inteiro = número sem parte fracionária
(ES3 não distingue 2 de 2.0)."""
import math
from .erros import erro


def _ausente(v, nome):
    if v is None:
        raise erro("CAMPO_AUSENTE", "'%s' é obrigatório" % nome, {"campo": nome})


def _eh_numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def numero(v, nome, minimo=None, maximo=None):
    _ausente(v, nome)
    if not _eh_numero(v):
        raise erro("TIPO_INVALIDO", "'%s' deve ser número" % nome, {"campo": nome})
    if not math.isfinite(v):
        raise erro("VALOR_INVALIDO", "'%s' deve ser finito" % nome, {"campo": nome})
    if minimo is not None and v < minimo:
        raise erro("FORA_DO_LIMITE", "'%s' menor que %s" % (nome, minimo), {"campo": nome, "valor": v, "minimo": minimo})
    if maximo is not None and v > maximo:
        raise erro("FORA_DO_LIMITE", "'%s' maior que %s" % (nome, maximo), {"campo": nome, "valor": v, "maximo": maximo})
    return v


def inteiro(v, nome, minimo=None, maximo=None):
    numero(v, nome, minimo, maximo)
    if math.floor(v) != v:
        raise erro("TIPO_INVALIDO", "'%s' deve ser inteiro" % nome, {"campo": nome, "valor": v})
    return v


def texto(v, nome, nao_vazio=False):
    _ausente(v, nome)
    if not isinstance(v, str):
        raise erro("TIPO_INVALIDO", "'%s' deve ser texto" % nome, {"campo": nome})
    if nao_vazio and v.strip(" \t\r\n") == "":
        raise erro("VALOR_INVALIDO", "'%s' não pode ser vazio" % nome, {"campo": nome})
    return v


def booleano(v, nome):
    _ausente(v, nome)
    if not isinstance(v, bool):
        raise erro("TIPO_INVALIDO", "'%s' deve ser verdadeiro/falso" % nome, {"campo": nome})
    return v


def um_de(v, nome, opcoes):
    _ausente(v, nome)
    for o in opcoes:
        if o == v and type(o) is type(v):
            return v
    raise erro("VALOR_INVALIDO", "'%s' fora das opções" % nome, {"campo": nome, "valor": v, "opcoes": list(opcoes)})


def objeto(v, nome, obrigatorios=None):
    _ausente(v, nome)
    if not isinstance(v, dict):
        raise erro("TIPO_INVALIDO", "'%s' deve ser objeto" % nome, {"campo": nome})
    for c in obrigatorios or []:
        if v.get(c) is None:
            raise erro("CAMPO_AUSENTE", "'%s.%s' é obrigatório" % (nome, c), {"campo": nome + "." + c})
    return v


def lista(v, nome, min_itens=0):
    _ausente(v, nome)
    if not isinstance(v, list):
        raise erro("TIPO_INVALIDO", "'%s' deve ser lista" % nome, {"campo": nome})
    if len(v) < min_itens:
        raise erro("FORA_DO_LIMITE", "'%s' precisa de %d item(ns)" % (nome, min_itens), {"campo": nome, "minimo": min_itens})
    return v
