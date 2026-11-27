"""Produção de uma ENTREGA: um briefing em um ou mais formatos → peças pelo adaptador Photoshop + registro da entrega.

Classificação (nunca confundir):
  · 'saida_tecnica_concluida' — TODAS as peças passaram pelo adaptador com status 'ok' (arquivos finais conferidos);
  · 'incompleta'              — qualquer peça falhou, inclusive na gravação: a entrega INTEIRA não vale, mesmo que
                                outras peças tenham arquivos;
  · 'aprovada_para_publicacao' é SEMPRE false aqui. Aprovação é decisão do dono, registrada fora do motor
    (PENDENCIAS/historico do projeto); o motor nunca aprova nem exporta para publicação.
Tudo é compilado ANTES de chamar o Photoshop: um estilo ou conteúdo inválido não produz nenhuma peça.
O registro '<nome>.entrega.json' é gravado por último, de forma atômica e sem sobrescrever."""
import datetime, json, os, sys
from . import carregar as C
from . import compilar as K
from . import texturas as TX
from nucleo.erros import erro, NucleoErro


def _executor(briefing):
    """P1.3.6: cada peça passa pelo EXECUTOR central (trava do programa, limites de tempo, verificação, registro e
    isolamento de incompletos). Importado só na produção (compilar não precisa do Photoshop)."""
    caminho = os.path.join(C.RAIZ, "sistema", "executar", "python")
    if caminho not in sys.path:
        sys.path.insert(0, caminho)
    from executor import executor as EX

    def executar(trabalho, carimbo):
        r = EX.executar(trabalho, "photoshop", {"marca": briefing.get("marca"), "projeto": briefing["saida"]["pasta"], "estilo": briefing.get("estilo"),
                                                "briefing": briefing.get("id"), "formato": trabalho.get("id")}, carimbo)
        return EX.como_manifesto(r)
    return executar


def produzir(briefing, pastas_estilos=None, carimbo=None, executar=None, modo=None):
    """'modo' (P1.3.8, compositor.modos): campos do modo de produção gravados na entrega (nenhum modo aprova)."""
    C.validar(briefing, "briefing.v1")
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    pasta = os.path.join(C.RAIZ, briefing["saida"]["pasta"])
    registro = os.path.join(pasta, briefing["saida"]["nome"] + ".entrega.json")
    if os.path.exists(registro):
        raise erro("VALOR_INVALIDO", "a entrega já existe (sobrescrita proibida)", {"arquivo": registro, "motivo": "sobrescrita"})
    compilados = [(f,) + K.compilar(briefing, f, pastas_estilos) for f in briefing["formatos"]]   # 1º tudo valida
    # P1.3.5: texturas determinísticas que o estilo pede (grão): geradas se faltarem, conferidas se já existirem
    for _, _, rel in compilados:
        for tx in rel.get("texturas", []):
            caminho, _sha = TX.garantir_grao(os.path.join(C.RAIZ, os.path.dirname(tx["arquivo"])), tx["largura"], tx["altura"], tx["semente"], tx["desvio"])
            if os.path.normcase(caminho) != os.path.normcase(os.path.join(C.RAIZ, tx["arquivo"])):
                raise erro("VALOR_INVALIDO", "textura gerada em lugar inesperado", {"esperado": tx["arquivo"], "gerado": caminho})
    executar = executar or _executor(briefing)
    pecas = []
    for formato, trabalho, rel in compilados:
        try:
            man, res = executar(trabalho, carimbo)
            pecas.append({"formato": formato, "status": man["status"], "execucao": man["execucao"], "execucao_executor": man.get("execucao_executor"),
                          "arquivos_finais": man["arquivos_finais"], "erro": None if man["status"] == "ok" else (res.get("erro") or {}).get("codigo"),
                          "avisos": rel["avisos"], "variantes": rel["variantes"], "assinatura_trabalho": rel["assinatura_trabalho"]})
        except Exception as e:  # noqa: BLE001 — uma peça que falha não derruba o registro; a entrega fica 'incompleta'
            pecas.append({"formato": formato, "status": "falha", "execucao": None, "arquivos_finais": {},
                          "erro": e.codigo if isinstance(e, NucleoErro) else type(e).__name__, "avisos": rel["avisos"], "variantes": rel["variantes"],
                          "assinatura_trabalho": rel["assinatura_trabalho"]})
    completa = all(p["status"] == "ok" and p["arquivos_finais"] for p in pecas)
    entrega = {"esquema": "agilize-studio/entrega@1", "briefing": briefing["id"], "estilo": briefing["estilo"], "carimbo": carimbo,
               "classificacao": "saida_tecnica_concluida" if completa else "incompleta",
               "valida_como_saida_tecnica": completa, "aprovada_para_publicacao": False,
               "aprovacao": {"status": "pendente", "regra": "aprovação visual é do dono; o motor nunca aprova nem publica"},
               "pecas": pecas}
    if modo:
        entrega.update(modo)
        entrega["aprovada_para_publicacao"] = False
    os.makedirs(pasta, exist_ok=True)
    tmp = registro + ".parcial"
    with open(tmp, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entrega, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    if os.path.exists(registro):
        raise erro("VALOR_INVALIDO", "a entrega apareceu durante a produção", {"arquivo": registro, "motivo": "sobrescrita"})
    os.replace(tmp, registro)
    return entrega
