r"""Linha de comando do adaptador Photoshop (P1.3.3).

Uso (na raiz AGILIZE):
  py sistema\adaptadores\photoshop\python\executar_trabalho.py <trabalho.json> --so-validar   → só a validação obrigatória
  py sistema\adaptadores\photoshop\python\executar_trabalho.py <trabalho.json>                → valida e executa no Photoshop
Saída 0 = ok · 1 = recusado ou falhou (nenhum arquivo final é declarado)."""
import datetime, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.normpath(os.path.join(AQUI, "..", "..", "..", "nucleo", "python")))
from nucleo import config, erros  # noqa: E402
from adaptador_photoshop import validar as VAL, executar as EXE  # noqa: E402


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print(__doc__); return 2
    try:
        dados = config.ler_json(argv[0])
        if "--so-validar" in argv:
            _, rel = VAL.validar(dados, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
            print(json.dumps(rel, ensure_ascii=False, indent=1)); return 0
        m, _ = EXE.executar(dados)
        print(json.dumps({k: m[k] for k in ("status", "execucao", "arquivos_finais", "parciais")}, ensure_ascii=False, indent=1))
        return 0 if m["status"] == "ok" else 1
    except erros.NucleoErro as e:
        print(json.dumps(e.como_dict(), ensure_ascii=False, indent=1)); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
