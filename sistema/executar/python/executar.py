r"""Linha de comando do executor (P1.3.6). Na raiz AGILIZE:

  py sistema\executar\python\executar.py executar <trabalho.json> [--programa photoshop] [--tempo-max S] [--projeto X --marca Y --estilo Z]
  py sistema\executar\python\executar.py cancelar <id_execucao>          pede o cancelamento cooperativo
  py sistema\executar\python\executar.py estado <id_execucao>            estado atual + últimos eventos
  py sistema\executar\python\executar.py listar [n]                      últimas execuções
  py sistema\executar\python\executar.py sondar [programa]               o programa está aberto e respondendo? (só leitura)
  py sistema\executar\python\executar.py recuperar                       marca como interrompidas as execuções órfãs
  py sistema\executar\python\executar.py liberar <programa> --motivo "..."  (pessoa) libera uma trava presa em intervenção humana
  py sistema\executar\python\executar.py exclusivo [--motivo M] [--tempo-max S] -- <comando...>
                                                                        (P1.3.7) roda um comando manual que usa o Photoshop
                                                                        (ex.: extrair_referencia.ps1) sob a trava do executor

Saída 0 = concluído tecnicamente (ou comando ok) · 1 = falhou/recusado · 2 = uso · 3 = cancelado/interrompido.
Concluído tecnicamente NÃO é aprovação visual nem autorização de publicação."""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from executor import configuracao as CF, estados as E, executor as EX, programas as PG, registro as RG, trava as TR  # noqa: E402
from nucleo import config  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402


def _opt(argv, nome, padrao=None):
    return argv[argv.index(nome) + 1] if nome in argv and argv.index(nome) + 1 < len(argv) else padrao


def _p(o):
    print(json.dumps(o, ensure_ascii=False, indent=1))


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print(__doc__); return 2
    cmd, resto = argv[0], argv[1:]
    try:
        if cmd == "executar" and resto:
            trabalho = config.ler_json(resto[0])
            ajustes = {"tempo_max_s": float(_opt(resto, "--tempo-max"))} if _opt(resto, "--tempo-max") else None
            ctx = {k: _opt(resto, "--" + k) for k in ("projeto", "marca", "estilo") if _opt(resto, "--" + k)}
            r = EX.executar(trabalho, _opt(resto, "--programa", "photoshop"), ctx, ajustes=ajustes)
            _p({k: r[k] for k in ("execucao", "estado", "valida_como_saida_tecnica", "motivo_falha", "motivo_interrupcao",
                                  "intervencao_humana", "arquivos_produzidos", "isolados", "duracao_s", "aprovacao_visual", "publicacao")})
            return 0 if r["estado"] == E.CONCLUIDO else (3 if r["estado"] in (E.CANCELADO, E.INTERROMPIDO) else 1)
        if cmd == "cancelar" and resto:
            _p({"pedido": EX.pedir_cancelamento(resto[0])}); return 0
        if cmd == "estado" and resto:
            d = os.path.join(EX.pasta_execucoes(), resto[0])
            _p({"estado": RG.ler(os.path.join(d, "estado.json")), "ultimos_eventos": RG.eventos(d)[-8:],
                "registro_final": os.path.exists(os.path.join(d, "registro.json"))}); return 0
        if cmd == "listar":
            n = int(resto[0]) if resto else 10
            base = EX.pasta_execucoes()
            ids = sorted([x for x in os.listdir(base) if EX._ID.match(x)])[-n:] if os.path.isdir(base) else []
            _p([{"execucao": i, "estado": (RG.ler(os.path.join(base, i, "estado.json")) or {}).get("estado")} for i in ids]); return 0
        if cmd == "sondar":
            _p(PG.obter(resto[0] if resto else "photoshop").sondar(CF.carregar())); return 0
        if cmd == "recuperar":
            _p(EX.recuperar_orfas("manual")); return 0
        if cmd == "exclusivo" and "--" in resto and resto.index("--") + 1 < len(resto):
            from executor import exclusao
            r = exclusao.rodar(resto[resto.index("--") + 1:], _opt(resto[:resto.index("--")], "--motivo", "comando_manual"),
                               float(_opt(resto[:resto.index("--")], "--tempo-max", "1800")))
            sys.stdout.flush(); sys.stdout.buffer.write(r.stdout or b""); sys.stdout.buffer.write(r.stderr or b"")
            return r.returncode
        if cmd == "liberar" and resto and _opt(resto, "--motivo"):
            _p({"trava_movida_para": TR.liberar_manual(EX.dir_travas(), resto[0], _opt(resto, "--motivo"))}); return 0
        print(__doc__); return 2
    except NucleoErro as e:
        _p(e.como_dict()); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
