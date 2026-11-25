"""Log estruturado e rastreabilidade. O núcleo NÃO lê o relógio (determinismo): o instante e o carimbo
vêm do chamador. id de execução = 'AAAAMMDD-HHMMSS-<hash das entradas>'. Hash curto = FNV-1a 32 bits
sobre UTF-8 (não é criptográfico; serve para identificar, não para proteger)."""
import re
from .erros import erro, normalizar
from . import validacao as v
from .jsonc import serializar
import copy

NIVEIS = ["info", "aviso", "erro"]
_CARIMBO = re.compile(r"\d{8}-\d{6}")
_IDEXEC = re.compile(r"\d{8}-\d{6}-[0-9a-f]{8}")


def hash_curto(texto):
    v.texto(texto, "texto")
    h = 0x811C9DC5
    for b in texto.encode("utf-8"):
        h ^= b
        h = (h * 16777619) & 0xFFFFFFFF
    return "%08x" % h


def id_execucao(carimbo, entrada):
    v.texto(carimbo, "carimbo")
    if not _CARIMBO.fullmatch(carimbo):
        raise erro("VALOR_INVALIDO", "carimbo deve ser AAAAMMDD-HHMMSS", {"carimbo": carimbo})
    return carimbo + "-" + hash_curto(v.texto(entrada, "entrada"))


class Log:
    def __init__(self, id_exec, relogio=None):
        v.texto(id_exec, "id_execucao")
        if not _IDEXEC.fullmatch(id_exec):
            raise erro("VALOR_INVALIDO", "id de execução fora do padrão", {"id_execucao": id_exec})
        self._id, self._rel, self._e = id_exec, relogio, []

    def registrar(self, nivel, etapa, evento, dados=None):
        v.um_de(nivel, "nivel", NIVEIS); v.texto(etapa, "etapa", True); v.texto(evento, "evento", True)
        if dados is not None:
            v.objeto(dados, "dados")
        e = {"seq": len(self._e) + 1, "id_execucao": self._id, "nivel": nivel, "etapa": etapa, "evento": evento,
             "dados": copy.deepcopy(dados or {})}
        if self._rel is not None:
            e["instante"] = v.texto(self._rel(), "instante")
        self._e.append(e)
        return copy.deepcopy(e)

    def registrar_erro(self, etapa, excecao):
        n = normalizar(excecao)
        return self.registrar("erro", etapa, n["codigo"], n)

    def entradas(self):
        return copy.deepcopy(self._e)

    def contagem(self):
        c = {n: 0 for n in NIVEIS}
        for e in self._e:
            c[e["nivel"]] += 1
        return c

    def jsonl(self):
        return "".join(serializar(e) + "\n" for e in self._e)


def criar_log(id_exec, relogio=None):
    return Log(id_exec, relogio)
