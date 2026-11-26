"""Integridade de arquivos (P1.3.6): ativos de ENTRADA (estrutura + SHA-256) e arquivos PRODUZIDOS (PSD e JPEG).
Só biblioteca padrão; o Pillow (já instalado) é usado, se existir, para decodificar JPEG por inteiro."""
import hashlib, os, struct, zlib
from nucleo.erros import erro

try:
    from PIL import Image as _PIL
except ImportError:                                  # sem Pillow: JPEG conferido só pela estrutura de marcadores
    _PIL = None


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _corrompido(caminho, porque):
    return erro("VALOR_INVALIDO", "arquivo corrompido: %s (%s)" % (os.path.basename(caminho), porque),
                {"motivo": "arquivo_corrompido", "arquivo": caminho, "detalhe": porque})


def _png(b, caminho):
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise _corrompido(caminho, "assinatura PNG ausente")
    i, primeiro, fim, dims = 8, True, False, None
    while i + 8 <= len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        tipo = b[i + 4:i + 8]
        if i + 12 + n > len(b):
            raise _corrompido(caminho, "bloco %r truncado" % tipo)
        if struct.unpack(">I", b[i + 8 + n:i + 12 + n])[0] != (zlib.crc32(b[i + 4:i + 8 + n]) & 0xFFFFFFFF):
            raise _corrompido(caminho, "CRC do bloco %r não confere" % tipo)
        if primeiro:
            if tipo != b"IHDR" or n != 13:
                raise _corrompido(caminho, "o primeiro bloco não é IHDR")
            dims = struct.unpack(">II", b[i + 8:i + 16])
            primeiro = False
        i += 12 + n
        if tipo == b"IEND":
            fim = True
            break
    if not fim:
        raise _corrompido(caminho, "bloco IEND ausente (arquivo truncado)")
    if not dims or dims[0] < 1 or dims[1] < 1:
        raise _corrompido(caminho, "dimensões inválidas")
    return "png", dims


def _jpeg(b, caminho):
    if b[:3] != b"\xff\xd8\xff":
        raise _corrompido(caminho, "assinatura JPEG ausente")
    if b.rstrip(b"\x00")[-2:] != b"\xff\xd9":
        raise _corrompido(caminho, "marcador de fim (EOI) ausente: arquivo truncado")
    dims = None
    if _PIL is not None:
        try:
            import io
            with _PIL.open(io.BytesIO(b)) as im:
                im.load()                            # decodifica tudo: pega truncamento no meio
                dims = im.size
        except Exception as e:  # noqa: BLE001
            raise _corrompido(caminho, "o JPEG não decodifica (%s)" % type(e).__name__)
    return "jpeg", dims


def _psd(b, caminho, largura=None, altura=None):
    """cabeçalho + comprimentos das seções + dados da imagem composta (RLE ou crus) contra o tamanho do arquivo."""
    if len(b) < 26 or b[:4] != b"8BPS":
        raise _corrompido(caminho, "assinatura PSD ausente")
    versao, = struct.unpack(">H", b[4:6])
    canais, alt, larg, prof, modo = struct.unpack(">HIIHH", b[12:26])
    if versao != 1 or not (1 <= canais <= 56) or prof not in (1, 8, 16, 32):
        raise _corrompido(caminho, "cabeçalho PSD inválido")
    if (largura is not None and larg != largura) or (altura is not None and alt != altura):
        raise _corrompido(caminho, "dimensões %dx%d diferentes das pedidas %sx%s" % (larg, alt, largura, altura))
    i = 26
    for secao in ("modo de cor", "recursos", "camadas e máscaras"):
        if i + 4 > len(b):
            raise _corrompido(caminho, "seção '%s' truncada" % secao)
        n, = struct.unpack(">I", b[i:i + 4])
        i += 4 + n
        if i > len(b):
            raise _corrompido(caminho, "seção '%s' passa do fim do arquivo" % secao)
    if i + 2 > len(b):
        raise _corrompido(caminho, "dados da imagem composta ausentes")
    comp, = struct.unpack(">H", b[i:i + 2]); i += 2
    resto = len(b) - i
    if comp == 0:
        precisa = canais * alt * larg * max(1, prof // 8)
        if resto < precisa:
            raise _corrompido(caminho, "imagem composta truncada")
    elif comp == 1:
        tabela = canais * alt * 2
        if resto < tabela:
            raise _corrompido(caminho, "tabela RLE truncada")
        soma = sum(struct.unpack(">%dH" % (canais * alt), b[i:i + tabela]))
        if resto < tabela + soma:
            raise _corrompido(caminho, "imagem composta (RLE) truncada")
    elif comp not in (2, 3):
        raise _corrompido(caminho, "compressão desconhecida %d" % comp)
    return "psd", (larg, alt), {"canais": canais, "profundidade": prof, "modo": modo}


def _tiff(b, caminho):
    if b[:4] not in (b"II*\x00", b"MM\x00*"):
        raise _corrompido(caminho, "assinatura TIFF ausente")
    return "tiff", None


def conferir_entrada(caminho):
    """ativo de entrada legível e íntegro → {'sha256', 'bytes', 'formato', 'largura', 'altura'}; senão erro estruturado."""
    if not os.path.isfile(caminho):
        raise erro("ARQUIVO_AUSENTE", "ativo não encontrado: %s" % os.path.basename(caminho), {"arquivo": caminho, "motivo": "ativo_ausente"})
    with open(caminho, "rb") as f:
        b = f.read()
    if not b:
        raise _corrompido(caminho, "arquivo vazio")
    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".png":
        fmt, dims = _png(b, caminho)
    elif ext in (".jpg", ".jpeg"):
        fmt, dims = _jpeg(b, caminho)
    elif ext == ".psd":
        fmt, dims, _ = _psd(b, caminho)
    elif ext in (".tif", ".tiff"):
        fmt, dims = _tiff(b, caminho)
    else:
        raise erro("VALOR_INVALIDO", "formato de ativo não suportado: %s" % ext, {"arquivo": caminho, "motivo": "formato_desconhecido"})
    return {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "formato": fmt,
            "largura": dims[0] if dims else None, "altura": dims[1] if dims else None}


def conferir_psd(caminho, largura, altura):
    with open(caminho, "rb") as f:
        b = f.read()
    _, dims, info = _psd(b, caminho, largura, altura)
    return dict(info, largura=dims[0], altura=dims[1], bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def conferir_jpeg(caminho):
    with open(caminho, "rb") as f:
        b = f.read()
    _, dims = _jpeg(b, caminho)
    return {"largura": dims[0] if dims else None, "altura": dims[1] if dims else None, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
