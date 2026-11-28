r"""Bateria de testes do AGILIZE STUDIO por nível (P1.3.8) — menos tempo e menos contexto, sem afrouxar critério.

  py -X utf8 testes\bateria.py rapida   [arquivos...]   só as suítes AFETADAS, SEM Photoshop (AGILIZE_SEM_PHOTOSHOP=1)
  py -X utf8 testes\bateria.py afetadas [arquivos...]   as suítes AFETADAS, COM Photoshop (integração)
  py -X utf8 testes\bateria.py completa                 TODAS as suítes, com o repositório CONGELADO (marcos de aprovação)
  py -X utf8 testes\bateria.py suite <nome> [-k padrão]  uma suíte (ou alguns testes dela)
Sem arquivos, 'rapida' e 'afetadas' usam o que mudou em relação ao HEAD (git diff + arquivos novos).

Regras:
  · as suítes rodam UMA POR VEZ (as que usam o Photoshop respeitam a trava do executor);
  · o relatório na tela é RESUMIDO (uma linha por suíte); a saída completa de cada suíte, a lista do que mudou e as
    verificações ficam em .execucoes\baterias\<carimbo>\ (fora do Git) — o detalhe é consultado só quando preciso;
  · 'completa' é a ÚNICA válida para um commit: grava a assinatura do repositório antes e depois (qualquer mudança
    durante a bateria a INVALIDA), confere execuções órfãs e travas, PSDs protegidos, credenciais, binários grandes e
    espaços em fim de linha; nunca reaproveita resultado anterior;
  · 'rapida'/'afetadas' podem REAPROVEITAR uma suíte que passou antes com a MESMA assinatura de entrada (SHA-256 dos
    arquivos de que ela depende, inclusive ela mesma) — '--sem-reaproveitar' desliga. Um resultado reaproveitado é
    marcado como tal no relatório; nunca vale como bateria de commit.
O mapa 'suíte → arquivos de que depende' está em MAPA (abaixo); um arquivo fora do mapa seleciona TODAS as suítes
(conservador), exceto documentação (.md) e resultados fora do Git."""
import datetime, fnmatch, hashlib, json, os, subprocess, sys, time

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SUITES = {
    "nucleo": "testes/nucleo/test_nucleo.py",
    "identidade": "testes/identidade/test_identidade.py",
    "adaptador": "testes/adaptador_photoshop/test_adaptador.py",
    "composicao": "testes/composicao/test_composicao.py",
    "cena": "testes/composicao/test_cena.py",
    "regressao": "testes/regressao/test_regressao.py",
    "executor": "testes/executor/test_executor.py",
    "incremental": "testes/incremental/test_incremental.py",
    "producao": "testes/producao/test_producao.py",
    "recursos": "testes/recursos/test_recursos.py",
}
TODAS = list(SUITES)
# padrão de caminho (relativo à raiz, '/') → suítes afetadas. A ordem não importa: os conjuntos são somados.
MAPA = [
    ("sistema/nucleo/*", TODAS),
    ("sistema/adaptadores/photoshop/*", ["nucleo", "adaptador", "composicao", "cena", "executor", "incremental", "producao"]),
    ("sistema/composicoes/*", ["composicao", "cena", "incremental", "producao", "recursos"]),
    ("sistema/regressao/*", ["regressao", "adaptador", "incremental", "producao", "recursos"]),
    ("sistema/executar/*", ["executor", "adaptador", "composicao", "cena", "incremental", "producao"]),
    ("sistema/identidade/*", ["identidade", "composicao", "cena", "incremental", "producao"]),
    ("marcas/*", ["identidade", "composicao", "cena", "incremental", "producao"]),
    ("testes/nucleo/*", ["nucleo"]),
    ("testes/identidade/*", ["identidade", "composicao", "cena"]),
    ("testes/adaptador_photoshop/*", ["adaptador", "composicao", "cena", "executor", "incremental", "producao"]),
    ("testes/composicao/*", ["composicao", "cena", "incremental", "producao"]),
    ("testes/regressao/*", ["regressao"]),
    ("testes/executor/*", ["executor", "producao"]),
    ("testes/incremental/*", ["incremental", "producao", "recursos"]),
    ("testes/recursos/*", ["recursos"]),
    ("projetos/_demonstracoes/*", ["recursos"]),
    ("sistema/estilos/*", ["composicao", "cena", "incremental", "producao", "recursos"]),
    ("testes/producao/*", ["producao"]),
    ("testes/bateria.py", []), ("testes/psd-protegidos.json", []),
    (".gitignore", []), (".gitattributes", []),
]
IGNORAR = ("*.md",)


def _git(*args):
    return subprocess.run(["git"] + list(args), cwd=RAIZ, capture_output=True, text=True, encoding="utf-8").stdout


def mudados():
    out = set()
    for linha in _git("diff", "--name-only", "HEAD").splitlines() + _git("ls-files", "-o", "--exclude-standard").splitlines():
        if linha.strip():
            out.add(linha.strip().replace("\\", "/"))
    return sorted(out)


def selecionar(arquivos):
    """(suítes, explicação por arquivo). Arquivo fora do mapa → todas (conservador)."""
    sel, porque = set(), {}
    for a in arquivos:
        a = a.replace("\\", "/")
        if any(fnmatch.fnmatch(os.path.basename(a), p) for p in IGNORAR):
            porque[a] = "documentação: nenhuma suíte"; continue
        achou = [s for padrao, s in MAPA if fnmatch.fnmatch(a, padrao)]
        if not achou:
            sel.update(TODAS); porque[a] = "fora do mapa: TODAS (conservador)"; continue
        for s in achou:
            sel.update(s)
        porque[a] = sorted({x for s in achou for x in s}) or "nenhuma suíte"
    return [s for s in TODAS if s in sel], porque


def _dependencias(suite):
    """arquivos de que a suíte depende: os de todos os padrões do MAPA que a selecionam + o arquivo dela."""
    padroes = [p for p, s in MAPA if suite in s]
    arqs = set(_git("ls-files").splitlines()) | set(_git("ls-files", "-o", "--exclude-standard").splitlines())
    return sorted(a for a in arqs if a == SUITES[suite] or any(fnmatch.fnmatch(a, p) for p in padroes))


def assinatura_entrada(suite):
    h = hashlib.sha256()
    for a in _dependencias(suite):
        p = os.path.join(RAIZ, a)
        if os.path.isfile(p):
            h.update(a.encode("utf-8") + b"\0")
            with open(p, "rb") as f:
                h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def assinatura_repositorio():
    """mesma assinatura usada nas baterias manuais: diff do que é versionado + SHA-256 dos arquivos novos."""
    h = hashlib.sha256(_git("diff", "HEAD", "--binary").encode("utf-8"))
    for a in sorted(_git("ls-files", "-o", "--exclude-standard").splitlines()):
        with open(os.path.join(RAIZ, a), "rb") as f:
            h.update(a.encode("utf-8") + hashlib.sha256(f.read()).digest())
    return h.hexdigest() + ":" + _git("rev-parse", "HEAD").strip()


def _dir_baterias():
    return os.path.join(RAIZ, ".execucoes", "baterias")


def _ultimo_ok(suite, sem_ps, assinatura):
    d = _dir_baterias()
    if not os.path.isdir(d):
        return None
    for nome in sorted(os.listdir(d), reverse=True):
        p = os.path.join(d, nome, "resumo.json")
        try:
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        for s in r.get("suites", []):
            if (s["suite"] == suite and s["ok"] and not s.get("reaproveitado") and s["assinatura_entrada"] == assinatura
                    and s["sem_photoshop"] == sem_ps):
                return dict(s, de=nome)
    return None


def rodar_suite(suite, pasta, sem_ps, filtro=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if sem_ps:
        env["AGILIZE_SEM_PHOTOSHOP"] = "1"; env["AGILIZE_PHOTOSHOP"] = "0"
    cmd = [sys.executable, "-X", "utf8", SUITES[suite]] + (["-k", filtro] if filtro else [])
    t0 = time.time()
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, env=env)
    saida = (r.stdout + r.stderr).decode("utf-8", "replace")
    log = os.path.join(pasta, suite + ".log")
    with open(log, "w", encoding="utf-8", newline="\n") as f:
        f.write(saida)
    import re
    ran = re.findall(r"^Ran (\d+) tests?", saida, re.M)
    skip = re.findall(r"skipped=(\d+)", saida)
    falhas = re.findall(r"^(FAIL|ERROR): (\S+)", saida, re.M)
    return {"suite": suite, "ok": r.returncode == 0 and bool(ran), "testes": int(ran[-1]) if ran else 0, "pulados": int(skip[-1]) if skip else 0,
            "falhas": ["%s %s" % f for f in falhas], "segundos": round(time.time() - t0, 1), "log": os.path.relpath(log, RAIZ).replace("\\", "/"),
            "sem_photoshop": sem_ps, "filtro": filtro}


def verificacoes_de_commit():
    """o que a bateria de commit confere além dos testes (somente leitura)."""
    out = {}
    out["diff_check_ok"] = subprocess.run(["git", "diff", "--check", "HEAD"], cwd=RAIZ, capture_output=True).returncode == 0
    grandes = []
    for a in _git("ls-files", "-o", "--exclude-standard").splitlines() + _git("diff", "--name-only", "HEAD").splitlines():
        p = os.path.join(RAIZ, a)
        if os.path.isfile(p) and os.path.getsize(p) > 1_000_000:
            grandes.append(a)
    out["arquivos_maiores_que_1mb"] = grandes
    out["remotos_git"] = [l for l in _git("remote", "-v").splitlines() if l.strip()]
    out["hook_pre_push_bloqueia"] = "exit 1" in open(os.path.join(RAIZ, "sistema", "git-hooks", "pre-push"), encoding="utf-8").read()
    sys.path.insert(0, os.path.join(RAIZ, "sistema", "executar", "python"))
    sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo", "python"))
    ex = os.path.join(RAIZ, ".execucoes")
    travas = os.path.join(ex, "_travas")
    out["travas_ativas"] = sorted(n for n in os.listdir(travas) if n.endswith(".trava")) if os.path.isdir(travas) else []
    finais = {"concluido_tecnicamente", "interrompido", "falhou", "cancelado"}
    sem_final = []
    if os.path.isdir(ex):
        for d in sorted(os.listdir(ex)):
            p = os.path.join(ex, d, "registro.json")
            if d.startswith("_") or d == "baterias" or not os.path.isdir(os.path.join(ex, d)):
                continue
            try:
                with open(p, encoding="utf-8") as f:
                    e = json.load(f).get("estado")
            except (OSError, ValueError):
                e = "sem_registro"
            if e not in finais:
                sem_final.append([d, e])
    out["execucoes_sem_estado_final"] = sem_final
    prot = os.path.join(RAIZ, "testes", "psd-protegidos.json")
    with open(prot, encoding="utf-8") as f:
        lista = json.load(f)["arquivos"]
    alterados = []
    for rel, sha in lista.items():
        p = os.path.expanduser(rel) if rel.startswith("~") else os.path.join(RAIZ, rel)
        try:
            h = hashlib.sha256()
            with open(p, "rb") as fo:
                for b in iter(lambda: fo.read(1 << 20), b""):
                    h.update(b)
            if h.hexdigest() != sha:
                alterados.append([rel, "sha_diferente"])
        except OSError:
            alterados.append([rel, "ausente"])
    out["psd_protegidos"] = {"conferidos": len(lista), "alterados": alterados}
    out["possiveis_credenciais"] = credenciais()
    return out


def credenciais():
    """arquivos que o Git versionaria com algo parecido com credencial ou e-mail pessoal (o VALOR nunca é exibido)."""
    import re
    padroes = {"chave_openai": rb"sk-(?:proj-)?[A-Za-z0-9_-]{20,}", "chave_aws": rb"AKIA[0-9A-Z]{16}", "token_github": rb"gh[pousr]_[A-Za-z0-9]{30,}",
               "chave_privada": rb"-----BEGIN [A-Z ]*PRIVATE" + rb" KEY-----",
               "atribuicao_de_segredo": rb"(?i)(api[_-]?key|secret|senha|password)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]",
               "email_pessoal": rb"[A-Za-z0-9._%+-]+@(?:gmail|hotmail|outlook|yahoo)\.[a-z.]+"}
    achados = []
    for a in _git("ls-files", "--others", "--cached", "--exclude-standard").splitlines():
        p = os.path.join(RAIZ, a)
        if not a.strip() or not os.path.isfile(p) or a in ("testes/bateria.py", "sistema/git-hooks/pre-commit"):
            continue
        with open(p, "rb") as f:
            b = f.read()
        for nome, rx in padroes.items():
            if re.search(rx, b):
                achados.append([a, nome])
    return achados


def main(argv):
    if not argv or argv[0] not in ("rapida", "afetadas", "completa", "suite"):
        print(__doc__); return 2
    modo, resto = argv[0], argv[1:]
    reaproveitar = "--sem-reaproveitar" not in resto and modo in ("rapida", "afetadas")
    resto = [a for a in resto if a != "--sem-reaproveitar"]
    carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    pasta = os.path.join(_dir_baterias(), "%s-%s" % (carimbo, modo))
    os.makedirs(pasta)
    resumo = {"esquema": "agilize-studio/bateria@1", "modo": modo, "carimbo": carimbo, "head": _git("rev-parse", "HEAD").strip(),
              "valida_para_commit": False, "suites": []}
    filtro = None
    if modo == "suite":
        suites = [resto[0]]
        if "-k" in resto:
            filtro = resto[resto.index("-k") + 1]
    elif modo == "completa":
        suites = TODAS
    else:
        arqs = resto or mudados()
        suites, porque = selecionar(arqs)
        resumo["arquivos"] = porque
    sem_ps = modo == "rapida"
    if modo == "completa":
        resumo["assinatura_antes"] = assinatura_repositorio()
    for s in suites:
        ass = assinatura_entrada(s)
        ant = _ultimo_ok(s, sem_ps, ass) if reaproveitar and not filtro else None
        if ant:
            item = dict(ant, reaproveitado=True)
        else:
            item = rodar_suite(s, pasta, sem_ps, filtro)
            item["assinatura_entrada"] = ass
            item["reaproveitado"] = False
        resumo["suites"].append(item)
        marca = "reaproveitada de " + item.get("de", "") if item.get("reaproveitado") else "%ss" % item["segundos"]
        print("%-12s %s  %3d testes  %2d pulados  (%s)%s" % (s, "OK   " if item["ok"] else "FALHA", item["testes"], item["pulados"], marca,
                                                          ("  " + "; ".join(item["falhas"][:3])) if item["falhas"] else ""))
    if modo == "completa":
        resumo["assinatura_depois"] = assinatura_repositorio()
        resumo["repositorio_inalterado"] = resumo["assinatura_antes"] == resumo["assinatura_depois"]
        resumo["verificacoes"] = verificacoes_de_commit()
        v = resumo["verificacoes"]
        resumo["valida_para_commit"] = (resumo["repositorio_inalterado"] and all(s["ok"] for s in resumo["suites"]) and v["diff_check_ok"]
                                       and not v["arquivos_maiores_que_1mb"] and not v["remotos_git"] and v["hook_pre_push_bloqueia"]
                                       and not v["travas_ativas"] and not v["execucoes_sem_estado_final"]
                                       and not v["psd_protegidos"]["alterados"] and not v["possiveis_credenciais"])
        # P1.3.9: na completa (sempre COM Photoshop) nenhum teste pode ser pulado — um pulo esconde uma conferência
        # (ex.: evidência ES3 do Photoshop desatualizada depois de mudar tokens.json da marca).
        resumo["pulados"] = sum(s["pulados"] for s in resumo["suites"])
        resumo["valida_para_commit"] = resumo["valida_para_commit"] and resumo["pulados"] == 0
        print("repositório inalterado: %s · travas ativas: %d · execuções sem estado final: %d · PSDs protegidos alterados: %d/%d · "
              "credenciais: %d · diff-check: %s · pulados: %d · válida para commit: %s" % (
                  resumo["repositorio_inalterado"], len(v["travas_ativas"]), len(v["execucoes_sem_estado_final"]),
                  len(v["psd_protegidos"]["alterados"]), v["psd_protegidos"]["conferidos"], len(v["possiveis_credenciais"]),
                  v["diff_check_ok"], resumo["pulados"], resumo["valida_para_commit"]))
    total = sum(s["testes"] for s in resumo["suites"])
    print("total: %d testes em %d suíte(s) · detalhes em %s" % (total, len(resumo["suites"]), os.path.relpath(pasta, RAIZ)))
    with open(os.path.join(pasta, "resumo.json"), "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(resumo, ensure_ascii=False, indent=1) + "\n")
    return 0 if all(s["ok"] for s in resumo["suites"]) and (modo != "completa" or resumo["valida_para_commit"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
