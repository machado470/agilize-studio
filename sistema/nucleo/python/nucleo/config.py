"""Leitura e validação de configurações (contratos em sistema\\nucleo\\contratos\\).
A validação de esquema REUTILIZA o validador de sistema\\identidade (mesmo subconjunto de JSON Schema
que valida o marca.json). Palavras suportadas: identidade.PALAVRAS_SUPORTADAS (type, required, properties,
additionalProperties objeto ou false, items, enum, pattern, minimum/maximum, exclusiveMinimum/exclusiveMaximum,
minLength/maxLength, minItems/maxItems, minProperties, $ref). Um contrato com qualquer outra palavra é RECUSADO
(CONFIG_INVALIDA), para nenhuma regra ser ignorada em silêncio. Chaves '_...' são anotações e nunca são validadas.

Por desenho, a validação COMPLETA roda no Python, antes de chamar o programa Adobe; o ES3 só confere
JSON e esquema/versão (analisar). Ver README, 'Compatibilidade'."""
import os
from .erros import erro
from . import validacao as v
from .jsonc import analisar as _analisar
from .cores import _identidade   # módulo identidade já carregado (reuso do validador)

CONTRATOS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "contratos"))


def ler_json(caminho):
    v.texto(caminho, "caminho", True)
    if not os.path.isfile(caminho):
        raise erro("ARQUIVO_AUSENTE", "não encontrado: %s" % caminho, {"caminho": caminho})
    with open(caminho, "rb") as f:
        bruto = f.read()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise erro("JSON_INVALIDO", "arquivo não está em UTF-8", {"caminho": caminho, "posicao": e.start})
    try:
        return _analisar(texto)
    except Exception as e:  # noqa: BLE001
        if hasattr(e, "contexto"):
            e.contexto["caminho"] = caminho
        raise


def analisar(texto, esquema_id):
    """texto JSON → dados, conferindo o campo 'esquema' (mesma função do ES3)."""
    v.texto(esquema_id, "esquema_id", True)
    dados = _analisar(texto)
    v.objeto(dados, "config")
    if dados.get("esquema") != esquema_id:
        raise erro("ESQUEMA_INCOMPATIVEL", "esperado '%s'" % esquema_id, {"esperado": esquema_id, "recebido": dados.get("esquema")})
    return dados


def validar(dados, esquema):
    v.objeto(esquema, "esquema")
    ruins = _identidade.palavras_nao_suportadas(esquema)
    if ruins:
        raise erro("CONFIG_INVALIDA", "o contrato usa regra que o validador não aplica", {"erros": ruins, "motivo": "contrato_nao_suportado"})
    erros = []
    _identidade._checar(dados, esquema, esquema, "config", erros)
    if erros:
        raise erro("CONFIG_INVALIDA", "%d problema(s) no contrato" % len(erros), {"erros": erros})
    return dados


def contrato(nome):
    """carrega sistema\\nucleo\\contratos\\<nome>.json"""
    v.texto(nome, "contrato", True)
    return ler_json(os.path.join(CONTRATOS, nome + ".json"))


def carregar(caminho, nome_contrato):
    """lê, confere esquema/versão e valida contra o contrato. Devolve os dados (sem resolver tokens)."""
    esq = contrato(nome_contrato)
    dados = ler_json(caminho)
    v.objeto(dados, "config")
    if dados.get("esquema") != esq.get("$id"):
        raise erro("ESQUEMA_INCOMPATIVEL", "esperado '%s'" % esq.get("$id"),
                   {"esperado": esq.get("$id"), "recebido": dados.get("esquema"), "caminho": caminho})
    return validar(dados, esq)
