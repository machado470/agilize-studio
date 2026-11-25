"""Erros estruturados: código estável + mensagem + contexto. Mesmo catálogo do jsx\\erros.jsx."""

CODIGOS = {
    "CAMPO_AUSENTE": "campo obrigatório ausente",
    "TIPO_INVALIDO": "tipo de valor inválido",
    "VALOR_INVALIDO": "valor inválido",
    "FORA_DO_LIMITE": "valor fora do limite permitido",
    "GEOMETRIA_INVALIDA": "geometria impossível",
    "UNIDADE_INVALIDA": "unidade de medida desconhecida",
    "JSON_INVALIDO": "texto JSON inválido",
    "ARQUIVO_AUSENTE": "arquivo não encontrado",
    "ESQUEMA_INCOMPATIVEL": "configuração de outro esquema/versão",
    "CONFIG_INVALIDA": "configuração não atende ao contrato",
    "TOKEN_INEXISTENTE": "token não existe nesta marca",
    "TOKEN_PROVISORIO": "token provisório não autorizado",
    "CAMPANHA_INEXISTENTE": "campanha não existe nesta marca",
    "REGRA_DA_MARCA_PROTEGIDA": "campanha tentou substituir regra da marca",
    "TEXTO_NAO_CABE": "texto não cabe sem ficar abaixo do mínimo",
    "ID_INVALIDO": "identificador fora do padrão",
    "ELEMENTO_DUPLICADO": "identificador já registrado",
    "ELEMENTO_INEXISTENTE": "identificador não registrado",
    "CODIGO_DESCONHECIDO": "código de erro fora do catálogo",
    "ERRO_EXTERNO": "erro fora do núcleo (programa, sistema)",
}


class NucleoErro(Exception):
    def __init__(self, codigo, mensagem, contexto=None):
        if codigo not in CODIGOS:
            contexto = {"codigo_pedido": codigo}
            codigo, mensagem = "CODIGO_DESCONHECIDO", "código fora do catálogo: %s" % codigo
        self.codigo, self.mensagem, self.contexto = codigo, mensagem, dict(contexto or {})
        Exception.__init__(self, "%s: %s" % (codigo, mensagem))

    def como_dict(self):
        return {"codigo": self.codigo, "mensagem": self.mensagem, "contexto": dict(self.contexto)}


def erro(codigo, mensagem, contexto=None):
    """cria (não lança) um NucleoErro — uso: raise erro(...)."""
    return NucleoErro(codigo, mensagem, contexto)


def normalizar(e):
    """qualquer exceção → {codigo, mensagem, contexto}."""
    if isinstance(e, NucleoErro):
        return e.como_dict()
    return {"codigo": "ERRO_EXTERNO", "mensagem": str(e), "contexto": {"tipo": type(e).__name__}}


def capturar(fn, args=None):
    """executa fn(*args) e devolve {ok, valor} ou {ok: False, erro} — nunca lança."""
    try:
        return {"ok": True, "valor": fn(*(args or []))}
    except Exception as e:  # noqa: BLE001 — é exatamente o propósito
        return {"ok": False, "erro": normalizar(e)}


def codigos():
    return sorted(CODIGOS)
