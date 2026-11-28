"""P-047 · validação do PROTÓTIPO com dados REAIS lidos (somente leitura) do repositório, num armazém TEMPORÁRIO.
Nunca toca em Backups\\AGILIZE. Mede deduplicação, tempos, verificação, restauração e cópia externa."""
import json, os, shutil, stat, sys, tempfile, time
RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "backup"))
import armazem as AR

t0 = time.time()
T = tempfile.mkdtemp(prefix="armreal_")
fontes = {"studio/marcas": os.path.join(RAIZ, "marcas"),
          "studio/testes/regressao/referencias": os.path.join(RAIZ, "testes", "regressao", "referencias"),
          "studio/projetos": os.path.join(RAIZ, "projetos"),
          "studio/.execucoes/_travas": os.path.join(RAIZ, ".execucoes", "_travas")}
EXCLUIR = r"/cache-slides/|/__pycache__/"
FIXADOS = r"^studio/\.execucoes/_travas/abandonadas/"
a = AR.Armazem(os.path.join(T, "armazem"))
res = {}
t = time.time(); r1 = a.criar_backup("b1", fontes, excluir=EXCLUIR, fixados=FIXADOS); res["b1"] = dict(r1, segundos=round(time.time() - t, 1))
t = time.time(); r2 = a.criar_backup("b2", fontes, excluir=EXCLUIR, fixados=FIXADOS); res["b2_sem_mudanca"] = dict(r2, segundos=round(time.time() - t, 1))
t = time.time(); res["verificar_problemas"] = len(a.verificar()); res["verificar_s"] = round(time.time() - t, 1)
obj_bytes = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(os.path.join(a.raiz, "objetos")) for f in fs)
res["armazem_objetos_MB"] = round(obj_bytes / 1e6, 1)
res["dois_backups_completos_MB_sem_dedup"] = round((r1["bytes"] + r2["bytes"]) / 1e6, 1)
t = time.time(); n = a.restaurar("b1", os.path.join(T, "rest")); res["restaurar"] = {"arquivos": n, "segundos": round(time.time() - t, 1)}
# a restauração confere byte a byte com a origem (o que a política inclui)
dif = 0
for it in a.manifesto("b1")["arquivos"]:
    pre, _, resto = it["caminho"].partition("/")
    for k, v in fontes.items():
        if it["caminho"].startswith(k + "/"):
            orig = os.path.join(v, *it["caminho"][len(k) + 1:].split("/"))
            if AR.sha_arquivo(orig) != it["sha256"]:
                dif += 1
res["restauracao_difere_da_origem"] = dif
psd = [i for i in a.manifesto("b1")["arquivos"] if i["caminho"].endswith(".psd")]
res["psds"] = {"arquivos": len(psd), "conteudos_unicos": len({i["sha256"] for i in psd}),
               "MB_total": round(sum(i["bytes"] for i in psd) / 1e6, 1), "MB_unicos": round(sum({i["sha256"]: i["bytes"] for i in psd}.values()) / 1e6, 1)}
res["evidencias_fixadas"] = sum(1 for i in a.manifesto("b1")["arquivos"] if i["fixado"])
t = time.time(); a.exportar(os.path.join(T, "externo")); res["exportar_s"] = round(time.time() - t, 1)
b = AR.Armazem(os.path.join(T, "externo")); res["externo_verificar_problemas"] = len(b.verificar(arvore=False))
res["total_s"] = round(time.time() - t0, 1)
print(json.dumps(res, ensure_ascii=False, indent=1))
def libera(f, p, _):
    os.chmod(p, stat.S_IWRITE); f(p)
shutil.rmtree(AR._longo(T), onerror=libera)                 # dados TEMPORÁRIOS do protótipo (cópias), nunca backups reais
