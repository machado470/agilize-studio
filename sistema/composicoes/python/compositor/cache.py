r"""Cache de slides montados (P1.3.7): '<cache>\<marca>\<formato>\<chave[:16]>\' (o selo guarda a chave inteira).

Uma entrada só vale quando tem o SELO ('selo.json'), gravado POR ÚLTIMO e uma única vez, depois de o executor
concluir a montagem tecnicamente e de cada arquivo ser conferido. Conteúdo:
  dependencias.json   manifesto de dependências do slide (gravado antes da montagem)
  slide.trabalho.json / slide.psd / slide.previa.jpg / slide.pagina-NN.jpg / slide.inventario.json / slide.manifesto.json
  selo.json           chave completa, isolamento, SHA-256 de cada arquivo, execução do executor

Antes de reutilizar (conferir), TUDO é checado de novo: selo legível, chave e isolamento (marca, projeto, formato)
iguais, manifesto de dependências íntegro, cada arquivo presente com o SHA-256 do selo e o PSD estruturalmente íntegro.
Uma entrada sem selo (montagem interrompida), com dependência não identificável (P1.3.8) ou que não confere é INVALIDADA: movida para '<cache>\_invalidas\'
(nunca apagada) e o slide é montado de novo. Nada é sobrescrito."""
import datetime, json, os, re
from nucleo.erros import erro

ESQUEMA_SELO = "agilize-studio/selo-slide@1"
NOME = "slide"
CAMINHO_MAX = 240        # o Windows limita a 260 (MAX_PATH); margem para nomes do Photoshop ('.parcial.psd', prévias)
_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def _ig():
    from executor import integridade as IG       # o executor (P1.3.6) já está no caminho: produzir o importa
    return IG


def pasta_entrada(cache, isolamento, chave):
    for k in ("marca", "formato"):
        if not _SLUG.match(isolamento[k] or ""):
            raise erro("VALOR_INVALIDO", "isolamento: '%s' fora do padrão" % k, {"valor": isolamento[k]})
    d = os.path.join(cache, isolamento["marca"], isolamento["formato"], chave[:16])
    # REGRAS-OPERACIONAIS 8: o maior caminho gravado na entrada (ou ao invalidá-la) tem de caber no limite do Windows
    pior = max(len(os.path.abspath(d)) + 1 + len("dependencias.json.parcial"),
               len(os.path.join(os.path.abspath(cache), "_invalidas", chave[:16] + "-20261126000000-99", NOME + ".inventario.json")))
    if pior > CAMINHO_MAX:
        raise erro("FORA_DO_LIMITE", "caminho do cache longo demais para o Windows (%d > %d caracteres): use uma pasta de cache mais curta" % (pior, CAMINHO_MAX),
                   {"motivo": "caminho_longo", "caminho": d, "comprimento": pior})
    return d   # nome curto (limite de caminho do Windows); o selo confere a chave INTEIRA


def _ler_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def gravar_novo(p, dados):
    tmp = p + ".parcial"
    with open(tmp, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    if os.path.exists(p):
        raise erro("VALOR_INVALIDO", "o arquivo apareceu durante a gravação (sobrescrita proibida)", {"arquivo": p, "motivo": "sobrescrita"})
    os.replace(tmp, p)


def conferir(d, man, largura, altura, exigir_identificavel=True):
    """(ok, motivo, selo). Nunca lança por entrada ruim: o motivo diz o que houve.
    P1.3.8: se alguma dependência do slide não pode ser identificada com segurança (fonte ausente ou ambígua), a
    entrada NUNCA é reutilizada ('dependencia_nao_identificada'): o slide é invalidado e montado de novo.
    'exigir_identificavel=False' só serve para conferir a integridade de uma entrada recém-selada."""
    if not os.path.isdir(d):
        return False, "ausente", None
    if exigir_identificavel and man.get("nao_identificaveis"):
        return False, "dependencia_nao_identificada", None
    p = os.path.join(d, "selo.json")
    if not os.path.isfile(p):
        return False, "incompleta_sem_selo", None
    try:
        selo = _ler_json(p)
    except (OSError, ValueError):
        return False, "selo_corrompido", None
    if not isinstance(selo, dict) or selo.get("esquema") != ESQUEMA_SELO:
        return False, "selo_corrompido", None
    if selo.get("isolamento") != man["isolamento"]:
        return False, "isolamento_violado", selo
    if selo.get("chave") != man["chave"]:
        return False, "chave_diferente", selo
    IG = _ig()
    try:
        if IG.sha256(os.path.join(d, "dependencias.json")) != selo.get("dependencias_sha256"):
            return False, "dependencias_alteradas", selo
        dep = _ler_json(os.path.join(d, "dependencias.json"))
        if dep.get("chave") != man["chave"]:
            return False, "dependencias_alteradas", selo
    except (OSError, ValueError):
        return False, "dependencias_ausentes", selo
    arqs = selo.get("arquivos") or {}
    if NOME + ".psd" not in arqs or NOME + ".inventario.json" not in arqs:
        return False, "selo_incompleto", selo
    for nome, sha in sorted(arqs.items()):
        a = os.path.join(d, nome)
        if not os.path.isfile(a):
            return False, "arquivo_ausente:" + nome, selo
        if IG.sha256(a) != sha:
            return False, "arquivo_alterado:" + nome, selo
    try:
        IG.conferir_psd(os.path.join(d, NOME + ".psd"), largura, altura)
    except Exception:  # noqa: BLE001 — qualquer defeito estrutural invalida a entrada
        return False, "psd_corrompido", selo
    return True, "valida", selo


def invalidar(cache, d, motivo):
    """move a entrada para '<cache>\\_invalidas\\...' (nunca apaga) e registra o motivo. Devolve o destino relativo."""
    rel = os.path.relpath(d, cache)
    carimbo = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    base = os.path.join(cache, "_invalidas", os.path.basename(d) + "-" + carimbo)
    destino, k = base, 1
    while os.path.exists(destino):
        k += 1
        destino = "%s-%d" % (base, k)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    os.replace(d, destino)
    gravar_novo(os.path.join(destino, "invalidada.json"), {"motivo": motivo, "instante": carimbo, "origem": rel.replace("\\", "/")})
    return os.path.relpath(destino, cache).replace("\\", "/")


def selar(d, man, registro_executor):
    IG = _ig()
    arqs = {}
    for nome in sorted(os.listdir(d)):
        if nome.startswith(NOME + ".") and os.path.isfile(os.path.join(d, nome)):
            arqs[nome] = IG.sha256(os.path.join(d, nome))
    selo = {"esquema": ESQUEMA_SELO, "chave": man["chave"], "isolamento": man["isolamento"],
            "dependencias_sha256": IG.sha256(os.path.join(d, "dependencias.json")), "arquivos": arqs,
            "execucao_executor": registro_executor.get("execucao"), "estado_executor": registro_executor.get("estado"),
            "aprovacao_visual": "pendente", "publicacao": "bloqueada",
            "criado": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    gravar_novo(os.path.join(d, "selo.json"), selo)
    return selo
