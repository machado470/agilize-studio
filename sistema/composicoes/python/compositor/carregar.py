"""Carga e validação estrutural de estilos, receitas e briefings (contratos em ..\\..\\contratos).
Herança de estilos ('herda'): resolvida em ordem, com DETECÇÃO DE CICLO; mescla profunda determinística
(objetos mesclam chave a chave; listas e valores simples substituem)."""
import copy, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
COMPOSICOES = os.path.normpath(os.path.join(AQUI, "..", ".."))
RAIZ = os.path.normpath(os.path.join(COMPOSICOES, "..", ".."))
for _p in (os.path.join(RAIZ, "sistema", "nucleo", "python"), os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "python")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from nucleo import config  # noqa: E402
from nucleo.erros import erro  # noqa: E402

CONTRATOS = os.path.join(COMPOSICOES, "contratos")
RECEITAS = os.path.join(COMPOSICOES, "receitas")
ESTILOS = os.path.join(RAIZ, "sistema", "estilos")
TIPOS_DE_PAGINA = ["capa", "problema", "conteudo", "metodo", "beneficios", "cta"]


def contrato(nome):
    return config.ler_json(os.path.join(CONTRATOS, nome + ".json"))


def validar(dados, nome):
    esq = contrato(nome)
    if not isinstance(dados, dict) or dados.get("esquema") != esq["$id"]:
        raise erro("ESQUEMA_INCOMPATIVEL", "esperado '%s'" % esq["$id"], {"esperado": esq["$id"], "recebido": dados.get("esquema") if isinstance(dados, dict) else None})
    return config.validar(dados, esq)


def mesclar(base, por_cima):
    if isinstance(base, dict) and isinstance(por_cima, dict):
        r = copy.deepcopy(base)
        for k in sorted(por_cima):
            r[k] = mesclar(base[k], por_cima[k]) if k in base else copy.deepcopy(por_cima[k])
        return r
    return copy.deepcopy(por_cima)


def _arquivo_estilo(eid, pastas):
    for p in pastas:
        c = os.path.join(p, eid, "estilo.json")
        if os.path.isfile(c):
            return c
    raise erro("ARQUIVO_AUSENTE", "estilo '%s' não encontrado" % eid, {"estilo": eid, "pastas": pastas})


def carregar_estilo(eid, pastas=None):
    """estilo com a herança resolvida (sem validar a mescla final — o compositor valida por formato e tipo de página)."""
    pastas = list(pastas or []) + [ESTILOS]
    cadeia, lidos, atual = [], [], eid
    while atual is not None:
        if atual in cadeia:
            raise erro("CONFIG_INVALIDA", "herança circular de estilos: %s" % " → ".join(cadeia + [atual]),
                       {"cadeia": cadeia + [atual], "motivo": "heranca_circular"})
        if len(cadeia) >= 8:
            raise erro("CONFIG_INVALIDA", "herança longa demais (máximo 8 níveis)", {"cadeia": cadeia})
        cadeia.append(atual)
        dados = config.ler_json(_arquivo_estilo(atual, pastas))
        if not isinstance(dados, dict) or dados.get("id") != atual:
            raise erro("CONFIG_INVALIDA", "o arquivo do estilo '%s' não declara o mesmo id" % atual, {"estilo": atual})
        lidos.append(dados)
        atual = dados.get("herda")
    efetivo = {}
    for d in reversed(lidos):                                # do ancestral para o filho
        efetivo = mesclar(efetivo, {k: v for k, v in d.items() if k != "herda"})
    efetivo["esquema"] = "agilize-studio/estilo@1"
    efetivo["id"] = eid
    validar(efetivo, "estilo.v1")                            # estrutura do estilo-base (campos desconhecidos, faixas)
    return efetivo, cadeia


def carregar_receita(tipo, pasta=None):
    r = config.ler_json(os.path.join(pasta or RECEITAS, tipo + ".json"))
    validar(r, "receita.v1")
    if r["id"] != tipo:
        raise erro("CONFIG_INVALIDA", "receita '%s' declara id '%s'" % (tipo, r["id"]), {})
    return r


def receita_com_variante(tipo, variante, pastas_projeto=None):
    """P1.3.5: a variante escolhida pelo estilo pode vir da receita GENÉRICA (sistema\\composicoes\\receitas) ou de uma
    receita do PROJETO (pastas do briefing). Devolve a receita que contém a variante (com os campos DELA). Nome de
    variante repetido em duas receitas é ambíguo e recusado; variante inexistente devolve a genérica (o compositor
    então explica quais variantes existem)."""
    fontes = []
    for p in pastas_projeto or []:
        if os.path.isabs(p) or ".." in p.replace("\\", "/").split("/"):
            raise erro("VALOR_INVALIDO", "pasta de receitas do projeto deve ser relativa à raiz, sem '..'", {"pasta": p})
        c = os.path.join(RAIZ, p, tipo + ".json")
        if os.path.isfile(c):
            fontes.append(carregar_receita(tipo, os.path.join(RAIZ, p)))
    generica = carregar_receita(tipo)
    fontes.append(generica)
    donas = [r for r in fontes if variante in r["variantes"]]
    if len(donas) > 1:
        raise erro("CONFIG_INVALIDA", "variante '%s' de '%s' existe em mais de uma receita (ambígua)" % (variante, tipo),
                   {"variante": variante, "tipo": tipo, "motivo": "variante_ambigua"})
    if donas:
        return donas[0]
    todas = dict(generica)
    todas["variantes"] = {}
    for r in fontes:
        todas["variantes"].update(r["variantes"])
    return todas
