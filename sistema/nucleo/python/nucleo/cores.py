"""Cores: hex ↔ RGB, mistura, luminância e contraste (WCAG 2).
Luminância e contraste REUTILIZAM sistema\\identidade\\identidade.py (a mesma fórmula que validou a marca);
aqui só se acrescenta a validação de entrada. Nenhuma cor de marca é definida neste módulo."""
import os, re, sys
from .erros import erro
from . import validacao as v
from .geometria import arredondar

_ID = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "identidade"))
if _ID not in sys.path:
    sys.path.insert(0, _ID)
import identidade as _identidade  # noqa: E402  (reuso — não duplicar a fórmula)

_HEX = re.compile(r"#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})")


def normalizar_hex(h):
    v.texto(h, "cor")
    m = _HEX.fullmatch(h)
    if not m:
        raise erro("VALOR_INVALIDO", "cor hex inválida: %s" % h, {"valor": h})
    s = m.group(1)
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return "#" + s.upper()


def hex_para_rgb(h):
    s = normalizar_hex(h)
    return [int(s[i:i + 2], 16) for i in (1, 3, 5)]


def rgb_para_hex(rgb):
    v.lista(rgb, "rgb", 3)
    if len(rgb) != 3:
        raise erro("VALOR_INVALIDO", "rgb deve ter 3 canais", {"valor": rgb})
    for i, c in enumerate(rgb):
        v.inteiro(c, "rgb[%d]" % i, 0, 255)
    return "#%02X%02X%02X" % tuple(int(c) for c in rgb)


def luminancia(h):
    return _identidade.luminancia(normalizar_hex(h))


def contraste(a, b):
    return _identidade.contraste(normalizar_hex(a), normalizar_hex(b))


def atende_contraste(frente, fundo, minimo):
    v.numero(minimo, "minimo", 1, 21)
    c = contraste(frente, fundo)
    return {"razao": arredondar(c, 2), "minimo": minimo, "ok": c >= minimo}


def misturar(a, b, t):
    v.numero(t, "t", 0, 1)
    ra, rb = hex_para_rgb(a), hex_para_rgb(b)
    return rgb_para_hex([int(arredondar(ra[i] + (rb[i] - ra[i]) * t, 0)) for i in range(3)])
