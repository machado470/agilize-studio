"""Validação OBRIGATÓRIA de uma RECOMPOSIÇÃO (P1.3.7): PSDs de slide já montados → um PSD panorâmico editável.

validar(dados, carimbo) → (resolvido, relatorio), como validar.validar, mas para o esquema
'agilize-studio/recomposicao-photoshop@1' (contrato em contratos/recomposicao-photoshop.v1.json):
  1. contrato fechado (campos desconhecidos recusados);
  2. limites operacionais do limites.json (lados, área, páginas, resolução, memória estimada);
  3. cada slide: caminho relativo dentro das raízes de ENTRADA, PSD existente, SHA-256 igual ao declarado
     (o slide que o compositor conferiu é o que o Photoshop abre), altura igual, deslocamento que leva a página ao
     lugar dela, prefixos de id válidos;
  4. saída dentro das raízes de SAÍDA, fora das pastas protegidas, sem nenhum '<nome>.*' existente.
Nada aqui toca o Photoshop."""
import copy, glob, hashlib, os, re
from . import limites as LIM
from . import validar as VAL
from nucleo import config, log, jsonc
from nucleo.erros import erro

CONTRATO = os.path.join(LIM.ADAPTADOR, "contratos", "recomposicao-photoshop.v1.json")
ESQUEMA = "agilize-studio/recomposicao-photoshop@1"
ESQUEMA_RESOLVIDO = "agilize-studio/recomposicao-photoshop-resolvido@1"


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def validar(dados, carimbo):
    L = LIM.carregar()
    original = copy.deepcopy(dados)
    T = copy.deepcopy(dados)
    config.validar(T, config.ler_json(CONTRATO))
    d, slides = T["documento"], T["slides"]
    prob = []
    paginas = d["paginas"]
    for k in ("largura", "altura"):
        if not L["lado_min_px"] <= d[k] <= L["lado_max_px"]:
            prob.append("documento.%s=%s fora de %s..%s px" % (k, d[k], L["lado_min_px"], L["lado_max_px"]))
    if d["largura"] * d["altura"] > L["area_max_px"]:
        prob.append("documento: área %d px acima de %d" % (d["largura"] * d["altura"], L["area_max_px"]))
    if paginas > L["paginas_max"]:
        prob.append("documento.paginas=%d acima de %d" % (paginas, L["paginas_max"]))
    if not L["resolucao_min"] <= d["resolucao"] <= L["resolucao_max"]:
        prob.append("documento.resolucao=%s fora de %s..%s" % (d["resolucao"], L["resolucao_min"], L["resolucao_max"]))
    if d["largura"] % paginas:
        prob.append("documento.largura não é múltiplo de paginas")
    pp = (T.get("previa") or {}).get("paginas")
    if pp is not None and (pp != sorted(set(pp)) or any(not 1 <= x <= paginas for x in pp)):
        prob.append("previa.paginas: números de página crescentes, sem repetir, de 1 a %d" % paginas)
    if len(slides) != paginas:
        prob.append("slides: %d slide(s) para %d página(s)" % (len(slides), paginas))
    if prob:
        raise erro("FORA_DO_LIMITE", "recomposição fora dos limites operacionais", {"erros": prob})
    lp = d["largura"] // paginas
    saida_slides, maior = [], 0
    for i, s in enumerate(slides):
        onde = "slides[%d]" % i
        if s["pagina"] != i + 1:
            prob.append("%s: página %d fora de ordem" % (onde, s["pagina"]))
        p = VAL._caminho(s["arquivo"], L["raizes_entrada"], L, onde + ".arquivo")
        if not p.lower().endswith(".psd"):
            prob.append("%s: o slide tem de ser um PSD" % onde); continue
        if not os.path.isfile(p):
            raise erro("ARQUIVO_AUSENTE", "PSD do slide não encontrado", {"arquivo": s["arquivo"], "pagina": s["pagina"]})
        if _sha(p) != s["sha256"]:
            raise erro("VALOR_INVALIDO", "o PSD do slide mudou depois de conferido (SHA-256 diferente)",
                       {"arquivo": s["arquivo"], "pagina": s["pagina"], "motivo": "slide_alterado"})
        if s["altura"] != d["altura"]:
            prob.append("%s: altura %d ≠ altura do documento %d" % (onde, s["altura"], d["altura"]))
        if not 0 <= s["origem_x"] <= s["largura"] - lp:
            prob.append("%s: a página (origem %d) não cabe no slide de %d px" % (onde, s["origem_x"], s["largura"]))
        if s["deslocamento_x"] != (s["pagina"] - 1) * lp - s["origem_x"]:
            prob.append("%s: deslocamento %d não leva a página ao lugar dela" % (onde, s["deslocamento_x"]))
        maior = max(maior, s["largura"] * s["altura"])
        r = dict(s, arquivo=p.replace("\\", "/"))
        r.pop("sha256")
        saida_slides.append(r)
    if prob:
        raise erro("VALOR_INVALIDO", "%d problema(s) na recomposição" % len(prob), {"erros": prob})
    mb = (d["largura"] * d["altura"] + maior) * 4 * 2 / 1048576.0      # mesma conta do ES3 (ps-recompor.jsx)
    if mb > L["memoria_estimada_max_mb"]:
        raise erro("FORA_DO_LIMITE", "recomposição fora dos limites operacionais",
                   {"erros": ["memória estimada %.0f MB acima de %d MB" % (mb, L["memoria_estimada_max_mb"])]})
    pasta = VAL._caminho(T["saida"]["pasta"], L["raizes_saida"], L, "saida.pasta", saida=True)
    nome = T["saida"]["nome"]
    existentes = sorted(glob.glob(os.path.join(glob.escape(pasta), glob.escape(nome) + ".*")))
    if existentes:
        raise erro("VALOR_INVALIDO", "já existem arquivos de saída (sobrescrita proibida)", {"arquivos": existentes, "motivo": "sobrescrita"})
    execucao = log.id_execucao(carimbo, jsonc.serializar(original))
    resolvido = {"esquema": ESQUEMA_RESOLVIDO, "id": T["id"], "execucao": execucao, "marca": T.get("marca"),
                 "saida": {"pasta": pasta.replace("\\", "/"), "nome": nome},
                 "documento": {"largura": d["largura"], "altura": d["altura"], "resolucao": d["resolucao"], "paginas": paginas,
                               "largura_pagina": lp, "fundo": d.get("fundo", "transparente")},
                 "previa": T.get("previa", {}), "slides": saida_slides}
    relatorio = {"execucao": execucao, "memoria_estimada_mb": round(mb, 1), "avisos": [], "operacoes": len(slides),
                 "slides_sha256": {str(s["pagina"]): s["sha256"] for s in slides}}
    return resolvido, relatorio


def eh_recomposicao(trabalho):
    return isinstance(trabalho, dict) and trabalho.get("esquema") in (ESQUEMA, ESQUEMA_RESOLVIDO)
