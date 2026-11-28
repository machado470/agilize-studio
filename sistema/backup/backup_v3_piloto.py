r"""P-047 · ferramenta PILOTO de backup deduplicado (v3). NÃO substitui a v2 (Backups\AGILIZE\_ferramentas).

  py -X utf8 sistema\backup\backup_v3_piloto.py criar
  py -X utf8 sistema\backup\backup_v3_piloto.py verificar
  py -X utf8 sistema\backup\backup_v3_piloto.py restaurar <nome> <pasta NOVA>
  py -X utf8 sistema\backup\backup_v3_piloto.py exportar <pasta NOVA>      (cópia autocontida; no mesmo disco NÃO é externa)

Armazém do piloto: %USERPROFILE%\Backups\AGILIZE_piloto_v3 (separado de Backups\AGILIZE; nada lá é lido além do que
esta ferramenta gravou). Mesmas origens e filtros da v2. Categoria H (reproduzível) fica de fora; evidências de
execução e incidentes ficam (fixadas)."""
import datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armazem as AR  # noqa: E402

U = os.path.expanduser("~")
ARMAZEM = os.path.join(U, "Backups", "AGILIZE_piloto_v3")
PROIBIDOS_V2 = os.path.join(U, "Backups", "AGILIZE")
FONTES = {
    "studio/AGILIZE": os.path.join(U, "AGILIZE"),
    "trabalho/AGILIZE": os.path.join(U, "Documents", "Carrosséis", "AGILIZE"),
    "skills/carrossel-photoshop": os.path.join(U, ".claude", "skills", "carrossel-photoshop"),
    "skills/agilize-producao": os.path.join(U, ".claude", "skills", "agilize-producao"),
    "fontes": {"pasta": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"), "so_topo": True,
               "filtro": lambda n: n.startswith(("SpaceGrotesk-", "Inter-", "BarlowCondensed-"))},
    "memoria": {"pasta": os.path.join(U, ".claude", "projects", "C--Users-william-machado-Desktop-carrossel-photoshop", "memory"),
                "so_topo": True, "filtro": lambda n: n.startswith("agilize-") or n == "MEMORY.md"},
}
# H — reproduzíveis (regenerados pelos testes e pelo motor)
EXCLUIR = (r"^studio/AGILIZE/testes/[^/]+/resultados/|/cache-slides/|^studio/AGILIZE/biblioteca/comum/raster/texturas/"
           r"|^studio/AGILIZE/\.execucoes/")
# G — evidências SEMPRE mantidas (mesmo dentro de pastas H)
FIXADOS = (r"^studio/AGILIZE/\.execucoes/(?:[^/]+/registro\.json$|baterias/[^/]+/resumo\.json$|_travas/|[^/]+/incompletos/)"
           # evidência ES3 do Photoshop: só se refaz COM o Photoshop (a restauração sem ele perderia a conferência)
           r"|^studio/AGILIZE/testes/nucleo/resultados/photoshop_")


def categoria(rel):
    if rel.startswith("studio/AGILIZE/.git/"):
        return "A"
    if rel.startswith("studio/AGILIZE/testes/regressao/referencias/"):
        return "E"
    if rel.startswith("studio/AGILIZE/marcas/") or rel.startswith("fontes/") or rel.startswith("trabalho/AGILIZE/marca."):
        return "B"
    if "/ativos/" in rel or rel.startswith("trabalho/AGILIZE/referencias/") or rel.startswith("studio/AGILIZE/biblioteca/"):
        return "D"
    if rel.startswith("studio/AGILIZE/projetos/") or rel.startswith("trabalho/AGILIZE/"):
        return "C"
    if rel.startswith("studio/AGILIZE/.execucoes/"):
        return "G"
    if rel.endswith(".md") or rel.startswith(("memoria/", "skills/")):
        return "F"
    return "A"


def fontes_existentes():
    out = {}
    for k, v in FONTES.items():
        pasta = v["pasta"] if isinstance(v, dict) else v
        if os.path.isdir(pasta):
            out[k] = v
        else:
            print("AVISO: origem ausente, ignorada: %s" % pasta)
    return out


def main(argv):
    if not argv:
        print(__doc__); return 2
    a = AR.Armazem(ARMAZEM)
    if argv[0] == "criar":
        nome = "piloto_" + datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        r = a.criar_backup(nome, fontes_existentes(), categoria=categoria, excluir=EXCLUIR, fixados=FIXADOS)
        print(json.dumps(r, ensure_ascii=False, indent=1)); return 0
    if argv[0] == "verificar":
        p = a.verificar(); print(json.dumps({"problemas": p[:50], "total": len(p)}, ensure_ascii=False, indent=1)); return 1 if p else 0
    if argv[0] == "restaurar":
        proib = [v["pasta"] if isinstance(v, dict) else v for v in FONTES.values()] + [PROIBIDOS_V2]
        n = a.restaurar(argv[1], argv[2], proibidos=proib); print("restaurados %d arquivos em %s" % (n, argv[2])); return 0
    if argv[0] == "exportar":
        if AR._dentro(argv[1], PROIBIDOS_V2) or AR._dentro(argv[1], ARMAZEM):
            print("destino proibido"); return 2
        n = a.exportar(argv[1]); print("exportados %d objetos para %s (mesmo disco = teste, NÃO backup externo)" % (n, argv[1])); return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
