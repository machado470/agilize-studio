"""Ciclo de vida de UMA execução (P1.3.6). Estados explícitos, transições fechadas e cada mudança registrada.

A aprovação visual e a autorização de publicação NÃO são estados do executor: ficam fora dele (decisão do dono).
O registro de cada execução carrega 'aprovacao_visual: pendente' e 'publicacao: bloqueada', sempre."""
from nucleo.erros import erro

AGUARDANDO = "aguardando_execucao"
VALIDANDO = "validando"
EXECUTANDO = "em_execucao"
VERIFICANDO = "verificando_resultados"
CONCLUIDO = "concluido_tecnicamente"
INTERROMPIDO = "interrompido"
FALHOU = "falhou"
CANCELADO = "cancelado"

ESTADOS = [AGUARDANDO, VALIDANDO, EXECUTANDO, VERIFICANDO, CONCLUIDO, INTERROMPIDO, FALHOU, CANCELADO]
FINAIS = frozenset([CONCLUIDO, INTERROMPIDO, FALHOU, CANCELADO])
TRANSICOES = {
    AGUARDANDO: frozenset([VALIDANDO, FALHOU, CANCELADO, INTERROMPIDO]),
    VALIDANDO: frozenset([EXECUTANDO, FALHOU, CANCELADO, INTERROMPIDO]),
    EXECUTANDO: frozenset([VERIFICANDO, FALHOU, CANCELADO, INTERROMPIDO]),
    VERIFICANDO: frozenset([CONCLUIDO, FALHOU, CANCELADO, INTERROMPIDO]),
    CONCLUIDO: frozenset(), INTERROMPIDO: frozenset(), FALHOU: frozenset(), CANCELADO: frozenset(),
}
# fora do executor, sempre: o executor nunca aprova nem publica
APROVACAO_VISUAL = "pendente"
PUBLICACAO = "bloqueada"


def permitida(de, para):
    return para in TRANSICOES.get(de, frozenset())


class Ciclo:
    """máquina de estados de uma execução; 'aviso' é chamado a cada transição (o registro grava o evento)."""

    def __init__(self, id_execucao, aviso, relogio):
        self.id, self._aviso, self._rel = id_execucao, aviso, relogio
        self.estado = AGUARDANDO
        self.historico = [{"de": None, "para": AGUARDANDO, "instante": relogio(), "motivo": "criada"}]
        aviso(self.historico[0])

    def ir(self, para, motivo, dados=None):
        if para not in TRANSICOES:
            raise erro("VALOR_INVALIDO", "estado desconhecido: %s" % para, {"motivo": "estado_desconhecido", "estado": para})
        if not permitida(self.estado, para):
            raise erro("VALOR_INVALIDO", "transição inválida %s → %s" % (self.estado, para),
                       {"motivo": "transicao_invalida", "de": self.estado, "para": para, "execucao": self.id})
        t = {"de": self.estado, "para": para, "instante": self._rel(), "motivo": motivo}
        if dados:
            t["dados"] = dados
        self.estado = para
        self.historico.append(t)
        self._aviso(t)
        return t

    @property
    def final(self):
        return self.estado in FINAIS
