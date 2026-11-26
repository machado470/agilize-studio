r"""QA técnico da R4 reconstruída (P1.3.5) — SOMENTE LEITURA. Não aprova nada: mede e relata.

Uso (na raiz AGILIZE):
  py projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\qa_r4_reconstruida.py <pasta da montagem psd\AAAAMMDD-HHMMSS> <pasta do candidato de regressão>

Lê: '<nome>.trabalho.json' (papel tipográfico de cada texto), '<nome>.inventario.json' (medido no Photoshop) e as
PNGs sem perdas do candidato (slide-NN.png, extraídas do PSD pelo extrator de regressão).
Confere, por texto: (1) corpo ≥ mínimo da marca para o papel; (2) tinta dentro da margem segura; (3) CONTRASTE MEDIDO
no render, contra o que de fato está atrás do texto (imagens, gradientes, luzes), não contra a cor nominal do fundo.
Também relata a legibilidade no celular (corpo efetivo numa tela de 390 px de largura, token 'celular-verificacao').
Escreve qa.json e qa.md numa pasta NOVA dentro da montagem (nunca sobrescreve)."""
import datetime, glob, json, os, sys
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo", "python"))
from nucleo import config, tokens, tipografia, cores  # noqa: E402


def _lum(rgb):
    def c(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(rgb[0]) + 0.7152 * c(rgb[1]) + 0.0722 * c(rgb[2])


def _razao(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _mistura(f, b, a):
    return tuple(f[i] * a + b[i] * (1 - a) for i in range(3))


def medir_contraste(img, caixa, cor_hex, opacidade):
    """fundo = ANEL de 4 a 16 px em volta da caixa da tinta (o que fica imediatamente atrás e ao redor do texto), sem
    pixels da cor do texto. Dentro da caixa a borda suavizada das letras falsearia o 'pior caso'.
    Devolve mediana, pior 5% e pior do contraste entre a cor efetiva do texto e esses pixels."""
    x0, y0, x1, y1 = [int(round(v)) for v in caixa]
    W, H = img.size
    texto = cores.hex_para_rgb(cor_hex)
    fundo = []
    px = img.load()
    for y in range(max(0, y0 - 16), min(H, y1 + 16), 2):
        for x in range(max(0, x0 - 16), min(W, x1 + 16), 2):
            if x0 - 4 <= x < x1 + 4 and y0 - 4 <= y < y1 + 4:
                continue
            p = px[x, y][:3]
            if sum(abs(p[i] - texto[i]) for i in range(3)) > 120:
                fundo.append(p)
    if not fundo:
        return None
    fundo.sort(key=_lum)
    med = fundo[len(fundo) // 2]
    ef = _mistura(texto, med, opacidade / 100.0)
    rs = sorted(_razao(_mistura(texto, f, opacidade / 100.0), f) for f in fundo)
    return {"mediana": round(_razao(ef, med), 2), "pior_5pct": round(rs[max(0, len(rs) // 20)], 2), "pior": round(rs[0], 2), "amostras": len(fundo)}


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    mont, cand = argv[0], argv[1]
    trab = json.load(open(glob.glob(os.path.join(mont, "*.trabalho.json"))[0], encoding="utf-8"))
    inv = json.load(open(glob.glob(os.path.join(mont, "*.inventario.json"))[0], encoding="utf-8"))
    br = json.load(open(os.path.join(AQUI, "briefing.json"), encoding="utf-8"))
    res = tokens.criar_resolvedor(config.ler_json(os.path.join(RAIZ, br["marca"]["tokens"])), {"campanha": br["marca"]["campanha"]})
    regras = tipografia.regras_de_tokens(res)
    margem, cel = res.valor("margem-segura"), res.valor("celular-verificacao")
    lim = {"manchete": res.valor("contraste-manchete-min"), "destaque": res.valor("contraste-manchete-min")}
    lim_apoio = res.valor("contraste-apoio-min")
    lp, H = trab["documento"]["largura_pagina"], trab["documento"]["altura"]
    ops = {o["id"]: o for o in trab["operacoes"]}
    imgs = {}
    linhas = []
    for c in inv["camadas"]:
        if c["tipo"] != "texto" or c["id"] not in ops:
            continue
        o = ops[c["id"]]
        pg = int(c["caixa"]["x"] // lp) + 1
        x0 = c["caixa"]["x"] - (pg - 1) * lp
        caixa = [x0, c["caixa"]["y"], x0 + c["caixa"]["largura"], c["caixa"]["y"] + c["caixa"]["altura"]]
        papel = o.get("papel_tipografico")
        tam = c["texto"]["tamanho_px"]
        minimo = regras.get(papel, {}).get("min")
        if pg not in imgs:
            imgs[pg] = Image.open(os.path.join(cand, "slide-%02d.png" % pg)).convert("RGB")
        # textos dentro de componentes (cartões, placas, botão, tela) ficam sobre superfície própria: a margem não se aplica
        em_componente = o.get("pai", "").find("componente") >= 0
        dentro = caixa[0] >= margem - 0.5 and caixa[2] <= lp - margem + 0.5 and caixa[1] >= margem - 0.5 and caixa[3] <= H - margem + 0.5
        ct = medir_contraste(imgs[pg], caixa, c["texto"]["cor"], c["opacidade"])
        alvo = lim.get(papel, lim_apoio)
        linhas.append({"pagina": pg, "texto": c["texto"]["conteudo"], "papel": papel, "tamanho_px": tam, "minimo_marca": minimo,
                       "tamanho_ok": minimo is None or tam >= minimo - 0.01, "caixa": [round(v) for v in caixa],
                       "margem_ok": dentro or em_componente, "em_componente": em_componente,
                       "contraste_medido": ct, "contraste_alvo": alvo,
                       "contraste_ok_mediana": ct is not None and ct["mediana"] >= alvo, "contraste_ok_pior_5pct": ct is not None and ct["pior_5pct"] >= alvo,
                       "corpo_no_celular_px": round(tam * cel / lp, 1)})
    carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    saida = os.path.join(mont, "qa_" + carimbo)
    os.makedirs(saida)
    resumo = {"textos": len(linhas), "abaixo_do_minimo": sum(1 for l in linhas if not l["tamanho_ok"]),
              "fora_da_margem": sum(1 for l in linhas if not l["margem_ok"]),
              "contraste_mediana_abaixo": sum(1 for l in linhas if not l["contraste_ok_mediana"]),
              "contraste_pior5_abaixo": sum(1 for l in linhas if not l["contraste_ok_pior_5pct"]),
              "menor_corpo_no_celular_px": min(l["corpo_no_celular_px"] for l in linhas)}
    with open(os.path.join(saida, "qa.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump({"montagem": mont, "candidato": cand, "resumo": resumo, "textos": linhas}, f, ensure_ascii=False, indent=1)
    L = ["# QA técnico · R4 reconstruída", "", "Mede; não aprova. Contraste MEDIDO no render (fundo real atrás do texto). Celular: largura %d px." % cel, "",
         "**Resumo:** %s" % json.dumps(resumo, ensure_ascii=False), "",
         "| pág. | texto | papel | corpo (mín.) | margem | contraste mediana / pior 5%% / pior (alvo) | corpo no celular |", "|---|---|---|---|---|---|---|"]
    for l in linhas:
        ct = l["contraste_medido"] or {}
        L.append("| %d | %s | %s | %s (%s)%s | %s | %s / %s / %s (%s)%s | %s px |" % (
            l["pagina"], l["texto"][:28], l["papel"], l["tamanho_px"], l["minimo_marca"], "" if l["tamanho_ok"] else " **ABAIXO**",
            "ok" if l["margem_ok"] else "**FORA**", ct.get("mediana"), ct.get("pior_5pct"), ct.get("pior"), l["contraste_alvo"],
            "" if l["contraste_ok_pior_5pct"] else " **atenção**", l["corpo_no_celular_px"]))
    with open(os.path.join(saida, "qa.md"), "x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print(json.dumps(resumo, ensure_ascii=False)); print(saida)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
