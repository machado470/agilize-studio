r"""Prévias TÉCNICAS da R4 reconstruída (P1.3.5) — para avaliação do dono, NÃO são peças de publicação.

Uso (na raiz AGILIZE):
  py projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\previas_tecnicas.py <candidato (slide-NN.png)> <relatório de regressão (pasta)>
Gera numa pasta NOVA previas\<carimbo>\ (fora do Git):
  · slide-NN.jpg (5 individuais, 1080×1350) · panoramica.jpg · celular.png (simulação a 390 px de largura, token
    'celular-verificacao') · lado-a-lado-NN.jpg (R4 original | reconstruída) · mapa-NN.png (mapas da regressão).
Cada arquivo composto leva a faixa "PRÉVIA TÉCNICA — não aprovada para publicação"."""
import datetime, os, shutil, sys
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..", "..", ".."))
REF = os.path.join(RAIZ, "testes", "regressao", "referencias", "agilize-seguidores-x-clientes", "r4")
FAIXA = "PRÉVIA TÉCNICA · R4 reconstruída (P1.3.5) · não aprovada para publicação"
CELULAR = 390


def _fonte(t):
    for n in ("arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(n, t)
        except OSError:
            pass
    return ImageFont.load_default()


def _faixa(img, texto=FAIXA):
    h = max(28, img.height // 40)
    o = Image.new("RGB", (img.width, img.height + h), "#111111")
    o.paste(img, (0, 0))
    ImageDraw.Draw(o).text((12, img.height + h // 5), texto, fill="#DDDDDD", font=_fonte(int(h * 0.55)))
    return o


def main(argv):
    cand, regr = argv[0], argv[1]
    saida = os.path.join(AQUI, "previas", datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(saida)
    slides = [Image.open(os.path.join(cand, "slide-%02d.png" % i)).convert("RGB") for i in range(1, 6)]
    refs = [Image.open(os.path.join(REF, "slide-%02d.png" % i)).convert("RGB") for i in range(1, 6)]
    for i, s in enumerate(slides, 1):
        s.save(os.path.join(saida, "slide-%02d.jpg" % i), quality=92)
    W, H = slides[0].size
    pano = Image.new("RGB", (W * 5, H))
    for i, s in enumerate(slides):
        pano.paste(s, (i * W, 0))
    pano = pano.resize((W * 5 // 3, H // 3), Image.LANCZOS)
    _faixa(pano).save(os.path.join(saida, "panoramica.jpg"), quality=90)
    # celular: cada slide na largura real de exibição (390 px), lado a lado, com moldura de tela
    k = CELULAR / W
    cel = [s.resize((CELULAR, int(H * k)), Image.LANCZOS) for s in slides]
    mg, topo = 24, 60
    tela = Image.new("RGB", (len(cel) * (CELULAR + mg) + mg, cel[0].height + topo + mg), "#F2F2F2")
    d = ImageDraw.Draw(tela)
    for i, c in enumerate(cel):
        x = mg + i * (CELULAR + mg)
        d.rounded_rectangle([x - 6, topo - 6, x + CELULAR + 6, topo + c.height + 6], 18, fill="#000000")
        tela.paste(c, (x, topo))
        d.text((x, 18), "slide %d · %d px de largura" % (i + 1, CELULAR), fill="#333333", font=_fonte(20))
    _faixa(tela).save(os.path.join(saida, "celular.png"))
    for i, (r, s) in enumerate(zip(refs, slides), 1):
        lado = Image.new("RGB", (W * 2 + 20, H + 60), "#111111")
        lado.paste(r, (0, 60)); lado.paste(s, (W + 20, 60))
        dd = ImageDraw.Draw(lado)
        dd.text((16, 14), "R4 ORIGINAL (referência técnica provisória)", fill="#FFFFFF", font=_fonte(30))
        dd.text((W + 36, 14), "RECONSTRUÍDA (arquitetura nova)", fill="#FFFFFF", font=_fonte(30))
        _faixa(lado.resize((lado.width // 2, lado.height // 2), Image.LANCZOS)).save(os.path.join(saida, "lado-a-lado-%02d.jpg" % i), quality=90)
        m = os.path.join(regr, "mapas", "slide-%02d.png" % i)
        if os.path.isfile(m):
            shutil.copyfile(m, os.path.join(saida, "mapa-%02d.png" % i))
    print(saida)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
