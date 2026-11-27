r"""P1.3.7 · demonstração com uma CÓPIA DE TESTE da R5 (a R5 original não é tocada: SHA-256 de todos os arquivos do
projeto conferido antes e depois).

Sequência (tudo pelo executor, em sequência no Photoshop):
  A  montagem COMPLETA da cópia (referência)            inc1  incremental a frio (monta os 5 slides e recompõe)
  inc2 incremental sem alteração (reutiliza os 5)       inc3  alteração CONTROLADA do slide 3 (subtítulo)
  B  montagem COMPLETA da cópia alterada (referência da alteração)
Comparações (pixels exatos + sistema de regressão + inventário/editabilidade): inc1×A, inc2×A, inc3×B e inc3×inc2
(só o slide 3 pode mudar). Medições: validação, dependências, montagem por slide, recomposição, prévias, total e
sobrecarga do executor. Relatório: <cópia>\relatorio-p137.json e .md.

Uso (na raiz AGILIZE):  py testes\incremental\demonstrar_r5.py"""
import copy, datetime, hashlib, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoio_incremental as A  # noqa: E402
from compositor import produzir as PR, incremental as INC  # noqa: E402

FRASE_ANTES = "Estratégia transforma presença em escolha."
FRASE_DEPOIS = "Estratégia transforma presença em decisão."


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hashes_r5():
    out = {}
    for r, _, fs in os.walk(A.R5):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, A.R5).replace("\\", "/")] = _sha(p)
    return out


def registro(id_):
    return A.ler(os.path.join(A.RAIZ, ".execucoes", id_, "registro.json"))


def tempos_completa(e):
    reg = registro(e["pecas"][0]["execucao_executor"])
    rp = reg.get("resultado_programa") or {}
    por_pagina = {}
    # tempos por operação (o 'tempos_ms' não vai para o registro; está no manifesto do adaptador na pasta da peça)
    return {"executor_s": reg["duracao_s"], "validando_s": reg["duracoes_s"].get("validando"), "es3_ms": rp.get("duracao_ms"),
            "etapas_ms": rp.get("etapas_ms"), "sobrecarga_executor_s": round(reg["duracao_s"] - rp["duracao_ms"] / 1000.0, 3),
            "operacoes_mais_lentas_ms": reg["operacoes"]["mais_lentas_ms"], "operacoes_total_ms": reg["operacoes"]["total_ms"], "por_pagina": por_pagina}


def tempos_por_pagina(pasta, nome):
    """soma dos tempos das operações por página, do manifesto do adaptador (montagem completa)."""
    man = A.ler(os.path.join(pasta, nome + ".manifesto.json"))
    out = {}
    for oid, ms in (man.get("photoshop") or {}).get("tempos_ms") or []:
        out[oid[:3]] = out.get(oid[:3], 0) + ms
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t_ini = time.time()
    antes = hashes_r5()
    carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    d, rel = A.pasta_teste("r5-copia")
    for sub in ("ativos", "receitas"):
        shutil.copytree(os.path.join(A.R5, sub), os.path.join(d, sub))
    b = A.briefing_r5()
    for pg in b["paginas"]:
        if pg.get("imagem"):
            pg["imagem"] = rel + "/ativos/" + os.path.basename(pg["imagem"])
    b["receitas"] = [rel + "/receitas"]
    A.gravar(os.path.join(d, "briefing.json"), b)
    b2 = copy.deepcopy(b)
    assert b2["paginas"][2]["subtitulo"] == FRASE_ANTES, b2["paginas"][2]["subtitulo"]
    b2["paginas"][2]["subtitulo"] = FRASE_DEPOIS
    A.gravar(os.path.join(d, "briefing-alterado.json"), b2)
    cache = os.path.join(d, "cache-slides")
    nome = "seguidores-x-clientes-r5-feed-retrato"
    R = {"copia": rel, "carimbo": carimbo, "alteracao": {"slide": 3, "campo": "subtitulo", "antes": FRASE_ANTES, "depois": FRASE_DEPOIS},
         "aprovacao_visual": "pendente", "publicacao": "bloqueada", "etapas": {}}

    def etapa(chave, f):
        t = time.time()
        e = f()
        R["etapas"][chave] = {"segundos": round(time.time() - t, 1), "classificacao": e["classificacao"]}
        print(chave, R["etapas"][chave], flush=True)
        assert e["classificacao"] == "saida_tecnica_concluida", json.dumps(e["pecas"], ensure_ascii=False)[:2000]
        return e

    eA = etapa("A_completa", lambda: PR.produzir(A.com_saida(b, rel + "/A-completa"), None, carimbo))
    e1 = etapa("inc1_frio", lambda: INC.produzir_incremental(A.com_saida(b, rel + "/inc1"), cache, rel, None, carimbo))
    e2 = etapa("inc2_sem_alteracao", lambda: INC.produzir_incremental(A.com_saida(b, rel + "/inc2"), cache, rel, None, carimbo, anterior=e1["pecas"][0]["incremental"]))
    e3 = etapa("inc3_slide3_alterado", lambda: INC.produzir_incremental(A.com_saida(b2, rel + "/inc3"), cache, rel, None, carimbo, anterior=e2["pecas"][0]["incremental"]))
    eB = etapa("B_completa_alterada", lambda: PR.produzir(A.com_saida(b2, rel + "/B-completa"), None, carimbo))
    incs = {k: A.ler(os.path.join(A.RAIZ, e["pecas"][0]["incremental"])) for k, e in (("inc1", e1), ("inc2", e2), ("inc3", e3))}
    R["decisoes"] = {k: {"reconstruidos": v["reconstruidos"], "reutilizados": v["reutilizados"],
                         "previas_geradas": v["recomposicao"]["previas_geradas"], "previas_copiadas": sorted(v["recomposicao"]["previas_copiadas"]),
                         "motivos": {s["pagina"]: {"decisao": s["decisao"], "motivo": s["motivo"], "diferencas": s.get("diferencas")} for s in v["slides"]}}
                     for k, v in incs.items()}
    R["chaves"] = {k: {s["pagina"]: s["chave"][:16] for s in v["slides"]} for k, v in incs.items()}
    # ---- medições
    R["tempos"] = {"completa_A": tempos_completa(eA), "completa_B": tempos_completa(eB)}
    R["tempos"]["completa_A"]["por_pagina_ms"] = tempos_por_pagina(os.path.join(d, "A-completa"), nome)
    R["tempos"]["completa_B"]["por_pagina_ms"] = tempos_por_pagina(os.path.join(d, "B-completa"), nome)
    for k, v in incs.items():
        R["tempos"][k] = {"validacao_s": v["tempos_s"]["validacao"], "total_s": v["tempos_s"]["total"],
                          "slides": {s["pagina"]: dict(s["tempos_s"], **({"es3": s["tempos_es3"]} if s.get("tempos_es3") else {})) for s in v["slides"]},
                          "recomposicao_s": v["tempos_s"]["recomposicao"], "recomposicao_es3": v["recomposicao"]["tempos_es3"]}
    # ---- comparações
    psd = lambda pasta: os.path.join(d, pasta, nome + ".psd")
    refs = {}
    for k in ("A-completa", "inc1", "inc2", "inc3", "B-completa"):
        refs[k] = A.extrair(psd(k), os.path.join(d, "ref-" + k), 1080)
    R["comparacoes"] = {}
    for ref, cand in (("A-completa", "inc1"), ("A-completa", "inc2"), ("B-completa", "inc3"), ("inc2", "inc3")):
        px = A.comparar_pixels(refs[ref], refs[cand])
        rg = A.regressao(os.path.relpath(refs[ref], A.RAIZ), os.path.relpath(refs[cand], A.RAIZ), "p137_r5_%s_x_%s" % (ref, cand), os.path.join(d, "regressao-%s-x-%s" % (ref, cand)))
        invr = A.inventario_resumo(A.ler(os.path.join(d, ref, nome + ".inventario.json")))
        invc = A.inventario_resumo(A.ler(os.path.join(d, cand, nome + ".inventario.json")))
        dif_inv = sorted(k for k in set(invr) | set(invc) if invr.get(k) != invc.get(k))
        R["comparacoes"]["%s x %s" % (ref, cand)] = {
            "pixels": px, "regressao": {"veredito": rg["veredito"], "regressoes": rg["total_regressoes"],
                                        "paginas": {p["pagina"]: {"veredito": p["veredito"], "itens": len(p["itens"])} for p in rg["paginas"]}},
            "inventario_camadas": len(invc), "inventario_diferencas": dif_inv[:40], "inventario_diferencas_total": len(dif_inv)}
    tipos = {}
    for v in A.inventario_resumo(A.ler(os.path.join(d, "inc3", nome + ".inventario.json"))).values():
        tipos[v["tipo"]] = tipos.get(v["tipo"], 0) + 1
    R["editabilidade_inc3"] = tipos
    depois = hashes_r5()
    R["r5_original_intacta"] = antes == depois
    R["r5_arquivos_conferidos"] = len(antes)
    R["duracao_total_s"] = round(time.time() - t_ini, 1)
    A.gravar(os.path.join(d, "relatorio-p137.json"), R)
    print(json.dumps({k: R[k] for k in ("decisoes", "r5_original_intacta", "duracao_total_s")}, ensure_ascii=False, indent=1))
    for k, v in R["comparacoes"].items():
        print(k, "pixels iguais:", {n: x["igual"] for n, x in v["pixels"].items()}, "regressão:", v["regressao"]["veredito"], "inv dif:", v["inventario_diferencas_total"])
    return 0 if R["r5_original_intacta"] else 1


if __name__ == "__main__":
    sys.exit(main())
