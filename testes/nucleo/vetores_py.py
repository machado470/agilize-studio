"""Executa os vetores compartilhados (testes\\nucleo\\vetores\\*.json) com o núcleo Python.
Mesmo formato de saída do executor ES3 (testes\\nucleo\\es3\\executor.js), para comparar as duas."""
import glob, json, math, os, sys

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo", "python"))
from nucleo import (erros, validacao, jsonc, cores, geometria, grade, alinhamento,  # noqa: E402
                    tipografia, tokens, elementos, log, config)

MODULOS = {"erros": erros, "validacao": validacao, "json": jsonc, "cores": cores, "geometria": geometria,
           "grade": grade, "alinhamento": alinhamento, "tipografia": tipografia, "tokens": tokens,
           "elementos": elementos, "log": log, "config": config}


def carregar_vetores():
    out = []
    for p in sorted(glob.glob(os.path.join(RAIZ, "testes", "nucleo", "vetores", "*.json"))):
        with open(p, encoding="utf-8") as f:
            out.extend(jsonc.analisar(f.read())["vetores"])   # mesmo leitor do núcleo (o ES3 também usa o seu)
    return out


def _ler(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8-sig") as f:
        return jsonc.analisar(f.read())


def preparar(x):
    if isinstance(x, list):
        return [preparar(i) for i in x]
    if isinstance(x, dict):
        if list(x) == ["$arquivo"]:
            return _ler(x["$arquivo"])
        if list(x) == ["$resolvedor"]:
            return tokens.criar_resolvedor(_ler(x["$resolvedor"]["arquivo"]), x["$resolvedor"]["opcoes"])
        if list(x) == ["$double"]:
            sg, hi, lo, e = x["$double"]
            return sg * math.ldexp(hi * 2 ** 26 + lo, e)
        if list(x) == ["$erro"]:
            return erros.NucleoErro(*x["$erro"])
        return {k: preparar(v) for k, v in x.items()}
    return x


def executar(vetores):
    res = []
    for v in vetores:
        mod, nome = v["f"].split(".")
        try:
            r = getattr(MODULOS[mod], nome)(*preparar(v["a"]))
            if "m" in v:
                obj, r = r, []
                for metodo, args in v["m"]:
                    try:
                        r.append({"r": getattr(obj, metodo)(*preparar(args))})
                    except Exception as e:  # noqa: BLE001
                        r.append({"erro": erros.normalizar(e)["codigo"]})
            res.append({"id": v["id"], "r": r})
        except Exception as e:  # noqa: BLE001
            res.append({"id": v["id"], "erro": erros.normalizar(e)["codigo"]})
    return res


def igual(a, b, eps=1e-9):
    """compara resultados; números com tolerância relativa (Python e ES3 podem diferir no último bit do pow)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= eps * max(1.0, abs(a), abs(b))
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(igual(x, y, eps) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(igual(a[k], b[k], eps) for k in a)
    return a == b


def conferir(vetores, resultados):
    """lista de divergências entre o esperado nos vetores e os resultados (vazia = tudo certo)."""
    por_id = {r["id"]: r for r in resultados}; falhas = []
    for v in vetores:
        r = por_id.get(v["id"])
        if r is None:
            falhas.append((v["id"], "sem resultado")); continue
        if "erro" in v:
            if r.get("erro") != v["erro"]:
                falhas.append((v["id"], "esperado erro %s, veio %s" % (v["erro"], r)))
        elif "erro" in r:
            falhas.append((v["id"], "erro inesperado %s" % r["erro"]))
        elif v["r"] != "PARIDADE" and not igual(v["r"], r["r"], 0 if v.get("exato") else 1e-9):
            falhas.append((v["id"], "esperado %s, veio %s" % (json.dumps(v["r"], ensure_ascii=False)[:300], json.dumps(r["r"], ensure_ascii=False)[:300])))
    return falhas


if __name__ == "__main__":
    vs = carregar_vetores(); rs = executar(vs); fs = conferir(vs, rs)
    for i, m in fs:
        print("FALHA", i, m)
    print("%d vetores, %d falha(s)" % (len(vs), len(fs)))
    sys.exit(1 if fs else 0)
