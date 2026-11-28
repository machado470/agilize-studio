"""Compila briefing + estilo + receitas + tokens da marca → trabalho do adaptador Photoshop (um por formato).

compilar(briefing, formato, pastas_estilos) → (trabalho, relatorio)   — função pura e determinística.
P1.3.7: preparar(...) valida o briefing inteiro; compilar_slide(prep, i) gera UM slide sozinho (posição canônica 'p01',
com uma página de folga de cada lado que tem vizinha) — as mesmas operações da montagem completa, deslocadas.

Ordem das proteções (todas antes de qualquer chamada ao Photoshop):
  1. contratos (briefing, estilo efetivo por formato e tipo de página, receitas): campos desconhecidos, faixas, tipos;
  2. estilo × MARCA: tokens existentes e do tipo certo, fontes só da marca, tamanhos ≥ mínimo da marca,
     margem ≥ margem segura, contraste ≥ mínimo APROVADO (proposto = aviso) → REGRA_DA_MARCA_PROTEGIDA;
  3. conteúdo × RECEITA: campos obrigatórios/desconhecidos, tamanhos, quantidade de itens, campo sem zona na
     variante escolhida (elemento incompatível), imagem ausente (omitir ou falhar, conforme o estilo);
  4. texto que não cabe: recusado (TEXTO_NAO_CABE) — nunca reduzido abaixo do estilo/mínimo da marca;
  5. o trabalho gerado ainda passa pela validação obrigatória do adaptador (limites, memória, caminhos, sobrescrita).
"""
import math, os, re
from . import carregar as C
from . import cena as CENA
from nucleo import config, tokens, tipografia, cores, grade, geometria, log, jsonc
from nucleo.erros import erro, NucleoErro

ESTIMATIVA_LARGURA = 0.55       # largura média de caractere / corpo, para estimar linhas de parágrafo (conservadora)
LIMITE_INFERIOR_LARGURA = 0.40  # abaixo disto nenhuma fonte de texto usual cabe: recusa antecipada de linha impossível
SUBIDA = 0.85                   # fração do corpo acima da linha de base (posiciona a 1ª linha dentro da zona)
PAPEIS_TEXTO = {"titulo": "titulo", "subtitulo": "subtitulo", "texto": "texto", "itens": "item", "cta": "cta"}
_TOKEN_NO_TEXTO = re.compile(r"\{[a-z0-9][a-z0-9-]*\}")


def _r(x):
    return geometria.arredondar(x, 2)


class _Problemas:
    def __init__(self):
        self.marca, self.config, self.avisos = [], [], []
        self.componentes_usados = set()      # P1.3.7: dependências do slide (componentes instanciados)
        self.pagina_real = self.total_paginas = None   # P1.3.10: numeração (o slide montado sozinho fica na posição 1)
        self.cortes = []                     # P1.3.10: cortes tipográficos autorizados pela receita

    def lancar(self):
        self.marca, self.config = list(dict.fromkeys(self.marca)), list(dict.fromkeys(self.config))   # sem repetir por página
        if self.marca:
            raise erro("REGRA_DA_MARCA_PROTEGIDA", "o estilo/conteúdo viola regra obrigatória da marca", {"erros": self.marca + self.config})
        if self.config:
            raise erro("CONFIG_INVALIDA", "%d problema(s) de configuração" % len(self.config), {"erros": self.config})


# ---------------------------------------------------------------- estilo efetivo × marca
def estilo_efetivo(base, formato, tipo, fundo=None):
    """identidade (tokens) → estilo base → por formato → por tipo → FUNDO NOMEADO da página (P1.3.10). O fundo só troca
    paleta/fundo do estilo; o contraste de todos os papéis é conferido de novo contra ele (validar_estilo_na_marca)."""
    e = base
    if formato in base.get("por_formato", {}):
        e = C.mesclar(e, base["por_formato"][formato])
    if tipo in base.get("por_tipo", {}):
        e = C.mesclar(e, base["por_tipo"][tipo])
    if fundo is not None:
        e = C.mesclar(e, base["fundos"][fundo])
    e = {k: v for k, v in e.items() if k not in ("por_formato", "por_tipo", "fundos")}
    C.validar(e, "estilo.v1")
    return e


def _cor(ref, res, onde, P):
    try:
        if ref.startswith("{"):
            d = res.detalhe(ref[1:-1])
            if d["tipo"] != "cor":
                P.config.append("%s: token '%s' não é cor" % (onde, ref)); return None
            return d["valor"]
        return cores.normalizar_hex(ref)
    except NucleoErro as e:
        P.config.append("%s: %s (%s)" % (onde, e.mensagem, e.codigo)); return None


def _contraste(P, res, frente, fundos, token, onde):
    try:
        d = res.detalhe(token)
    except NucleoErro:
        P.avisos.append("%s: a marca não define '%s'; contraste não conferido" % (onde, token)); return
    for f in fundos:
        r = cores.contraste(frente, f)
        if r < d["valor"]:
            msg = "%s: contraste %.2f:1 abaixo de %s:1 (%s, camada %s)" % (onde, r, d["valor"], token, d["camada"])
            (P.marca if d["camada"] == "padrao" else P.avisos).append(msg)


def validar_estilo_na_marca(E, res, regras, receita, tipo, P):
    """estilo efetivo de UM tipo de página contra a marca; devolve o 'resolvido' (cores hex, fontes PostScript)."""
    pal = {}
    for k, ref in sorted(E["paleta"].items()):
        if not re.match(r"^[a-z][a-z0-9_]*$", k):
            P.config.append("paleta: nome de cor '%s' inválido (minúsculas, números e _)" % k); continue
        pal[k] = _cor(ref, res, "paleta.%s" % k, P)
    def chave(k, onde):
        if k not in pal or pal[k] is None:
            P.config.append("%s: cor '%s' não está na paleta" % (onde, k)); return None
        return pal[k]
    tip = {}
    for papel, t in sorted(E["tipografia"].items()):
        onde = "tipografia.%s" % papel
        try:
            d = res.detalhe(t["fonte"][1:-1])
            if d["tipo"] != "postscript":
                P.config.append("%s: '%s' não é fonte (PostScript) da marca" % (onde, t["fonte"])); fonte = None
            else:
                fonte = d["valor"]
        except NucleoErro as e:
            P.config.append("%s: %s (%s)" % (onde, e.mensagem, e.codigo)); fonte = None
        if t["papel_marca"] not in regras:
            P.config.append("%s: papel '%s' não existe nas regras tipográficas da marca" % (onde, t["papel_marca"])); minimo = None
        else:
            for a in tipografia.verificar_tamanho(regras, t["papel_marca"], t["tamanho_px"]):
                if a["nivel"] == "erro":
                    P.marca.append("%s: %s px (%s para o papel '%s' da marca, limite %s)" % (onde, t["tamanho_px"], a["codigo"], t["papel_marca"], a["limite"]))
            minimo = regras[t["papel_marca"]].get("min")
        tip[papel] = dict(t, fonte=fonte, cor_hex=chave(t["cor"], onde), minimo=minimo)
    margem_marca = res.valor("margem-segura")
    margem = E.get("espacamento", {}).get("margem_px", margem_marca)
    if margem < margem_marca:
        P.marca.append("espacamento.margem_px %s menor que a margem segura da marca (%s)" % (margem, margem_marca))
    fundos = [x for x in (pal.get("fundo"), pal.get("fundo_2") if E["fundo"]["tipo"] == "gradiente" else None) if x]
    if E["fundo"]["tipo"] == "gradiente" and not pal.get("fundo_2"):
        P.config.append("fundo: gradiente exige paleta.fundo_2")
    for papel, t in sorted(tip.items()):
        limiar = "contraste-manchete-min" if papel == "titulo" or t["papel_marca"] in ("manchete", "destaque") else "contraste-apoio-min"
        if t.get("sobre"):                                   # P1.3.5: o papel declara a superfície onde fica (ex.: cartão branco)
            sup = chave(t["sobre"], "tipografia.%s.sobre" % papel)
            if sup and t["cor_hex"]:
                _contraste(P, res, t["cor_hex"], [sup], limiar, "tipografia.%s (sobre %s)" % (papel, t["sobre"]))
        elif t["cor_hex"] and fundos and papel != "cta" and not (papel == "item" and E["itens"].get("superficie")):
            _contraste(P, res, t["cor_hex"], fundos, limiar, "tipografia.%s" % papel)
    for i, l in enumerate(E["fundo"].get("luzes", [])):
        chave(l["cor"], "fundo.luzes[%d]" % i)
    for i, d in enumerate(E.get("decoracao", [])):
        chave(d["cor"], "decoracao[%d]" % i)
        if d["caixa"]["x"] + d["caixa"]["largura"] > 1 or d["caixa"]["y"] + d["caixa"]["altura"] > 1:
            P.config.append("decoracao[%d]: caixa passa da página (invadiria a página vizinha)" % i)
    for k in ("sombra", "brilho"):
        if k in E["protagonista"]:
            chave(E["protagonista"][k]["cor"], "protagonista.%s" % k)
    if E["protagonista"]["ajuste"] == "cobrir" and E["protagonista"].get("mascara", "nenhuma") != "nenhuma":
        P.config.append("protagonista: 'cobrir' já recorta na caixa; não combine com 'mascara' (elementos incompatíveis)")
    cta_fundo = chave(E["cta"]["cor_fundo"], "cta.cor_fundo")
    if cta_fundo and tip.get("cta", {}).get("cor_hex"):
        _contraste(P, res, tip["cta"]["cor_hex"], [cta_fundo], "contraste-apoio-min", "cta (texto × botão)")
    if "sombra" in E["cta"]:
        chave(E["cta"]["sombra"]["cor"], "cta.sombra")
    it = E["itens"]
    for k in ("cor_marcador", "cor_numero"):
        if k in it:
            chave(it[k], "itens.%s" % k)
    if it["marcador"] != "nenhum" and not ("cor_marcador" in it and "cor_numero" in it):
        P.config.append("itens: marcador exige cor_marcador e cor_numero")
    if it.get("superficie"):
        sup, ts = chave("superficie", "itens.superficie"), chave("texto_na_superficie", "itens.superficie")
        if sup and ts:
            _contraste(P, res, ts, [sup], "contraste-apoio-min", "itens (texto × superfície)")
    CENA.validar_fundo_e_tratamentos(E, pal, tip, P, res)
    CENA.validar_componentes(E, pal, tip, P)
    variante = E["composicao"].get(tipo)
    if variante is None:
        P.config.append("composicao.%s: o estilo não escolheu variante para este tipo de página" % tipo); v = None
    elif variante not in receita["variantes"]:
        P.config.append("composicao.%s: variante '%s' não existe na receita (há: %s)" % (tipo, variante, sorted(receita["variantes"]))); v = None
    else:
        v = receita["variantes"][variante]
        if E["marca"]["paginas"] != "nenhuma" and E["marca"]["posicao"] not in v["marca"]:
            P.config.append("marca.posicao '%s' colide com a variante '%s' de %s" % (E["marca"]["posicao"], variante, tipo))
    return {"paleta": pal, "tipografia": tip, "margem": margem, "variante": variante, "zonas": v["zonas"] if v else {},
            "cena": v.get("cena") if v else None}


# ---------------------------------------------------------------- conteúdo × receita
def validar_conteudo(pg, i, receita, S, E, P, briefing=None):
    onde = "paginas[%d] (%s)" % (i, pg["tipo"])
    if S.get("cena"):
        CENA.validar_conteudo_cena(pg, onde, S["cena"], E, S, briefing or {}, P)
    elif "enfase" in pg or "icones" in pg:
        P.config.append("%s: 'enfase' e 'icones' só valem em variante com cena (elemento incompatível)" % onde)
    for k in sorted(pg):
        if k in ("tipo", "enfase", "icones", "fundo", "numeracao"):
            continue
        if k not in receita["campos"]:
            P.config.append("%s: campo '%s' não existe na receita '%s' (elemento incompatível)" % (onde, k, receita["id"])); continue
        if k not in S["zonas"] and S["variante"] and not S.get("cena"):
            P.config.append("%s: a variante '%s' não tem lugar para '%s' (elemento incompatível)" % (onde, S["variante"], k))
    for k, c in sorted(receita["campos"].items()):
        v = pg.get(k)
        if v is None:
            if c["obrigatorio"]:
                P.config.append("%s: '%s' é obrigatório" % (onde, k))
            continue
        textos = v if isinstance(v, list) else [v]
        if c["tipo"] == "lista":
            if not c.get("min_itens", 1) <= len(v) <= c.get("max_itens", 12):
                P.config.append("%s: '%s' precisa de %d a %d itens" % (onde, k, c.get("min_itens", 1), c.get("max_itens", 12)))
        if c["tipo"] != "imagem":
            for t in textos:
                if "max_caracteres" in c and len(t) > c["max_caracteres"]:
                    P.config.append("%s: '%s' com %d caracteres (máximo %d)" % (onde, k, len(t), c["max_caracteres"]))
                if "max_linhas" in c and t.count("\n") + 1 > c["max_linhas"]:
                    P.config.append("%s: '%s' com mais de %d linhas" % (onde, k, c["max_linhas"]))
                if _TOKEN_NO_TEXTO.search(t):
                    P.config.append("%s: '%s' contém '{...}' (reservado a tokens da marca)" % (onde, k))


# ---------------------------------------------------------------- geração das operações
class _Gerador:
    def __init__(self, n_pag):
        self.ops, self.cont = [], {}

    def id(self, pag, papel):
        k = (pag, papel); self.cont[k] = self.cont.get(k, 0) + 1
        if self.cont[k] > 99:
            raise erro("FORA_DO_LIMITE", "elementos '%s' demais na página %d" % (papel, pag), {})
        return "p%02d-%s-%02d" % (pag, papel, self.cont[k])

    def add(self, op):
        self.ops.append(op); return op["id"]


def _zona_abs(z, sz):
    return {"x": _r(sz["x"] + z["x"] * sz["largura"]), "y": _r(sz["y"] + z["y"] * sz["altura"]),
            "largura": _r(z["largura"] * sz["largura"]), "altura": _r(z["altura"] * sz["altura"])}


def _x_alinhado(z, al):
    return {"esquerda": z["x"], "centro": _r(z["x"] + z["largura"] / 2), "direita": _r(z["x"] + z["largura"])}[al]


def _linhas(G, pag, pai, papel_el, texto, t, z, al, onde, P):
    """texto em linhas de ponto (cada linha com 'caber' até o mínimo da marca)."""
    linhas = texto.upper().split("\n") if t.get("maiusculas") else texto.split("\n")
    ef = t.get("entrelinha_fator", 1.15)
    alt = t["tamanho_px"] * (1 + ef * (len(linhas) - 1))
    if alt > z["altura"] + 0.5:
        P.config.append("%s: %d linha(s) de %s px pedem %.0f px de altura; a zona tem %.0f (TEXTO_NAO_CABE — o tamanho não é reduzido)" % (onde, len(linhas), t["tamanho_px"], alt, z["altura"]))
    for k, lin in enumerate(linhas):
        minimo = t["minimo"] or t["tamanho_px"]
        if len(lin) * minimo * LIMITE_INFERIOR_LARGURA > z["largura"]:
            P.config.append("%s: a linha '%s…' não cabe na zona nem no mínimo da marca (%s px) — TEXTO_NAO_CABE" % (onde, lin[:24], minimo))
        G.add({"op": "texto", "id": G.id(pag, papel_el), "pai": pai, "texto": lin, "fonte": t["fonte"], "tamanho_px": t["tamanho_px"],
               "papel_tipografico": t["papel_marca"], "cor": t["cor_hex"], "x": _x_alinhado(z, al),
               "y": _r(z["y"] + t["tamanho_px"] * SUBIDA + k * t["tamanho_px"] * ef), "alinhamento": al,
               "rastreamento": t.get("rastreamento", 0), "caber": {"largura_max_px": z["largura"], "minimo_px": minimo}, "nome": lin[:40]})


def _paragrafo(G, pag, pai, papel_el, texto, t, z, al, onde, P, regras, cor=None):
    ef = t.get("entrelinha_fator", 1.3)
    cpl = max(1, int(z["largura"] // (t["tamanho_px"] * ESTIMATIVA_LARGURA)))
    n = sum(max(1, math.ceil(len(p) / cpl)) for p in texto.split("\n"))
    if n * t["tamanho_px"] * ef > z["altura"] + 0.5:
        P.config.append("%s: ~%d linha(s) a %s px não cabem em %.0f px de altura (TEXTO_NAO_CABE — encurte o texto; o tamanho não é reduzido)" % (onde, n, t["tamanho_px"], z["altura"]))
    mx = regras.get(t["papel_marca"], {}).get("max_linhas")
    if mx is not None and n > mx:
        P.marca.append("%s: ~%d linhas acima do máximo da marca para '%s' (%d)" % (onde, n, t["papel_marca"], mx))
    G.add({"op": "texto", "id": G.id(pag, papel_el), "pai": pai, "texto": texto, "fonte": t["fonte"], "tamanho_px": t["tamanho_px"],
           "papel_tipografico": t["papel_marca"], "cor": cor or t["cor_hex"], "alinhamento": al, "rastreamento": t.get("rastreamento", 0),
           "entrelinha_px": _r(t["tamanho_px"] * ef), "caixa": z, "nome": texto[:40].replace("\n", " ")})


def _efeito(G, pag, alvo, nome, e, pal, recorte, tipo):
    G.add({"op": "efeito", "id": G.id(pag, tipo), "alvo": alvo, "tipo": tipo, "cor": pal[e["cor"]], "dx": e["dx"], "dy": e["dy"],
           "desfoque_px": e["desfoque_px"], "opacidade": e["opacidade"], "recortar_em": recorte, "nome": nome})


def _pagina(G, n, pg, E, S, pagina, regras, assinatura, P, raiz):
    pal, tip = S["paleta"], S["tipografia"]
    if S.get("cena"):                                       # P1.3.5: composição detalhada (posições da cena + componentes do estilo)
        return CENA.pagina(G, n, pg, E, S, pagina, regras, P.briefing, P, raiz, P.ampliacao)
    sz = grade.area_util(pagina, S["margem"])
    resp = E.get("espacamento", {}).get("respiro_px", 24)
    onde = "página %d (%s)" % (n, pg["tipo"])
    # fundo
    gf = G.add({"op": "grupo", "id": G.id(n, "fundo"), "nome": "FUNDO"})
    preench = {"cor": pal["fundo"]} if E["fundo"]["tipo"] == "solido" else \
        {"gradiente": {"tipo": "linear", "angulo": E["fundo"].get("angulo", 90), "paradas": [{"cor": pal["fundo"], "posicao": 0}, {"cor": pal["fundo_2"], "posicao": 1}]}}
    G.add({"op": "forma", "id": G.id(n, "base"), "pai": gf, "tipo": "retangulo", "retangulo": pagina, "preenchimento": preench, "nome": "BASE"})
    for l in E["fundo"].get("luzes", []):
        G.add({"op": "luz", "id": G.id(n, "luz"), "pai": gf, "cor": pal[l["cor"]], "desfoque_px": l["desfoque_px"], "opacidade": l["opacidade"],
               "retangulo": {"x": _r(pagina["x"] + l["x"] * pagina["largura"]), "y": _r(l["y"] * pagina["altura"]),
                             "largura": _r(l["largura"] * pagina["largura"]), "altura": _r(l["altura"] * pagina["altura"])},
               "recortar_em": pagina, "nome": "LUZ"})
    # decoração (elementos gráficos do estilo)
    decs = [d for d in E.get("decoracao", []) if pg["tipo"] in d.get("tipos_de_pagina", C.TIPOS_DE_PAGINA)]
    if decs:
        gd = G.add({"op": "grupo", "id": G.id(n, "decoracao"), "nome": "DECORACAO"})
        for d in decs:
            c = {"x": _r(pagina["x"] + d["caixa"]["x"] * pagina["largura"]), "y": _r(d["caixa"]["y"] * pagina["altura"]),
                 "largura": _r(d["caixa"]["largura"] * pagina["largura"]), "altura": _r(d["caixa"]["altura"] * pagina["altura"])}
            if d["tipo"] == "circulo":                      # círculo de verdade em qualquer formato: diâmetro = menor lado da caixa
                dm = min(c["largura"], c["altura"])
                c = {"x": _r(c["x"] + (c["largura"] - dm) / 2), "y": _r(c["y"] + (c["altura"] - dm) / 2), "largura": _r(dm), "altura": _r(dm)}
            if d["tipo"] in ("circulo", "faixa"):
                G.add({"op": "forma", "id": G.id(n, "decoracao"), "pai": gd, "tipo": "elipse" if d["tipo"] == "circulo" else "retangulo",
                       "retangulo": c, "preenchimento": {"cor": pal[d["cor"]]}, "opacidade": d["opacidade"], "nome": d["tipo"].upper()})
            else:
                esp, raio = d.get("espaco_px", 40), d.get("raio_px", 3)
                cols, lins = int(c["largura"] // esp) + 1, int(c["altura"] // esp) + 1
                if cols * lins > 80:
                    P.config.append("%s: decoração 'pontos' geraria %d formas (máximo 80)" % (onde, cols * lins)); continue
                for yy in range(lins):
                    for xx in range(cols):
                        G.add({"op": "forma", "id": G.id(n, "ponto"), "pai": gd, "tipo": "elipse", "opacidade": d["opacidade"],
                               "retangulo": {"x": _r(c["x"] + xx * esp - raio), "y": _r(c["y"] + yy * esp - raio), "largura": 2 * raio, "altura": 2 * raio},
                               "preenchimento": {"cor": pal[d["cor"]]}, "nome": "PONTO"})
    # conteúdo
    gc = G.add({"op": "grupo", "id": G.id(n, "conteudo"), "nome": "CONTEUDO"})
    Z = {k: _zona_abs(z, sz) for k, z in S["zonas"].items()}
    AL = {k: E.get("alinhamento") or z.get("alinhamento", "esquerda") for k, z in S["zonas"].items()}   # o estilo pode alinhar os textos
    if pg.get("imagem") and "imagem" in Z:
        if not os.path.isfile(os.path.join(raiz, pg["imagem"])):
            if E["protagonista"]["ausente"] == "falhar":
                P.config.append("%s: imagem ausente '%s' (o estilo exige o protagonista)" % (onde, pg["imagem"]))
            else:
                P.avisos.append("%s: imagem ausente '%s' — protagonista omitido (regra do estilo)" % (onde, pg["imagem"]))
        else:
            z = Z["imagem"]; pr = E["protagonista"]
            im = G.add({"op": "imagem", "id": G.id(n, "protagonista"), "pai": gc, "arquivo": pg["imagem"], "caixa": z, "ajuste": pr["ajuste"],
                        "ampliacao_max_pct": P.ampliacao, "nome": "PROTAGONISTA"})
            for k in ("sombra", "brilho"):
                if k in pr:
                    _efeito(G, n, im, k.upper() + " DO PROTAGONISTA", pr[k], pal, pagina, k)
            if pr.get("mascara", "nenhuma") != "nenhuma":
                G.add({"op": "mascara", "id": G.id(n, "mascara"), "alvo": im, "tipo": pr["mascara"], "retangulo": z})
    for campo in ("titulo", "subtitulo"):
        if pg.get(campo) and campo in Z:
            _linhas(G, n, gc, campo, pg[campo], tip[campo], Z[campo], AL[campo], "%s %s" % (onde, campo), P)
    if pg.get("texto") and "texto" in Z:
        _paragrafo(G, n, gc, "texto", pg["texto"], tip["texto"], Z["texto"], AL["texto"], onde + " texto", P, regras)
    if pg.get("itens") and "itens" in Z:
        _itens(G, n, gc, pg["itens"], E, S, Z["itens"], AL["itens"], S["zonas"]["itens"].get("disposicao", "lista"), resp, onde, P, regras, pagina)
    if pg.get("cta") and "cta" in Z:
        z, c, t = Z["cta"], E["cta"], tip["cta"]
        h = c["altura_px"]; w = _r(z["largura"] * c["largura_fator"])
        if h > z["altura"] + 0.5:
            P.config.append("%s: botão de %s px não cabe na zona de %.0f px" % (onde, h, z["altura"]))
        x = {"esquerda": z["x"], "centro": _r(z["x"] + (z["largura"] - w) / 2), "direita": _r(z["x"] + z["largura"] - w)}[AL["cta"]]
        bt = {"x": x, "y": _r(z["y"] + (z["altura"] - h) / 2), "largura": w, "altura": h}
        f = {"op": "forma", "id": G.id(n, "botao"), "pai": gc, "tipo": c["forma"], "retangulo": bt, "preenchimento": {"cor": pal[c["cor_fundo"]]}, "nome": "BOTAO"}
        if c["forma"] == "retangulo_arredondado":
            f["raio_px"] = c.get("raio_px", h / 2)
        botao = G.add(f)
        if "sombra" in c:
            _efeito(G, n, botao, "SOMBRA DO BOTAO", c["sombra"], pal, pagina, "sombra")
        _linhas(G, n, gc, "cta", pg["cta"], t, {"x": _r(bt["x"] + resp), "y": _r(bt["y"] + (h - t["tamanho_px"]) / 2), "largura": _r(w - 2 * resp), "altura": t["tamanho_px"]},
                "centro", onde + " cta", P)
    # assinatura da marca
    m = E["marca"]
    if m["paginas"] == "todas" or (m["paginas"] == "capa_e_cta" and pg["tipo"] in ("capa", "cta")):
        if not assinatura:
            P.config.append("%s: o estilo posiciona a assinatura, mas o briefing não tem 'assinatura'" % onde)
        else:
            t = tip["assinatura"]; lado, al = m["posicao"].split("_")
            al = {"esquerda": "esquerda", "centro": "centro", "direita": "direita"}[al]
            gm = G.add({"op": "grupo", "id": G.id(n, "marca"), "nome": "MARCA"})
            y = _r(sz["y"] + t["tamanho_px"] * SUBIDA) if lado == "topo" else _r(sz["y"] + sz["altura"])
            G.add({"op": "texto", "id": G.id(n, "assinatura"), "pai": gm, "texto": assinatura.upper() if t.get("maiusculas") else assinatura,
                   "fonte": t["fonte"], "tamanho_px": t["tamanho_px"], "papel_tipografico": t["papel_marca"], "cor": t["cor_hex"],
                   "x": _x_alinhado(sz, al), "y": y, "alinhamento": al, "rastreamento": t.get("rastreamento", 0),
                   "caber": {"largura_max_px": sz["largura"], "minimo_px": t["minimo"] or t["tamanho_px"]}, "nome": "ASSINATURA"})


def _itens(G, n, gc, itens, E, S, z, al, disp, resp, onde, P, regras, pagina):
    t, it, pal = S["tipografia"]["item"], E["itens"], S["paleta"]
    k = len(itens)
    if disp == "lista":
        h = (z["altura"] - (k - 1) * resp) / k
        if h < t["tamanho_px"] * 1.1:
            P.config.append("%s: %d itens não cabem na zona (%.0f px por item para corpo %s)" % (onde, k, h, t["tamanho_px"])); return
        m = min(h, t["tamanho_px"] * 2.0) if it["marcador"] != "nenhum" else 0
        for i, txt in enumerate(itens):
            y0 = z["y"] + i * (h + resp)
            if m:
                G.add({"op": "forma", "id": G.id(n, "marcador"), "pai": gc, "tipo": "elipse" if it["marcador"] == "circulo" else "retangulo",
                            "retangulo": {"x": _r(z["x"]), "y": _r(y0 + (h - m) / 2), "largura": _r(m), "altura": _r(m)},
                            "preenchimento": {"cor": pal[it["cor_marcador"]]}, "nome": "MARCADOR %d" % (i + 1)})
                G.add({"op": "texto", "id": G.id(n, "numero"), "pai": gc, "texto": str(i + 1), "fonte": t["fonte"], "tamanho_px": t["tamanho_px"],
                       "papel_tipografico": t["papel_marca"], "cor": pal[it["cor_numero"]], "x": _r(z["x"] + m / 2),
                       "y": _r(y0 + h / 2 + t["tamanho_px"] * 0.35), "alinhamento": "centro", "nome": "NUMERO %d" % (i + 1)})
            zt = {"x": _r(z["x"] + m + (resp if m else 0)), "y": _r(y0 + (h - t["tamanho_px"]) / 2), "largura": _r(z["largura"] - m - (resp if m else 0)), "altura": t["tamanho_px"]}
            _linhas(G, n, gc, "item", txt, t, zt, "esquerda", "%s item %d" % (onde, i + 1), P)
    else:
        cols = min(it.get("colunas_grade", 2), k); lins = math.ceil(k / cols)
        w = (z["largura"] - (cols - 1) * resp) / cols; h = (z["altura"] - (lins - 1) * resp) / lins
        for i, txt in enumerate(itens):
            c = {"x": _r(z["x"] + (i % cols) * (w + resp)), "y": _r(z["y"] + (i // cols) * (h + resp)), "largura": _r(w), "altura": _r(h)}
            cor = None
            if it.get("superficie"):
                f = {"op": "forma", "id": G.id(n, "cartao"), "pai": gc, "tipo": E["cta"]["forma"], "retangulo": c, "preenchimento": {"cor": pal["superficie"]}, "nome": "CARTAO %d" % (i + 1)}
                if E["cta"]["forma"] == "retangulo_arredondado":
                    f["raio_px"] = min(E["cta"].get("raio_px", 24), h / 2)
                G.add(f); cor = pal["texto_na_superficie"]
            dentro = {"x": _r(c["x"] + resp), "y": _r(c["y"] + resp), "largura": _r(max(1, w - 2 * resp)), "altura": _r(max(1, h - 2 * resp))}
            _paragrafo(G, n, gc, "item", txt, t, dentro, "centro" if al == "centro" else "esquerda", "%s item %d" % (onde, i + 1), P, regras, cor)


_NUM_CAMPO = re.compile(r"\{(pagina|total)(?::(0?[1-3])d)?\}")


def _validar_numeracao(base, P):
    """P1.3.10: o formato só aceita {pagina}/{total} (com zeros opcionais: {pagina:02d}); nada de expressão."""
    n = base.get("numeracao")
    if not n:
        return False
    resto = _NUM_CAMPO.sub("", n["formato"])
    if "{" in resto or "}" in resto:
        P.config.append("numeracao.formato '%s': só {pagina} e {total} (ex.: '{pagina:02d} / {total:02d}')" % n["formato"])
        return False
    return n.get("ativa", True)


def formatar_numeracao(formato, pagina, total):
    def troca(m):
        v = pagina if m.group(1) == "pagina" else total
        return ("%0" + m.group(2) + "d") % v if m.group(2) else str(v)
    return _NUM_CAMPO.sub(troca, formato)


# ---------------------------------------------------------------- entrada
def preparar(briefing, formato, pastas_estilos=None):
    """valida o briefing INTEIRO para um formato (contratos, estilo × marca, conteúdo × receita) e devolve o que a
    geração precisa. Nada é gerado com estilo/conteúdo inválido. Usado por compilar() e compilar_slide() (P1.3.7)."""
    C.validar(briefing, "briefing.v1")
    if formato not in briefing["formatos"]:
        raise erro("VALOR_INVALIDO", "formato '%s' não está no briefing" % formato, {"formato": formato})
    op = {"campanha": briefing["marca"]["campanha"]} if "campanha" in briefing["marca"] else None
    res = tokens.criar_resolvedor(config.ler_json(os.path.join(C.RAIZ, briefing["marca"]["tokens"])), op)
    base, cadeia = C.carregar_estilo(briefing["estilo"], pastas_estilos)
    if "marcas" in base and res.marca() not in base["marcas"]:
        raise erro("CONFIG_INVALIDA", "o estilo '%s' é das marcas %s, não de '%s'" % (base["id"], base["marcas"], res.marca()),
                   {"estilo": base["id"], "marca": res.marca(), "motivo": "estilo_de_outra_marca"})
    regras = tipografia.regras_de_tokens(res)
    paginas = briefing["paginas"]
    fmt = grade.montar_formato({"id": briefing["id"], "formato_marca": formato, "paginas": len(paginas)}, res)
    P = _Problemas()
    P.ampliacao = res.valor("ampliacao-max-pct") if res.existe("ampliacao-max-pct") else 100
    P.briefing = briefing
    estados = []
    numeracao_ok = _validar_numeracao(base, P)
    for i, pg in enumerate(paginas):
        t = pg["tipo"]
        fundo = pg.get("fundo")
        if fundo is not None and fundo not in base.get("fundos", {}):
            P.config.append("paginas[%d] (%s): fundo '%s' não existe no estilo (há: %s)" % (i, t, fundo, sorted(base.get("fundos", {}))))
            fundo = None
        E = estilo_efetivo(base, formato, t, fundo)
        receita = C.receita_com_variante(t, E["composicao"].get(t), briefing.get("receitas"))
        S = validar_estilo_na_marca(E, res, regras, receita, t, P)
        validar_conteudo(pg, i, receita, S, E, P, briefing)
        if S.get("cena"):
            b, pr = S["cena"]["base"], fmt["paginas"][i]["pagina"]
            if (b["largura"], b["altura"]) != (pr["largura"], pr["altura"]):
                P.config.append("paginas[%d] (%s): a cena '%s' foi composta para %dx%d; o formato '%s' tem %dx%d (elemento incompatível — escolha outra variante para este formato)"
                                % (i, t, S["variante"], b["largura"], b["altura"], formato, pr["largura"], pr["altura"]))
        estados.append((E, S))
    P.lancar()                                              # nada é gerado com estilo/conteúdo inválido
    return {"briefing": briefing, "formato": formato, "res": res, "base": base, "cadeia": cadeia, "regras": regras,
            "paginas": paginas, "fmt": fmt, "P": P, "estados": estados, "numeracao_ok": numeracao_ok}


def compilar(briefing, formato, pastas_estilos=None):
    prep = preparar(briefing, formato, pastas_estilos)
    paginas, fmt, P, estados, regras, res, base = prep["paginas"], prep["fmt"], prep["P"], prep["estados"], prep["regras"], prep["res"], prep["base"]
    G = _Gerador(len(paginas))
    texturas = []
    P.cortes = []
    for i, pg in enumerate(paginas):
        E, S = estados[i]
        P.pagina_real, P.total_paginas = i + 1, len(paginas)
        tx = _pagina(G, i + 1, pg, E, S, fmt["paginas"][i]["pagina"], regras, briefing.get("assinatura"), P, C.RAIZ)
        for x in tx or []:
            if x not in texturas:
                texturas.append(x)
    P.lancar()
    trabalho = {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "%s-%s" % (briefing["id"], formato), "marca": dict(briefing["marca"]),
                "saida": {"pasta": briefing["saida"]["pasta"], "nome": "%s-%s" % (briefing["saida"]["nome"], formato)},
                "documento": {"largura": fmt["documento"]["largura"], "altura": fmt["altura"], "resolucao": 72, "paginas": len(paginas), "fundo": "transparente"},
                "previa": {"largura_max": 1600, "por_pagina": True}, "operacoes": G.ops}
    relatorio = {"estilo": base["id"], "heranca": prep["cadeia"], "formato": formato, "marca": res.marca(),
                 "variantes": [{"pagina": i + 1, "tipo": pg["tipo"], "variante": estados[i][1]["variante"]} for i, pg in enumerate(paginas)],
                 "operacoes": len(G.ops), "avisos": list(dict.fromkeys(P.avisos)), "texturas": texturas, "assinatura_trabalho": log.hash_curto(jsonc.serializar(trabalho))}
    if P.cortes:                                            # só quando há: projetos anteriores mantêm o relatório idêntico
        relatorio["cortes_autorizados"] = list(P.cortes)
    return trabalho, relatorio


def contexto_slide(indice, total):
    """folga (em páginas) à esquerda e à direita do slide: a mesma tela vizinha que ele tem na montagem completa."""
    return (1 if indice > 0 else 0, 1 if indice < total - 1 else 0)


def compilar_slide(prep, indice):
    """P1.3.7: operações de UM slide, montado sozinho num documento com a página na posição canônica 1 (ids 'p01-',
    grupo 'Slide 01') e uma página de folga de cada lado que tem vizinha na montagem completa. As operações são as da
    montagem completa deslocadas e com outro prefixo de id (teste de equivalência). 'saida' fica para quem chama."""
    briefing, paginas, fmt = prep["briefing"], prep["paginas"], prep["fmt"]
    esq, dir_ = contexto_slide(indice, len(paginas))
    W, H = fmt["largura"], fmt["altura"]
    total = 1 + esq + dir_
    P = _Problemas()
    P.ampliacao, P.briefing = prep["P"].ampliacao, briefing
    G = _Gerador(1)
    E, S = prep["estados"][indice]
    P.pagina_real, P.total_paginas, P.cortes = indice + 1, len(paginas), []    # P1.3.10: número REAL (o slide fica na posição 1)
    tx = _pagina(G, 1, paginas[indice], E, S, grade.pagina(esq + 1, W, H), prep["regras"], briefing.get("assinatura"), P, C.RAIZ)
    P.lancar()
    trabalho = {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "%s-%s-slide" % (briefing["id"], prep["formato"]), "marca": dict(briefing["marca"]),
                "saida": None,
                "documento": {"largura": W * total, "altura": H, "resolucao": 72, "paginas": total, "fundo": "transparente"},
                "previa": {"largura_max": 1600, "por_pagina": True, "paginas": [esq + 1]}, "operacoes": G.ops}
    rel = {"pagina": indice + 1, "tipo": paginas[indice]["tipo"], "variante": S["variante"], "contexto": [esq, dir_], "origem_x": esq * W,
           "operacoes": len(G.ops), "avisos": list(dict.fromkeys(P.avisos)), "texturas": list(tx or []),
           "componentes_usados": sorted(P.componentes_usados)}
    if P.cortes:
        rel["cortes_autorizados"] = list(P.cortes)
    return trabalho, rel
