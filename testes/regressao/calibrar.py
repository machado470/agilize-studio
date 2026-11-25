"""Calibração das tolerâncias com evidência real (P1.3.1). Somente leitura das referências.
Uso (na raiz AGILIZE):  py testes\\regressao\\calibrar.py
Mede, bloco a bloco, o PISO DE RUÍDO (mesma arte, grão aleatório diferente; mesma arte, PNG × JPEG q10) e os
SINAIS REAIS (correções do QA da R4; mudanças R3 → R4), e mostra a margem entre eles para cada tolerância.
"""
import json, os, sys
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "regressao"))
import imagens  # noqa: E402

with open(os.path.join(RAIZ, "sistema", "regressao", "tolerancias.json"), encoding="utf-8") as f:
    TOL = json.load(f)["imagem"]
REFS = os.path.join(RAIZ, "testes", "regressao", "referencias", "agilize-seguidores-x-clientes")
PREV = os.path.join(os.path.expanduser("~"), "Documents", "Carrosséis", "AGILIZE", "2026-11-20 Seguidores x Clientes V3")


def medir(ref, cand):
    r = imagens.comparar(ref, cand, TOL)
    bl = r["blocos"]
    return {"media_global": r.get("media_diferenca", 0), "pct_pixels": r.get("pct_pixels_alterados", 0),
            "bloco_media": max(b["media"] for b in bl), "bloco_estrutura": max(b["estrutura"] for b in bl),
            "bloco_delta_e": max(b["delta_e"] for b in bl), "status": r["status"], "_blocos": bl}


ruido = []
for s in (2, 3, 4):   # pre-qa × r4: arte idêntica, só o grão aleatório difere (duas montagens)
    ruido.append(("grão: pre-qa×r4 slide %d" % s, medir(os.path.join(REFS, "r4-pre-qa", "slide-%02d.png" % s), os.path.join(REFS, "r4", "slide-%02d.png" % s))))
for s in range(1, 6):  # mesma montagem: render PNG × prévia JPEG q10
    ruido.append(("JPEG: r4 png×jpg slide %d" % s, medir(os.path.join(REFS, "r4", "slide-%02d.png" % s), os.path.join(PREV, "previa_r4_slide-%d.jpg" % s))))
sinal = []
for s in (1, 5):
    sinal.append(("QA R4: pre-qa×r4 slide %d" % s, medir(os.path.join(REFS, "r4-pre-qa", "slide-%02d.png" % s), os.path.join(REFS, "r4", "slide-%02d.png" % s))))
for s in (1, 2, 4, 5):
    sinal.append(("R3→R4 slide %d" % s, medir(os.path.join(REFS, "r3", "slide-%02d.png" % s), os.path.join(REFS, "r4", "slide-%02d.png" % s))))

chaves = ["media_global", "pct_pixels", "bloco_media", "bloco_estrutura", "bloco_delta_e"]
print("| caso | " + " | ".join(chaves) + " | status |"); print("|---" * (len(chaves) + 2) + "|")
for nome, m in ruido + sinal:
    print("| %s | %s | %s |" % (nome, " | ".join("%.3f" % m[k] for k in chaves), m["status"]))
print("\nPISO DE RUÍDO (máximo observado) × TOLERÂNCIA × margem:")
for k in chaves:
    mx = max(m[k] for _, m in ruido)
    print("  %-16s ruído máx %.3f · tolerância %.3f · margem %+.0f%%" % (k, mx, TOL[k], 100.0 * (TOL[k] - mx) / TOL[k]))
# falso negativo conhecido: blocos de sombra alterados na R3→R4 que ficaram abaixo da tolerância
_, m4 = [x for x in sinal if x[0] == "R3→R4 slide 4"][0]
nao = [b for b in m4["_blocos"] if not b["categorias"] and b["lin"] >= 4]
pior = max(nao, key=lambda b: b["media"])
print("\nFALSO NEGATIVO (sombras das placas, R3→R4 slide 4): maior bloco NÃO marcado: média %.2f · estrutura %.2f · ΔE %.2f (tolerâncias %.1f / %.1f / %.1f)"
      % (pior["media"], pior["estrutura"], pior["delta_e"], TOL["bloco_media"], TOL["bloco_estrutura"], TOL["bloco_delta_e"]))
