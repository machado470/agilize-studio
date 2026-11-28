"""Núcleo da identidade visual do AGILIZE STUDIO (independente de marca).

- carregar(marca_dir)            → (dados, bytes_originais)
- validar_esquema(dados)         → lista de erros contra esquema-marca.v1.json (subconjunto de JSON Schema)
- validar_semantica(dados)       → (erros, avisos): referências de cor, faixas, contraste, fontes instaladas
- tokens(dados)                  → dict plano {nome: {valor, tipo, camada, origem}}
- gerar(dados, bruto)            → {nome_arquivo: bytes} — determinístico (mesma entrada = mesmos bytes)
Só usa a biblioteca padrão do Python.
"""
import hashlib, json, os, re, struct

AQUI = os.path.dirname(os.path.abspath(__file__))
ESQUEMA = os.path.join(AQUI, "esquema-marca.v1.json")
VERSAO_GERADOR = "1.1.0"
ARQUIVOS_GERADOS = ["marca.jsx", "base.css", "tabela-de-tokens.md", "tokens.json", "cores.ase"]


# ---------------------------------------------------------------- carga
def carregar(marca_dir):
    p = os.path.join(marca_dir, "identidade", "marca.json")
    with open(p, "rb") as f:
        bruto = f.read()
    return json.loads(bruto.decode("utf-8")), bruto


def hash_fonte(bruto):
    return hashlib.sha256(bruto).hexdigest()


# ---------------------------------------------------------------- esquema (subconjunto de JSON Schema)
# Palavras do subconjunto suportado. Qualquer outra num esquema é recusada por palavras_nao_suportadas(), para que um
# contrato nunca dependa de uma regra que o validador ignoraria em silêncio. Chaves que começam com '_' são anotações.
PALAVRAS_SUPORTADAS = {
    "type", "required", "properties", "additionalProperties", "items", "enum", "pattern",
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "minLength", "maxLength",
    "minItems", "maxItems", "minProperties", "$ref",
    "$id", "definitions", "titulo", "descricao"}           # metadados (não validam nada)
_TIPOS_SUPORTADOS = {"object", "array", "string", "boolean", "integer", "number"}


def palavras_nao_suportadas(sch, onde="esquema"):
    """lista de problemas de um ESQUEMA (palavra desconhecida, tipo desconhecido, $ref quebrado). Vazia = utilizável."""
    out = []
    def visitar(no, onde_):
        if not isinstance(no, dict):
            out.append("%s: subesquema deve ser objeto" % onde_); return
        for k, x in no.items():
            if k.startswith("_"):
                continue
            if k not in PALAVRAS_SUPORTADAS:
                out.append("%s: palavra '%s' não suportada pelo validador" % (onde_, k))
            elif k == "type" and x not in _TIPOS_SUPORTADOS:
                out.append("%s: tipo '%s' não suportado" % (onde_, x))
            elif k == "$ref":
                try:
                    _resolver({"$ref": x}, sch)
                except ValueError as e:
                    out.append("%s: %s" % (onde_, e))
            elif k in ("properties", "definitions"):
                for kk, sub in x.items():
                    visitar(sub, "%s.%s.%s" % (onde_, k, kk))
            elif k == "items" or (k == "additionalProperties" and isinstance(x, dict)):
                visitar(x, "%s.%s" % (onde_, k))
            elif k == "additionalProperties" and not isinstance(x, bool):
                out.append("%s: additionalProperties deve ser objeto ou booleano" % onde_)
    visitar(sch, onde)
    return out


def _resolver(no, raiz):
    vistos = 0
    while isinstance(no, dict) and "$ref" in no:
        ref = no["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/"):
            raise ValueError("$ref inválido: %r (só '#/...' local)" % (ref,))
        no = raiz
        for c in ref[2:].split("/"):
            if not isinstance(no, dict) or c not in no:
                raise ValueError("$ref inexistente: %s" % ref)
            no = no[c]
        vistos += 1
        if vistos > 32:
            raise ValueError("$ref circular: %s" % ref)
    return no


def _eh_numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _mesmo_valor(a, b):
    """igualdade estrita para enum: True ≠ 1; números comparam por valor (1 = 1.0)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if _eh_numero(a) and _eh_numero(b):
        return a == b
    return type(a) is type(b) and a == b


def _casa_padrao(padrao, v):
    """busca como no JSON Schema (ECMA). Diferença corrigida: no Python, '$' aceita um '\\n' final; aqui não."""
    for m in re.finditer(padrao, v):
        if not padrao.endswith("$") or padrao.endswith("\\$") or m.end() == len(v):
            return True
    return False


def _checar(v, sch, raiz, onde, erros):
    try:
        sch = _resolver(sch, raiz)
    except ValueError as e:
        erros.append("%s: esquema com problema — %s" % (onde, e)); return
    t = sch.get("type")
    tipos = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t in tipos and not isinstance(v, tipos[t]):
        erros.append("%s: esperado %s" % (onde, t)); return
    if t == "integer" and not (isinstance(v, int) and not isinstance(v, bool)):
        erros.append("%s: esperado inteiro" % onde); return
    if t == "number" and not _eh_numero(v):
        erros.append("%s: esperado número" % onde); return
    if "enum" in sch and not any(_mesmo_valor(v, e) for e in sch["enum"]):
        erros.append("%s: valor '%s' fora de %s" % (onde, v, sch["enum"]))
    if isinstance(v, str):
        if "pattern" in sch and not _casa_padrao(sch["pattern"], v):
            erros.append("%s: '%s' não segue o padrão %s" % (onde, v, sch["pattern"]))
        if "minLength" in sch and len(v) < sch["minLength"]:
            erros.append("%s: texto com menos de %s caractere(s)" % (onde, sch["minLength"]))
        if "maxLength" in sch and len(v) > sch["maxLength"]:
            erros.append("%s: texto com mais de %s caractere(s)" % (onde, sch["maxLength"]))
    if _eh_numero(v):
        if "minimum" in sch and v < sch["minimum"]:
            erros.append("%s: menor que %s" % (onde, sch["minimum"]))
        if "maximum" in sch and v > sch["maximum"]:
            erros.append("%s: maior que %s" % (onde, sch["maximum"]))
        if "exclusiveMinimum" in sch and v <= sch["exclusiveMinimum"]:
            erros.append("%s: deve ser maior que %s" % (onde, sch["exclusiveMinimum"]))
        if "exclusiveMaximum" in sch and v >= sch["exclusiveMaximum"]:
            erros.append("%s: deve ser menor que %s" % (onde, sch["exclusiveMaximum"]))
    if isinstance(v, dict):
        for r in sch.get("required", []):
            if r not in v:
                erros.append("%s: campo obrigatório ausente '%s'" % (onde, r))
        if "minProperties" in sch and len([k for k in v if not k.startswith("_")]) < sch["minProperties"]:
            erros.append("%s: precisa de pelo menos %d item(ns)" % (onde, sch["minProperties"]))
        props = sch.get("properties", {})
        extra = sch.get("additionalProperties", True)
        for k, sub in v.items():
            if k in props:
                _checar(sub, props[k], raiz, onde + "." + k, erros)
            elif k.startswith("_"):
                continue                                   # anotação ('_status', '_sobre'...): nunca validada
            elif extra is False:
                erros.append("%s: campo desconhecido '%s'" % (onde, k))
            elif isinstance(extra, dict):
                _checar(sub, extra, raiz, onde + "." + k, erros)
    if isinstance(v, list):
        if "minItems" in sch and len(v) < sch["minItems"]:
            erros.append("%s: precisa de pelo menos %d item(ns)" % (onde, sch["minItems"]))
        if "maxItems" in sch and len(v) > sch["maxItems"]:
            erros.append("%s: aceita no máximo %d item(ns)" % (onde, sch["maxItems"]))
        if "items" in sch:
            for i, it in enumerate(v):
                _checar(it, sch["items"], raiz, "%s[%d]" % (onde, i), erros)


def validar_esquema(dados):
    with open(ESQUEMA, encoding="utf-8") as f:
        raiz = json.load(f)
    erros = []
    _checar(dados, raiz, raiz, "marca", erros)
    return erros


# ---------------------------------------------------------------- cores e contraste
def _hex_rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminancia(h):
    def c(x):
        x /= 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (c(x) for x in _hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(h1, h2):
    a, b = sorted((luminancia(h1), luminancia(h2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def _itens(d):
    """itens de um dicionário de cores ignorando anotações (chaves que começam com _)."""
    return [(k, v) for k, v in (d or {}).items() if not k.startswith("_")]


def paleta(dados, campanha=None):
    """nome → hex: oficiais + provisórios (+ cores da campanha, que podem sobrepor nomes só dentro dela)."""
    p = {k: v["hex"] for k, v in dados["oficial"]["cores"].items()}
    for k, v in _itens(dados["provisorio"].get("neutros")):
        p.setdefault(k, v["hex"])
    if campanha:
        p.update({k: v["hex"] for k, v in dados["campanhas"][campanha]["cores"].items()})
    return p


CAMPOS_CAMPANHA = {"status", "uso_futuro", "cores", "tipografia", "efeitos", "iluminacao", "protagonistas", "contraste_pares"}


def campanhas(dados):
    return [k for k in dados["campanhas"] if not k.startswith("_")]


# ---------------------------------------------------------------- semântica
def _fontes_instaladas():
    nomes = set()
    for d in (os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")):
        if os.path.isdir(d):
            for n in os.listdir(d):
                nomes.add(os.path.splitext(n)[0].lower())
    return nomes


def validar_semantica(dados, checar_fontes=True):
    erros, avisos = [], []
    of = dados["oficial"]; cores_of = of["cores"]
    for nome, g in of.get("gradientes", {}).items():
        for lado in ("de", "para"):
            if g[lado] not in cores_of:
                erros.append("oficial.gradientes.%s.%s: cor '%s' não existe em oficial.cores" % (nome, lado, g[lado]))
    pmin = dados["padroes"]["tipografia_minimos_px"]
    for k, v in pmin.items():
        if isinstance(v, dict) and "min" in v and "max" in v and v["min"] > v["max"]:
            erros.append("padroes.tipografia_minimos_px.%s: min > max" % k)
    if not (pmin["rotulo"]["min"] < pmin["apoio"]["min"] < pmin["manchete"]["min"]):
        erros.append("padroes.tipografia_minimos_px: hierarquia esperada rótulo < apoio < manchete")
    pct = dados["padroes"]["presenca_marca"]["min_slides_destaque_medio_alto_pct"]
    if not 0 <= pct <= 100:
        erros.append("padroes.presenca_marca.min_slides_destaque_medio_alto_pct fora de 0–100")
    lim = dados["padroes"]["presenca_marca"]["limiares_px"]
    if lim.get("medio", 0) >= lim.get("alto", 1):
        erros.append("padroes.presenca_marca.limiares_px: 'medio' deve ser < 'alto'")
    if lim.get("selo", 0) < pmin["assinatura"]["min"]:
        erros.append("limiar de selo menor que o mínimo da assinatura")
    # provisório: wordmark referencia oficial
    wm = dados["provisorio"].get("wordmark")
    if wm:
        if wm.get("fonte") not in of["tipografia"]:
            erros.append("provisorio.wordmark.fonte '%s' não está em oficial.tipografia" % wm.get("fonte"))
        for ref in (wm.get("cor"), wm.get("ponto", {}).get("cor")):
            if ref and ref not in cores_of:
                erros.append("provisorio.wordmark: cor '%s' não está em oficial.cores" % ref)
    # campanhas
    familias_oficiais = {f["familia"] for f in of["tipografia"].values()}
    cmin = dados["padroes"]["contraste"]
    # P1.3.9: uma campanha NÃO contorna a identidade permanente. Ela não redefine cor oficial nem ocupa o nome de uma
    # tipografia oficial (os tokens 'camp-<id>-cor-<nome>' / 'camp-<id>-fonte-<nome>-*' têm prioridade dentro da campanha
    # e sobreporiam os oficiais), e não declara regras (padrões, contraste, margens): só cores, fontes, efeitos e notas.
    slug_cores_of = {_slug(k) for k in cores_of}
    slug_tip_of = {_slug(k) for k in of["tipografia"]}
    neutros = dict(_itens(dados["provisorio"].get("neutros")))
    for c in campanhas(dados):
        cp = dados["campanhas"][c]
        extras = sorted(set(cp) - CAMPOS_CAMPANHA)
        if extras:
            erros.append("campanhas.%s: campo(s) %s não permitido(s) — campanha não declara regras nem identidade" % (c, ", ".join(extras)))
        for k, v in cp.get("cores", {}).items():
            if _slug(k) in slug_cores_of:
                erros.append("campanhas.%s.cores.%s redefine uma cor OFICIAL (proibido: a identidade permanente não muda por campanha)" % (c, k))
            elif k in neutros and isinstance(v, dict) and str(v.get("hex", "")).upper() != str(neutros[k].get("hex", "")).upper():
                avisos.append("campanhas.%s.cores.%s sobrepõe o provisório '%s' com outro valor (só dentro da campanha)" % (c, k, k))
        for k in cp.get("tipografia", {}):
            if _slug(k) in slug_tip_of:
                erros.append("campanhas.%s.tipografia.%s usa o nome de uma tipografia OFICIAL (sobreporia os tokens 'fonte-%s-*')" % (c, k, _slug(k)))
    for c in campanhas(dados):
        cp = dados["campanhas"][c]; pal = paleta(dados, c)
        if "obrigat" in cp.get("uso_futuro", "").lower():
            avisos.append("campanhas.%s.uso_futuro diz 'obrigatório' — campanhas não devem virar identidade sem decisão" % c)
        for nome, ef in cp.get("efeitos", {}).items():
            if isinstance(ef, dict) and "cor" in ef and ef["cor"] not in pal:
                erros.append("campanhas.%s.efeitos.%s.cor '%s' inexistente" % (c, nome, ef["cor"]))
        for nome, f in cp.get("tipografia", {}).items():
            if f["familia"] in familias_oficiais:
                avisos.append("campanhas.%s.tipografia.%s repete uma família oficial" % (c, nome))
        for par in cp.get("contraste_pares", []):
            for lado in ("texto", "fundo"):
                if par[lado] not in pal:
                    erros.append("campanhas.%s.contraste_pares: cor '%s' inexistente" % (c, par[lado]))
            if par["texto"] in pal and par["fundo"] in pal:
                r = contraste(pal[par["texto"]], pal[par["fundo"]])
                alvo = cmin["manchete_min"] if par.get("papel") == "manchete" else cmin["texto_apoio_min"]
                if r < alvo:
                    aprovado = cmin["_status"].upper().startswith("APROVADO")
                    msg = "contraste %s/%s = %.2f:1 abaixo do mínimo %s %.1f:1 (%s)" % (par["texto"], par["fundo"], r, "aprovado" if aprovado else "proposto", alvo, c)
                    (erros if aprovado else avisos).append(msg)
    ids = [p["id"] for p in dados["pendente_aprovacao"]]
    if len(ids) != len(set(ids)):
        erros.append("pendente_aprovacao: ids repetidos")
    # P1.3.2a: tokens inequívocos e papéis genéricos (sem nomes de cor de uma marca no gerador)
    erros += problemas_de_campanhas(dados)
    try:
        papeis(dados)
    except ValueError as e:
        erros += e.args[0]
    pq = (dados["provisorio"].get("compat_carrossel_photoshop", {}) or {}).get("papelQuente_campanha", "")
    if pq:
        c, _, k = pq.partition(".")
        if k not in (dados["campanhas"].get(c, {}) if c in campanhas(dados) else {}).get("cores", {}):
            erros.append("provisorio.compat_carrossel_photoshop.papelQuente_campanha: '%s' não existe (use '<campanha>.<cor>')" % pq)
    if not erros:
        col = []; tokens(dados, col); erros += sorted(set(col))
    if checar_fontes:
        inst = _fontes_instaladas()
        todas = list(of["tipografia"].items()) + [(c + "." + k, f) for c in campanhas(dados) for k, f in dados["campanhas"][c].get("tipografia", {}).items()]
        for nome, f in todas:
            for ps in f["postscript"].values():
                if ps.lower() not in inst:
                    avisos.append("fonte %s (%s) não encontrada pelo nome de arquivo em Fonts (conferir instalação)" % (ps, nome))
    if dados["marca"]["tipo"] == "modelo" or "PREENCHER" in json.dumps(dados, ensure_ascii=False):
        avisos.append("contém campos 'PREENCHER' (modelo de marca)")
    return erros, avisos


# ---------------------------------------------------------------- tokens
def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def problemas_de_campanhas(dados):
    """ids de campanha que tornariam os tokens ambíguos: slug vazio, slugs iguais, ou um slug que é prefixo
    de outro seguido de '-' ('v3' e 'v3-x': 'camp-v3-x-cor-a' poderia ser da 'v3'). Ver PENDENCIAS/DECISOES P1.3.2a."""
    out = []; slugs = {}
    for c in campanhas(dados):
        s = _slug(c)
        if not s:
            out.append("campanhas.%s: id sem letras ou números" % c); continue
        if s in slugs:
            out.append("campanhas: '%s' e '%s' geram o mesmo id de token '%s'" % (slugs[s], c, s))
        slugs.setdefault(s, c)
    for a in slugs:
        for b in slugs:
            if a != b and b.startswith(a + "-"):
                out.append("campanhas: o id '%s' é prefixo de '%s' (tokens ambíguos); renomeie uma delas" % (slugs[a], slugs[b]))
    return out


def tokens(dados, colisoes=None):
    """colisoes=None → lança ValueError se dois itens gerarem o mesmo nome de token; com uma lista, só anota nela."""
    t = {}
    def add(nome, valor, tipo, camada, origem=""):
        if nome in t:
            msg = "token '%s' gerado duas vezes (nomes diferentes viram o mesmo slug)" % nome
            if colisoes is None:
                raise ValueError(msg)
            colisoes.append(msg)
        t[nome] = {"valor": valor, "tipo": tipo, "camada": camada, "origem": origem}
    of = dados["oficial"]
    for k, v in of["cores"].items():
        add("cor-" + _slug(k), v["hex"], "cor", "oficial", v["origem"])
    for k, g in of.get("gradientes", {}).items():
        add("gradiente-" + _slug(k), "linear-gradient(%gdeg, %s, %s)" % (g["angulo"], of["cores"][g["de"]]["hex"], of["cores"][g["para"]]["hex"]), "gradiente", "oficial", g.get("origem", ""))
    for k, f in of["tipografia"].items():
        add("fonte-" + _slug(k), f["familia"], "fonte", "oficial", f["origem"])
        for peso, ps in f["postscript"].items():
            add("fonte-%s-ps-%s" % (_slug(k), peso), ps, "postscript", "oficial", f["origem"])
    pd = dados["padroes"]
    add("margem-segura", pd["margens"]["segura_px"], "px", "padrao")
    for k, v in pd["tipografia_minimos_px"].items():
        for kk in ("min", "max", "ideal", "ideal_max", "max_linhas"):
            if kk in v:
                add("tipo-%s-%s" % (_slug(k), _slug(kk)), v[kk], "linhas" if kk == "max_linhas" else "px", "padrao")
    for k, v in pd["presenca_marca"]["limiares_px"].items():
        add("marca-limiar-" + _slug(k), v, "px", "padrao")
    add("marca-min-slides-destaque-pct", pd["presenca_marca"]["min_slides_destaque_medio_alto_pct"], "pct", "padrao")
    add("celular-verificacao", pd["legibilidade"]["verificacao_celular_px"], "px", "padrao")
    cam_c = "padrao" if pd["contraste"]["_status"].upper().startswith("APROVADO") else "padrao (proposto)"
    add("contraste-apoio-min", pd["contraste"]["texto_apoio_min"], "razao", cam_c, pd["contraste"]["_status"])
    add("contraste-manchete-min", pd["contraste"]["manchete_min"], "razao", cam_c, pd["contraste"]["_status"])
    add("ampliacao-max-pct", pd["elementos_graficos"]["ampliacao_max_pct"], "pct", "padrao")
    for k, f in pd["formatos"].items():
        add("formato-%s-largura" % _slug(k), f["largura"], "px", "padrao"); add("formato-%s-altura" % _slug(k), f["altura"], "px", "padrao")
    for c in campanhas(dados):
        cp = dados["campanhas"][c]; pre = "camp-" + _slug(c) + "-"
        for k, v in cp["cores"].items():
            add(pre + "cor-" + _slug(k), v["hex"], "cor", "campanha", v["origem"])
        for k, f in cp.get("tipografia", {}).items():
            add(pre + "fonte-" + _slug(k), f["familia"], "fonte", "campanha", f.get("nota", ""))
            for peso, ps in f["postscript"].items():
                add(pre + "fonte-%s-ps-%s" % (_slug(k), peso), ps, "postscript", "campanha")
    for k, v in _itens(dados["provisorio"].get("neutros")):
        add("prov-cor-" + _slug(k), v["hex"], "cor", "provisorio", v["origem"])
    return t


# ---------------------------------------------------------------- papéis de cor/fonte (P-024: nada de nomes de uma marca)
PAPEIS = ("destaque", "destaque_2", "texto_no_destaque", "escuro", "gradiente", "fonte_titulo", "fonte_texto")


def papeis(dados):
    """papel → nome na identidade da marca. Fonte: provisorio.compat_carrossel_photoshop.papeis (opcional).
    O que não for declarado sai de uma regra GENÉRICA (igual para toda marca):
      gradiente = 1º gradiente oficial · destaque/destaque_2 = 'de'/'para' desse gradiente
      escuro = cor oficial de menor luminância · texto_no_destaque = cor oficial de maior contraste com o destaque
      fonte_titulo/fonte_texto = 'titulo'/'texto' (nomes de papel do esquema do studio, não de uma marca)
    Lança ValueError (lista de problemas) se algo faltar ou apontar para o que não existe."""
    of = dados["oficial"]; cores = of["cores"]; grads = of.get("gradientes", {}) or {}
    dec = dict((dados["provisorio"].get("compat_carrossel_photoshop", {}) or {}).get("papeis", {}) or {})
    prob = ["papeis.%s: papel desconhecido (use %s)" % (k, ", ".join(PAPEIS)) for k in dec if not k.startswith("_") and k not in PAPEIS]
    p = {k: v for k, v in dec.items() if k in PAPEIS}
    if "gradiente" not in p and grads:
        p["gradiente"] = next(iter(grads))
    if p.get("gradiente") is not None and p["gradiente"] not in grads:
        prob.append("papeis.gradiente: gradiente '%s' não existe em oficial.gradientes" % p["gradiente"])
    g = grads.get(p.get("gradiente")) if p.get("gradiente") in grads else None
    if "destaque" not in p:
        if g:
            p["destaque"] = g["de"]
        else:
            prob.append("papeis.destaque: a marca não tem gradiente oficial; declare provisorio.compat_carrossel_photoshop.papeis.destaque")
    if "destaque_2" not in p and (g or "destaque" in p):
        p["destaque_2"] = g["para"] if g else p["destaque"]
    nomes = list(cores)
    if "escuro" not in p and nomes:
        p["escuro"] = min(nomes, key=lambda n: (luminancia(cores[n]["hex"]), nomes.index(n)))
    if "texto_no_destaque" not in p and p.get("destaque") in cores:
        hx = cores[p["destaque"]]["hex"]
        p["texto_no_destaque"] = max(nomes, key=lambda n: (contraste(cores[n]["hex"], hx), -nomes.index(n)))
    for k in ("destaque", "destaque_2", "texto_no_destaque", "escuro"):
        if k in p and p[k] not in cores:
            prob.append("papeis.%s: cor '%s' não existe em oficial.cores" % (k, p[k]))
    p.setdefault("fonte_titulo", "titulo"); p.setdefault("fonte_texto", "texto")
    for k in ("fonte_titulo", "fonte_texto"):
        if p[k] not in of["tipografia"]:
            prob.append("papeis.%s: fonte '%s' não existe em oficial.tipografia" % (k, p[k]))
    if prob:
        raise ValueError(prob)
    return p


def _ps(fonte, preferido, maior):
    """PostScript do peso preferido; senão o peso mais leve (texto) ou mais pesado (título)."""
    ps = fonte["postscript"]
    if preferido in ps:
        return ps[preferido]
    pesos = sorted(ps, key=lambda w: (int(w) if str(w).isdigit() else 0, w))
    return ps[pesos[-1] if maior else pesos[0]]


# ---------------------------------------------------------------- MARCA compatível com carrossel-photoshop
def marca_compat(dados):
    of, pv = dados["oficial"], dados["provisorio"]
    pp = papeis(dados)
    cor = lambda n: of["cores"][n]["hex"]
    neu = {k: v["hex"] for k, v in _itens(pv.get("neutros"))}
    ft, fx = of["tipografia"][pp["fonte_titulo"]], of["tipografia"][pp["fonte_texto"]]
    tit_forte = _ps(ft, "700", True)
    pq = pv.get("compat_carrossel_photoshop", {}).get("papelQuente_campanha", "")
    papel_quente = neu.get("papel", "#FFFFFF")
    if pq and "." in pq:
        c, k = pq.split(".", 1)
        papel_quente = dados["campanhas"][c]["cores"][k]["hex"]
    arq = of["logotipo"]["arquivos"]
    return {
        "tipo": dados["marca"]["tipo"], "nome": dados["marca"]["nome"], "handle": dados["marca"]["handle"],
        "cta": dados["marca"].get("cta_padrao", ""), "chrome": pv.get("compat_carrossel_photoshop", {}).get("chrome", "nenhum"),
        "destaque": cor(pp["destaque"]), "textoNoDestaque": cor(pp["texto_no_destaque"]),
        "brilho": [cor(pp["destaque"]), cor(pp["destaque_2"])],
        "anotacao": cor(pp["destaque_2"]), "simbolo": arq.get("vetor") or "", "logo": arq.get("png_alta") or "",
        "fonteRegular": [_ps(fx, "400", False), fx["familia"], "ArialMT"],
        "fonteMedia": [tit_forte, fx["postscript"].get("600", tit_forte), "Arial-BoldMT"],
        "papel": neu.get("papel", "#FFFFFF"), "papelQuente": papel_quente, "preto": cor(pp["escuro"]),
        "grafite": neu.get("grafite", cor(pp["escuro"])), "tinta": cor(pp["escuro"]), "tinta2": neu.get("tinta_2", "#555555"),
        "muted": neu.get("muted", "#999999"),
    }


# ---------------------------------------------------------------- Adobe Swatch Exchange (.ase) — Photoshop e Illustrator
def _ase_nome(s):
    u = (s + "\0").encode("utf-16-be")
    return struct.pack(">H", len(u) // 2) + u


def ase(grupos):
    """grupos: [(nome_grupo, [(nome_cor, hex), ...]), ...] → bytes .ase (RGB, cores globais)."""
    blocos = []
    for g, cores in grupos:
        n = _ase_nome(g); blocos.append(struct.pack(">HI", 0xC001, len(n)) + n)
        for nome, hx in cores:
            r, gg, b = (x / 255.0 for x in _hex_rgb(hx))
            corpo = _ase_nome(nome) + b"RGB " + struct.pack(">fffH", r, gg, b, 0)
            blocos.append(struct.pack(">HI", 0x0001, len(corpo)) + corpo)
        blocos.append(struct.pack(">HI", 0xC002, 0))
    return b"ASEF" + struct.pack(">HHI", 1, 0, len(blocos)) + b"".join(blocos)


def ler_ase(b):
    assert b[:4] == b"ASEF"; n = struct.unpack(">I", b[8:12])[0]; i = 12; out = []; grupo = None
    for _ in range(n):
        tipo, tam = struct.unpack(">HI", b[i:i + 6]); i += 6; corpo = b[i:i + tam]; i += tam
        if tipo == 0xC001:
            k = struct.unpack(">H", corpo[:2])[0]; grupo = corpo[2:2 + 2 * k].decode("utf-16-be").rstrip("\0")
        elif tipo == 0x0001:
            k = struct.unpack(">H", corpo[:2])[0]; nome = corpo[2:2 + 2 * k].decode("utf-16-be").rstrip("\0"); j = 2 + 2 * k
            r, g, bb = struct.unpack(">fff", corpo[j + 4:j + 16])
            out.append((grupo, nome, "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in (r, g, bb))))
    return out


# ---------------------------------------------------------------- geração
def _cabecalho(dados, bruto, comentario):
    linhas = ["GERADO AUTOMATICAMENTE a partir de marcas/%s/identidade/marca.json — NÃO EDITE ESTE ARQUIVO." % dados["marca"]["id"],
              "Para mudar: edite marca.json e rode  py sistema\\identidade\\gerar.py marcas\\%s" % dados["marca"]["id"],
              "fonte sha256=%s · gerador %s · esquema %s" % (hash_fonte(bruto), VERSAO_GERADOR, dados["esquema"])]
    return "\n".join(comentario(l) for l in linhas) + "\n"


def gerar(dados, bruto):
    t = tokens(dados); mid = dados["marca"]["id"]; saida = {}
    js = lambda o: json.dumps(o, ensure_ascii=True, indent=1)
    # marca.jsx (ES3, ExtendScript — Photoshop e Illustrator)
    jsx = _cabecalho(dados, bruto, lambda l: "// " + l)
    jsx += "// MARCA_ESTUDIO = identidade completa; TOKENS = valores planos; MARCA = formato esperado pela skill carrossel-photoshop.\n"
    jsx += "var MARCA_ESTUDIO = " + js(dados) + ";\n"
    jsx += "var TOKENS = " + js({k: v["valor"] for k, v in t.items()}) + ";\n"
    jsx += "var MARCA = " + js(marca_compat(dados)) + ";\n"
    saida["marca.jsx"] = jsx.encode("utf-8")
    # base.css (web e peças HTML)
    css = _cabecalho(dados, bruto, lambda l: "/* " + l + " */")
    var = lambda k: "--%s-%s" % (mid, k)
    css += ":root{\n"
    for k, v in t.items():
        val = v["valor"]
        if v["tipo"] == "px": val = "%spx" % val
        elif v["tipo"] in ("fonte",): val = '"%s"' % val
        elif v["tipo"] == "postscript": continue
        css += "  %s: %s; /* %s */\n" % (var(k), val, v["camada"])
    pp = papeis(dados)                                   # papéis genéricos (P-024), nunca nomes de cor de uma marca
    cor_var = lambda n: "var(%s)" % var("cor-" + _slug(n))
    muted = "var(%s)" % var("prov-cor-muted") if "prov-cor-muted" in t else "#999999"
    css += "  /* aliases compatíveis com o base.css legado das peças HTML */\n"
    css += "  --destaque: %s; --destaque2: %s; --anotacao: %s; --card: %s; --muted: %s;\n" % (
        cor_var(pp["destaque"]), cor_var(pp["destaque_2"]), cor_var(pp["destaque_2"]), cor_var(pp["escuro"]), muted)
    css += '  --fonte: var(%s), "Helvetica Neue", Arial, sans-serif; --titulo: var(%s), var(%s), Arial, sans-serif;\n}\n' % (
        var("fonte-" + _slug(pp["fonte_texto"])), var("fonte-" + _slug(pp["fonte_titulo"])), var("fonte-" + _slug(pp["fonte_texto"])))
    css += "*{box-sizing:border-box;margin:0;padding:0}\nhtml,body{background:transparent}\n"
    css += "body{font-family:var(--fonte);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;padding:20px}\n"
    css += "h1,h2,h3,.titulo{font-family:var(--titulo);font-weight:700}\n"
    css += ".card{background:var(--card);border:1.5px solid rgba(255,255,255,.12);border-radius:28px;padding:40px 42px;color:#fff}\n"
    botao = "var(%s)" % var("gradiente-" + _slug(pp["gradiente"])) if pp.get("gradiente") else cor_var(pp["destaque"])
    css += ".botao{background:%s;color:#fff;border-radius:999px;padding:14px 26px;font-weight:600}\n" % botao
    saida["base.css"] = css.encode("utf-8")
    # tokens.json (scripts Python/ExtendScript/web)
    aviso = "GERADO AUTOMATICAMENTE a partir de marcas/%s/identidade/marca.json — NÃO EDITE ESTE ARQUIVO (gerador %s)" % (mid, VERSAO_GERADOR)
    saida["tokens.json"] = (json.dumps({"_gerado": aviso, "fonte_sha256": hash_fonte(bruto), "marca": mid, "tokens": t}, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    # cores.ase (amostras para Photoshop e Illustrator)
    grupos = [("%s · oficial" % dados["marca"]["nome"], [(k, v["hex"]) for k, v in dados["oficial"]["cores"].items()])]
    for c in campanhas(dados):
        grupos.append(("%s · campanha %s" % (dados["marca"]["nome"], c), [(k, v["hex"]) for k, v in dados["campanhas"][c]["cores"].items()]))
    if dados["provisorio"].get("neutros"):
        grupos.append(("%s · provisório" % dados["marca"]["nome"], [(k, v["hex"]) for k, v in _itens(dados["provisorio"]["neutros"])]))
    saida["cores.ase"] = ase(grupos)
    # tabela-de-tokens.md
    md = _cabecalho(dados, bruto, lambda l: "<!-- " + l + " -->")
    md += "\n# Tokens · %s\n\nCamadas: **oficial** (identidade permanente) · **padrao** (regras de produção aprovadas) · **campanha** (escolha criativa, não obrigatória) · **provisorio** (até decisão).\n" % dados["marca"]["nome"]
    for camada in ("oficial", "padrao", "padrao (proposto)", "campanha", "provisorio"):
        linhas = [(k, v) for k, v in t.items() if v["camada"] == camada]
        if not linhas: continue
        md += "\n## %s\n\n| token | valor | tipo | origem |\n|---|---|---|---|\n" % camada
        for k, v in linhas:
            md += "| `%s` | %s | %s | %s |\n" % (k, v["valor"], v["tipo"], v["origem"].replace("|", "/"))
    for c in campanhas(dados):
        pal = paleta(dados, c); cm = dados["padroes"]["contraste"]
        md += "\n## Contraste · campanha %s (limiares %s)\n\n| texto | fundo | papel | razão | alvo | ok |\n|---|---|---|---|---|---|\n" % (c, cm["_status"].split("—")[0].strip())
        for p in dados["campanhas"][c].get("contraste_pares", []):
            r = contraste(pal[p["texto"]], pal[p["fundo"]]); alvo = cm["manchete_min"] if p.get("papel") == "manchete" else cm["texto_apoio_min"]
            md += "| %s | %s | %s | %.2f:1 | %.1f:1 | %s |\n" % (p["texto"], p["fundo"], p.get("papel", ""), r, alvo, "sim" if r >= alvo else "**não**")
    md += "\n## Pendente de aprovação do dono\n\n" + "".join("- **%s** · %s (%s) — %s%s\n" % (p["id"], p["tema"], p.get("ref", ""), p["status"], (" · " + p["decisao"]) if p.get("decisao") else "") for p in dados["pendente_aprovacao"])
    saida["tabela-de-tokens.md"] = md.encode("utf-8")
    return saida


def comparar_gerados(marca_dir, dados, bruto):
    """Regenera em memória e compara com o disco. Devolve lista de divergências."""
    esperado = gerar(dados, bruto); pasta = os.path.join(marca_dir, "identidade", "gerados"); dif = []
    for nome, conteudo in esperado.items():
        p = os.path.join(pasta, nome)
        if not os.path.exists(p):
            dif.append("%s: ausente (rode o gerador)" % nome)
        else:
            with open(p, "rb") as f:
                if f.read() != conteudo:
                    dif.append("%s: diverge de marca.json (editado à mão ou desatualizado)" % nome)
    return dif
