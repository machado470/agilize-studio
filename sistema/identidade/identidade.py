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
def _resolver(no, raiz):
    while isinstance(no, dict) and "$ref" in no:
        caminho = no["$ref"].lstrip("#/").split("/")
        no = raiz
        for c in caminho:
            no = no[c]
    return no


def _checar(v, sch, raiz, onde, erros):
    sch = _resolver(sch, raiz)
    t = sch.get("type")
    tipos = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t in tipos and not isinstance(v, tipos[t]):
        erros.append("%s: esperado %s" % (onde, t)); return
    if t == "integer" and not (isinstance(v, int) and not isinstance(v, bool)):
        erros.append("%s: esperado inteiro" % onde); return
    if t == "number" and not (isinstance(v, (int, float)) and not isinstance(v, bool)):
        erros.append("%s: esperado número" % onde); return
    if "enum" in sch and v not in sch["enum"]:
        erros.append("%s: valor '%s' fora de %s" % (onde, v, sch["enum"]))
    if "pattern" in sch and isinstance(v, str) and not re.match(sch["pattern"], v):
        erros.append("%s: '%s' não segue o padrão %s" % (onde, v, sch["pattern"]))
    if "minimum" in sch and isinstance(v, (int, float)) and v < sch["minimum"]:
        erros.append("%s: menor que %s" % (onde, sch["minimum"]))
    if isinstance(v, dict):
        for r in sch.get("required", []):
            if r not in v:
                erros.append("%s: campo obrigatório ausente '%s'" % (onde, r))
        if "minProperties" in sch and len([k for k in v if not k.startswith("_")]) < sch["minProperties"]:
            erros.append("%s: precisa de pelo menos %d item(ns)" % (onde, sch["minProperties"]))
        props = sch.get("properties", {})
        for k, sub in v.items():
            if k in props:
                _checar(sub, props[k], raiz, onde + "." + k, erros)
            elif "additionalProperties" in sch and isinstance(sch["additionalProperties"], dict) and not k.startswith("_"):
                _checar(sub, sch["additionalProperties"], raiz, onde + "." + k, erros)
    if isinstance(v, list) and "items" in sch:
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


def tokens(dados):
    t = {}
    def add(nome, valor, tipo, camada, origem=""):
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


# ---------------------------------------------------------------- MARCA compatível com carrossel-photoshop
def marca_compat(dados):
    of, pv = dados["oficial"], dados["provisorio"]
    cor = lambda n: of["cores"][n]["hex"]
    neu = {k: v["hex"] for k, v in _itens(pv.get("neutros"))}
    tit, txt = of["tipografia"]["titulo"]["postscript"], of["tipografia"]["texto"]["postscript"]
    pq = pv.get("compat_carrossel_photoshop", {}).get("papelQuente_campanha", "")
    papel_quente = neu.get("papel", "#FFFFFF")
    if pq and "." in pq:
        c, k = pq.split(".", 1)
        papel_quente = dados["campanhas"][c]["cores"][k]["hex"]
    arq = of["logotipo"]["arquivos"]
    return {
        "tipo": dados["marca"]["tipo"], "nome": dados["marca"]["nome"], "handle": dados["marca"]["handle"],
        "cta": dados["marca"].get("cta_padrao", ""), "chrome": pv.get("compat_carrossel_photoshop", {}).get("chrome", "nenhum"),
        "destaque": cor("laranja"), "textoNoDestaque": cor("preto"), "brilho": [cor("laranja"), cor("laranja_2")],
        "anotacao": cor("laranja_2"), "simbolo": arq.get("vetor") or "", "logo": arq.get("png_alta") or "",
        "fonteRegular": [txt["400"], of["tipografia"]["texto"]["familia"], "ArialMT"],
        "fonteMedia": [tit["700"], txt.get("600", tit["700"]), "Arial-BoldMT"],
        "papel": neu.get("papel", "#FFFFFF"), "papelQuente": papel_quente, "preto": cor("preto"),
        "grafite": neu.get("grafite", cor("preto")), "tinta": cor("preto"), "tinta2": neu.get("tinta_2", "#555555"),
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
    comp = marca_compat(dados)
    css += "  /* aliases compatíveis com o base.css legado das peças HTML */\n"
    css += "  --destaque: var(%s); --destaque2: var(%s); --anotacao: var(%s); --card: var(%s); --muted: var(%s);\n" % (
        var("cor-laranja"), var("cor-laranja-2"), var("cor-laranja-2"), var("cor-preto"), var("prov-cor-muted"))
    css += '  --fonte: var(%s), "Helvetica Neue", Arial, sans-serif; --titulo: var(%s), var(%s), Arial, sans-serif;\n}\n' % (var("fonte-texto"), var("fonte-titulo"), var("fonte-texto"))
    css += "*{box-sizing:border-box;margin:0;padding:0}\nhtml,body{background:transparent}\n"
    css += "body{font-family:var(--fonte);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;padding:20px}\n"
    css += "h1,h2,h3,.titulo{font-family:var(--titulo);font-weight:700}\n"
    css += ".card{background:var(--card);border:1.5px solid rgba(255,255,255,.12);border-radius:28px;padding:40px 42px;color:#fff}\n"
    css += ".botao{background:var(%s);color:#fff;border-radius:999px;padding:14px 26px;font-weight:600}\n" % var("gradiente-laranja")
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
