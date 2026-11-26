"""Configuração do executor: arquivo fixo sistema\\executar\\executor.json + faixas permitidas (no código)."""
import hashlib, json, os
from nucleo.erros import erro

AQUI = os.path.dirname(os.path.abspath(__file__))
EXECUTAR = os.path.normpath(os.path.join(AQUI, "..", ".."))
RAIZ = os.path.normpath(os.path.join(EXECUTAR, "..", ".."))
ARQUIVO = os.path.join(EXECUTAR, "executor.json")
ESQUEMA = "agilize-studio/executor@1"

# faixas (mín, máx) em segundos / MB: nem o arquivo nem um ajuste por chamada saem delas
FAIXAS = {"tempo_max_s": (1, 14400), "sem_resposta_s": (1, 3600), "cancelamento_espera_s": (1, 1800), "espera_trava_s": (0, 3600),
          "pulso_trava_s": (1, 60), "trava_sem_pulso_s": (5, 3600), "sonda_tempo_max_s": (1, 600),
          "disco_livre_min_mb": (0, 1048576), "memoria_livre_min_mb": (0, 1048576)}
AJUSTAVEIS = set(FAIXAS)                         # o que uma chamada pode ajustar (sempre dentro das faixas)


def _conferir(c, origem):
    prob = []
    if not isinstance(c, dict):
        raise erro("CONFIG_INVALIDA", "configuração do executor não é um objeto", {"origem": origem})
    if c.get("esquema") != ESQUEMA:
        prob.append("esquema deve ser %s" % ESQUEMA)
    if not isinstance(c.get("versao"), int) or isinstance(c.get("versao"), bool):
        prob.append("versao deve ser inteiro")
    if c.get("pasta_execucoes") != ".execucoes":
        prob.append("pasta_execucoes deve ser '.execucoes' (o ES3 só aceita controle nela)")
    for k, (a, b) in FAIXAS.items():
        v = c.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            prob.append("%s deve ser número" % k)
        elif not a <= v <= b:
            prob.append("%s=%s fora da faixa [%s, %s]" % (k, v, a, b))
    if not isinstance(c.get("programas"), dict):
        prob.append("programas deve ser objeto")
    conhecidas = set(FAIXAS) | {"_sobre", "esquema", "versao", "pasta_execucoes", "programas"}
    prob += ["campo desconhecido: %s" % k for k in sorted(set(c) - conhecidas)]
    if prob:
        raise erro("CONFIG_INVALIDA", "configuração do executor inválida", {"origem": origem, "erros": prob})
    return c


def carregar(caminho=None, ajustes=None):
    caminho = caminho or ARQUIVO
    try:
        with open(caminho, "rb") as f:
            bruto = f.read()
        c = json.loads(bruto.decode("utf-8"))
    except OSError:
        raise erro("ARQUIVO_AUSENTE", "configuração do executor ausente", {"arquivo": caminho})
    except ValueError as e:
        raise erro("CONFIG_INVALIDA", "configuração do executor não é JSON válido", {"arquivo": caminho, "erros": [str(e)]})
    c = _conferir(c, caminho)
    for k, v in (ajustes or {}).items():
        if k not in AJUSTAVEIS:
            raise erro("CONFIG_INVALIDA", "ajuste não permitido: %s" % k, {"erros": ["ajuste desconhecido: %s" % k]})
        c = dict(c, **{k: v})
    c = _conferir(c, "ajustes")
    c["_sha256"] = hashlib.sha256(bruto).hexdigest()[:16]
    return c
