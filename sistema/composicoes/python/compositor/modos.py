r"""Modos de produção explícitos (P1.3.8).

  produzir_revisao(...)  MODO REVISÃO — montagem INCREMENTAL: reaproveita os slides válidos do cache, prioriza a
                         velocidade, preserva a editabilidade (nada é achatado). As saídas são PRÉVIAS DE REVISÃO NÃO
                         APROVADAS: o nome ganha o sufixo '-revisao' e os registros dizem natureza
                         'previa_de_revisao_nao_aprovada' e apta_para_publicacao false. Não substitui a produção final.
  produzir_final(...)    MODO FINAL — montagem COMPLETA num único documento (produzir.produzir): NÃO lê nem reutiliza
                         PSD intermediário do cache; antes do Photoshop confere que TODAS as dependências são
                         identificáveis com segurança (fontes pelo nome PostScript interno, imagens, texturas,
                         identidade); depois roda as verificações técnicas e grava o MANIFESTO DE PRODUÇÃO
                         '<nome>.producao.json' (entradas, motor, ambiente do Photoshop, saídas com SHA-256 e as
                         assinaturas binária, estrutural e de pixels do PSD).

Nos dois modos: aprovação visual humana OBRIGATÓRIA ('pendente'), publicação 'bloqueada'. Uma conclusão técnica não
autoriza publicação. A montagem completa é o modo final obrigatório porque a montagem por slide difere em pixels
mínimos na borda de textos e vetores (P-041: o Photoshop guarda coordenadas com resíduo de ponto flutuante que
depende do tamanho do documento — ver DECISOES D-07x)."""
import copy, datetime, json, os, sys
from . import carregar as C
from . import compilar as K
from . import dependencias as DEP
from . import fontes as FT
from . import produzir as PR
from . import incremental as INC
from nucleo.erros import erro

SUFIXO_REVISAO = "-revisao"
AVISO_REVISAO = "PRÉVIA DE REVISÃO (montagem incremental) — NÃO aprovada para publicação; não substitui a produção final."
AVISO_FINAL = "Produção final técnica: aprovação visual do dono PENDENTE; publicação BLOQUEADA até a aprovação."
ESQUEMA_PRODUCAO = "agilize-studio/producao-final@1"


def _modo_revisao():
    return {"modo_producao": "revisao", "natureza": "previa_de_revisao_nao_aprovada", "apta_para_publicacao": False,
            "aprovacao_visual": "pendente", "publicacao": "bloqueada", "aviso": AVISO_REVISAO}


def _modo_final():
    return {"modo_producao": "final", "natureza": "producao_final_tecnica", "apta_para_publicacao": False,
            "reutiliza_cache": False, "aprovacao_visual": "pendente", "publicacao": "bloqueada", "aviso": AVISO_FINAL}


def produzir_revisao(briefing, cache, projeto=None, pastas_estilos=None, carimbo=None, anterior=None, executar=None):
    b = copy.deepcopy(briefing)
    if not b["saida"]["nome"].endswith(SUFIXO_REVISAO):
        b["saida"]["nome"] += SUFIXO_REVISAO
    return INC.produzir_incremental(b, cache, projeto, pastas_estilos, carimbo, anterior, True, executar, modo=_modo_revisao())


def dependencias_finais(briefing, formato, pastas_estilos=None):
    """todas as dependências de UM formato, resolvidas com segurança (sem Photoshop). Lança erro se alguma não puder
    ser identificada: o modo final nunca produz com uma fonte ambígua ou ausente."""
    trabalho, rel = K.compilar(briefing, formato, pastas_estilos)
    ops = trabalho["operacoes"]
    imagens = {}
    for a in sorted({o["arquivo"] for o in ops if o.get("op") == "imagem"}):
        p = os.path.join(C.RAIZ, a)
        imagens[a] = DEP.sha_arquivo(p) if os.path.isfile(p) else None
    fontes = {f: FT.resolver(f) for f in sorted({o["fonte"] for o in ops if o.get("op") == "texto"})}
    tokens = os.path.join(C.RAIZ, briefing["marca"]["tokens"])
    problemas = [{"fonte": k, "estado": v["estado"], "candidatos": v.get("candidatos")} for k, v in fontes.items() if v["estado"] != "identificada"]
    problemas += [{"arquivo": a, "estado": "ausente"} for a, s in imagens.items() if s is None]
    if problemas:
        raise erro("VALOR_INVALIDO", "o modo final exige dependências identificáveis com segurança", {"motivo": "dependencia_nao_identificada",
                                                                                                    "formato": formato, "problemas": problemas})
    return trabalho, rel, {
        "formato": formato, "assinatura_trabalho": rel.get("assinatura_trabalho"), "operacoes_sha256": DEP.sha_json(ops),
        "imagens_e_texturas": imagens,
        "fontes": {k: {"arquivo": v["arquivo"], "sha256": v["sha256"], "face": v.get("face", 0)} for k, v in fontes.items()},
        "identidade": {"tokens": briefing["marca"]["tokens"], "sha256": DEP.sha_arquivo(tokens), "campanha": briefing["marca"].get("campanha")},
        "estilo": briefing["estilo"],
    }


def _psd_regressao():
    p = os.path.join(C.RAIZ, "sistema", "regressao")
    if p not in sys.path:
        sys.path.insert(0, p)
    import psd as PSD
    return PSD


def produzir_final(briefing, pastas_estilos=None, carimbo=None, executar=None):
    C.validar(briefing, "briefing.v1")
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    pasta = os.path.join(C.RAIZ, briefing["saida"]["pasta"])
    reg_prod = os.path.join(pasta, briefing["saida"]["nome"] + ".producao.json")
    if os.path.exists(reg_prod):
        raise erro("VALOR_INVALIDO", "o manifesto de produção já existe (sobrescrita proibida)", {"arquivo": reg_prod, "motivo": "sobrescrita"})
    entradas = {f: dependencias_finais(briefing, f, pastas_estilos)[2] for f in briefing["formatos"]}     # 1º tudo resolve
    motor = DEP.motor()
    entrega = PR.produzir(briefing, pastas_estilos, carimbo, executar, modo=_modo_final())
    PSD = _psd_regressao()
    pecas, ok_tudo = [], entrega["valida_como_saida_tecnica"]
    for p in entrega["pecas"]:
        item = {"formato": p["formato"], "status": p["status"], "execucao_executor": p.get("execucao_executor"),
                "arquivos": p["arquivos_finais"], "verificacoes": {}}
        if p["status"] == "ok":
            v = item["verificacoes"]
            v["hashes_conferidos"] = all(os.path.isfile(os.path.join(pasta, n)) and DEP.sha_arquivo(os.path.join(pasta, n)) == s
                                         for n, s in p["arquivos_finais"].items())
            psd = [n for n in p["arquivos_finais"] if n.endswith(".psd")]
            nome = psd[0][:-4] if psd else None
            v["inventario_presente"] = bool(nome) and os.path.isfile(os.path.join(pasta, nome + ".inventario.json"))
            man_ad = os.path.join(pasta, nome + ".manifesto.json") if nome else None
            ambiente = {}
            if man_ad and os.path.isfile(man_ad):
                with open(man_ad, encoding="utf-8") as f:
                    ma = json.load(f)
                ambiente = dict((ma.get("photoshop") or {}).get("ambiente") or {}, programa=(ma.get("photoshop") or {}).get("programa"))
                v["preferencias_restauradas"] = (ma.get("photoshop") or {}).get("preferencias_restauradas") is True
                v["documentos_do_usuario_intactos"] = (ma.get("photoshop") or {}).get("documentos_preexistentes_intactos") is True
            item["ambiente_photoshop"] = ambiente
            if psd:
                cam = os.path.join(pasta, psd[0])
                fmt = K.preparar(briefing, p["formato"], pastas_estilos)["fmt"]
                item["assinaturas_psd"] = PSD.assinaturas(cam, fmt["largura"])
                v["perfil_de_cor_srgb"] = item["assinaturas_psd"]["perfil_icc"].startswith("sRGB")
                v["sem_achatamento"] = item["assinaturas_psd"]["camadas"] > 1
            item["verificacoes_ok"] = all(x is True for x in v.values())
            ok_tudo = ok_tudo and item["verificacoes_ok"]
        pecas.append(item)
    producao = {"esquema": ESQUEMA_PRODUCAO, "briefing": briefing["id"], "briefing_sha256": DEP.sha_json(briefing), "carimbo": carimbo,
                "modo": _modo_final(), "classificacao": "producao_final_tecnica_concluida" if ok_tudo else "producao_final_incompleta",
                "entrega": os.path.relpath(os.path.join(pasta, briefing["saida"]["nome"] + ".entrega.json"), C.RAIZ).replace("\\", "/"),
                "entradas": entradas,
                "motor": {"adaptador_e_nucleo_es3": motor["sha256"], "arquivos": motor["arquivos"], "compositor": DEP.compositor()},
                "pecas": pecas,
                "aprovacao_visual": {"estado": "pendente", "regra": "obrigatória; só o dono aprova — uma conclusão técnica NÃO autoriza publicação"},
                "publicacao": "bloqueada"}
    os.makedirs(pasta, exist_ok=True)
    tmp = reg_prod + ".parcial"
    with open(tmp, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(producao, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    if os.path.exists(reg_prod):
        raise erro("VALOR_INVALIDO", "o manifesto de produção apareceu durante a produção", {"arquivo": reg_prod, "motivo": "sobrescrita"})
    os.replace(tmp, reg_prod)
    return producao
