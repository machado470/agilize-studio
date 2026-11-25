"""Comparação genérica de inventários de documento (esquema agilize-studio/inventario@1).

O inventário descreve, por página/slide, textos (conteúdo, fonte, tamanho, cor, rastreamento, alinhamento,
caixa) e objetos (tipo, nome, caixa). Ele é produzido por um adaptador de programa (Photoshop hoje,
Illustrator no futuro); esta comparação não sabe de qual programa veio.
"""
import json

ESQUEMA = "agilize-studio/inventario@1"


def carregar(p):
    with open(p, encoding="utf-8") as f:
        inv = json.load(f)
    if inv.get("esquema") != ESQUEMA:
        raise ValueError("inventário com esquema inesperado: %s" % inv.get("esquema"))
    return inv


def _chave_texto(t):
    return t["caminho"]


def _mov(c1, c2):
    return max(abs(x - y) for x, y in zip(c1, c2))


def comparar_pagina(pr, pc, tol):
    dif = []
    if (pr["largura"], pr["altura"]) != (pc["largura"], pc["altura"]):
        dif.append({"tipo": "dimensao", "alvo": pr["id"], "de": [pr["largura"], pr["altura"]], "para": [pc["largura"], pc["altura"]]})
    tr = {_chave_texto(t): t for t in pr["textos"]}; tc = {_chave_texto(t): t for t in pc["textos"]}
    # textos que mudaram de nome/caminho mas têm o mesmo conteúdo: pareia por conteúdo
    sobra_r = [k for k in tr if k not in tc]; sobra_c = [k for k in tc if k not in tr]
    for kr in list(sobra_r):
        for kc in list(sobra_c):
            if tr[kr]["conteudo"] == tc[kc]["conteudo"]:
                tc[kr] = tc.pop(kc); sobra_r.remove(kr); sobra_c.remove(kc); break
    for k in sobra_r:
        dif.append({"tipo": "texto_removido", "alvo": tr[k]["conteudo"][:40], "caminho": k})
    for k in sobra_c:
        dif.append({"tipo": "texto_adicionado", "alvo": tc[k]["conteudo"][:40], "caminho": k})
    for k in tr:
        if k not in tc:
            continue
        a, b = tr[k], tc[k]; alvo = a["conteudo"][:40]
        if a["conteudo"] != b["conteudo"]:
            dif.append({"tipo": "texto_conteudo", "alvo": alvo, "de": a["conteudo"], "para": b["conteudo"]})
        if a["fonte"] != b["fonte"]:
            dif.append({"tipo": "tipografia_fonte", "alvo": alvo, "de": a["fonte"], "para": b["fonte"]})
        if abs(a["tamanho"] - b["tamanho"]) > tol["tamanho_px"]:
            dif.append({"tipo": "tipografia_tamanho", "alvo": alvo, "de": a["tamanho"], "para": b["tamanho"]})
        if a.get("rastreamento") != b.get("rastreamento"):
            dif.append({"tipo": "tipografia_rastreamento", "alvo": alvo, "de": a.get("rastreamento"), "para": b.get("rastreamento")})
        if a.get("cor") != b.get("cor"):
            dif.append({"tipo": "tipografia_cor", "alvo": alvo, "de": a.get("cor"), "para": b.get("cor")})
        if a.get("alinhamento") != b.get("alinhamento"):
            dif.append({"tipo": "tipografia_alinhamento", "alvo": alvo, "de": a.get("alinhamento"), "para": b.get("alinhamento")})
        m = _mov(a["caixa"], b["caixa"])
        if m > tol["posicao_px"]:
            dif.append({"tipo": "texto_posicao", "alvo": alvo, "de": a["caixa"], "para": b["caixa"], "deslocamento_px": m})
    orr = {o["caminho"]: o for o in pr["objetos"]}; oc = {o["caminho"]: o for o in pc["objetos"]}
    for k in orr:
        if k not in oc:
            dif.append({"tipo": "objeto_removido", "alvo": orr[k]["nome"], "caminho": k})
        else:
            m = _mov(orr[k]["caixa"], oc[k]["caixa"])
            if m > tol["posicao_px"]:
                dif.append({"tipo": "objeto_posicao", "alvo": orr[k]["nome"], "de": orr[k]["caixa"], "para": oc[k]["caixa"], "deslocamento_px": m})
    for k in oc:
        if k not in orr:
            dif.append({"tipo": "objeto_adicionado", "alvo": oc[k]["nome"], "caminho": k})
    if pr.get("camadas_total") != pc.get("camadas_total"):
        dif.append({"tipo": "info_contagem_camadas", "alvo": pr["id"], "de": pr.get("camadas_total"), "para": pc.get("camadas_total")})
    return dif


def comparar(inv_r, inv_c, tol):
    pr = {p["id"]: p for p in inv_r["paginas"]}; pc = {p["id"]: p for p in inv_c["paginas"]}
    out = {}
    for k in pr:
        out[k] = comparar_pagina(pr[k], pc[k], tol) if k in pc else [{"tipo": "pagina_removida", "alvo": k}]
    for k in pc:
        if k not in pr:
            out[k] = [{"tipo": "pagina_adicionada", "alvo": k}]
    return out
