"""Validação OBRIGATÓRIA de um trabalho do adaptador Photoshop, antes de qualquer chamada ao programa.

validar(dados, carimbo) → (resolvido, relatorio)
  1. tokens da marca resolvidos pelo núcleo ('{cor-destaque}' → valor), se o trabalho tiver 'marca';
  2. contrato trabalho-photoshop.v1 (validador compartilhado: tipos, máximos, campos desconhecidos);
  3. regras por operação: campos obrigatórios e permitidos, pai/alvo criados antes, cores, faixas;
  4. limites operacionais (limites.json): lados, área, páginas, resolução, memória estimada, operações, textos;
  5. tipografia da marca (núcleo) quando a operação declara 'papel_tipografico';
  6. caminhos: entrada e saída só dentro das raízes permitidas, nunca em pasta protegida, sem '..';
     nenhum arquivo de saída pode existir (sobrescrita proibida).
Devolve o trabalho RESOLVIDO (coordenadas absolutas, caminhos absolutos), que é o único formato aceito pelo ES3.
Qualquer problema → NucleoErro (códigos do catálogo do núcleo). Nada aqui toca o Photoshop."""
import copy, glob, os, re
from . import limites as LIM
from nucleo import config, tokens, grade, tipografia, cores, elementos, log, jsonc, erros, geometria  # noqa: F401
from nucleo.erros import erro

CONTRATO = os.path.join(LIM.ADAPTADOR, "contratos", "trabalho-photoshop.v1.json")
ESQUEMA_RESOLVIDO = "agilize-studio/trabalho-photoshop-resolvido@1"
BASE = ["nome"]
CAMPOS = {   # permitidos por operação (além de op e id) — mesma lista fechada do ES3 (jsx\ps-validar.jsx)
    "grupo": BASE + ["pai"],
    "texto": BASE + ["pai", "pagina", "texto", "fonte", "tamanho_px", "cor", "x", "y", "caixa", "alinhamento", "rastreamento",
                     "entrelinha_px", "caber", "opacidade", "modo_mistura", "papel_tipografico"],
    "forma": BASE + ["pai", "pagina", "tipo", "retangulo", "raio_px", "pontos", "partes", "contorno_px", "preenchimento", "opacidade", "modo_mistura"],
    "imagem": BASE + ["pai", "pagina", "arquivo", "caixa", "ajuste", "ampliacao_max_pct", "desfoque_px", "opacidade", "modo_mistura"],
    "mascara": BASE + ["alvo", "pagina", "tipo", "retangulo", "suavizar_px", "inverter"],
    "recorte": BASE + ["alvo"],
    "efeito": BASE + ["alvo", "pagina", "tipo", "cor", "dx", "dy", "desfoque_px", "opacidade", "modo_mistura", "posicao", "recortar_em"],
    "luz": BASE + ["pai", "pagina", "retangulo", "forma", "raio_px", "cor", "desfoque_px", "opacidade", "modo_mistura", "recortar_em", "abaixo_de"],
    "transformar": BASE + ["alvo", "pagina", "escala_pct", "rotacao_graus", "mover_para", "dx", "dy"],
    "alinhar": BASE + ["alvo", "pagina", "referencia", "referencia_retangulo", "horizontal", "vertical"],
    # P1.3.5
    "encostar": BASE + ["alvo", "em", "espaco_px"],
    "risco": BASE + ["alvo", "cor", "espessura_px", "folga_px", "opacidade"],
}
OBRIGATORIOS = {"grupo": [], "texto": ["texto", "fonte", "tamanho_px", "cor"], "forma": ["tipo", "preenchimento"],
                "imagem": ["arquivo", "caixa"], "mascara": ["alvo", "tipo", "retangulo"], "recorte": ["alvo"],
                "efeito": ["alvo", "tipo", "cor"], "luz": ["retangulo", "cor", "desfoque_px"], "transformar": ["alvo"],
                "alinhar": ["alvo", "referencia"], "encostar": ["alvo", "em"], "risco": ["alvo", "cor", "espessura_px"]}
TIPOS = {"forma": ["retangulo", "retangulo_arredondado", "elipse", "poligono", "composta"], "mascara": ["retangulo", "elipse"], "efeito": ["sombra", "brilho"]}
TIPOS_PARTE = ["retangulo", "retangulo_arredondado", "elipse", "poligono"]
PARTES_MAX = 12
_CONTROLE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f]")


def _falha(msg, problemas):
    return erro("CONFIG_INVALIDA", msg, {"erros": problemas})


def _norm(p):
    return os.path.normcase(os.path.realpath(p))


def _dentro(c, base):
    return c == base or c.startswith(base + os.sep)


def _raiz_abs(rel):
    return _norm(os.path.expanduser(rel)) if rel.startswith("~") else _norm(os.path.join(LIM.RAIZ, rel))


def _caminho(rel, raizes, L, nome, saida=False):
    if os.path.isabs(rel) or re.match(r"^[A-Za-z]:", rel) or rel.startswith(("\\", "/")):
        raise erro("VALOR_INVALIDO", "%s: use caminho relativo à raiz AGILIZE" % nome, {"caminho": rel, "motivo": "caminho_absoluto"})
    if ".." in re.split(r"[\\/]", rel):
        raise erro("VALOR_INVALIDO", "%s: '..' não é permitido" % nome, {"caminho": rel})
    real = os.path.realpath(os.path.join(LIM.RAIZ, rel)); c = os.path.normcase(real)
    if not any(_dentro(c, _raiz_abs(r)) for r in raizes):
        raise erro("VALOR_INVALIDO", "%s fora das raízes permitidas %s" % (nome, raizes), {"caminho": rel, "motivo": "fora_das_raizes"})
    if saida and any(_dentro(c, _raiz_abs(p)) for p in L["protegidas"]):
        raise erro("VALOR_INVALIDO", "%s dentro de pasta protegida" % nome, {"caminho": rel, "motivo": "pasta_protegida"})
    return real


def _deslocar(o, dx):
    """coordenadas locais da página → absolutas no documento horizontal."""
    for k in ("caixa", "retangulo", "recortar_em", "mover_para", "referencia_retangulo"):
        if k in o:
            o[k] = dict(o[k]); o[k]["x"] = o[k]["x"] + dx
    if "x" in o:
        o["x"] = o["x"] + dx
    if "pontos" in o:
        o["pontos"] = [{"x": p["x"] + dx, "y": p["y"]} for p in o["pontos"]]
    if "partes" in o:
        o["partes"] = [dict(p) for p in o["partes"]]
        for p in o["partes"]:
            _deslocar(p, dx)


def validar(dados, carimbo):
    L = LIM.carregar()
    if not isinstance(dados, dict):
        raise erro("TIPO_INVALIDO", "trabalho deve ser objeto")
    original = copy.deepcopy(dados)
    T = copy.deepcopy(dados)
    res = None
    # 1. tokens da marca (antes do contrato: '{formato-quadrado-largura}' vira número)
    if isinstance(T.get("marca"), dict) and isinstance(T["marca"].get("tokens"), str):
        p = _caminho(T["marca"]["tokens"], ["marcas", "testes"], L, "marca.tokens")
        op = {k: T["marca"][k] for k in ("campanha", "permitir_provisorio") if k in T["marca"]}
        res = tokens.criar_resolvedor(config.ler_json(p), op)
        for k in ("documento", "operacoes", "previa"):
            if k in T:
                T[k] = res.resolver_referencias(T[k])
    # 2. contrato
    config.validar(T, config.ler_json(CONTRATO))
    d, ops = T["documento"], T["operacoes"]
    prob = []
    # 4. limites do documento
    paginas = d.get("paginas", 1)
    for k, v in (("largura", d["largura"]), ("altura", d["altura"])):
        if not L["lado_min_px"] <= v <= L["lado_max_px"]:
            prob.append("documento.%s=%s fora de %s..%s px" % (k, v, L["lado_min_px"], L["lado_max_px"]))
    if d["largura"] * d["altura"] > L["area_max_px"]:
        prob.append("documento: área %d px acima de %d" % (d["largura"] * d["altura"], L["area_max_px"]))
    if paginas > L["paginas_max"]:
        prob.append("documento.paginas=%d acima de %d" % (paginas, L["paginas_max"]))
    if not L["resolucao_min"] <= d["resolucao"] <= L["resolucao_max"]:
        prob.append("documento.resolucao=%s fora de %s..%s" % (d["resolucao"], L["resolucao_min"], L["resolucao_max"]))
    if d["largura"] % paginas:
        prob.append("documento.largura não é múltiplo de paginas")
    if len(ops) > L["operacoes_max"]:
        prob.append("operacoes: %d acima de %d" % (len(ops), L["operacoes_max"]))
    pp = (T.get("previa") or {}).get("paginas")          # P1.3.7: só as prévias pedidas (crescentes, sem repetir, ≤ páginas)
    if pp is not None and (pp != sorted(set(pp)) or any(not 1 <= x <= paginas for x in pp)):
        prob.append("previa.paginas: números de página crescentes, sem repetir, de 1 a %d" % paginas)
    if prob:
        raise erro("FORA_DO_LIMITE", "trabalho fora dos limites operacionais", {"erros": prob})
    lp = d["largura"] // paginas
    regras = tipografia.regras_de_tokens(res) if res else None
    # 3. regras por operação
    vistos, grupos, avisos, saida_ops = {}, set(), [], []
    for i, o in enumerate(ops):
        onde = "operacoes[%d] %s" % (i, o.get("id"))
        op = o["op"]
        extra = sorted(set(o) - set(CAMPOS[op]) - {"op", "id"})
        if extra:
            prob.append("%s: campo(s) %s não pertencem a '%s'" % (onde, extra, op))
        for k in OBRIGATORIOS[op]:
            if k not in o:
                prob.append("%s: '%s' é obrigatório em '%s'" % (onde, k, op))
        if op in TIPOS and o.get("tipo") not in TIPOS[op]:
            prob.append("%s: tipo '%s' não vale para '%s' (use %s)" % (onde, o.get("tipo"), op, TIPOS[op]))
        try:
            pid = elementos.ler_id(o["id"])
            if pid["pagina"] > paginas:
                prob.append("%s: id aponta para a página %d, o documento tem %d" % (onde, pid["pagina"], paginas))
        except erros.NucleoErro as e:
            prob.append("%s: id inválido (%s)" % (onde, e.mensagem))
        if o["id"] in vistos:
            prob.append("%s: id repetido" % onde)
        if "pai" in o and o["pai"] not in grupos:
            prob.append("%s: pai '%s' não é um grupo criado antes" % (onde, o["pai"]))
        if "alvo" in o:
            if o["alvo"] not in vistos:
                prob.append("%s: alvo '%s' não foi criado antes" % (onde, o["alvo"]))
            elif op in ("recorte", "efeito") and o["alvo"] in grupos:
                prob.append("%s: '%s' não vale para grupo" % (onde, op))
        if "pagina" in o and o["pagina"] > paginas:
            prob.append("%s: pagina %d não existe" % (onde, o["pagina"]))
        for k in ("cor",):
            if k in o:
                try:
                    o[k] = cores.normalizar_hex(o[k])
                except erros.NucleoErro:
                    prob.append("%s: cor inválida '%s'" % (onde, o[k]))
        if op == "texto":
            if ("caixa" in o) == ("x" in o or "y" in o) or ("caixa" not in o and not ("x" in o and "y" in o)):
                prob.append("%s: informe 'x' e 'y' (texto de ponto) OU 'caixa' (parágrafo)" % onde)
            if len(o.get("texto", "")) > L["texto_caracteres_max"]:
                prob.append("%s: texto com mais de %d caracteres" % (onde, L["texto_caracteres_max"]))
            if _CONTROLE.search(o.get("texto", "")):
                prob.append("%s: texto com caractere de controle (só '\\n' é aceito)" % onde)
            if not L["texto_tamanho_min_px"] <= o.get("tamanho_px", 1) <= L["texto_tamanho_max_px"]:
                prob.append("%s: tamanho_px fora de %s..%s" % (onde, L["texto_tamanho_min_px"], L["texto_tamanho_max_px"]))
            if not L["rastreamento_min"] <= o.get("rastreamento", 0) <= L["rastreamento_max"]:
                prob.append("%s: rastreamento fora de %s..%s" % (onde, L["rastreamento_min"], L["rastreamento_max"]))
            if "caber" in o and "caixa" in o:
                prob.append("%s: 'caber' vale só para texto de ponto" % onde)
            if "papel_tipografico" in o:
                if not regras:
                    prob.append("%s: papel_tipografico exige 'marca'" % onde)
                elif o["papel_tipografico"] not in regras:
                    prob.append("%s: papel '%s' sem regra na marca" % (onde, o["papel_tipografico"]))
                else:
                    for a in tipografia.verificar_tamanho(regras, o["papel_tipografico"], o["tamanho_px"]):
                        (prob if a["nivel"] == "erro" else avisos).append("%s: %s %s (limite %s)" % (onde, a["codigo"], a["valor"], a["limite"]))
                    mn = regras[o["papel_tipografico"]].get("min")
                    if "caber" in o and mn is not None and o["caber"]["minimo_px"] < mn:
                        prob.append("%s: caber.minimo_px %s abaixo do mínimo da marca %s" % (onde, o["caber"]["minimo_px"], mn))
        if op == "forma":
            pr = o.get("preenchimento", {})
            if ("cor" in pr) == ("gradiente" in pr):
                prob.append("%s: preenchimento precisa de 'cor' OU 'gradiente'" % onde)
            if "cor" in pr:
                try:
                    pr["cor"] = cores.normalizar_hex(pr["cor"])
                except erros.NucleoErro:
                    prob.append("%s: cor inválida" % onde)
            if "gradiente" in pr:
                pos = [p["posicao"] for p in pr["gradiente"]["paradas"]]
                if pos != sorted(pos):
                    prob.append("%s: paradas do gradiente fora de ordem" % onde)
                for p in pr["gradiente"]["paradas"]:
                    try:
                        p["cor"] = cores.normalizar_hex(p["cor"])
                    except erros.NucleoErro:
                        prob.append("%s: cor de gradiente inválida" % onde)
            if o.get("tipo") == "composta":
                # P1.3.5: várias partes SOMADAS numa única camada de forma (ícones): uma camada editável, sem pixels
                partes = o.get("partes")
                if not isinstance(partes, list) or not 1 <= len(partes) <= PARTES_MAX:
                    prob.append("%s: 'composta' precisa de 'partes' (1..%d)" % (onde, PARTES_MAX))
                    partes = []
                for k in ("retangulo", "pontos", "raio_px", "contorno_px"):
                    if k in o:
                        prob.append("%s: '%s' não vale para 'composta' (vai em cada parte)" % (onde, k))
                for j, p in enumerate(partes):
                    op_ = "%s.partes[%d]" % (onde, j)
                    if not isinstance(p, dict) or p.get("tipo") not in TIPOS_PARTE:
                        prob.append("%s: tipo de parte inválido (use %s)" % (op_, TIPOS_PARTE)); continue
                    extra_p = sorted(set(p) - {"tipo", "retangulo", "pontos", "raio_px"})
                    if extra_p:
                        prob.append("%s: campo(s) %s não pertencem a uma parte" % (op_, extra_p))
                    if p["tipo"] == "poligono":
                        if not isinstance(p.get("pontos"), list) or not 3 <= len(p["pontos"]) <= L["pontos_poligono_max"]:
                            prob.append("%s: polígono precisa de 3..%d 'pontos'" % (op_, L["pontos_poligono_max"]))
                    elif not isinstance(p.get("retangulo"), dict) or not p["retangulo"].get("largura", 0) > 0 or not p["retangulo"].get("altura", 0) > 0:
                        prob.append("%s: '%s' precisa de 'retangulo' com largura e altura > 0" % (op_, p["tipo"]))
            elif o.get("tipo") == "poligono":
                if "pontos" not in o:
                    prob.append("%s: polígono precisa de 'pontos'" % onde)
                elif len(o["pontos"]) > L["pontos_poligono_max"]:
                    prob.append("%s: pontos demais" % onde)
            elif "retangulo" not in o:
                prob.append("%s: '%s' precisa de 'retangulo'" % (onde, o.get("tipo")))
            if "partes" in o and o.get("tipo") != "composta":
                prob.append("%s: 'partes' só vale para tipo 'composta'" % onde)
            if "contorno_px" in o:
                # contorno = anel interno da própria forma (subcaminho subtraído): continua vetorial e editável
                if o.get("tipo") not in ("retangulo", "retangulo_arredondado", "elipse"):
                    prob.append("%s: 'contorno_px' vale para retângulo, retângulo arredondado e elipse" % onde)
                elif "retangulo" in o and not 0 < o["contorno_px"] < min(o["retangulo"]["largura"], o["retangulo"]["altura"]) / 2:
                    prob.append("%s: 'contorno_px' precisa ser > 0 e menor que metade do menor lado" % onde)
        if op == "imagem":
            try:
                c = _caminho(o["arquivo"], L["raizes_entrada"], L, onde + ".arquivo")
                ext = os.path.splitext(c)[1].lower().lstrip(".")
                if not os.path.isfile(c):
                    prob.append("%s: imagem não encontrada: %s" % (onde, o["arquivo"]))
                elif ext not in L["imagem_extensoes"]:
                    prob.append("%s: extensão '%s' não permitida" % (onde, ext))
                elif os.path.getsize(c) > L["imagem_bytes_max"]:
                    prob.append("%s: imagem maior que %d bytes" % (onde, L["imagem_bytes_max"]))
                o["arquivo"] = c.replace("\\", "/")
            except erros.NucleoErro as e:
                prob.append("%s: %s" % (onde, e.mensagem))
        if op == "transformar" and not any(k in o for k in ("escala_pct", "rotacao_graus", "mover_para", "dx", "dy")):
            prob.append("%s: nada a transformar" % onde)
        if op == "transformar" and "escala_pct" in o and not L["escala_min_pct"] <= o["escala_pct"] <= L["escala_max_pct"]:
            prob.append("%s: escala_pct fora de %s..%s" % (onde, L["escala_min_pct"], L["escala_max_pct"]))
        if op == "alinhar":
            if "horizontal" not in o and "vertical" not in o:
                prob.append("%s: informe 'horizontal' e/ou 'vertical'" % onde)
            if o.get("referencia") in ("pagina", "zona_segura") and "pagina" not in o:
                prob.append("%s: referência '%s' exige 'pagina'" % (onde, o.get("referencia")))
            if o.get("referencia") == "zona_segura" and not res:
                prob.append("%s: 'zona_segura' exige 'marca' (margem-segura)" % onde)
            if (o.get("referencia") == "retangulo") != ("referencia_retangulo" in o):
                prob.append("%s: 'referencia_retangulo' vai junto (e só junto) de referencia 'retangulo'" % onde)
        if op == "luz":
            if o.get("forma", "elipse") not in ("elipse", "retangulo", "retangulo_arredondado"):
                prob.append("%s: forma da luz '%s' inválida (elipse, retangulo, retangulo_arredondado)" % (onde, o.get("forma")))
            if "raio_px" in o and o.get("forma") != "retangulo_arredondado":
                prob.append("%s: 'raio_px' só vale para forma 'retangulo_arredondado'" % onde)
            if "abaixo_de" in o and (o["abaixo_de"] not in vistos or o["abaixo_de"] in grupos):
                prob.append("%s: 'abaixo_de' precisa ser uma camada (não grupo) criada antes" % onde)
        if op == "encostar":
            if o.get("em") not in vistos:
                prob.append("%s: 'em' ('%s') não foi criado antes" % (onde, o.get("em")))
            if o.get("em") == o.get("alvo"):
                prob.append("%s: um elemento não encosta em si mesmo" % onde)
            if abs(o.get("espaco_px", 0)) > L["deslocamento_max_px"]:
                prob.append("%s: espaco_px acima de %s px" % (onde, L["deslocamento_max_px"]))
        if op == "risco":
            if vistos.get(o.get("alvo")) != "texto":
                prob.append("%s: 'risco' só vale para um texto criado antes" % onde)
            if not 0 < o.get("espessura_px", 0) <= 200 or not 0 <= o.get("folga_px", 0) <= 200:
                prob.append("%s: espessura_px (0..200] e folga_px [0..200]" % onde)
        if o.get("desfoque_px", 0) > L["desfoque_max_px"]:
            prob.append("%s: desfoque acima de %s px" % (onde, L["desfoque_max_px"]))
        for k in ("dx", "dy"):
            if abs(o.get(k, 0)) > L["deslocamento_max_px"]:
                prob.append("%s: %s acima de %s px" % (onde, k, L["deslocamento_max_px"]))
        vistos[o["id"]] = op
        if op == "grupo":
            grupos.add(o["id"])
        # coordenadas absolutas e referência resolvida
        r = copy.deepcopy(o)
        pg = r.pop("pagina", None)
        if pg:
            _deslocar(r, (pg - 1) * lp)
        if op == "alinhar" and not prob:
            ref = r.pop("referencia")
            if ref == "documento":
                r["referencia_ret"] = geometria.retangulo(0, 0, d["largura"], d["altura"])
            elif ref == "retangulo":
                r["referencia_ret"] = r.pop("referencia_retangulo")
            else:
                pag = grade.pagina(pg, lp, d["altura"])
                r["referencia_ret"] = pag if ref == "pagina" else grade.area_util(pag, res.valor("margem-segura"))
        saida_ops.append(r)
    if prob:
        raise _falha("%d problema(s) nas operações" % len(prob), prob)
    # 4b. memória estimada (por área, sobre as operações resolvidas; mesma fórmula do ES3)
    mb = LIM.memoria_estimada_mb(d, saida_ops)
    if mb > L["memoria_estimada_max_mb"]:
        raise erro("FORA_DO_LIMITE", "trabalho fora dos limites operacionais",
                   {"erros": ["memória estimada %.0f MB acima de %d MB" % (mb, L["memoria_estimada_max_mb"])]})
    # 6. saída (sobrescrita proibida: nenhum arquivo '<nome>.*' pode existir)
    pasta = _caminho(T["saida"]["pasta"], L["raizes_saida"], L, "saida.pasta", saida=True)
    nome = T["saida"]["nome"]
    existentes = sorted(glob.glob(os.path.join(glob.escape(pasta), glob.escape(nome) + ".*")))
    if existentes:
        raise erro("VALOR_INVALIDO", "já existem arquivos de saída (sobrescrita proibida)", {"arquivos": existentes, "motivo": "sobrescrita"})
    execucao = log.id_execucao(carimbo, jsonc.serializar(original))
    resolvido = {"esquema": ESQUEMA_RESOLVIDO, "id": T["id"], "execucao": execucao,
                 "marca": {"id": res.marca(), "campanha": res.campanha()} if res else None,
                 "saida": {"pasta": pasta.replace("\\", "/"), "nome": nome},
                 "documento": {"largura": d["largura"], "altura": d["altura"], "resolucao": d["resolucao"], "paginas": paginas,
                               "largura_pagina": lp, "fundo": d.get("fundo", "transparente")},
                 "previa": T.get("previa", {}), "operacoes": saida_ops}
    relatorio = {"execucao": execucao, "memoria_estimada_mb": round(mb, 1), "avisos": avisos, "operacoes": len(ops)}
    return resolvido, relatorio
