"""Comparação genérica de imagens (independente de programa: Photoshop, Illustrator, web).

comparar(ref, cand, tol) → dict com métricas, blocos alterados e categoria de cada alteração:
  dimensao      tamanho diferente (para a comparação de pixels)
  composicao    estrutura mudou no bloco (desvio da diferença no bloco: elemento entrou/saiu/mudou de forma)
  posicao       mesma estrutura, deslocada (a mudança estrutural é explicada por um deslocamento de até ±32 px)
  cor           estrutura igual, cor média mudou (ΔE acima do limite)
  transparencia canal alfa diferente (só quando alguma imagem tem alfa)
Antes de medir, as duas imagens passam por desfoque gaussiano leve (raio na tolerância) para que grão
aleatório e compressão JPEG não virem falso alarme. Só usa Pillow.
"""
from PIL import Image, ImageChops, ImageCms, ImageDraw, ImageFilter, ImageFont, ImageStat

_SRGB = ImageCms.createProfile("sRGB")
_LAB = ImageCms.createProfile("LAB")
_RGB2LAB = ImageCms.buildTransformFromOpenProfiles(_SRGB, _LAB, "RGB", "LAB")


def _abrir(p_ou_img):
    im = p_ou_img if isinstance(p_ou_img, Image.Image) else Image.open(p_ou_img)
    im.load()
    return im


def _tem_alfa(im):
    return im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)


def _rgb(im):
    if _tem_alfa(im):  # compõe sobre cinza neutro para comparar cor sem depender do fundo
        base = Image.new("RGBA", im.size, (128, 128, 128, 255)); base.alpha_composite(im.convert("RGBA")); return base.convert("RGB")
    return im.convert("RGB")


def _lab_media(im_rgb):
    lab = ImageCms.applyTransform(im_rgb, _RGB2LAB)
    L, a, b = ImageStat.Stat(lab).mean
    return (L * 100.0 / 255.0, a - 128.0, b - 128.0)


def _delta_e(c1, c2):
    return sum((x - y) ** 2 for x, y in zip(c1, c2)) ** 0.5


def _diff_max_canal(a, b):
    d = ImageChops.difference(a, b).split()
    m = d[0]
    for c in d[1:]:
        m = ImageChops.lighter(m, c)
    return m  # L: maior diferença entre canais por pixel


def _procurar_deslocamento(la, lb, d, limiar, regiao, maximo):
    """Procura [dx, dy] (passos de 4 px, até ±maximo) que explique a mudança SÓ nos pixels alterados (máscara).
    Devolve o deslocamento se o erro na máscara cair para ≤ 30% do erro sem deslocamento."""
    l, t, r, b = regiao; f = 4
    tam = (max(1, (r - l) // f), max(1, (b - t) // f))
    A = la.crop((l, t, r, b)).resize(tam)
    masc = d.crop((l, t, r, b)).point(lambda v: 255 if v >= limiar else 0).resize(tam, Image.NEAREST)
    if not masc.getbbox():
        return None
    def erro(dx, dy):
        cx = (l + dx, t + dy, r + dx, b + dy)
        if cx[0] < 0 or cx[1] < 0 or cx[2] > lb.size[0] or cx[3] > lb.size[1]:
            return None
        return ImageStat.Stat(ImageChops.difference(A, lb.crop(cx).resize(tam)), masc).mean[0]
    base = erro(0, 0)
    if not base or base < 1:
        return None
    melhor, alvo = None, base * 0.3
    passo = max(1, maximo // f)
    for dy in range(-passo, passo + 1):
        for dx in range(-passo, passo + 1):
            if dx == 0 and dy == 0:
                continue
            e = erro(dx * f, dy * f)
            if e is not None and e < alvo:
                alvo, melhor = e, [dx * f, dy * f]   # quanto o conteúdo se moveu da referência para o candidato (y negativo = subiu)
    return melhor


def _iou_bordas(la, lb, d, limiar_pixel, regiao, limiar_borda):
    """IoU das bordas nítidas SÓ no anel em volta dos pixels alterados.
    Recolorir: o contorno do que mudou continua nos dois, no mesmo lugar (IoU alto).
    Remover/adicionar/deslocar/mudar texto: o contorno some, aparece ou anda (IoU baixo)."""
    m = d.crop(regiao).point(lambda v: 255 if v >= limiar_pixel else 0)
    anel = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m.filter(ImageFilter.MinFilter(7)))
    if not anel.getbbox():
        return 0.0
    def bordas(l):
        c = l.crop(regiao)   # gradiente em 2 px (responde a bordas suavizadas; o Laplaciano FIND_EDGES não responde)
        g = ImageChops.lighter(ImageChops.difference(c, ImageChops.offset(c, 2, 0)), ImageChops.difference(c, ImageChops.offset(c, 0, 2)))
        return ImageChops.multiply(g.point(lambda v: 255 if v >= limiar_borda else 0), anel)
    ea, eb = bordas(la), bordas(lb)
    uni = ImageChops.lighter(ea, eb).histogram()[255]
    if not uni:
        return 0.0
    return ImageChops.darker(ea, eb).histogram()[255] / float(uni)


def comparar(ref, cand, tol, grade=(8, 10)):
    a, b = _abrir(ref), _abrir(cand)
    res = {"dimensao_ref": list(a.size), "dimensao_cand": list(b.size), "alteracoes": [], "blocos": []}
    if a.size != b.size:
        res["status"] = "alterado"
        res["alteracoes"].append({"categoria": "dimensao", "detalhe": "%dx%d → %dx%d" % (a.size + b.size)})
        return res
    r = tol["raio_desfoque"]
    ar, br = _rgb(a).filter(ImageFilter.GaussianBlur(r)), _rgb(b).filter(ImageFilter.GaussianBlur(r))
    d = _diff_max_canal(ar, br)
    hist = d.histogram(); tot = sum(hist)
    res["media_diferenca"] = round(ImageStat.Stat(d).mean[0], 3)
    res["pct_pixels_alterados"] = round(100.0 * sum(hist[tol["limiar_pixel"]:]) / tot, 4)
    # estrutura: desvio-padrão da diferença ASSINADA de luminância no bloco.
    # Mudança uniforme de cor → desvio ~0 (só a média muda). Objeto que entrou/saiu/mexeu → desvio alto.
    la, lb = ar.convert("L"), br.convert("L")
    assinada = ImageChops.subtract(la, lb, scale=2.0, offset=128)   # (A−B)/2 + 128: sem saturar
    alfa = _tem_alfa(a) or _tem_alfa(b)
    if alfa:
        aa = a.convert("RGBA").getchannel("A"); ab = b.convert("RGBA").getchannel("A")
        dal = ImageChops.difference(aa, ab)
        res["alfa_media_diferenca"] = round(ImageStat.Stat(dal).mean[0], 3)
        res["alfa_caixa_ref"], res["alfa_caixa_cand"] = aa.getbbox(), ab.getbbox()
    W, H = a.size; nx, ny = grade; bw, bh = W / nx, H / ny
    for j in range(ny):
        for i in range(nx):
            caixa = (int(i * bw), int(j * bh), int((i + 1) * bw), int((j + 1) * bh))
            md = ImageStat.Stat(d.crop(caixa)).mean[0]
            est = ImageStat.Stat(assinada.crop(caixa)).stddev[0] * 2.0   # volta à escala 0–255
            dE = _delta_e(_lab_media(ar.crop(caixa)), _lab_media(br.crop(caixa)))
            bloco = {"col": i, "lin": j, "caixa": caixa, "media": round(md, 2), "estrutura": round(est, 2), "delta_e": round(dE, 2)}
            cats = []
            if est > tol["bloco_estrutura"]:
                cats.append("composicao")
            elif dE > tol["bloco_delta_e"] or md > tol["bloco_media"]:
                cats.append("cor")
            if alfa:
                ma = ImageStat.Stat(dal.crop(caixa)).mean[0]; bloco["alfa"] = round(ma, 2)
                if ma > tol["bloco_alfa"]:
                    cats.append("transparencia")
            bloco["categorias"] = cats
            res["blocos"].append(bloco)
    alterados = [x for x in res["blocos"] if x["categorias"]]
    # agrupa blocos alterados vizinhos (4-vizinhança) em ilhas: cada ilha é UMA alteração com região própria,
    # para que mudanças independentes no mesmo slide não se fundam numa região única (evidência: slide 5 da R4)
    pos = {(x["col"], x["lin"]): x for x in alterados}; visto = set(); ilhas = []
    for k in sorted(pos):
        if k in visto: continue
        pilha, ilha = [k], []
        visto.add(k)
        while pilha:
            c = pilha.pop(); ilha.append(pos[c])
            for v in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)):
                if v in pos and v not in visto:
                    visto.add(v); pilha.append(v)
        ilhas.append(ilha)
    for ilha in ilhas:
        l = min(x["caixa"][0] for x in ilha); t = min(x["caixa"][1] for x in ilha)
        rr = max(x["caixa"][2] for x in ilha); bb = max(x["caixa"][3] for x in ilha)
        cats_ilha = {c for x in ilha for c in x["categorias"]}
        item = {"regiao": [l, t, rr, bb], "blocos": len(ilha)}
        # prioridade (do mais específico ao mais geral): transparência > posição > cor (formas no mesmo lugar) > composição
        if "transparencia" in cats_ilha:
            item["categoria"] = "transparencia"
        elif "composicao" in cats_ilha:
            desl = _procurar_deslocamento(la, lb, d, tol["limiar_pixel"], (l, t, rr, bb), tol.get("busca_deslocamento_px", 32))
            iou = _iou_bordas(la, lb, d, tol["limiar_pixel"], (l, t, rr, bb), tol.get("limiar_borda", 24))
            item["formas_iou"] = round(iou, 3)
            if desl:
                item["categoria"], item["deslocamento_px"] = "posicao", desl
                for x in ilha:
                    x["categorias"] = ["posicao" if c == "composicao" else c for c in x["categorias"]]
            elif iou >= tol.get("iou_formas_iguais", 0.85):
                item["categoria"] = "cor"
                for x in ilha:
                    x["categorias"] = ["cor" if c == "composicao" else c for c in x["categorias"]]
            else:
                item["categoria"] = "composicao"
        else:
            item["categoria"] = "cor"
        extras = sorted(cats_ilha - {item["categoria"], "composicao" if item["categoria"] == "posicao" else ""})
        if extras:
            item["tambem"] = extras
        res["alteracoes"].append(item)
    res["alteracoes"].sort(key=lambda a: (a["regiao"][1], a["regiao"][0]))
    global_ok = res["media_diferenca"] <= tol["media_global"] and res["pct_pixels_alterados"] <= tol["pct_pixels"]
    if not global_ok and not res["alteracoes"]:
        res["alteracoes"].append({"categoria": "global", "detalhe": "diferença espalhada acima da tolerância global"})
    res["status"] = "igual" if not res["alteracoes"] else "alterado"
    res["_diff"] = d  # para o mapa (removido antes de serializar)
    return res


def _fonte(tam):
    """Fonte com acentos para os rótulos do mapa (Inter/Arial instaladas); cai na fonte embutida do Pillow se faltar."""
    import os
    for p in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts", "Inter-Medium.otf"),
              os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf")):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, tam)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:
        return ImageFont.load_default()


def mapa(ref, cand, res, destino, titulo=""):
    """Gera PNG lado a lado: referência | candidato | mapa de calor com blocos alterados marcados."""
    a, b = _rgb(_abrir(ref)), _rgb(_abrir(cand))
    W, H = a.size
    if "_diff" in res:
        d = res["_diff"].point(lambda v: min(255, v * 6))
        calor = Image.merge("RGB", (d, d.point(lambda v: v // 3), Image.new("L", d.size, 0)))
        fundo = b.convert("L").point(lambda v: v // 3).convert("RGB")
        calor = ImageChops.add(fundo, calor)
        dr = ImageDraw.Draw(calor)
        cores = {"composicao": (255, 60, 60), "posicao": (255, 200, 0), "cor": (80, 160, 255), "transparencia": (190, 90, 255)}
        for x in res["blocos"]:
            if x["categorias"]:
                dr.rectangle(x["caixa"], outline=cores[x["categorias"][0]], width=5)
    else:
        calor = Image.new("RGB", (W, H), (60, 0, 0)); b = b.resize((W, H))
    esc = 0.5; w2, h2 = int(W * esc), int(H * esc)
    folha = Image.new("RGB", (w2 * 3 + 40, h2 + 70), (24, 24, 24))
    for k, im in enumerate((a, b, calor)):
        folha.paste(im.resize((w2, h2)), (10 + k * (w2 + 10), 60))
    dr = ImageDraw.Draw(folha)
    f = _fonte(20)
    for k, rot in enumerate(("REFERÊNCIA", "CANDIDATO", "DIFERENÇAS")):
        dr.text((10 + k * (w2 + 10), 8), rot, fill=(255, 255, 255), font=f)
    leg = [("composição", (255, 60, 60)), ("posição", (255, 200, 0)), ("cor", (80, 160, 255)), ("alfa", (190, 90, 255))]
    x = 10 + 2 * (w2 + 10) + 130
    for nome, cor in leg:   # legenda em cores, cabe na largura do painel
        dr.rectangle((x, 12, x + 14, 26), fill=cor); dr.text((x + 18, 8), nome, fill=(220, 220, 220), font=f); x += 22 + int(dr.textlength(nome, font=f)) + 12
    if titulo:
        dr.text((10, 34), titulo + " · " + res["status"].upper(), fill=(255, 170, 60), font=f)
    folha.save(destino)
    return destino
