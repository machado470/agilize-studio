"""Apoio aos testes da montagem incremental (P1.3.7). Projetos de teste são CÓPIAS em
testes\\adaptador_photoshop\\resultados\\incremental\\ (raiz de saída permitida, fora do Git); nada original é tocado."""
import copy, json, os, shutil, subprocess, sys, tempfile

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
for p in (os.path.join(RAIZ, "sistema", "composicoes", "python"), os.path.join(RAIZ, "sistema", "executar", "python"),
          os.path.join(RAIZ, "testes", "adaptador_photoshop"), os.path.join(RAIZ, "testes", "executor"), os.path.join(RAIZ, "sistema", "regressao")):
    if p not in sys.path:
        sys.path.insert(0, p)
from compositor import compilar as K, incremental as INC, dependencias as DEP, cache as CA, produzir as PR  # noqa: E402,F401

RESULTADOS = os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados", "incremental")
REL = "testes/adaptador_photoshop/resultados/incremental"
FIXTURES = os.path.join(RAIZ, "testes", "composicao", "fixtures")
ESTILOS_FIXTURE = os.path.join(FIXTURES, "estilos")
R5 = os.path.join(RAIZ, "projetos", "agilize", "carrosseis", "2026-11-20-seguidores-x-clientes")
ADP = os.path.join(RAIZ, "sistema", "adaptadores", "photoshop")


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def gravar(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def pasta_teste(prefixo):
    os.makedirs(RESULTADOS, exist_ok=True)
    d = tempfile.mkdtemp(prefix=prefixo[:4] + "_", dir=RESULTADOS)      # nomes curtos: limite de caminho do Windows
    return d, REL + "/" + os.path.basename(d)


def briefing_a(paginas=("capa", "problema", "cta")):
    """briefing de teste da P1.3.4 (marca fictícia, quadrado 1200×1200) reduzido às páginas pedidas. O protagonista é um
    PNG sintético destes testes (gerado se faltar), para não depender de resultados de outras suítes."""
    import apoio
    img = os.path.join(RESULTADOS, "ativos", "protagonista.png")
    if not os.path.isfile(img):
        os.makedirs(os.path.dirname(img), exist_ok=True)
        apoio.png(img, 600, 600)
    b = ler(os.path.join(FIXTURES, "briefings", "briefing-a.json"))
    for pg in b["paginas"]:
        if pg.get("imagem"):
            pg["imagem"] = REL + "/ativos/protagonista.png"
    por_tipo = {p["tipo"]: p for p in b["paginas"]}
    b["paginas"] = [copy.deepcopy(por_tipo[t]) for t in paginas]
    return b


def briefing_r5():
    return ler(os.path.join(R5, "briefing.json"))


def com_saida(b, pasta_rel, nome=None):
    b = copy.deepcopy(b)
    b["saida"] = {"pasta": pasta_rel, "nome": nome or b["saida"]["nome"]}
    return b


def paginas_ops(trabalho, n):
    pre = "p%02d-" % n
    return [o for o in trabalho["operacoes"] if o["id"].startswith(pre)]


def canonico_para_posicao(ops, n, dx):
    """operações canônicas de um slide (p01, página na folga) → as da montagem completa na página n (deslocamento dx)."""
    sys.path.insert(0, os.path.join(ADP, "python"))
    from adaptador_photoshop import validar as VAL
    out = []
    for o in ops:
        r = copy.deepcopy(o)
        VAL._deslocar(r, dx)
        for k in ("id", "pai", "alvo", "em", "abaixo_de"):
            if isinstance(r.get(k), str) and r[k].startswith("p01-"):
                r[k] = "p%02d-" % n + r[k][4:]
        if r.get("op") == "grupo" and r.get("nome") == "Slide 01":
            r["nome"] = "Slide %02d" % n
        out.append(r)
    return out


def extrair(psd, saida, largura_slide):
    """referência de regressão de um PSD (somente leitura), sob a trava do executor."""
    from executor import exclusao
    r = exclusao.rodar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ADP, "regressao", "extrair_referencia.ps1"),
                        "-Psd", psd, "-Saida", saida, "-LarguraSlide", str(largura_slide)], "teste_incremental_extrair", 900)
    if r.returncode != 0:
        raise AssertionError("extração falhou: " + r.stdout.decode("utf-8", "replace")[-800:])
    return saida


def comparar_pixels(ref, cand):
    """diferença EXATA (sem tolerância) entre os PNG de página de duas referências."""
    from PIL import Image, ImageChops
    out = {}
    for n in sorted(f for f in os.listdir(ref) if f.startswith("slide-") and f.endswith(".png")):
        a, b = Image.open(os.path.join(ref, n)).convert("RGBA"), Image.open(os.path.join(cand, n)).convert("RGBA")
        if a.size != b.size:
            out[n] = {"igual": False, "motivo": "tamanho", "ref": a.size, "cand": b.size}; continue
        # ATENÇÃO (achado da P1.3.7): em RGBA, Image.getbbox() olha SÓ o canal alfa — duas imagens opacas de cores
        # diferentes davam "igual". A igualdade agora é byte a byte, e a caixa/contagem saem de cada canal separado.
        igual = a.tobytes() == b.tobytes()
        d = ImageChops.difference(a, b)
        bandas = d.split()
        mx = max(x[1] for x in d.getextrema())
        marca = bandas[0]
        for bd in bandas[1:]:
            marca = ImageChops.lighter(marca, bd)                         # >0 onde QUALQUER canal difere
        bbox = marca.getbbox()
        px = sum(1 for v in marca.getdata() if v) if bbox else 0
        out[n] = {"igual": igual, "max_diferenca": mx, "pixels_diferentes": px, "caixa": bbox}
        assert igual == (bbox is None), n                                  # as duas medidas têm de concordar
    return out


def regressao(ref, cand, id_caso, saida):
    import regressao as RG
    caso = {"id": id_caso, "referencia": ref, "candidato": cand, "esperadas": []}
    rel, pasta = RG.executar(caso, saida)
    return rel


def ordem_camadas(inv):
    return [(c["nome"], c["pai"], c["profundidade"]) for c in inv["camadas"]]


def inventario_resumo(inv):
    """o que a EDITABILIDADE exige, por camada: tipo, texto (conteúdo, fonte, tamanho), máscaras, objeto inteligente."""
    out = {}
    for c in inv["camadas"]:
        k = c["nome"]
        out[k] = {"tipo": c["tipo"], "pai": c["pai"], "mascara_de_camada": c["mascara_de_camada"], "mascara_vetorial": c["mascara_vetorial"],
                  "recorte": c["recorte"], "visivel": c["visivel"], "opacidade": c["opacidade"], "modo": c["modo"], "caixa": c["caixa"],
                  "texto": c.get("texto"), "objeto_inteligente": c.get("objeto_inteligente")}
    return out


def executor_falso(cenario="ok", contador=None):
    """'executar(trabalho, carimbo)' que NÃO usa o Photoshop: valida pelo adaptador e escreve PSD/JPEG mínimos (para
    testar cache, selo, invalidação e isolamento sem gastar tempo de Photoshop)."""
    sys.path.insert(0, os.path.join(ADP, "python"))
    import programa_falso as PF
    from adaptador_photoshop import validar as VAL, recompor as RC

    def executar(trabalho, carimbo):
        if contador is not None:
            contador.append(trabalho["id"])
        if cenario == "falha":
            return {"execucao": "falso", "estado": "falhou", "erros": [{"codigo": "ERRO_EXTERNO"}]}
        res, rel = (RC.validar if RC.eh_recomposicao(trabalho) else VAL.validar)(trabalho, carimbo)
        pasta, nome = res["saida"]["pasta"], res["saida"]["nome"]
        os.makedirs(pasta, exist_ok=True)
        d = res["documento"]
        PF.psd_minimo(os.path.join(pasta, nome + ".psd"), d["largura"], d["altura"])
        PF.jpeg_minimo(os.path.join(pasta, nome + ".previa.jpg"), 16, 16)
        arqs = [nome + ".psd", nome + ".previa.jpg"]
        pv = res.get("previa") or {}
        if pv.get("por_pagina", True) and d["paginas"] > 1:
            for p in (pv["paginas"] if "paginas" in pv else range(1, d["paginas"] + 1)):
                PF.jpeg_minimo(os.path.join(pasta, "%s.pagina-%02d.jpg" % (nome, p)), 16, 16); arqs.append("%s.pagina-%02d.jpg" % (nome, p))
        for k in ("inventario", "manifesto", "trabalho"):
            with open(os.path.join(pasta, "%s.%s.json" % (nome, k)), "x", encoding="utf-8") as f:
                f.write("{}\n")
        sha = {a: DEP.sha_arquivo(os.path.join(pasta, a)) for a in arqs}
        return {"execucao": "falso-" + nome, "estado": "concluido_tecnicamente", "duracao_s": 0.01, "arquivos_produzidos": sha,
                "resultado_programa": {"duracao_ms": 5}, "trabalho": {"execucao_adaptador": res["execucao"]}, "erros": []}
    return executar


ES3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "es3")


def _jsx(acao, caminho=""):
    """documentos.jsx (apoio de teste): abrir/fechar UM PSD pelo caminho, listar nomes abertos. Chame dentro de exclusao.exclusiva."""
    jsx = os.path.join(ES3, "documentos.jsx")
    cmd = ("$ps = New-Object -ComObject Photoshop.Application; [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false); "
           "Write-Output $ps.DoJavaScriptFile('%s', @('%s', '%s'))" % (jsx.replace("'", "''"), acao, caminho.replace("'", "''")))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, timeout=300)
    out = r.stdout.decode("utf-8", "replace").strip()
    if not out:                                   # nunca falhar em silêncio: um apoio quebrado invalidaria o teste
        raise AssertionError("documentos.jsx falhou: " + (r.stdout + r.stderr).decode("utf-8", "replace")[-600:])
    return out


def abrir_no_photoshop(caminho):
    return _jsx("abrir", caminho)


def fechar_no_photoshop(caminho):
    return _jsx("fechar", caminho)


def documentos_abertos():
    return _jsx("listar")
