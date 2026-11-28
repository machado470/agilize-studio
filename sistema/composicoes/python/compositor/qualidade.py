r"""Verificação do DOCUMENTO FINAL (P1.3.10): presença da marca e margens medidas no PSD produzido — não no plano.

verificar(psd, inventario, trabalho, briefing, res, largura, altura, margem, cortes_autorizados) → relatório.

Fontes de verdade, todas do resultado: o inventário que o adaptador extraiu do Photoshop (tipo, pai, caixa real,
visibilidade, opacidade, conteúdo/cor/tamanho REAL dos textos), as máscaras de camada lidas do PSD
(sistema\regressao\psd.py) e a imagem composta salva no PSD (os pixels que se veem). O trabalho só diz a página
de cada camada (prefixo 'pNN-' do id).

MARGENS — cada camada visível é classificada:
  · fundo        (dentro de um grupo FUNDO): só não pode invadir a página vizinha;
  · logotipo     (texto igual à assinatura do briefing): dentro da margem segura;
  · texto        (demais textos): dentro da margem segura — salvo CORTE AUTORIZADO pela receita, que precisa de
                 máscara contida na própria página (é registrado como exceção criativa, não como violação);
  · decorativo   (formas, imagens, objetos inteligentes): pode sangrar além da margem, nunca para a vizinha.
  A caixa efetiva é a caixa da camada recortada pela máscara (quando há); tolerância de 2 px (suavização).

PRESENÇA DA MARCA — por página, só conta uma ocorrência que:
  · é um TEXTO cujo conteúdo é a assinatura (não basta uma camada com o nome da marca);
  · está visível (ela e os grupos acima), com opacidade efetiva ≥ 50 %;
  · está inteira na página e dentro da margem segura (sem impor posição: qualquer lugar da área útil vale);
  · aparece de fato na imagem composta (≥ 4 % dos pixels da caixa têm a cor dela — não está coberta);
  · tem contraste com o fundo medido na composta ≥ o mínimo de manchete da marca;
  · tamanho real classificado pelos limiares DA identidade (selo / médio / alto).
  Regras do conjunto, da identidade (marca.json → padroes.presenca_marca): 'todos_os_slides' e o percentual mínimo de
  slides com destaque médio ou alto. Cada empresa usa os próprios valores."""
import json, os, sys
from nucleo import cores

TOL = 2
FRACAO_VISIVEL_MIN = 0.04
OPACIDADE_MIN = 50


def _psd_mod():
    p = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "regressao"))
    if p not in sys.path:
        sys.path.insert(0, p)
    import psd as PSD
    return PSD


def regras_da_marca(briefing, res, raiz):
    """limiares (tokens) + 'todos_os_slides' (marca.json da identidade, ao lado dos derivados)."""
    r = {"selo": res.valor("marca-limiar-selo"), "medio": res.valor("marca-limiar-medio"), "alto": res.valor("marca-limiar-alto"),
         "min_pct": res.valor("marca-min-slides-destaque-pct"), "contraste": res.valor("contraste-manchete-min"), "todos_os_slides": True}
    p = os.path.normpath(os.path.join(raiz, os.path.dirname(briefing["marca"]["tokens"]), "..", "marca.json"))
    try:
        with open(p, encoding="utf-8") as f:
            r["todos_os_slides"] = bool(json.load(f)["padroes"]["presenca_marca"].get("todos_os_slides", True))
    except (OSError, ValueError, KeyError):
        pass                                                  # sem a fonte: conservador (todos os slides)
    return r


def _ret(c):
    return [c["x"], c["y"], c["x"] + c["largura"], c["y"] + c["altura"]]


def _inter(a, b):
    r = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
    return r if r[0] < r[2] and r[1] < r[3] else None


def _dentro(a, b, tol=TOL):
    return a[0] >= b[0] - tol and a[1] >= b[1] - tol and a[2] <= b[2] + tol and a[3] <= b[3] + tol


def _pagina_de(cam):
    i = cam.get("id") or ""
    return int(i[1:3]) if len(i) > 3 and i[0] == "p" and i[1:3].isdigit() else None


def verificar(psd, inventario, briefing, res, largura, altura, margem, cortes_autorizados=(), raiz="."):
    PSD = _psd_mod()
    with open(inventario, encoding="utf-8") as f:
        inv = json.load(f)
    camadas = inv["camadas"]
    por_id = {c["id"]: c for c in camadas if c.get("id")}
    mascaras = {c["nome"]: c["mascara_ret"] for c in PSD.ler(psd)["camadas"] if c.get("mascara_ret")}
    comp = PSD.composta(psd).convert("RGB")
    n_pag = max((_pagina_de(c) or 0) for c in camadas)
    assinatura = (briefing.get("assinatura") or "").strip().upper()
    cortes = {c["id"]: c for c in cortes_autorizados}
    R = regras_da_marca(briefing, res, raiz)

    def visivel_e_opacidade(c):
        op, x = 1.0, c
        while x is not None:
            if not x.get("visivel", True):
                return False, 0
            op *= x.get("opacidade", 100) / 100.0
            x = por_id.get(x.get("pai"))
        return True, op * 100

    def no_grupo_fundo(c):
        x = por_id.get(c.get("pai"))
        while x is not None:
            if x.get("nome", "").split(" | ")[-1].upper() == "FUNDO":
                return True
            x = por_id.get(x.get("pai"))
        return False

    base_do_recorte = {}                                   # camada com máscara de recorte → camada base (a próxima abaixo, mesmo pai)
    for k, c in enumerate(camadas):
        if c.get("recorte"):
            for d in camadas[k + 1:]:
                if d.get("pai") == c.get("pai") and not d.get("recorte"):
                    base_do_recorte[c.get("id")] = d; break

    def caixa_efetiva(c, prof=0):
        """caixa da camada recortada pela máscara dela, pelas máscaras dos grupos acima e, se for recorte, pela base."""
        ef = _ret(c["caixa"])
        x = c
        while x is not None and ef is not None:
            m = mascaras.get(x.get("nome"))
            if m and m["cor_padrao"] == 0:
                ef = _inter(ef, m["caixa"])
            x = por_id.get(x.get("pai"))
        b = base_do_recorte.get(c.get("id"))
        if ef is not None and b is not None and b.get("caixa") and prof < 4:
            eb = caixa_efetiva(b, prof + 1)
            ef = _inter(ef, eb) if eb else None
        return ef

    margens, excecoes, ignoradas = [], [], 0
    ocorrencias = {p: [] for p in range(1, n_pag + 1)}
    for c in camadas:
        pg = _pagina_de(c)
        if c["tipo"] == "grupo" or pg is None or not c.get("caixa"):
            continue
        vis, opac = visivel_e_opacidade(c)
        if not vis or opac <= 0:
            ignoradas += 1; continue
        pagina = [(pg - 1) * largura, 0, pg * largura, altura]
        util = [pagina[0] + margem, margem, pagina[2] - margem, altura - margem]
        m = mascaras.get(c["nome"])
        efetiva = caixa_efetiva(c)
        if efetiva is None:
            continue                                          # totalmente escondida pela máscara
        texto = c.get("texto") or {}
        e_marca = c["tipo"] == "texto" and texto.get("conteudo", "").strip().upper() == assinatura and bool(assinatura)
        classe = "fundo" if no_grupo_fundo(c) else "logotipo" if e_marca else "texto" if c["tipo"] == "texto" else "decorativo"
        reg = {"camada": c["nome"], "pagina": pg, "classe": classe, "caixa_efetiva": efetiva}
        if classe in ("texto", "logotipo"):
            if c["id"] in cortes:
                ok_mask = bool(m) and _dentro(m["caixa"], pagina, 0)
                excecoes.append(dict(reg, tipo="corte_tipografico_autorizado", motivo=cortes[c["id"]].get("motivo"),
                                     mascara_na_propria_pagina=ok_mask))
                if not ok_mask or not _dentro(efetiva, pagina):
                    margens.append(dict(reg, violacao="corte_sem_mascara_na_propria_pagina"))
            elif not _dentro(efetiva, util):
                margens.append(dict(reg, violacao="fora_da_margem_segura", area_util=util))
        elif not _dentro(efetiva, pagina):
            # a caixa passa da página: confere os PIXELS reais (a caixa inclui pixels fora da tela, que não aparecem)
            alfa = PSD.alfa_visivel_fora(psd, c["id"], pagina, n_pag * largura, altura)
            if alfa == 0:
                excecoes.append(dict(reg, tipo="caixa_maior_que_o_visivel", detalhe="sem pixel visível fora da página"))
            else:
                margens.append(dict(reg, violacao="invade_pagina_vizinha", pagina_ret=pagina,
                                    alfa_visivel_fora=alfa if alfa is not None else "nao_verificavel"))
        if e_marca:
            ocorrencias[pg].append((c, efetiva, opac, pagina, util))

    # presença da marca, página a página, medida na composta
    paginas = []
    for pg in range(1, n_pag + 1):
        melhores = []
        for c, ef, opac, pagina, util in ocorrencias[pg]:
            t = c["texto"]; cor = t.get("cor")
            if not cor:                                       # sem a cor real não há como medir: nunca aprova
                melhores.append({"camada": c["nome"], "valida": False, "problemas": ["cor do texto não registrada no inventário"]})
                continue
            x0, y0, x1, y1 = [int(round(v)) for v in ef]
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, comp.size[0]), min(y1, comp.size[1])
            prob = []
            if opac < OPACIDADE_MIN:
                prob.append("opacidade %.0f%% < %d%%" % (opac, OPACIDADE_MIN))
            if not _dentro(ef, util):
                prob.append("fora da área útil")
            px = list(comp.crop((x0, y0, x1, y1)).getdata()) if x1 > x0 and y1 > y0 else []
            alvo = cores.hex_para_rgb(cor)
            # fundo = mediana de uma FAIXA de 16 px em volta da caixa (dentro da página), não de dentro dela
            px0, py0, px1, py1 = [int(v) for v in pagina]
            ax0, ay0, ax1, ay1 = max(x0 - 16, px0), max(y0 - 16, py0), min(x1 + 16, px1), min(y1 + 16, py1)
            anel = [comp.getpixel((x, y)) for y in range(ay0, ay1, 2) for x in range(ax0, ax1, 2)
                    if not (x0 <= x < x1 and y0 <= y < y1)]
            fundo = "#%02X%02X%02X" % tuple(sorted(p[i] for p in anel)[len(anel) // 2] for i in range(3)) if anel else None
            fr = cores.hex_para_rgb(fundo) if fundo else None
            dist = lambda a, b: sum(abs(a[i] - b[i]) for i in range(3))  # noqa: E731
            # visível = pixel com a cor da marca E diferente do fundo (coberta ou da cor do fundo → não conta)
            perto = [q for q in px if dist(q, alvo) <= 60 and (fr is None or dist(q, fr) > 60)]
            frac = len(perto) / float(len(px)) if px else 0.0
            if frac < FRACAO_VISIVEL_MIN:
                prob.append("não aparece na imagem final (%.1f%% dos pixels com a cor da marca)" % (100 * frac))
            ctr = cores.contraste(cor, fundo) if fundo else None
            if ctr is not None and ctr < R["contraste"]:
                prob.append("contraste %.2f:1 < %s:1 (fundo medido %s)" % (ctr, R["contraste"], fundo))
            tam = t.get("tamanho_px") or 0
            nivel = "alto" if tam >= R["alto"] else "medio" if tam >= R["medio"] else "selo" if tam >= R["selo"] else "abaixo_do_selo"
            if nivel == "abaixo_do_selo":
                prob.append("tamanho %s px < selo %s px" % (tam, R["selo"]))
            melhores.append({"camada": c["nome"], "tamanho_px": tam, "nivel": nivel, "contraste": round(ctr, 2) if ctr else None,
                             "fundo_medido": fundo, "fracao_visivel": round(frac, 3), "valida": not prob, "problemas": prob})
        validas = [m for m in melhores if m["valida"]]
        ordem = {"alto": 3, "medio": 2, "selo": 1}
        nivel = max((m["nivel"] for m in validas), key=lambda n: ordem.get(n, 0), default=None)
        paginas.append({"pagina": pg, "nivel": nivel, "ocorrencias": melhores})
    com_marca = [p for p in paginas if p["nivel"]]
    destaque = [p for p in paginas if p["nivel"] in ("medio", "alto")]
    pct = round(100.0 * len(destaque) / max(1, n_pag), 1)
    prob_marca = []
    if R["todos_os_slides"] and len(com_marca) < n_pag:
        prob_marca.append("páginas sem marca válida: %s" % [p["pagina"] for p in paginas if not p["nivel"]])
    if pct < R["min_pct"]:
        prob_marca.append("%.0f%% das páginas com marca média/alta < %s%% (identidade)" % (pct, R["min_pct"]))
    return {"esquema": "agilize-studio/qualidade-documento@1",
            "presenca_marca": {"regras": R, "paginas": paginas, "pct_medio_ou_alto": pct, "ok": not prob_marca, "problemas": prob_marca},
            "margens": {"margem_px": margem, "violacoes": margens, "excecoes_autorizadas": excecoes, "camadas_ocultas_ignoradas": ignoradas,
                        "ok": not margens},
            "ok": not prob_marca and not margens}
