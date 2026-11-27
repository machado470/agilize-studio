r"""Simulação de leitura em celular (P1.3.8) — só para AVALIAÇÃO VISUAL; nunca é peça de publicação.

Moldura GENÉRICA (nenhuma marca, ícone ou interface de rede social real): um aparelho de 393×852 pt (proporção
comum de celular), tela clara, uma barra de cabeçalho neutra, o slide na largura da tela (como num feed), indicador
de posição do carrossel e linhas cinza no lugar da legenda. Densidade 3× (1179×2556 px por aparelho), reduzida para
revisão. Gera uma imagem por slide e uma folha com todos lado a lado.
Entrada: os JPEG de página da produção (somente leitura). Saída: PNG numa pasta nova (nunca sobrescreve)."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H, ESC = 1179, 2556, 3          # pixels do aparelho (393×852 pt a 3×)


def _fonte(tam):
    """Inter SemiBold (ou Arial) achada pelo nome PostScript interno; sem ela, a fonte padrão do Pillow."""
    try:
        from compositor import fontes as FT
        for nome in ("Inter-SemiBold", "ArialMT"):
            r = FT.resolver(nome)
            if r["estado"] == "identificada":
                for c in FT.indice().get(nome, []):
                    return ImageFont.truetype(c["caminho"], tam)
    except Exception:  # noqa: BLE001 — a simulação continua legível com a fonte padrão
        pass
    return ImageFont.load_default(size=tam)


def aparelho(slide, pagina, total, rotulo="REVISÃO VISUAL — NÃO É PEÇA DE PUBLICAÇÃO"):
    """um aparelho com o slide 'slide' (PIL.Image) na posição 'pagina' de 'total'."""
    tela = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(tela)
    f_peq, f_med = _fonte(13 * ESC), _fonte(15 * ESC)
    d.text((24 * ESC, 16 * ESC), "9:41", fill=(20, 20, 20), font=f_med)                       # barra de status neutra
    d.rounded_rectangle((W - 80 * ESC, 20 * ESC, W - 24 * ESC, 32 * ESC), radius=4 * ESC, outline=(20, 20, 20), width=ESC)
    y = 60 * ESC
    d.ellipse((16 * ESC, y, 48 * ESC, y + 32 * ESC), fill=(210, 210, 210))                     # cabeçalho genérico do post
    d.rounded_rectangle((58 * ESC, y + 6 * ESC, 170 * ESC, y + 14 * ESC), radius=4 * ESC, fill=(190, 190, 190))
    d.rounded_rectangle((58 * ESC, y + 20 * ESC, 120 * ESC, y + 26 * ESC), radius=3 * ESC, fill=(220, 220, 220))
    y += 44 * ESC
    s = slide.convert("RGB")
    alt = round(W * s.size[1] / s.size[0])
    tela.paste(s.resize((W, alt), Image.LANCZOS), (0, y))
    y += alt + 12 * ESC
    cx = W // 2 - (total - 1) * 6 * ESC
    for i in range(total):                                                                      # indicador do carrossel
        cor = (40, 40, 40) if i + 1 == pagina else (200, 200, 200)
        d.ellipse((cx + i * 12 * ESC - 3 * ESC, y - 3 * ESC, cx + i * 12 * ESC + 3 * ESC, y + 3 * ESC), fill=cor)
    y += 20 * ESC
    for k, larg in enumerate((340, 300, 220)):                                                  # legenda: linhas neutras
        d.rounded_rectangle((16 * ESC, y + k * 18 * ESC, (16 + larg) * ESC, y + k * 18 * ESC + 8 * ESC), radius=4 * ESC, fill=(225, 225, 225))
    d.text((16 * ESC, H - 60 * ESC), rotulo, fill=(160, 40, 40), font=f_peq)
    d.text((16 * ESC, H - 84 * ESC), "slide %d de %d" % (pagina, total), fill=(120, 120, 120), font=f_peq)
    corpo = Image.new("RGB", (W + 36 * ESC, H + 36 * ESC), (255, 255, 255))
    m = Image.new("L", corpo.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, corpo.size[0] - 1, corpo.size[1] - 1), radius=56 * ESC, fill=255)
    moldura = Image.new("RGB", corpo.size, (24, 24, 26))
    tm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(tm).rounded_rectangle((0, 0, W - 1, H - 1), radius=44 * ESC, fill=255)
    moldura.paste(tela, (18 * ESC, 18 * ESC), tm)
    corpo.paste(moldura, (0, 0), m)
    return corpo


def gerar(paginas_jpg, destino, escala=0.5):
    """paginas_jpg: lista ordenada dos JPEG de página. Cria 'destino' (não pode existir) com celular-NN.png e folha.png."""
    os.makedirs(destino)
    imgs = []
    for i, p in enumerate(paginas_jpg, 1):
        with Image.open(p) as im:
            a = aparelho(im.copy(), i, len(paginas_jpg))
        a = a.resize((round(a.size[0] * escala), round(a.size[1] * escala)), Image.LANCZOS)
        caminho = os.path.join(destino, "celular-%02d.png" % i)
        with open(caminho, "xb") as f:
            a.save(f, "PNG")
        imgs.append(a)
    margem = 40
    folha = Image.new("RGB", (sum(i.size[0] for i in imgs) + margem * (len(imgs) + 1), imgs[0].size[1] + 2 * margem), (236, 236, 236))
    x = margem
    for a in imgs:
        folha.paste(a, (x, margem)); x += a.size[0] + margem
    caminho = os.path.join(destino, "celular-folha.png")
    with open(caminho, "xb") as f:
        folha.save(f, "PNG")
    return sorted(os.listdir(destino))
