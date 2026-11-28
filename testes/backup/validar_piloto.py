r"""P-047 · validação da RESTAURAÇÃO INTEGRAL do piloto (somente leitura das origens e da pasta restaurada).

  py -X utf8 testes\backup\validar_piloto.py <pasta restaurada> <nome do backup>

Confere: histórico Git completo (fsck, commits, HEAD), cada arquivo do manifesto igual à origem viva, PSDs protegidos,
referências de regressão contra os próprios manifestos, ativos originais, evidências fixadas e o que ficou de fora."""
import hashlib, json, os, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "backup"))
import armazem as AR  # noqa: E402
import backup_v3_piloto as BP  # noqa: E402


def git(repo, *a):
    return subprocess.run(["git", "-C", repo] + list(a), capture_output=True, text=True, encoding="utf-8")


def main(rest, nome):
    a = AR.Armazem(BP.ARMAZEM)
    man = a.manifesto(nome)
    r = {"backup": nome, "arquivos": len(man["arquivos"])}
    origem = {k: (v["pasta"] if isinstance(v, dict) else v) for k, v in BP.FONTES.items()}
    # 1. cada arquivo restaurado = manifesto = origem viva
    dif_rest, dif_orig = [], []
    for it in man["arquivos"]:
        p = AR._longo(os.path.join(rest, *it["caminho"].split("/")))
        if AR.sha_arquivo(p) != it["sha256"]:
            dif_rest.append(it["caminho"])
        pre = next(k for k in origem if it["caminho"].startswith(k + "/"))
        o = AR._longo(os.path.join(origem[pre], *it["caminho"][len(pre) + 1:].split("/")))
        if not os.path.isfile(o) or AR.sha_arquivo(o) != it["sha256"]:
            dif_orig.append(it["caminho"])
    r["restaurado_difere_do_manifesto"] = dif_rest
    r["origem_mudou_desde_o_backup"] = dif_orig[:20]
    cats = {}
    for it in man["arquivos"]:
        cats[it["categoria"]] = cats.get(it["categoria"], 0) + it["bytes"]
    r["MB_por_categoria"] = {k: round(v / 1e6, 1) for k, v in sorted(cats.items())}
    r["evidencias_fixadas"] = sum(1 for it in man["arquivos"] if it["fixado"])
    # 2. Git: histórico completo
    repo_r, repo_o = os.path.join(rest, "studio", "AGILIZE"), origem["studio/AGILIZE"]
    fsck = git(repo_r, "fsck", "--full")
    r["git"] = {"fsck_ok": fsck.returncode == 0, "fsck_saida": [l for l in (fsck.stdout + fsck.stderr).splitlines() if l and not l.startswith("dangling")][:5],
                "commits_restaurado": int(git(repo_r, "rev-list", "--count", "--all").stdout.strip() or 0),
                "commits_origem": int(git(repo_o, "rev-list", "--count", "--all").stdout.strip() or 0),
                "head_restaurado": git(repo_r, "rev-parse", "HEAD").stdout.strip()[:7],
                "head_origem": git(repo_o, "rev-parse", "HEAD").stdout.strip()[:7],
                "log_igual": git(repo_r, "log", "--all", "--format=%H").stdout == git(repo_o, "log", "--all", "--format=%H").stdout,
                "status_restaurado": git(repo_r, "status", "--porcelain").stdout.splitlines(),
                "status_origem": git(repo_o, "status", "--porcelain").stdout.splitlines()}
    r["git"]["status_igual"] = r["git"]["status_restaurado"] == r["git"]["status_origem"]
    # 3. PSDs protegidos
    with open(os.path.join(RAIZ, "testes", "psd-protegidos.json"), encoding="utf-8") as f:
        prot = json.load(f)["arquivos"]
    ok_psd = {}
    for rel, sha in prot.items():
        if rel.startswith("~/Documents/Carrosséis/AGILIZE/"):
            p = os.path.join(rest, "trabalho", "AGILIZE", *rel[len("~/Documents/Carrosséis/AGILIZE/"):].split("/"))
        else:
            p = os.path.join(rest, "studio", "AGILIZE", *rel.split("/"))
        ok_psd[rel.split("/")[-1]] = os.path.isfile(p) and AR.sha_arquivo(p) == sha
    r["psd_protegidos"] = ok_psd
    # 4. referências de regressão contra os próprios manifestos
    refs = os.path.join(rest, "studio", "AGILIZE", "testes", "regressao", "referencias")
    conf, falhas = 0, []
    for raiz, _, fs in os.walk(refs):
        if "manifesto.json" in fs:
            with open(os.path.join(raiz, "manifesto.json"), encoding="utf-8-sig") as f:
                m = json.load(f)
            for item in m.get("arquivos", []):
                p = os.path.join(raiz, item["arquivo"])
                conf += 1
                if not os.path.isfile(p):
                    falhas.append(os.path.relpath(p, refs) + " (ausente)"); continue
                with open(p, "rb") as fo:
                    if hashlib.sha256(fo.read()).hexdigest() != item["sha256"]:
                        falhas.append(os.path.relpath(p, refs))
    r["referencias_regressao"] = {"arquivos_conferidos_pelo_manifesto": conf, "falhas": falhas,
                                  "png": sum(1 for _, _, fs in os.walk(refs) for f in fs if f.endswith(".png"))}
    # 5. ativos originais
    ativos = [it for it in man["arquivos"] if it["categoria"] == "D"]
    r["ativos_originais"] = {"arquivos": len(ativos), "MB": round(sum(i["bytes"] for i in ativos) / 1e6, 1),
                             "todos_iguais_a_origem": not any(i["caminho"] in dif_orig for i in ativos)}
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
