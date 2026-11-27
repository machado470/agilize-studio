r"""Montagem independente por slide e reconstrução incremental (P1.3.7).

  montar_slides(...)        um slide, um subconjunto ou todos: cada slide é montado SOZINHO (documento próprio, com uma
                            página de folga de cada lado que tem vizinha) e guardado no cache com o selo; um slide cujo
                            resultado selado confere com as dependências atuais é REUTILIZADO, nunca remontado.
  produzir_incremental(...) entrega completa: monta só o que mudou, reutiliza o resto e RECOMPÕE o PSD panorâmico
                            editável (as camadas dos slides são duplicadas, deslocadas e renomeadas — nada é achatado);
                            gera de novo só as prévias afetadas (as outras são copiadas da entrega anterior e
                            conferidas por SHA-256).
Toda chamada real ao Photoshop passa pelo EXECUTOR (P1.3.6): trava do programa, limites, verificação e registro.
A reconstrução completa continua disponível (produzir.produzir) e serve de referência de equivalência; com
reutilizar=False todos os slides são remontados, mesmo os válidos (as entradas antigas vão para '_invalidas', nunca
são apagadas).
Saída técnica ≠ aprovação: todo registro diz aprovacao_visual 'pendente' e publicacao 'bloqueada'."""
import datetime, json, os, shutil, sys, time
from . import carregar as C
from . import compilar as K
from . import texturas as TX
from . import dependencias as DEP
from . import cache as CA
from nucleo.erros import erro, NucleoErro

ESQUEMA = "agilize-studio/montagem-incremental@1"
ESQUEMA_RECOMPOSICAO = "agilize-studio/recomposicao-photoshop@1"


def _executor():
    caminho = os.path.join(C.RAIZ, "sistema", "executar", "python")
    if caminho not in sys.path:
        sys.path.insert(0, caminho)
    from executor import executor as EX
    return EX


def _executar_padrao(contexto):
    EX = _executor()

    def executar(trabalho, carimbo):
        return EX.executar(trabalho, "photoshop", contexto, carimbo)
    return executar


def _rel(p):
    return os.path.relpath(p, C.RAIZ).replace("\\", "/")


def _garantir_texturas(rel):
    for tx in rel.get("texturas", []):
        caminho, _sha = TX.garantir_grao(os.path.join(C.RAIZ, os.path.dirname(tx["arquivo"])), tx["largura"], tx["altura"], tx["semente"], tx["desvio"])
        if os.path.normcase(caminho) != os.path.normcase(os.path.join(C.RAIZ, tx["arquivo"])):
            raise erro("VALOR_INVALIDO", "textura gerada em lugar inesperado", {"esperado": tx["arquivo"], "gerado": caminho})


def _tempos_es3(reg):
    rp = (reg or {}).get("resultado_programa") or {}
    return {"es3_ms": rp.get("duracao_ms"), "etapas_ms": rp.get("etapas_ms"), "executor_s": (reg or {}).get("duracao_s"),
            "sobrecarga_executor_s": round(reg["duracao_s"] - rp["duracao_ms"] / 1000.0, 3) if reg and rp.get("duracao_ms") is not None else None,
            "validando_s": ((reg or {}).get("duracoes_s") or {}).get("validando")}


def isolamento(prep, formato, projeto):
    return {"marca": prep["res"].marca(), "projeto": projeto or prep["briefing"]["id"], "formato": formato}


def montar_slides(briefing, formato, cache, paginas=None, projeto=None, pastas_estilos=None, reutilizar=True, carimbo=None,
                  executar=None, prep=None, anteriores=None):
    """monta (ou reutiliza) os slides pedidos ('paginas' = números 1..N; None = todos). Devolve um item por slide."""
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    if prep is None:
        C.validar(briefing, "briefing.v1")
        prep = K.preparar(briefing, formato, pastas_estilos)              # o briefing INTEIRO valida antes de qualquer slide
    n = len(prep["paginas"])
    pedidas = list(range(1, n + 1)) if paginas is None else list(paginas)
    for p in pedidas:
        if not isinstance(p, int) or not 1 <= p <= n:
            raise erro("VALOR_INVALIDO", "página %r fora do briefing (1..%d)" % (p, n), {"pagina": p})
    iso = isolamento(prep, formato, projeto)
    cache = os.path.abspath(cache)
    executar = executar or _executar_padrao({"marca": iso["marca"], "projeto": iso["projeto"], "estilo": briefing.get("estilo"),
                                             "briefing": briefing.get("id"), "formato": formato})
    out = []
    for p in pedidas:
        i = p - 1
        t0 = time.perf_counter()
        trabalho, rel = K.compilar_slide(prep, i)
        _garantir_texturas(rel)
        t1 = time.perf_counter()
        man = DEP.manifesto(prep, i, trabalho, rel, iso)
        t2 = time.perf_counter()
        d = CA.pasta_entrada(cache, iso, man["chave"])
        doc = trabalho["documento"]
        item = {"pagina": p, "chave": man["chave"], "pasta": _rel(d), "contexto": rel["contexto"], "origem_x": rel["origem_x"],
                "largura": doc["largura"], "altura": doc["altura"], "invalidada": None,
                "tempos_s": {"compilar_slide": round(t1 - t0, 3), "dependencias": round(t2 - t1, 3)}}
        ant = (anteriores or {}).get(p)
        ok, motivo, selo = CA.conferir(d, man, doc["largura"], doc["altura"])
        item["tempos_s"]["conferir_cache"] = round(time.perf_counter() - t2, 3)
        if ok and reutilizar:
            item.update(decisao="reutilizado", motivo="cache_valido", execucao_executor=selo.get("execucao_executor"),
                        psd_sha256=selo["arquivos"][CA.NOME + ".psd"], diferencas=DEP.diferencas(ant, man) if ant else [])
            item["manifesto"] = man
            out.append(item)
            continue
        if motivo != "ausente":                                          # sem selo, corrompida, adulterada ou forçada
            item["invalidada"] = {"motivo": motivo if not ok else "reconstrucao_forcada", "movida_para": CA.invalidar(cache, d, motivo if not ok else "reconstrucao_forcada")}
        os.makedirs(d)
        CA.gravar_novo(os.path.join(d, "dependencias.json"), man)
        trabalho["saida"] = {"pasta": _rel(d), "nome": CA.NOME}
        t3 = time.perf_counter()
        reg = executar(trabalho, carimbo)
        item["tempos_s"]["montagem"] = round(time.perf_counter() - t3, 3)
        item["tempos_es3"] = _tempos_es3(reg)
        item.update(decisao="reconstruido", motivo=motivo if motivo != "ausente" else "sem_resultado_valido",
                    execucao_executor=reg.get("execucao"), estado_executor=reg.get("estado"),
                    diferencas=DEP.diferencas(ant, man) if ant else ["sem_resultado_anterior"])
        if reg.get("estado") != "concluido_tecnicamente":
            item.update(decisao="falhou", erro=(reg.get("erros") or [{}])[-1].get("codigo") or reg.get("motivo_interrupcao"))
            item["manifesto"] = man
            out.append(item)                                             # sem selo: a próxima tentativa isola e remonta
            continue
        selo = CA.selar(d, man, reg)
        ok2, motivo2, _ = CA.conferir(d, man, doc["largura"], doc["altura"], exigir_identificavel=False)
        if not ok2:
            raise erro("VALOR_INVALIDO", "o slide recém-selado não confere", {"pagina": p, "motivo": motivo2})
        item["psd_sha256"] = selo["arquivos"][CA.NOME + ".psd"]
        item["manifesto"] = man
        out.append(item)
    return out


def _ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _anterior(caminho, formato, iso):
    """registro incremental anterior do MESMO isolamento: manifestos por página e prévias (com SHA-256)."""
    if not caminho:
        return None
    a = _ler(caminho if os.path.isabs(caminho) else os.path.join(C.RAIZ, caminho))
    if a.get("esquema") != ESQUEMA or a.get("isolamento") != iso:
        raise erro("VALOR_INVALIDO", "a entrega anterior é de outro projeto, marca ou formato", {"motivo": "isolamento_violado"})
    return a


def _previas_reaproveitaveis(ant, slides, n, pasta_ant):
    """páginas cuja prévia pode ser COPIADA da entrega anterior: mesmo número de páginas, mesmo slide (chave) na
    mesma posição e nas duas vizinhas (uma luz ou sombra pode passar da borda), e o arquivo anterior confere."""
    if not ant or ant.get("paginas") != n:
        return {}
    chaves_ant = {s["pagina"]: s["chave"] for s in ant["slides"]}
    chaves = {s["pagina"]: s["chave"] for s in slides}
    out = {}
    for p in range(1, n + 1):
        if any(chaves.get(q) != chaves_ant.get(q) for q in (p - 1, p, p + 1) if 1 <= q <= n):
            continue
        nome = (ant.get("previas") or {}).get(str(p))
        if not nome:
            continue
        a = os.path.join(pasta_ant, nome["arquivo"])
        if os.path.isfile(a) and DEP.sha_arquivo(a) == nome["sha256"]:
            out[p] = {"de": _rel(a), "sha256": nome["sha256"]}
    return out


def produzir_incremental(briefing, cache, projeto=None, pastas_estilos=None, carimbo=None, anterior=None, reutilizar=True, executar=None,
                         modo=None):
    """entrega por montagem incremental. 'anterior': '<nome>-<formato>.incremental.json' de uma entrega anterior do
    mesmo projeto (só para reaproveitar prévias e explicar as diferenças; os slides vêm do cache, sempre conferidos).
    'modo' (P1.3.8, compositor.modos): campos do modo de produção gravados na entrega e no registro incremental."""
    C.validar(briefing, "briefing.v1")
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    T0 = time.perf_counter()
    pasta = os.path.join(C.RAIZ, briefing["saida"]["pasta"])
    reg_entrega = os.path.join(pasta, briefing["saida"]["nome"] + ".entrega.json")
    if os.path.exists(reg_entrega):
        raise erro("VALOR_INVALIDO", "a entrega já existe (sobrescrita proibida)", {"arquivo": reg_entrega, "motivo": "sobrescrita"})
    t = time.perf_counter()
    preps = {f: K.preparar(briefing, f, pastas_estilos) for f in briefing["formatos"]}      # 1º tudo valida
    t_validacao = round(time.perf_counter() - t, 3)
    pecas = []
    for formato in briefing["formatos"]:
        prep = preps[formato]
        iso = isolamento(prep, formato, projeto)
        nome = "%s-%s" % (briefing["saida"]["nome"], formato)
        ex = executar or _executar_padrao({"marca": iso["marca"], "projeto": iso["projeto"], "estilo": briefing.get("estilo"),
                                           "briefing": briefing.get("id"), "formato": formato})
        try:
            ant = _anterior(anterior.get(formato) if isinstance(anterior, dict) else anterior, formato, iso)
            pasta_ant = os.path.dirname(os.path.join(C.RAIZ, anterior.get(formato) if isinstance(anterior, dict) else anterior)) if ant else None
            anteriores = {s["pagina"]: s["manifesto"] for s in ant["slides"]} if ant else None
            t = time.perf_counter()
            slides = montar_slides(briefing, formato, cache, None, projeto, pastas_estilos, reutilizar, carimbo, ex, prep, anteriores)
            t_slides = round(time.perf_counter() - t, 3)
            falhas = [s for s in slides if s["decisao"] == "falhou"]
            n = len(slides)
            W = prep["fmt"]["largura"]; H = prep["fmt"]["altura"]
            reaproveitar = _previas_reaproveitaveis(ant, slides, n, pasta_ant) if n > 1 else {}
            gerar = [p for p in range(1, n + 1) if p not in reaproveitar]
            registro = None
            if falhas:
                raise erro("ERRO_EXTERNO", "%d slide(s) não montaram" % len(falhas), {"paginas": [s["pagina"] for s in falhas], "motivo": "slide_falhou"})
            rec = {"esquema": ESQUEMA_RECOMPOSICAO, "id": "%s-%s" % (briefing["id"], formato),
                   "marca": dict({"id": iso["marca"]}, **({"campanha": briefing["marca"]["campanha"]} if briefing["marca"].get("campanha") else {})),
                   "saida": {"pasta": briefing["saida"]["pasta"], "nome": nome},
                   "documento": {"largura": W * n, "altura": H, "resolucao": 72, "paginas": n, "fundo": "transparente"},
                   "previa": {"largura_max": 1600, "por_pagina": True, "paginas": gerar},
                   "slides": [{"pagina": s["pagina"], "arquivo": s["pasta"] + "/" + CA.NOME + ".psd", "sha256": s["psd_sha256"],
                               "largura": s["largura"], "altura": s["altura"], "origem_x": s["origem_x"],
                               "deslocamento_x": (s["pagina"] - 1) * W - s["origem_x"], "id_de": "p01", "id_para": "p%02d" % s["pagina"],
                               "nome_de": "Slide 01", "nome_para": "Slide %02d" % s["pagina"]} for s in slides]}
            os.makedirs(pasta, exist_ok=True)
            t = time.perf_counter()
            registro = ex(rec, carimbo)
            t_recompor = round(time.perf_counter() - t, 3)
            if registro.get("estado") != "concluido_tecnicamente":
                raise erro("ERRO_EXTERNO", "a recomposição não concluiu (%s)" % registro.get("estado"),
                           {"motivo": "recomposicao_falhou", "execucao": registro.get("execucao"), "estado": registro.get("estado")})
            finais = dict(registro.get("arquivos_produzidos") or {})
            copiadas = {}
            for p, info in sorted(reaproveitar.items()):                  # prévias inalteradas: cópia conferida, sem sobrescrever
                destino = os.path.join(pasta, "%s.pagina-%02d.jpg" % (nome, p))
                if os.path.exists(destino):
                    raise erro("VALOR_INVALIDO", "a prévia já existe (sobrescrita proibida)", {"arquivo": destino, "motivo": "sobrescrita"})
                with open(os.path.join(C.RAIZ, info["de"]), "rb") as fo, open(destino, "xb") as fd:
                    shutil.copyfileobj(fo, fd)
                if DEP.sha_arquivo(destino) != info["sha256"]:
                    raise erro("VALOR_INVALIDO", "a cópia da prévia não confere", {"arquivo": destino})
                copiadas[os.path.basename(destino)] = dict(info)
                finais[os.path.basename(destino)] = info["sha256"]
            previas = {}
            for p in range(1, n + 1):
                k = "%s.pagina-%02d.jpg" % (nome, p)
                if k in finais:
                    previas[str(p)] = {"arquivo": k, "sha256": finais[k]}
            T = round(time.perf_counter() - T0, 3)
            inc = {"esquema": ESQUEMA, "briefing": briefing["id"], "formato": formato, "carimbo": carimbo, "isolamento": iso,
                   "cache": _rel(cache), "paginas": n, "reutilizar": reutilizar, "anterior": _rel(os.path.join(C.RAIZ, anterior.get(formato) if isinstance(anterior, dict) else anterior)) if ant else None,
                   "slides": slides,
                   "reutilizados": [s["pagina"] for s in slides if s["decisao"] == "reutilizado"],
                   "reconstruidos": [s["pagina"] for s in slides if s["decisao"] == "reconstruido"],
                   "recomposicao": {"execucao_executor": registro.get("execucao"), "arquivos": finais, "previas_geradas": gerar,
                                    "previas_copiadas": copiadas, "tempos_es3": _tempos_es3(registro)},
                   "previas": previas,
                   "tempos_s": {"validacao": t_validacao, "slides": t_slides, "recomposicao": t_recompor, "total": T},
                   "aprovacao_visual": "pendente", "publicacao": "bloqueada"}
            if modo:
                inc.update(modo)
            p_inc = os.path.join(pasta, nome + ".incremental.json")
            CA.gravar_novo(p_inc, inc)
            pecas.append({"formato": formato, "status": "ok", "execucao": registro.get("trabalho", {}).get("execucao_adaptador"),
                          "execucao_executor": registro.get("execucao"), "arquivos_finais": finais, "erro": None,
                          "incremental": _rel(p_inc), "reutilizados": inc["reutilizados"], "reconstruidos": inc["reconstruidos"],
                          "avisos": [], "variantes": [{"pagina": i + 1, "tipo": pg["tipo"], "variante": prep["estados"][i][1]["variante"]} for i, pg in enumerate(prep["paginas"])],
                          "assinatura_trabalho": None})
        except Exception as e:  # noqa: BLE001 — uma peça que falha não derruba o registro; a entrega fica 'incompleta'
            pecas.append({"formato": formato, "status": "falha", "execucao": None, "arquivos_finais": {},
                          "erro": e.codigo if isinstance(e, NucleoErro) else type(e).__name__,
                          "detalhe": e.como_dict() if isinstance(e, NucleoErro) else str(e), "avisos": [], "variantes": [], "assinatura_trabalho": None})
    completa = all(p["status"] == "ok" and p["arquivos_finais"] for p in pecas)
    entrega = {"esquema": "agilize-studio/entrega@1", "briefing": briefing["id"], "estilo": briefing["estilo"], "carimbo": carimbo,
               "modo": "incremental",
               "classificacao": "saida_tecnica_concluida" if completa else "incompleta",
               "valida_como_saida_tecnica": completa, "aprovada_para_publicacao": False,
               "aprovacao": {"status": "pendente", "regra": "aprovação visual é do dono; o motor nunca aprova nem publica"},
               "pecas": pecas}
    if modo:
        entrega.update(modo)
        entrega["aprovada_para_publicacao"] = False                          # nenhum modo aprova
    os.makedirs(pasta, exist_ok=True)
    CA.gravar_novo(reg_entrega, entrega)
    return entrega
