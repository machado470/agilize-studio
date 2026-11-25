"""Executa um caso de regressão: referência × candidato, por página/slide.

Uso:  py sistema\\regressao\\regressao.py <caso.json> [--saida <pasta>]
Caso (JSON):
  {"id": "...", "referencia": "<pasta>", "candidato": "<pasta>",
   "esperadas": [ {"pagina": "Slide 05", "origem": "imagem", "categorias": ["posicao"], "regiao": [x0,y0,x1,y1], "motivo": "..."},
                  {"pagina": "Slide 05", "origem": "inventario", "tipo": "tipografia_tamanho", "alvo": "PARE DE", "motivo": "..."} ],
   "tolerancias": "<arquivo opcional; padrão sistema\\regressao\\tolerancias.json>"}
Cada pasta tem slide-01.png… e inventario.json (agilize-studio/inventario@1), produzidos por um adaptador.
Saída (pasta nova, nunca sobrescreve): relatorio.json (automação), relatorio.md (leitura), mapas\\*.png.
Código de saída: 0 sem regressões · 1 com regressões · 2 erro de uso.
"""
import datetime as dt, glob, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import imagens, inventario  # noqa: E402

RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))


def _ler_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _gravar_json(obj, p):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def _abs(p):
    return p if os.path.isabs(p) else os.path.join(RAIZ, p)


def _intersecta(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _casa_imagem(alt, esp, pagina):
    return (esp.get("origem") == "imagem" and esp["pagina"] == pagina and
            (esp.get("categorias") in (None, ["*"]) or alt["categoria"] in esp["categorias"]) and
            ("regiao" not in alt or "regiao" not in esp or _intersecta(alt["regiao"], esp["regiao"])))


def _casa_inventario(dif, esp, pagina):
    t = esp.get("tipo", "*")
    return (esp.get("origem") == "inventario" and esp["pagina"] == pagina and
            (t == "*" or dif["tipo"] == t or (t.endswith("*") and dif["tipo"].startswith(t[:-1]))) and
            str(dif.get("alvo", "")).startswith(esp.get("alvo", "")))


def executar(caso, saida=None):
    tol = _ler_json(_abs(caso.get("tolerancias", os.path.join("sistema", "regressao", "tolerancias.json"))))
    ref, cand = _abs(caso["referencia"]), _abs(caso["candidato"])
    inv_r = inventario.carregar(os.path.join(ref, "inventario.json")); inv_c = inventario.carregar(os.path.join(cand, "inventario.json"))
    paginas = [p["id"] for p in inv_r["paginas"]]
    carimbo = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    saida = saida or os.path.join(RAIZ, "testes", "regressao", "resultados", "%s_%s" % (caso["id"], carimbo))
    if os.path.exists(saida):
        raise SystemExit("ERRO: pasta de saída já existe (nada é sobrescrito): " + saida)
    os.makedirs(os.path.join(saida, "mapas"))
    esperadas = caso.get("esperadas", []); usadas = set()
    difs_inv = inventario.comparar(inv_r, inv_c, tol["inventario"])
    rel = {"caso": caso["id"], "data": carimbo, "referencia": caso["referencia"], "candidato": caso["candidato"],
           "tolerancias": {k: v for k, v in tol.items() if not k.startswith("_")}, "paginas": []}
    for i, pid in enumerate(paginas):
        nome = "slide-%02d.png" % (i + 1)
        r = imagens.comparar(os.path.join(ref, nome), os.path.join(cand, nome), tol["imagem"])
        mapa = imagens.mapa(os.path.join(ref, nome), os.path.join(cand, nome), r, os.path.join(saida, "mapas", nome), "%s · %s" % (caso["id"], pid))
        r.pop("_diff", None)
        itens = []
        for alt in r["alteracoes"]:
            idx = next((k for k, e in enumerate(esperadas) if _casa_imagem(alt, e, pid)), None)
            if idx is not None: usadas.add(idx)
            itens.append({"origem": "imagem", **alt, "classe": "intencional" if idx is not None else "regressao", "motivo": esperadas[idx]["motivo"] if idx is not None else ""})
        for dif in difs_inv.get(pid, []):
            if dif["tipo"].startswith("info_"):
                itens.append({"origem": "inventario", **dif, "classe": "informativo", "motivo": ""}); continue
            idx = next((k for k, e in enumerate(esperadas) if _casa_inventario(dif, e, pid)), None)
            if idx is not None: usadas.add(idx)
            itens.append({"origem": "inventario", **dif, "classe": "intencional" if idx is not None else "regressao", "motivo": esperadas[idx]["motivo"] if idx is not None else ""})
        n_reg = sum(1 for x in itens if x["classe"] == "regressao")
        rel["paginas"].append({"pagina": pid, "imagem": {k: v for k, v in r.items() if k != "blocos"}, "blocos_alterados": [b for b in r["blocos"] if b["categorias"]],
                               "itens": itens, "regressoes": n_reg, "veredito": "REGRESSÃO" if n_reg else ("INTENCIONAL" if itens and any(x["classe"] == "intencional" for x in itens) else "IGUAL"),
                               "mapa": os.path.relpath(mapa, saida)})
    rel["esperadas_nao_observadas"] = [e for k, e in enumerate(esperadas) if k not in usadas]
    rel["total_regressoes"] = sum(p["regressoes"] for p in rel["paginas"])
    rel["veredito"] = "REPROVADO" if rel["total_regressoes"] else "APROVADO"
    with open(os.path.join(saida, "relatorio.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1)
    with open(os.path.join(saida, "relatorio.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(_markdown(rel))
    return rel, saida


def _markdown(rel):
    L = ["# Regressão · %s" % rel["caso"], "", "**Veredito: %s** · regressões: %d · referência `%s` · candidato `%s` · %s" % (
        rel["veredito"], rel["total_regressoes"], rel["referencia"], rel["candidato"], rel["data"]), "",
        "| Página | Veredito | Diferença média | % pixels | Alterações (imagem) | Itens de inventário |", "|---|---|---|---|---|---|"]
    for p in rel["paginas"]:
        im = p["imagem"]
        alts = ", ".join("%s(%d)" % (a["categoria"], a.get("blocos", 1)) for a in im.get("alteracoes", [])) or "—"
        inv = sum(1 for x in p["itens"] if x["origem"] == "inventario" and x["classe"] != "informativo")
        L.append("| %s | %s | %s | %s | %s | %d |" % (p["pagina"], p["veredito"], im.get("media_diferenca", "—"), im.get("pct_pixels_alterados", "—"), alts, inv))
    for p in rel["paginas"]:
        if not p["itens"]: continue
        L += ["", "## %s · %s" % (p["pagina"], p["veredito"]), "", "Mapa: `%s`" % p["mapa"], "", "| classe | origem | tipo | alvo/região | de → para | motivo |", "|---|---|---|---|---|---|"]
        for x in p["itens"]:
            tipo = x.get("tipo") or x.get("categoria"); alvo = x.get("alvo") or x.get("regiao") or x.get("detalhe", "")
            de_para = ("%s → %s" % (x.get("de"), x.get("para"))) if "de" in x else ""
            L.append("| %s | %s | %s | %s | %s | %s |" % (x["classe"], x["origem"], tipo, str(alvo).replace("|", "/"), str(de_para).replace("|", "/"), x["motivo"]))
    if rel["esperadas_nao_observadas"]:
        L += ["", "## ⚠ Alterações esperadas que NÃO apareceram", ""] + ["- %s · %s · %s" % (e["pagina"], e.get("tipo") or e.get("categorias"), e["motivo"]) for e in rel["esperadas_nao_observadas"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(2)
    caso = _ler_json(_abs(a[0]))
    rel, saida = executar(caso, a[a.index("--saida") + 1] if "--saida" in a else None)
    print("%s · %s · regressões: %d · relatório: %s" % (rel["caso"], rel["veredito"], rel["total_regressoes"], saida))
    for p in rel["paginas"]:
        print("  %-9s %-11s média %-6s itens %d" % (p["pagina"], p["veredito"], p["imagem"].get("media_diferenca", "—"), len(p["itens"])))
    sys.exit(1 if rel["total_regressoes"] else 0)
