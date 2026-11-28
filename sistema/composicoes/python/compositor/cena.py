"""Composição por CENA (P1.3.5) — variantes de receita com posições exatas + componentes gráficos do estilo.

A P1.3.4 compõe por ZONAS (frações da zona segura). Algumas peças precisam de composição precisa (ex.: escada de
placas, celular com notificações, botão com clique). A cena continua sendo SÓ DADOS:
  · RECEITA (do projeto) — onde: elementos em px num formato-base ('linhas', 'protagonista', 'componente', 'lista', 'luz');
  · ESTILO — como: paleta, papéis tipográficos, ênfase, tratamento do protagonista, luzes do foco, anéis, grão, vinheta e
    COMPONENTES (elementos gráficos em camadas com coordenadas lineares [cw, ch, px, cs]: nada é código);
  · BRIEFING — o quê: textos, ênfases (linha/palavras), ícones semânticos e imagens.
Nada aqui conhece marca, campanha ou peça: cores, fontes e medidas chegam pelo estilo e pela receita.

Proteções (antes do Photoshop): referência inexistente (papel, cor, componente, parâmetro, camada), dependência
circular entre componentes, número de linhas/itens diferente dos lugares da cena, ênfase impossível, imagem ausente,
formato com proporção diferente da base da cena, texto com 'caber' sempre limitado ao mínimo da marca."""
import os, re
from . import carregar as C
from . import texturas as TX
from nucleo import cores, geometria
from nucleo.erros import erro, NucleoErro
from adaptador_photoshop import limites as LIM

PASTA_TEXTURAS = os.path.join("biblioteca", "comum", "raster", "texturas")
PROFUNDIDADE_MAX = 4
_VAR = re.compile(r"\$([a-z][a-z0-9_]*)")
CONTEUDO_VARS = ("texto", "numero", "icone", "assinatura", "numeracao", "pagina", "total")   # P1.3.10: numeração


def _r(x):
    return geometria.arredondar(x, 2)


# ---------------------------------------------------------------- validação estática do estilo (componentes, ênfase, fundo)
def _refs_componente(comp):
    out = []
    for c in comp["camadas"]:
        if "componente" in c:
            out.append(c["componente"])
    return out


def _casa_padrao(ref, nome):
    """'icone-$icone' casa com 'icone-curtida' (o '$...' vale qualquer sufixo/trecho sem '-' extra)."""
    if "$" not in ref:
        return ref == nome
    rx = "^" + re.escape(ref).replace(r"\$", "$").replace("$icone", "[a-z0-9]+(?:-[a-z0-9]+)*") + "$"
    rx = re.sub(r"\$[a-z][a-z0-9_]*", "[a-z0-9]+(?:-[a-z0-9]+)*", rx)
    return re.match(rx, nome) is not None


def validar_componentes(E, pal, tip, P):
    comps = E.get("componentes", {})
    for nome, comp in sorted(comps.items()):
        onde = "componentes.%s" % nome
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", nome):
            P.config.append("%s: nome de componente inválido" % onde)
        par_s, par_n = comp.get("parametros", {}), comp.get("parametros_numericos", {})
        vistos = []
        for i, c in enumerate(comp["camadas"]):
            oc = "%s.camadas[%d] (%s)" % (onde, i, c["nome"])
            tipos = [k for k in ("forma", "luz", "texto", "componente") if k in c]
            if len(tipos) != 1:
                P.config.append("%s: declare exatamente um de forma/luz/texto/componente" % oc); continue
            t = tipos[0]
            for k in ("cor", "papel"):
                v = c.get(k)
                if v is None:
                    continue
                if v.startswith("$"):
                    if v[1:] not in par_s:
                        P.config.append("%s: '%s' usa o parâmetro '%s', não declarado em 'parametros'" % (oc, k, v)); continue
                    v = par_s[v[1:]]
                if k == "cor" and v not in pal:
                    P.config.append("%s: cor '%s' não está na paleta" % (oc, v))
                if k == "papel" and v not in tip:
                    P.config.append("%s: papel '%s' não existe na tipografia do estilo" % (oc, v))
            if "opacidade_de" in c and c["opacidade_de"] not in par_n:
                P.config.append("%s: 'opacidade_de' cita '%s', não declarado em 'parametros_numericos'" % (oc, c["opacidade_de"]))
            if t == "forma":
                if "cor" not in c:
                    P.config.append("%s: forma sem 'cor'" % oc)
                if c["forma"] == "composta" and "partes" not in c:
                    P.config.append("%s: forma 'composta' precisa de 'partes'" % oc)
                elif c["forma"] == "poligono" and "pontos" not in c:
                    P.config.append("%s: polígono precisa de 'pontos'" % oc)
                elif c["forma"] not in ("composta", "poligono") and "ret" not in c:
                    P.config.append("%s: forma precisa de 'ret'" % oc)
            if t == "luz":
                for k in ("ret", "cor", "desfoque_px", "opacidade"):
                    if k not in c:
                        P.config.append("%s: luz precisa de '%s'" % (oc, k))
                if c.get("recortar") == "camada_abaixo" and not vistos:
                    P.config.append("%s: 'camada_abaixo' exige uma camada antes" % oc)
            if t == "texto":
                for k in ("papel", "x", "y"):
                    if k not in c:
                        P.config.append("%s: texto precisa de '%s'" % (oc, k))
                lit = c["texto"]
                if not lit.startswith("$") and len(lit) > 3:
                    P.config.append("%s: texto literal só para glifos de ícone (até 3 caracteres); conteúdo vem do briefing" % oc)
                if lit.startswith("$") and lit[1:] not in CONTEUDO_VARS:
                    P.config.append("%s: variável de conteúdo '%s' inexistente (há %s)" % (oc, lit, list(CONTEUDO_VARS)))
            if t == "componente":
                if ("ret" in c) == ("ancora" in c):
                    P.config.append("%s: subcomponente precisa de 'ret' OU 'ancora'" % oc)
                if not any(_casa_padrao(c["componente"], n) for n in comps):
                    P.config.append("%s: componente '%s' inexistente" % (oc, c["componente"]))
                for k in c.get("parametros", {}):
                    pass                                     # conferidos na instância (dependem do componente alvo)
            if "encostar" in c and c["encostar"]["em"] not in vistos:
                P.config.append("%s: 'encostar.em' ('%s') precisa ser uma camada anterior do componente" % (oc, c["encostar"]["em"]))
            vistos.append(c["nome"])
    # dependências circulares (inclui referências com '$', que valem para todos os componentes que casam)
    cor_ = {}
    def visitar(n, pilha):
        if cor_.get(n) == 1:
            P.config.append("dependência circular entre componentes: %s" % " → ".join(pilha + [n])); return
        if cor_.get(n) == 2:
            return
        cor_[n] = 1
        for ref in _refs_componente(comps[n]):
            for m in sorted(comps):
                if _casa_padrao(ref, m):
                    visitar(m, pilha + [n])
        cor_[n] = 2
    for n in sorted(comps):
        visitar(n, [])


def validar_fundo_e_tratamentos(E, pal, tip, P, res):
    f = E["fundo"]
    foco = f.get("foco")
    if foco:
        for i, l in enumerate(foco["luzes"]):
            if l["cor"] not in pal:
                P.config.append("fundo.foco.luzes[%d]: cor '%s' não está na paleta" % (i, l["cor"]))
            if "y_px" in l and "dy" in l:
                P.config.append("fundo.foco.luzes[%d]: use 'y_px' OU 'dy'" % i)
        if "aneis" in foco and foco["aneis"]["cor"] not in pal:
            P.config.append("fundo.foco.aneis: cor '%s' não está na paleta" % foco["aneis"]["cor"])
    if "vinheta" in f and f["vinheta"]["cor"] not in pal:
        P.config.append("fundo.vinheta: cor '%s' não está na paleta" % f["vinheta"]["cor"])
    for i, e in enumerate(E["protagonista"].get("efeitos", [])):
        onde = "protagonista.efeitos[%d] (%s)" % (i, e["tipo"])
        req = {"sombra": ["cor", "dx", "dy", "desfoque_px", "opacidade"], "brilho": ["cor", "dx", "dy", "desfoque_px", "opacidade"],
               "eco": ["escala_pct", "dx", "dy", "opacidade"], "luz_recortada": ["cor", "elipses", "desfoque_px", "opacidade"],
               "sombra_contato": ["cor", "cx", "cy", "rx", "ry", "desfoque_px", "opacidade"]}[e["tipo"]]
        for k in req:
            if k not in e:
                P.config.append("%s: falta '%s'" % (onde, k))
        if "cor" in e and e["cor"] not in pal:
            P.config.append("%s: cor '%s' não está na paleta" % (onde, e["cor"]))
    en = E.get("enfase", {})
    fundo = pal.get("fundo")
    for tipo in ("destaque", "negado"):
        t = en.get(tipo)
        if not t:
            continue
        onde = "enfase.%s" % tipo
        if t["papel"] not in tip:
            P.config.append("%s: papel '%s' não existe na tipografia do estilo" % (onde, t["papel"])); continue
        cor_k = t.get("cor", tip[t["papel"]]["cor"])
        if cor_k not in pal:
            P.config.append("%s: cor '%s' não está na paleta" % (onde, cor_k)); continue
        if "risco" in t and t["risco"]["cor"] not in pal:
            P.config.append("%s.risco: cor '%s' não está na paleta" % (onde, t["risco"]["cor"]))
        if fundo and pal[cor_k]:
            # contraste da cor EFETIVA (com a opacidade da ênfase) sobre o fundo do estilo
            efetiva = _mistura(pal[cor_k], fundo, t.get("opacidade", 100) / 100.0)
            limiar = "contraste-manchete-min" if tip[t["papel"]]["papel_marca"] in ("manchete", "destaque") else "contraste-apoio-min"
            try:
                d = res.detalhe(limiar)
                r = cores.contraste(efetiva, fundo)
                if r < d["valor"]:
                    msg = "%s: contraste efetivo %.2f:1 (cor %s a %s%%) abaixo de %s:1 (%s)" % (onde, r, cor_k, t.get("opacidade", 100), d["valor"], limiar)
                    (P.marca if d["camada"] == "padrao" else P.avisos).append(msg)
            except NucleoErro:
                P.avisos.append("%s: a marca não define '%s'; contraste não conferido" % (onde, limiar))


def _mistura(frente, fundo, a):
    f, b = cores.hex_para_rgb(frente), cores.hex_para_rgb(fundo)
    return "#%02X%02X%02X" % tuple(int(round(f[i] * a + b[i] * (1 - a))) for i in range(3))


# ---------------------------------------------------------------- conteúdo × cena
def campos_da_cena(cena):
    out = set()
    for el in cena["elementos"]:
        if "campo" in el:
            out.add(el["campo"])
    return out


def validar_conteudo_cena(pg, onde, cena, E, S, briefing, P):
    lugares = campos_da_cena(cena)
    for k in sorted(pg):
        if k in ("tipo", "enfase", "icones", "fundo", "numeracao"):
            continue
        if k not in lugares:
            P.config.append("%s: a cena da variante '%s' não tem lugar para '%s' (elemento incompatível)" % (onde, S["variante"], k))
    for el in cena["elementos"]:
        if "corte" in el and el["tipo"] != "linhas":
            P.config.append("%s: 'corte' só vale para elemento 'linhas' (elemento incompatível)" % onde)
        if "corte" in el and len(set(el["corte"].get("lados", []))) != len(el["corte"].get("lados", [])):
            P.config.append("%s: 'corte.lados' repetidos" % onde)
        if el.get("numeracao") and not E.get("numeracao"):
            P.config.append("%s: a receita tem numeração, mas o estilo não define 'numeracao'" % onde)
        c = el.get("campo")
        if c in ("assinatura", "contato"):
            if not briefing.get(c):
                P.config.append("%s: a cena usa '%s', que o briefing não informa" % (onde, c))
            v = briefing.get(c)
        else:
            v = pg.get(c) if c else None
        if el["tipo"] == "linhas":
            if v is None:
                P.config.append("%s: a cena espera '%s'" % (onde, c)); continue
            n = v.count("\n") + 1
            if n != len(el["slots"]):
                P.config.append("%s: '%s' tem %d linha(s); a cena tem lugar para exatamente %d (TEXTO_NAO_CABE — o texto não é reduzido nem cortado)"
                                % (onde, c, n, len(el["slots"])))
        if el["tipo"] == "lista":
            if not isinstance(v, list):
                P.config.append("%s: a cena espera a lista '%s'" % (onde, c)); continue
            if len(v) != len(el["slots"]):
                P.config.append("%s: '%s' tem %d item(ns); a cena tem lugar para exatamente %d" % (onde, c, len(v), len(el["slots"])))
        if el["tipo"] in ("componente",) and c and v is None:
            P.config.append("%s: a cena espera '%s'" % (onde, c))
    ic = pg.get("icones")
    if ic is not None and len(ic) != len(pg.get("itens", [])):
        P.config.append("%s: 'icones' precisa ter um ícone por item (%d × %d)" % (onde, len(ic), len(pg.get("itens", []))))
    for i, en in enumerate(pg.get("enfase", [])):
        oe = "%s enfase[%d]" % (onde, i)
        txt = pg.get(en["campo"])
        if txt is None:
            P.config.append("%s: campo '%s' não existe na página" % (oe, en["campo"])); continue
        linhas = txt.split("\n")
        if en["linha"] > len(linhas):
            P.config.append("%s: linha %d não existe ('%s' tem %d)" % (oe, en["linha"], en["campo"], len(linhas))); continue
        if en["tipo"] not in E.get("enfase", {}):
            P.config.append("%s: o estilo não define a ênfase '%s'" % (oe, en["tipo"]))
        if "palavras" in en:
            pal_ = linhas[en["linha"] - 1].split(" ")
            w = sorted(en["palavras"])
            if w != list(range(w[0], w[-1] + 1)) or w[-1] > len(pal_):
                P.config.append("%s: 'palavras' precisa ser uma sequência contínua de palavras existentes" % oe)
            el = next((e for e in cena["elementos"] if e["tipo"] == "linhas" and e.get("campo") == en["campo"]), None)
            if el and el.get("alinhamento", "esquerda") != "esquerda":
                P.config.append("%s: ênfase por palavra só em linha alinhada à esquerda (elemento incompatível)" % oe)


# ---------------------------------------------------------------- geração
class _Ctx:
    def __init__(self, G, n, pagina, E, S, regras, briefing, pg, P, raiz, ampliacao):
        self.G, self.n, self.pagina, self.E, self.S, self.regras = G, n, pagina, E, S, regras
        self.briefing, self.pg, self.P, self.raiz, self.ampliacao = briefing, pg, P, raiz, ampliacao
        self.grupos = {}
        self.texturas = []

    def X(self, x):
        return _r(self.pagina["x"] + x)

    def pal(self, k):
        return self.S["paleta"][k]


def _ret(x0, y0, x1, y1):
    return {"x": _r(min(x0, x1)), "y": _r(min(y0, y1)), "largura": _r(abs(x1 - x0)), "altura": _r(abs(y1 - y0))}


def _grupo(cx, nome, pai):
    if nome is None:
        return pai
    k = (pai, nome)
    if k not in cx.grupos:
        cx.grupos[k] = cx.G.add({"op": "grupo", "id": cx.G.id(cx.n, "grupo"), "pai": pai, "nome": nome})
    return cx.grupos[k]


def _texto_op(cx, pai, texto, papel, x, y, al, largura_max, nome, cor=None, opacidade=None, corte=False):
    t = cx.S["tipografia"][papel]
    minimo = t["minimo"] or t["tamanho_px"]
    if t.get("maiusculas"):
        texto = texto.upper()
    o = {"op": "texto", "id": cx.G.id(cx.n, "texto"), "pai": pai, "texto": texto, "fonte": t["fonte"], "tamanho_px": t["tamanho_px"],
         "papel_tipografico": t["papel_marca"], "cor": cor or t["cor_hex"], "x": _r(x), "y": _r(y), "alinhamento": al,
         "rastreamento": t.get("rastreamento", 0), "nome": nome[:80]}
    if corte:                                                 # P1.3.10: corte intencional AUTORIZADO pela receita
        largura_max = None
    elif not largura_max:                                     # sem limite próprio: nunca passa da largura da zona segura
        largura_max = cx.pagina["largura"] - 2 * cx.S["margem"]
    if largura_max:
        if len(texto) * minimo * 0.40 > largura_max:
            cx.P.config.append("página %d: '%s…' não cabe em %.0f px nem no mínimo da marca (%s px) — TEXTO_NAO_CABE" % (cx.n, texto[:24], largura_max, minimo))
        o["caber"] = {"largura_max_px": _r(largura_max), "minimo_px": minimo}
    if opacidade is not None and opacidade != 100:
        o["opacidade"] = opacidade
    return cx.G.add(o)


def _fundo(cx, pai_pagina):
    E, cena, pg = cx.E, cx.S["cena"], cx.pagina
    W, H = pg["largura"], pg["altura"]
    f = E["fundo"]
    gf = cx.G.add({"op": "grupo", "id": cx.G.id(cx.n, "fundo"), "pai": pai_pagina, "nome": "FUNDO"})
    if f["tipo"] == "solido":
        pre = {"cor": cx.pal("fundo")}
    else:
        pre = {"gradiente": {"tipo": "linear", "angulo": f.get("angulo", 90), "paradas": [{"cor": cx.pal("fundo"), "posicao": 0}, {"cor": cx.pal("fundo_2"), "posicao": 1}]}}
    cx.G.add({"op": "forma", "id": cx.G.id(cx.n, "base"), "pai": gf, "tipo": "retangulo", "retangulo": pg, "preenchimento": pre, "nome": "BASE"})
    foco = f.get("foco")
    fc = cena["fundo"].get("foco")
    if foco and not fc:
        cx.P.config.append("página %d: o estilo tem luzes no foco, mas a cena não define 'fundo.foco'" % cx.n)
    def luzes(depois):
        for l in (foco or {}).get("luzes", []):
            if bool(l.get("depois_dos_aneis")) != depois or not fc:
                continue
            cy_ = l["y_px"] if "y_px" in l else fc[1] + l.get("dy", 0)
            cx_ = fc[0] + l.get("dx", 0)
            cx.G.add({"op": "luz", "id": cx.G.id(cx.n, "luz"), "pai": gf, "cor": cx.pal(l["cor"]), "desfoque_px": l["desfoque_px"],
                      "opacidade": l["opacidade"], "modo_mistura": l.get("modo", "tela"), "recortar_em": pg, "nome": l.get("nome", "LUZ"),
                      "retangulo": {"x": cx.X(cx_ - l["largura"] / 2), "y": _r(cy_ - l["altura"] / 2), "largura": l["largura"], "altura": l["altura"]}})
    luzes(False)
    an = cena["fundo"].get("aneis")
    if an and foco and "aneis" in foco:
        A = foco["aneis"]
        ga = cx.G.add({"op": "grupo", "id": cx.G.id(cx.n, "aneis"), "pai": gf, "nome": "ANEIS"})
        for k, raio in enumerate(an["raios"]):
            if raio <= A["espessura_px"]:
                cx.P.config.append("página %d: anel de raio %s não comporta a espessura %s" % (cx.n, raio, A["espessura_px"])); continue
            op = max(A["opacidade_minima"], A["opacidade_inicial"] + A["passo"] * k)
            cx.G.add({"op": "forma", "id": cx.G.id(cx.n, "anel"), "pai": ga, "tipo": "elipse", "contorno_px": A["espessura_px"],
                      "retangulo": {"x": cx.X(an["centro"][0] - raio), "y": _r(an["centro"][1] - raio), "largura": 2 * raio, "altura": 2 * raio},
                      "preenchimento": {"cor": cx.pal(A["cor"])}, "opacidade": op, "nome": "ANEL %s" % raio})
        cx.G.add({"op": "mascara", "id": cx.G.id(cx.n, "mascara"), "alvo": ga, "tipo": "retangulo", "retangulo": pg})
    elif an:
        cx.P.config.append("página %d: a cena pede anéis, mas o estilo não define 'fundo.foco.aneis'" % cx.n)
    luzes(True)
    if "grao" in f:
        g = f["grao"]
        nome_arq = TX.nome_grao(int(W), int(H), g["semente"], g["desvio"])
        rel = (PASTA_TEXTURAS + "/" + nome_arq).replace("\\", "/")
        cx.texturas.append({"arquivo": rel, "largura": int(W), "altura": int(H), "semente": g["semente"], "desvio": g["desvio"]})
        cx.G.add({"op": "imagem", "id": cx.G.id(cx.n, "grao"), "pai": gf, "arquivo": rel, "caixa": pg, "ajuste": "cobrir",
                  "ampliacao_max_pct": 100, "opacidade": g["opacidade"], "modo_mistura": g["modo"], "nome": g.get("nome", "GRAO")})
    if "vinheta" in f:
        v = f["vinheta"]
        vid = cx.G.add({"op": "forma", "id": cx.G.id(cx.n, "vinheta"), "pai": gf, "tipo": "retangulo", "retangulo": pg,
                        "preenchimento": {"cor": cx.pal(v["cor"])}, "opacidade": v["opacidade"], "nome": v.get("nome", "VINHETA")})
        rx, ry = v["rx"] * W, v["ry"] * H
        cx.G.add({"op": "mascara", "id": cx.G.id(cx.n, "mascara"), "alvo": vid, "tipo": "elipse", "inverter": True, "suavizar_px": v["suavizar_px"],
                  "retangulo": {"x": cx.X(v["cx"] * W - rx), "y": _r(v["cy"] * H - ry), "largura": _r(2 * rx), "altura": _r(2 * ry)}})


def _linhas(cx, el, pai):
    c = el["campo"]
    txt = cx.briefing.get(c) if c in ("assinatura", "contato") else cx.pg.get(c)
    if txt is None:
        return
    linhas = txt.split("\n")
    if len(linhas) != len(el["slots"]):
        return                                               # já registrado na validação de conteúdo
    en_cfg = cx.E.get("enfase", {})
    enf = {e["linha"]: e for e in cx.pg.get("enfase", []) if e["campo"] == c}
    al = el.get("alinhamento", "esquerda")
    corte = el.get("corte") if (el.get("corte") or {}).get("permitido") else None

    def cortar(tid):
        """máscara de camada = a PRÓPRIA página: o texto continua editável e nada aparece na página vizinha."""
        if corte:
            cx.G.add({"op": "mascara", "id": cx.G.id(cx.n, "mascara"), "alvo": tid, "tipo": "retangulo", "retangulo": cx.pagina})
            cx.P.cortes.append({"id": "p%02d-%s" % ((cx.P.pagina_real or cx.n), tid[4:]), "motivo": corte["motivo"],
                                "lados": corte.get("lados", [])})
        return tid
    for k, (lin, sl) in enumerate(zip(linhas, el["slots"])):
        papel = sl.get("papel", el["papel"])
        if papel not in cx.S["tipografia"]:
            cx.P.config.append("página %d: papel '%s' (cena, campo '%s') não existe na tipografia do estilo" % (cx.n, papel, c)); continue
        x, y = cx.X(el["x"] + sl.get("dx", 0)), sl["y"]
        e = enf.get(k + 1)
        if e and e["tipo"] in en_cfg and "palavras" not in e:
            t = en_cfg[e["tipo"]]
            cor = cx.pal(t["cor"]) if "cor" in t else None
            tid = cortar(_texto_op(cx, pai, lin, t["papel"], x, y, al, el.get("largura_max"), sl.get("nome", lin), cor, t.get("opacidade"), bool(corte)))
            if "risco" in t:
                cx.G.add({"op": "risco", "id": cx.G.id(cx.n, "risco"), "alvo": tid, "cor": cx.pal(t["risco"]["cor"]),
                          "espessura_px": t["risco"]["espessura_px"], "folga_px": t["risco"].get("folga_px", 0), "nome": "RISCO"})
        elif e and e["tipo"] in en_cfg:
            t = en_cfg[e["tipo"]]
            ws = lin.split(" "); a, b = min(e["palavras"]), max(e["palavras"])
            partes = [(" ".join(ws[:a - 1]), papel, None, None), (" ".join(ws[a - 1:b]), t["papel"], t.get("cor"), t.get("opacidade")),
                      (" ".join(ws[b:]), papel, None, None)]
            ant = None
            for s, p_, cor_k, opac in partes:
                if not s:
                    continue
                tid = cortar(_texto_op(cx, pai, s, p_, x, y, "esquerda", el.get("largura_max"), s, cx.pal(cor_k) if cor_k else None, opac, bool(corte)))
                if ant:
                    cx.G.add({"op": "encostar", "id": cx.G.id(cx.n, "encostar"), "alvo": tid, "em": ant, "espaco_px": en_cfg.get("espaco_palavra_px", 0)})
                ant = tid
        else:
            cortar(_texto_op(cx, pai, lin, papel, x, y, al, el.get("largura_max"), sl.get("nome", lin), corte=bool(corte)))


def _caixa_protagonista(cx, el, nat):
    nw, nh = nat
    if "largura" in el:
        w = el["largura"]; h = w * nh / nw
    else:
        h = el["altura"]; w = h * nw / nh
    if "centro" in el:
        x, y = el["centro"][0] - w / 2, el["centro"][1] - h / 2
    else:
        x, y = el["topo_esquerda"]
    return x, y, w, h


def _protagonista(cx, el, pai):
    arq = cx.pg.get(el["campo"])
    if not arq:
        return
    real = os.path.join(cx.raiz, arq)
    if not os.path.isfile(real):
        if cx.E["protagonista"]["ausente"] == "falhar":
            cx.P.config.append("página %d: imagem ausente '%s' (o estilo exige o protagonista)" % (cx.n, arq))
        else:
            cx.P.avisos.append("página %d: imagem ausente '%s' — protagonista omitido (regra do estilo)" % (cx.n, arq))
        return
    nat = LIM.tamanho_png(real)
    if not nat:
        cx.P.config.append("página %d: o protagonista da cena precisa ser PNG (a proporção é lida do cabeçalho): %s" % (cx.n, arq)); return
    if ("largura" in el) == ("altura" in el) or ("centro" in el) == ("topo_esquerda" in el):
        cx.P.config.append("página %d: protagonista da cena precisa de (centro OU topo_esquerda) e (largura OU altura)" % cx.n); return
    x, y, w, h = _caixa_protagonista(cx, el, nat)
    pg = cx.pagina
    gp = cx.G.add({"op": "grupo", "id": cx.G.id(cx.n, "protagonista"), "pai": pai, "nome": el.get("nome", "PROTAGONISTA")})
    efs = cx.E["protagonista"].get("efeitos", [])
    def mascara_pagina(alvo):
        cx.G.add({"op": "mascara", "id": cx.G.id(cx.n, "mascara"), "alvo": alvo, "tipo": "retangulo", "retangulo": pg})
    for e in efs:                                            # ecos primeiro: ficam no fundo do grupo
        if e["tipo"] != "eco":
            continue
        s = e["escala_pct"] / 100.0; w2, h2 = w * s, h * s
        eid = cx.G.add({"op": "imagem", "id": cx.G.id(cx.n, "eco"), "pai": gp, "arquivo": arq, "ajuste": "conter", "ampliacao_max_pct": cx.ampliacao,
                        "caixa": {"x": cx.X(x + w / 2 - w2 / 2 + e["dx"]), "y": _r(y + h - h2 + e["dy"]), "largura": _r(w2), "altura": _r(h2)},
                        "desfoque_px": e.get("desfoque_px", 0), "opacidade": e["opacidade"], "nome": e.get("nome", "ECO")})
        mascara_pagina(eid)
    im = cx.G.add({"op": "imagem", "id": cx.G.id(cx.n, "imagem"), "pai": gp, "arquivo": arq, "ajuste": "conter", "ampliacao_max_pct": cx.ampliacao,
                   "caixa": {"x": cx.X(x), "y": _r(y), "largura": _r(w), "altura": _r(h)}, "nome": el.get("nome_camada", "PROTAGONISTA")})
    for e in efs:
        if e["tipo"] in ("sombra", "brilho"):
            cx.G.add({"op": "efeito", "id": cx.G.id(cx.n, e["tipo"]), "alvo": im, "tipo": e["tipo"], "cor": cx.pal(e["cor"]), "dx": e["dx"], "dy": e["dy"],
                      "desfoque_px": e["desfoque_px"], "opacidade": e["opacidade"], "modo_mistura": e.get("modo", "tela" if e["tipo"] == "brilho" else "normal"),
                      "recortar_em": pg, "nome": e.get("nome", e["tipo"].upper())})
        elif e["tipo"] == "sombra_contato":
            cx.G.add({"op": "luz", "id": cx.G.id(cx.n, "contato"), "pai": gp, "cor": cx.pal(e["cor"]), "desfoque_px": e["desfoque_px"], "opacidade": e["opacidade"],
                      "modo_mistura": "normal", "abaixo_de": im, "nome": e.get("nome", "SOMBRA DE CONTATO"),
                      "retangulo": {"x": cx.X(x + (e["cx"] - e["rx"]) * w), "y": _r(y + (e["cy"] - e["ry"]) * h), "largura": _r(2 * e["rx"] * w), "altura": _r(2 * e["ry"] * h)}})
    for e in efs:
        if e["tipo"] == "luz_recortada":
            for q in e["elipses"]:
                lid = cx.G.add({"op": "luz", "id": cx.G.id(cx.n, "luz"), "pai": gp, "cor": cx.pal(e["cor"]), "desfoque_px": e["desfoque_px"],
                                "opacidade": e["opacidade"], "modo_mistura": e.get("modo", "tela"), "nome": e.get("nome", "LUZ RECORTADA"),
                                "retangulo": {"x": cx.X(x + (q["cx"] - q["rx"]) * w), "y": _r(y + (q["cy"] - q["ry"]) * h),
                                              "largura": _r(2 * q["rx"] * w), "altura": _r(2 * q["ry"] * h)}})
                cx.G.add({"op": "recorte", "id": cx.G.id(cx.n, "recorte"), "alvo": lid})
    sai = x < 0 or y < 0 or x + w > pg["largura"] or y + h > pg["altura"]
    mp = el.get("mascara_pagina")
    if mp is True or (mp is None and sai):
        mascara_pagina(im)


def _coord(c, w, h, cs):
    if len(c) == 4 and c[3] and cs is None:
        raise ValueError("coordenada usa o corpo do papel, mas a camada não tem papel")
    return c[0] * w + c[1] * h + c[2] + (c[3] * cs if len(c) == 4 and c[3] else 0)


def _subst(s, vars_):
    return _VAR.sub(lambda m: str(vars_.get(m.group(1), m.group(0))), s)


def _instanciar(cx, nome_comp, pai, caixa, ancora, vars_, params_s, params_n, nome=None, prof=0):
    comps = cx.E.get("componentes", {})
    nome_comp = _subst(nome_comp, vars_)
    if nome_comp not in comps:
        cx.P.config.append("página %d: componente '%s' inexistente no estilo" % (cx.n, nome_comp)); return None
    if prof > PROFUNDIDADE_MAX:
        cx.P.config.append("página %d: componentes aninhados demais (máximo %d)" % (cx.n, PROFUNDIDADE_MAX)); return None
    comp = comps[nome_comp]
    if hasattr(cx.P, "componentes_usados"):              # P1.3.7: dependências do slide
        cx.P.componentes_usados.add(nome_comp)
    ps = dict(comp.get("parametros", {})); pn = dict(comp.get("parametros_numericos", {}))
    for k, v in (params_s or {}).items():
        if k not in ps:
            cx.P.config.append("página %d: parâmetro '%s' não existe no componente '%s'" % (cx.n, k, nome_comp)); continue
        ps[k] = v
    for k, v in (params_n or {}).items():
        if k not in pn:
            cx.P.config.append("página %d: parâmetro numérico '%s' não existe no componente '%s'" % (cx.n, k, nome_comp)); continue
        pn[k] = v
    tip, pal = cx.S["tipografia"], cx.S["paleta"]
    def valor(v, tipo):
        if v is not None and v.startswith("$"):
            v = ps.get(v[1:])
        if tipo == "cor" and v not in pal:
            cx.P.config.append("página %d: componente '%s': cor '%s' não está na paleta" % (cx.n, nome_comp, v)); return None
        if tipo == "papel" and v not in tip:
            cx.P.config.append("página %d: componente '%s': papel '%s' não existe" % (cx.n, nome_comp, v)); return None
        return v
    if caixa:
        X0, Y0, w, h = caixa
    else:
        X0, Y0, w, h = ancora["x"], ancora["y"], 0, 0
    papel_comp = ps.get("papel")
    cs_comp = tip[papel_comp]["tamanho_px"] if papel_comp in tip else None
    g = cx.G.add({"op": "grupo", "id": cx.G.id(cx.n, "componente"), "pai": pai, "nome": _subst(nome or comp["nome"], vars_)[:80]})
    locais, ultimo = {}, None
    try:
        for c in comp["camadas"]:
            nm = _subst(c["nome"], vars_)[:80]
            papel = valor(c.get("papel"), "papel") if "papel" in c else None
            cs = tip[papel]["tamanho_px"] if papel else cs_comp
            def P_(cc):
                return _coord(cc, w, h, cs)
            def R_(r4):
                return _ret(cx.X(X0 + P_(r4[0])), Y0 + P_(r4[1]), cx.X(X0 + P_(r4[2])), Y0 + P_(r4[3]))
            opac = pn.get(c["opacidade_de"]) if "opacidade_de" in c else c.get("opacidade")
            lid = None
            if "forma" in c:
                cor = valor(c.get("cor"), "cor")
                if cor is None:
                    continue
                o = {"op": "forma", "id": cx.G.id(cx.n, "forma"), "pai": g, "tipo": c["forma"], "preenchimento": {"cor": pal[cor]}, "nome": nm}
                if c["forma"] == "composta":
                    partes = []
                    for pt in c["partes"]:
                        q = {"tipo": pt["forma"]}
                        if pt["forma"] == "poligono":
                            q["pontos"] = [{"x": cx.X(X0 + P_(a)), "y": _r(Y0 + P_(b))} for a, b in pt["pontos"]]
                        else:
                            q["retangulo"] = R_(pt["ret"])
                            if "raio" in pt:
                                q["raio_px"] = _r(max(0, P_(pt["raio"])))
                        partes.append(q)
                    o["partes"] = partes
                elif c["forma"] == "poligono":
                    o["pontos"] = [{"x": cx.X(X0 + P_(a)), "y": _r(Y0 + P_(b))} for a, b in c["pontos"]]
                else:
                    o["retangulo"] = R_(c["ret"])
                    if "raio" in c:
                        o["raio_px"] = _r(max(0, P_(c["raio"])))
                    if "contorno_px" in c:
                        o["contorno_px"] = c["contorno_px"]
                if opac is not None and opac != 100:
                    o["opacidade"] = opac
                if "modo" in c:
                    o["modo_mistura"] = c["modo"]
                lid = cx.G.add(o)
            elif "luz" in c:
                cor = valor(c["cor"], "cor")
                if cor is None:
                    continue
                o = {"op": "luz", "id": cx.G.id(cx.n, "luz"), "pai": g, "forma": c["luz"], "retangulo": R_(c["ret"]), "cor": pal[cor],
                     "desfoque_px": c["desfoque_px"], "opacidade": opac if opac is not None else 100, "modo_mistura": c.get("modo", "normal"), "nome": nm}
                if "raio" in c and c["luz"] == "retangulo_arredondado":
                    o["raio_px"] = _r(max(0, P_(c["raio"])))
                if c.get("recortar") == "pagina":
                    o["recortar_em"] = cx.pagina
                lid = cx.G.add(o)
                if c.get("recortar") == "camada_abaixo":
                    cx.G.add({"op": "recorte", "id": cx.G.id(cx.n, "recorte"), "alvo": lid})
            elif "texto" in c:
                if papel is None:
                    continue
                lit = c["texto"]
                txt = str(vars_.get(lit[1:], "")) if lit.startswith("$") else lit
                if not txt:
                    cx.P.config.append("página %d: componente '%s' precisa de '%s' e o conteúdo não tem" % (cx.n, nome_comp, lit)); continue
                lm = P_(c["caber"]) if "caber" in c else None
                cor = valor(c["cor"], "cor") if "cor" in c else None
                lid = _texto_op(cx, g, txt, papel, cx.X(X0 + P_(c["x"])), Y0 + P_(c["y"]), c.get("alinhamento", "esquerda"), lm, nm,
                                pal[cor] if cor else None, opac)
            else:
                sub = c["componente"]
                if "ret" in c:
                    r = R_(c["ret"]); bx = (r["x"] - cx.pagina["x"], r["y"], r["largura"], r["altura"]); an = None
                else:
                    a = c["ancora"]; bx = None
                    an = {"x": X0 + P_(a["x"]), "y": Y0 + P_(a["y"]), "alinhamento": a["alinhamento"]}
                sub_ps = dict(c.get("parametros", {}))
                lid = _instanciar(cx, sub, g, bx, an, vars_, sub_ps, None, nm, prof + 1)
            if lid is None:
                continue
            if "encostar" in c and c["encostar"]["em"] in locais:
                cx.G.add({"op": "encostar", "id": cx.G.id(cx.n, "encostar"), "alvo": lid, "em": locais[c["encostar"]["em"]],
                          "espaco_px": _r(_coord(c["encostar"]["espaco"], w, h, cs))})
            locais[c["nome"]] = lid; ultimo = lid
    except ValueError as e:
        cx.P.config.append("página %d: componente '%s': %s" % (cx.n, nome_comp, e)); return g
    if ancora is not None:                                   # o componente ancorado alinha pelo que foi MEDIDO no Photoshop
        ax, al = cx.X(ancora["x"]), ancora["alinhamento"]
        rx = {"esquerda": ax, "centro": ax - 0.5, "direita": ax - 1}[al]
        cx.G.add({"op": "alinhar", "id": cx.G.id(cx.n, "alinhar"), "alvo": g, "referencia": "retangulo", "horizontal": al,
                  "referencia_retangulo": {"x": _r(rx), "y": 0, "largura": 1, "altura": cx.pagina["altura"]}})
    return g


def pagina(G, n, pg, E, S, pagina_ret, regras, briefing, P, raiz, ampliacao):
    """gera as operações de UMA página composta por cena. Devolve as texturas que a página exige."""
    cx = _Ctx(G, n, pagina_ret, E, S, regras, briefing, pg, P, raiz, ampliacao)
    cena = S["cena"]
    gp = G.add({"op": "grupo", "id": G.id(n, "pagina"), "nome": "Slide %02d" % n})
    _fundo(cx, gp)
    vars_base = {"assinatura": briefing.get("assinatura", "")}
    num = E.get("numeracao")
    real, total = (P.pagina_real or n), (P.total_paginas or n)
    num_ligada = bool(num) and num.get("ativa", True) and briefing.get("numeracao", True) is not False and pg.get("numeracao", True) is not False
    if num_ligada:                                            # P1.3.10: número REAL da página, mesmo no slide montado sozinho
        from . import compilar as _K
        vars_base.update(pagina=str(real), total=str(total), numeracao=_K.formatar_numeracao(num["formato"], real, total))
    for el in cena["elementos"]:
        if el.get("numeracao") and not num_ligada:
            continue                                         # numeração desligada (estilo, briefing ou página)
        pai = _grupo(cx, el.get("grupo"), gp)
        t = el["tipo"]
        if t == "linhas":
            _linhas(cx, el, pai)
        elif t == "protagonista":
            _protagonista(cx, el, pai)
        elif t == "luz":
            if el["cor"] not in S["paleta"]:
                P.config.append("página %d: luz '%s': cor '%s' não está na paleta" % (n, el.get("nome"), el["cor"])); continue
            r = el["ret"]
            o = {"op": "luz", "id": G.id(n, "luz"), "pai": pai, "forma": el.get("forma", "elipse"), "cor": cx.pal(el["cor"]),
                 "retangulo": _ret(cx.X(r[0]), r[1], cx.X(r[2]), r[3]), "desfoque_px": el["desfoque_px"], "opacidade": el["opacidade"],
                 "modo_mistura": el.get("modo", "normal"), "recortar_em": pagina_ret, "nome": el.get("nome", "LUZ")}
            if "raio_px" in el:
                o["raio_px"] = el["raio_px"]
            G.add(o)
        elif t == "componente":
            v = dict(vars_base)
            if "campo" in el:
                v["texto"] = briefing.get(el["campo"]) if el["campo"] in ("assinatura", "contato") else pg.get(el["campo"])
            _instanciar(cx, el["componente"], pai, el.get("caixa"), el.get("ancora"), v, el.get("parametros"), el.get("parametros_numericos"), el.get("nome"))
        elif t == "lista":
            itens = pg.get(el["campo"]) or []
            if len(itens) != len(el["slots"]):
                continue
            ic = pg.get("icones") or []
            for i, (txt, sl) in enumerate(zip(itens, el["slots"])):
                v = dict(vars_base, texto=txt, numero="%02d" % (i + 1))
                if i < len(ic):
                    v["icone"] = ic[i]
                ps = dict(el.get("parametros", {})); ps.update(sl.get("parametros", {}))
                pn = dict(el.get("parametros_numericos", {})); pn.update(sl.get("parametros_numericos", {}))
                if "caixa" not in sl:
                    P.config.append("página %d: lista '%s': cada lugar precisa de 'caixa'" % (n, el["campo"])); continue
                _instanciar(cx, sl.get("componente", el.get("componente")), pai, sl["caixa"], None, v, ps, pn, sl.get("nome"))
    return cx.texturas
