"""JSON canônico: chaves em ordem, ASCII puro, números no formato do JavaScript (Number#toString).
Mesma saída byte a byte que NUCLEO.json.serializar (jsx\\json.jsx) — usado em log, hash e manifestos.
A leitura no Python usa o json da biblioteca padrão; no ES3 não há JSON nativo (PS 2021), daí jsx\\json.jsx."""
import json, math
from .erros import erro


def numero_texto(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise erro("TIPO_INVALIDO", "esperado número")
    if isinstance(x, int):
        if abs(x) <= 2 ** 53:
            return str(x)
        # P1.3.2a: acima de 2^53 o ES3 só tem o double mais próximo (e 10^21+ sai em expoente); o Python segue igual
        try:
            x = float(x)
        except OverflowError:
            raise erro("VALOR_INVALIDO", "inteiro grande demais para JSON canônico")
    if not math.isfinite(x):
        raise erro("VALOR_INVALIDO", "JSON não aceita NaN/Infinito")
    if x == 0:
        return "0"
    r = repr(x); neg = r.startswith("-"); r = r.lstrip("-")
    mant, exp = (r.split("e") + ["0"])[:2]
    ip, fp = (mant.split(".") + [""])[:2]
    tudo = ip + fp
    zeros = len(tudo) - len(tudo.lstrip("0"))
    n = len(ip) - zeros + int(exp)          # valor = 0.d1d2...dk × 10^n
    d = tudo.lstrip("0").rstrip("0"); k = len(d)
    if k <= n <= 21:
        s = d + "0" * (n - k)
    elif 0 < n <= 21:
        s = d[:n] + "." + d[n:]
    elif -6 < n <= 0:
        s = "0." + "0" * (-n) + d
    else:
        e = n - 1
        s = d[0] + ("." + d[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if neg else "") + s


def serializar(v):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return numero_texto(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=True)
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(serializar(x) for x in v) + "]"
    if isinstance(v, dict):
        for k in v:
            if not isinstance(k, str):
                raise erro("TIPO_INVALIDO", "chave de objeto deve ser texto", {"chave": repr(k)})
        return "{" + ",".join(json.dumps(k, ensure_ascii=True) + ":" + serializar(v[k]) for k in sorted(v)) + "}"
    raise erro("TIPO_INVALIDO", "valor não serializável", {"tipo": type(v).__name__})


def _recusar_constante(c):
    # JSON estrito, igual ao analisador ES3: NaN/Infinity não são JSON válido
    raise erro("JSON_INVALIDO", "constante não permitida: %s" % c)


FAIXA = (1e-300, 1e300)   # igual ao ES3: o ExtendScript zera números perto de 1e-308 (medido no PS 22.5)


def _na_faixa(x, txt):
    if x != 0 and not (FAIXA[0] <= abs(x) <= FAIXA[1]):
        raise erro("JSON_INVALIDO", "número fora da faixa suportada (1e-300 a 1e300): %s" % txt[:40])
    return x


def _ler_real(txt):
    return _na_faixa(float(txt), txt)


def _ler_inteiro(txt):
    # inteiros acima de 2^53 não existem no ES3 (viram o double mais próximo); aqui também, para paridade
    v = int(txt)
    return _na_faixa(v if abs(v) <= 2 ** 53 else float(v), txt)


def _objeto(pares):
    # P1.3.2a: chave repetida é ambígua (cada leitor poderia ficar com uma) e '__proto__' muda o protótipo em
    # motores ES3 que o suportam. Os dois leitores recusam, com o mesmo código.
    o = {}
    for k, x in pares:
        if k == "__proto__":
            raise erro("JSON_INVALIDO", "chave '__proto__' não permitida", {"chave": k})
        if k in o:
            raise erro("JSON_INVALIDO", "chave repetida: %s" % k[:40], {"chave": k})
        o[k] = x
    return o


def analisar(texto):
    if not isinstance(texto, str):
        raise erro("TIPO_INVALIDO", "JSON deve ser texto")
    if texto.startswith("\ufeff"):
        texto = texto[1:]
    try:
        return json.loads(texto, parse_constant=_recusar_constante, parse_float=_ler_real, parse_int=_ler_inteiro,
                          object_pairs_hook=_objeto)
    except json.JSONDecodeError as e:
        raise erro("JSON_INVALIDO", e.msg, {"posicao": e.pos, "linha": e.lineno, "coluna": e.colno})
