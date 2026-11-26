r"""Monta a R4 reconstruída (P1.3.5) só com a arquitetura nova: briefing.json + estilo agilize-campanha-cobre + receitas
do projeto → compositor → adaptador Photoshop. Nenhum código do script antigo (previa_r4.jsx) é usado.

Uso (na raiz AGILIZE):  py projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\montar.py [--so-compilar]
Cada montagem vai para psd\<carimbo>\ (pasta nova; nada é sobrescrito). Saída técnica ≠ aprovação: a entrega registra
'aprovada_para_publicacao': false — a aprovação visual é do dono."""
import copy, datetime, json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "composicoes", "python"))
from compositor import compilar as K, produzir as PR  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    with open(os.path.join(AQUI, "briefing.json"), encoding="utf-8") as f:
        b = json.load(f)
    try:
        if "--so-compilar" in argv:
            t, rel = K.compilar(b, b["formatos"][0])
            print(json.dumps({k: rel[k] for k in ("estilo", "variantes", "operacoes", "avisos", "assinatura_trabalho")}, ensure_ascii=False, indent=1))
            return 0
        carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        b = copy.deepcopy(b)
        b["saida"]["pasta"] = b["saida"]["pasta"] + "/" + carimbo
        t0 = time.time()
        e = PR.produzir(b, None, carimbo)
        print(json.dumps({"pasta": b["saida"]["pasta"], "segundos": round(time.time() - t0, 1), "classificacao": e["classificacao"],
                          "aprovada_para_publicacao": e["aprovada_para_publicacao"],
                          "pecas": [{k: p[k] for k in ("formato", "status", "erro", "arquivos_finais")} for p in e["pecas"]]}, ensure_ascii=False, indent=1))
        return 0 if e["classificacao"] == "saida_tecnica_concluida" else 1
    except NucleoErro as e:
        print(json.dumps(e.como_dict(), ensure_ascii=False, indent=1)); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
