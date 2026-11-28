r"""Produção da campanha 'Improviso custa caro' (P1.3.9) pelo motor comum — nenhum código próprio de campanha.

  py -X utf8 projetos\_demonstracoes\2026-11-28-p1310-recursos\produzir.py revisao [anterior.incremental.json]
  py -X utf8 projetos\_demonstracoes\2026-11-28-p1310-recursos\produzir.py final

revisão → compositor.modos.produzir_revisao (incremental, cache em cache-slides\, nome '-revisao');
final   → compositor.modos.produzir_final (montagem completa, sem cache, manifesto de produção).
Cada execução grava numa pasta NOVA psd\<carimbo>-<modo>\ (nada é sobrescrito)."""
import datetime, json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..", ".."))
for p in (os.path.join(RAIZ, "sistema", "composicoes", "python"), os.path.join(RAIZ, "sistema", "nucleo", "python"),
          os.path.join(RAIZ, "sistema", "executar", "python"), os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "python")):
    if p not in sys.path:
        sys.path.insert(0, p)
from compositor import modos as MO  # noqa: E402

REL = os.path.relpath(AQUI, RAIZ).replace("\\", "/")


def main(modo, anterior=None):
    with open(os.path.join(AQUI, "briefing.json"), encoding="utf-8") as f:
        b = json.load(f)
    carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    b["saida"] = {"pasta": "%s/psd/%s-%s" % (REL, carimbo, modo), "nome": b["saida"]["nome"]}
    t = time.perf_counter()
    if modo == "revisao":
        r = MO.produzir_revisao(b, os.path.join(AQUI, "cache-slides"), "demo-p1310", [os.path.join(AQUI, "estilos")], carimbo=carimbo, anterior=anterior)
        out = {"classificacao": r["classificacao"], "pecas": [{k: p.get(k) for k in ("status", "erro", "detalhe", "incremental", "reutilizados", "reconstruidos", "qualidade_documento")} for p in r["pecas"]]}
    else:
        r = MO.produzir_final(b, [os.path.join(AQUI, "estilos")], carimbo=carimbo)
        out = {"classificacao": r["classificacao"], "verificacoes": [p.get("verificacoes") for p in r["pecas"]], "alertas_de_qualidade": r.get("alertas_de_qualidade")}
    out.update(pasta=b["saida"]["pasta"], segundos=round(time.perf_counter() - t, 1))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
