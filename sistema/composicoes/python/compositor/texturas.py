"""Texturas determinísticas (P1.3.5): grão de filme reproduzível bit a bit, sem dependências (só biblioteca padrão).

PNG RGB (R = G = B), não em tons de cinza: ver nota em grao().
Por que não o 'Adicionar ruído' do Photoshop: ele é aleatório a cada execução — duas montagens iguais dariam
PSDs diferentes. Aqui o grão é um PNG gerado por um gerador pseudoaleatório PRÓPRIO
(xorshift64*, independente da versão do Python) + Box–Muller, com semente fixa. Mesma semente, mesmo tamanho e
mesmo desvio → mesmo arquivo, byte a byte (o teste confere o SHA-256).

O arquivo NÃO é versionado (binário, ~4 MB): é regenerado quando falta e conferido quando existe.
grao(largura, altura, semente, desvio) → bytes do PNG
garantir_grao(caminho, ...) → (caminho, sha256)  — gera se não existir; se existir com outro conteúdo, recusa."""
import hashlib, math, os, struct, zlib
from nucleo.erros import erro

_M64 = (1 << 64) - 1


def _xorshift(semente):
    x = (semente * 0x9E3779B97F4A7C15 + 0x632BE59BD9B4E019) & _M64 or 1
    while True:
        x ^= (x >> 12); x ^= (x << 25) & _M64; x ^= (x >> 27)
        yield ((x * 0x2545F4914F6CDD1D) & _M64) >> 11          # 53 bits


def _png_rgb(largura, altura, linhas):
    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)
    cru = b"".join(b"\x00" + l for l in linhas)
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0)) +
            bloco(b"IDAT", zlib.compress(cru, 9)) + bloco(b"IEND", b""))


def grao(largura, altura, semente, desvio):
    """ruído gaussiano em torno do cinza médio (128): neutro no modo 'sobrepor'."""
    if not (isinstance(largura, int) and isinstance(altura, int) and 1 <= largura <= 8000 and 1 <= altura <= 8000):
        raise erro("FORA_DO_LIMITE", "textura de grão: tamanho fora de 1..8000 px", {"largura": largura, "altura": altura})
    if not (isinstance(semente, int) and 0 <= semente < 2 ** 32) or not (0 < desvio <= 64):
        raise erro("VALOR_INVALIDO", "textura de grão: semente 0..2^32-1 e desvio 0..64", {"semente": semente, "desvio": desvio})
    g, k = _xorshift(semente), 1.0 / (1 << 53)
    n = largura * altura
    vals = bytearray(n)
    i = 0
    while i < n:
        u1 = (next(g) + 1) * k; u2 = next(g) * k
        r = math.sqrt(-2.0 * math.log(u1)) * desvio
        for z in (r * math.cos(2 * math.pi * u2), r * math.sin(2 * math.pi * u2)):
            if i < n:
                v = int(math.floor(128.0 + z + 0.5))
                vals[i] = 0 if v < 0 else (255 if v > 255 else v)
                i += 1
    # RGB com R = G = B (medido na P1.3.5: um PNG em TONS DE CINZA passa pelo perfil de cinza do Photoshop ao entrar num
    # documento RGB e o cinza 128 deixa de ser neutro no 'sobrepor' — o fundo inteiro clareava ~13%)
    return _png_rgb(largura, altura, [bytes(v for v in vals[y * largura:(y + 1) * largura] for _ in range(3)) for y in range(altura)])


def nome_grao(largura, altura, semente, desvio):
    return "grao-gauss-rgb-s%d-d%s-%dx%d.png" % (semente, ("%g" % desvio).replace(".", "p"), largura, altura)


def garantir_grao(pasta, largura, altura, semente, desvio):
    """gera a textura se faltar (escrita nova com 'x'); se já existir, confere que é idêntica ao que a semente produz."""
    dados = grao(largura, altura, semente, desvio)
    sha = hashlib.sha256(dados).hexdigest()
    caminho = os.path.join(pasta, nome_grao(largura, altura, semente, desvio))
    if os.path.exists(caminho):
        with open(caminho, "rb") as f:
            atual = hashlib.sha256(f.read()).hexdigest()
        if atual != sha:
            raise erro("VALOR_INVALIDO", "a textura existente não corresponde à semente (não é sobrescrita)", {"arquivo": caminho, "motivo": "textura_divergente"})
        return caminho, sha
    os.makedirs(pasta, exist_ok=True)
    with open(caminho, "xb") as f:
        f.write(dados)
    return caminho, sha
