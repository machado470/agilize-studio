r"""Dependências de cada slide e chave de cache determinística (P1.3.7).

manifesto(prep, indice, trabalho_slide, rel_slide, isolamento) → manifesto 'agilize-studio/dependencias-slide@1'

A CHAVE decide a reutilização. Ela é o SHA-256 do JSON canônico de:
  · isolamento: marca, projeto e formato (o mesmo slide em outra marca/projeto/formato nunca é reaproveitado);
  · contexto da tela: folga à esquerda/direita (luzes e desfoques são pintados na tela; o 1º e o último slide veem a
    borda do documento, os do meio veem a página vizinha);
  · operações canônicas do slide (página na posição 1, ids 'p01-'): é o que o adaptador recebe. Conteúdo, estilo,
    receita, componentes e fontes chegam ao Photoshop SÓ por aqui — uma mudança que não altera as operações deste
    slide não muda o resultado dele;
  · documento e prévia do slide (formato, resolução, tamanho);
  · SHA-256 de cada arquivo que as operações abrem (imagens e texturas) e das fontes usadas (arquivo instalado);
  · identidade visual INTEIRA (SHA-256 do tokens.json + campanha): conservador — uma regra global da marca refaz
    todos os slides, mesmo a que não mudaria a imagem;
  · motor relevante: SHA-256 de cada arquivo do adaptador Photoshop e do núcleo ES3 que ele carrega, do contrato
    do trabalho e dos limites, e a versão do esquema do cache.
As DEMAIS categorias (conteúdo, estilo efetivo, receita, componentes usados, contratos do compositor, versão do
compositor) são registradas para EXPLICAR por que um slide mudou; elas já estão refletidas nas operações."""
import glob, hashlib, os, re
from . import carregar as C
from nucleo import jsonc

ESQUEMA = "agilize-studio/dependencias-slide@1"
VERSAO_CACHE = 1
_FONTES_DIRS = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"), os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")]
_cache_arquivos = {}


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_json(x):
    return sha_bytes(jsonc.serializar(x).encode("utf-8"))


def sha_arquivo(p):
    """SHA-256 do arquivo; memoriza por (caminho, tamanho, mtime) dentro do processo."""
    st = os.stat(p)
    k = (os.path.normcase(os.path.abspath(p)), st.st_size, st.st_mtime_ns)
    if k not in _cache_arquivos:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        _cache_arquivos[k] = h.hexdigest()
    return _cache_arquivos[k]


def _rel(p):
    return os.path.relpath(p, C.RAIZ).replace("\\", "/")


def _arquivos_motor():
    ad = os.path.join(C.RAIZ, "sistema", "adaptadores", "photoshop")
    lista = [os.path.join(ad, "executar_trabalho.jsx"), os.path.join(ad, "executar_trabalho.ps1"), os.path.join(ad, "limites.json"),
             os.path.join(ad, "contratos", "trabalho-photoshop.v1.json"), os.path.join(ad, "jsx", "ordem.txt"),
             os.path.join(C.RAIZ, "sistema", "nucleo", "jsx", "ordem.txt")]
    lista += sorted(glob.glob(os.path.join(ad, "jsx", "*.jsx"))) + sorted(glob.glob(os.path.join(C.RAIZ, "sistema", "nucleo", "jsx", "*.jsx")))
    return lista


def motor():
    """versão RELEVANTE do motor: tudo o que o Photoshop executa para montar um slide."""
    arqs = {_rel(p): sha_arquivo(p) for p in _arquivos_motor()}
    return {"versao_cache": VERSAO_CACHE, "arquivos": arqs, "sha256": sha_json(arqs)}


def compositor():
    """versão do compositor (informativa: o que ele muda aparece nas operações)."""
    d = os.path.join(C.COMPOSICOES, "python", "compositor")
    arqs = {_rel(p): sha_arquivo(p) for p in sorted(glob.glob(os.path.join(d, "*.py")))}
    return sha_json(arqs)


def fonte(postscript):
    """arquivo instalado da fonte (nome do arquivo = nome PostScript, como as fontes da marca estão instaladas)."""
    for d in _FONTES_DIRS:
        for ext in (".otf", ".ttf"):
            p = os.path.join(d, postscript + ext)
            if os.path.isfile(p):
                return {"arquivo": os.path.basename(p), "sha256": sha_arquivo(p)}
    return {"arquivo": None, "sha256": None, "aviso": "arquivo da fonte não localizado pelo nome PostScript: só o nome entra na chave"}


def _contratos():
    out = {}
    for n in ("briefing.v1", "estilo.v1", "receita.v1"):
        out[n] = sha_arquivo(os.path.join(C.CONTRATOS, n + ".json"))
    return out


def _receita(prep, indice):
    pg = prep["paginas"][indice]
    E, S = prep["estados"][indice]
    rec = C.receita_com_variante(pg["tipo"], E["composicao"].get(pg["tipo"]), prep["briefing"].get("receitas"))
    return {"tipo": pg["tipo"], "variante": S["variante"], "sha256": sha_json(rec["variantes"].get(S["variante"]))}


def manifesto(prep, indice, trabalho, rel, isolamento):
    briefing = prep["briefing"]
    pg = prep["paginas"][indice]
    E, S = prep["estados"][indice]
    ops = trabalho["operacoes"]
    arquivos = sorted({o["arquivo"] for o in ops if o.get("op") == "imagem"})
    texturas = sorted({t["arquivo"] for t in rel.get("texturas", [])})
    imagens = {a: sha_arquivo(os.path.join(C.RAIZ, a)) for a in arquivos if a not in texturas}
    tex = {a: sha_arquivo(os.path.join(C.RAIZ, a)) for a in texturas}
    fontes = {f: fonte(f) for f in sorted({o["fonte"] for o in ops if o.get("op") == "texto"})}
    tokens_p = os.path.join(C.RAIZ, briefing["marca"]["tokens"])
    identidade = {"tokens": briefing["marca"]["tokens"], "sha256": sha_arquivo(tokens_p), "campanha": briefing["marca"].get("campanha")}
    mot = motor()
    comps_estilo = E.get("componentes", {})
    usados = sorted(rel.get("componentes_usados", []))
    estilo_sem_comp = {k: v for k, v in E.items() if k != "componentes"}
    doc = trabalho["documento"]
    formato = {"formato": isolamento["formato"], "largura_pagina": doc["largura"] // doc["paginas"], "altura": doc["altura"],
               "resolucao": doc["resolucao"], "contexto": {"folga_esquerda": rel["contexto"][0], "folga_direita": rel["contexto"][1]}}
    decisivo = {"esquema": ESQUEMA, "isolamento": isolamento, "formato": formato, "operacoes": sha_json(ops),
                "documento": doc, "previa": trabalho.get("previa"), "imagens": imagens, "texturas": tex,
                "fontes": {k: v["sha256"] or ("nome:" + k) for k, v in fontes.items()},
                "identidade": identidade, "motor": mot["sha256"]}
    chave = sha_json(decisivo)
    return {
        "esquema": ESQUEMA, "chave": chave, "isolamento": isolamento, "pagina_no_briefing": indice + 1,
        "dependencias": {
            "conteudo": {"sha256": sha_json(pg), "globais": sha_json({k: briefing.get(k) for k in ("assinatura", "contato")})},
            "imagens": imagens,
            "estilo": {"id": briefing["estilo"], "sha256_efetivo": sha_json(estilo_sem_comp)},
            "receita": _receita(prep, indice),
            "identidade": identidade,
            "componentes": {n: sha_json(comps_estilo[n]) for n in usados if n in comps_estilo},
            "fontes": fontes,
            "texturas": tex,
            "formato": formato,
            "contratos": _contratos(),
            "motor": {"adaptador_e_nucleo_es3": mot["sha256"], "versao_cache": VERSAO_CACHE, "compositor": compositor()},
            "operacoes": {"sha256": decisivo["operacoes"], "quantidade": len(ops)},
        },
        "decisivo": decisivo,
    }


def diferencas(anterior, atual):
    """categorias que mudaram entre dois manifestos do MESMO lugar (explica uma reconstrução)."""
    if not anterior:
        return ["sem_resultado_anterior"]
    out = []
    a, b = anterior.get("dependencias", {}), atual["dependencias"]
    for k in sorted(b):
        if jsonc.serializar(a.get(k)) != jsonc.serializar(b[k]):
            out.append(k)
    if anterior.get("isolamento") != atual["isolamento"]:
        out.append("isolamento")
    return out


_ID = re.compile(r"^p[0-9]{2}$")
