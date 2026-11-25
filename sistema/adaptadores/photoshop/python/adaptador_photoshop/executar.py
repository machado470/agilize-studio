"""Executa um trabalho no Photoshop: valida (obrigatório) → grava o trabalho resolvido → chama o ES3 por COM
(executar_trabalho.ps1, sem dependências Python) → confere o que voltou → grava o manifesto.

Linha de comando: python/executar_trabalho.py (ao lado deste pacote).
Classificação: status 'ok' só se o Photoshop respondeu ok, cada arquivo final existe, nenhum '.parcial' ficou e os
documentos que já estavam abertos continuam abertos. Senão 'falha' — e nenhum arquivo é declarado final."""
import datetime, glob, hashlib, json, os, subprocess
from . import limites as LIM
from . import validar as VAL
from nucleo import config, jsonc, log, erros  # noqa: F401
from nucleo.erros import erro

PS1 = os.path.join(LIM.ADAPTADOR, "executar_trabalho.ps1")


def _sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _gravar_novo(p, texto):
    with open(p, "x", encoding="utf-8", newline="\n") as f:     # 'x': nunca sobrescreve
        f.write(texto)


def preparar(dados, carimbo=None):
    """valida e grava '<nome>.trabalho.json' (resolvido, JSON canônico). Devolve (caminho, hash, resolvido, relatorio)."""
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    resolvido, rel = VAL.validar(dados, carimbo)
    pasta = resolvido["saida"]["pasta"]
    os.makedirs(pasta, exist_ok=True)
    texto = jsonc.serializar(resolvido)
    caminho = os.path.join(pasta, resolvido["saida"]["nome"] + ".trabalho.json")
    _gravar_novo(caminho, texto)
    return caminho, log.hash_curto(texto), resolvido, rel


def chamar_photoshop(caminho, hash_):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1, "-Trabalho", caminho, "-Hash", hash_],
                       capture_output=True, timeout=1800)
    saida = r.stdout.decode("utf-8", "replace").strip()
    try:
        return json.loads(saida.splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False, "etapa": "com", "erro": {"codigo": "ERRO_EXTERNO", "mensagem": (saida + r.stderr.decode("utf-8", "replace"))[-600:], "contexto": {}}}


def executar(dados, carimbo=None, hash_forcado=None):
    """valida, executa e classifica. hash_forcado só existe para o teste de integridade (trabalho adulterado)."""
    caminho, h, resolvido, rel = preparar(dados, carimbo)
    res = chamar_photoshop(caminho, hash_forcado or h)
    base = os.path.join(resolvido["saida"]["pasta"], resolvido["saida"]["nome"])
    parciais = sorted(glob.glob(glob.escape(base) + ".*parcial*"))
    finais = [os.path.normpath(a) for a in res.get("arquivos", [])] if res.get("ok") else []
    ok = bool(res.get("ok")) and finais and all(os.path.isfile(a) for a in finais) and not parciais \
        and res.get("documentos_preexistentes_intactos") is True
    manifesto = {"esquema": "agilize-studio/manifesto-adaptador@1", "status": "ok" if ok else "falha", "execucao": rel["execucao"],
                 "trabalho": os.path.basename(caminho), "relatorio": rel, "photoshop": {k: v for k, v in res.items() if k != "inventario"},
                 "arquivos_finais": {os.path.basename(a): _sha(a) for a in finais} if ok else {},
                 "parciais": [os.path.basename(p) for p in parciais]}
    if res.get("inventario") is not None:
        _gravar_novo(base + ".inventario.json", jsonc.serializar(res["inventario"]))
    _gravar_novo(base + ".manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return manifesto, res

