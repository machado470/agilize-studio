r"""Pacote de avaliação da candidata (P1.3.9): prévias, panorâmica, celular, relatório de qualidade, legenda e hashtags.

  py -X utf8 projetos\agilize\carrosseis\2026-11-27-improviso-custa-caro\pacote.py <pasta final> <pasta revisão>

Só LÊ as produções e grava numa pasta NOVA '<pasta final>\pacote\'. Usa apenas módulos comuns do motor
(sistema\regressao\psd.py, sistema\regressao\celular.py, núcleo de cores). Nenhuma peça é exportada para publicação."""
import hashlib, json, os, shutil, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..", "..", ".."))
for p in (os.path.join(RAIZ, "sistema", "regressao"), os.path.join(RAIZ, "sistema", "composicoes", "python"), os.path.join(RAIZ, "sistema", "nucleo", "python")):
    if p not in sys.path:
        sys.path.insert(0, p)
import psd as PSD  # noqa: E402
import celular  # noqa: E402
from nucleo import cores  # noqa: E402

W, H, M = 1080, 1350, 96
MIN = {"manchete": 90, "destaque": 140, "apoio": 34, "rotulo": 18, "assinatura": 40}

LEGENDA = """Improviso custa caro. 🧡

Toda semana a mesma pergunta: "o que eu posto hoje?". Quando cada post começa do zero, o perfil até aparece — mas não vende.

Os sinais costumam ser estes:
01 · post sem objetivo claro
02 · promoção de última hora
03 · bio que não diz o que você vende

Processo é o que transforma presença em venda. É assim que trabalhamos na AGILIZE.

Quer trocar o improviso por método? Fale com a AGILIZE — o link está na bio. 👉 @_grupoagilize"""

HASHTAGS = ["#marketingdigital", "#estrategiadeconteudo", "#instagramparanegocios", "#pequenasempresas", "#empreendedorismo",
            "#posicionamentodemarca", "#marketingparapequenasempresas", "#conteudoestrategico", "#vendasonline", "#agilize"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main(final, revisao):
    final, revisao = (os.path.join(RAIZ, x) if not os.path.isabs(x) else x for x in (final, revisao))
    pac = os.path.join(final, "pacote")
    os.makedirs(pac)
    prod = next(ler(os.path.join(final, n)) for n in os.listdir(final) if n.endswith(".producao.json"))
    base = next(n[:-4] for n in os.listdir(final) if n.endswith(".psd"))
    psd_f = os.path.join(final, base + ".psd")
    psd_r = next(os.path.join(revisao, n) for n in os.listdir(revisao) if n.endswith(".psd"))
    trab = ler(os.path.join(final, base + ".trabalho.json"))
    inv = ler(os.path.join(final, base + ".inventario.json"))
    # ---- prévias (cópias conferidas) e celular
    prev = {}
    for n in sorted(os.listdir(final)):
        if n.endswith(".jpg"):
            os.makedirs(os.path.join(pac, "previas"), exist_ok=True)
            d = os.path.join(pac, "previas", n)
            shutil.copyfile(os.path.join(final, n), d)
            assert sha(d) == sha(os.path.join(final, n))
            prev[n] = sha(d)
    paginas = [os.path.join(pac, "previas", n) for n in sorted(prev) if ".pagina-" in n]
    cel = celular.gerar(paginas, os.path.join(pac, "celular"))
    # ---- qualidade: tamanhos, margens, contraste, marca, editabilidade
    texto_ops = [o for o in trab["operacoes"] if o["op"] == "texto"]
    tamanhos = {}
    for o in texto_ops:
        papel = o["papel_tipografico"]
        tamanhos.setdefault(papel, []).append(o["tamanho_px"])
    tam_ok = {p: {"minimo_usado": min(v), "minimo_marca": MIN.get(p), "ok": MIN.get(p) is None or min(v) >= MIN[p]} for p, v in tamanhos.items()}
    fora = []
    for c in inv["camadas"]:
        if c["tipo"] != "texto" or not c.get("caixa"):
            continue
        cx = c["caixa"]; pg = int(cx["x"] // W); x0 = cx["x"] - pg * W
        if x0 < M - 2 or x0 + cx["largura"] > W - M + 2 or cx["y"] < M - 2 or cx["y"] + cx["altura"] > H - M + 2:
            fora.append({"camada": c["nome"], "pagina": pg + 1, "caixa": cx})
    pares = sorted({(o["cor"], o["papel_tipografico"], int(o["id"][1:3]), o.get("opacidade", 100)) for o in texto_ops})
    fundo = {1: "#F5F2EE", 2: "#0B0B0B", 3: "#F5F2EE", 4: "#F5F2EE", 5: "#0B0B0B"}
    contrastes = []
    for cor, papel, pg, opac in pares:
        sobre = "#FF6B00" if papel == "rotulo" and cor.upper() == "#0B0B0B" and pg == 5 else fundo[pg]
        efetiva = cor
        if opac < 100:                                   # cor efetiva da camada semitransparente sobre o fundo
            a, b = cores.hex_para_rgb(cor), cores.hex_para_rgb(sobre)
            efetiva = "#%02X%02X%02X" % tuple(int(round(a[i] * opac / 100 + b[i] * (1 - opac / 100))) for i in range(3))
        r = round(cores.contraste(efetiva, sobre), 2)
        lim = 3.0 if papel in ("manchete", "destaque", "assinatura") else 4.5
        contrastes.append({"pagina": pg, "papel": papel, "texto": cor, "opacidade": opac, "fundo": sobre, "razao": r, "minimo": lim, "ok": r >= lim})
    marca = []
    for pg in range(1, 6):
        ass = [o for o in texto_ops if o["id"].startswith("p%02d-" % pg) and o["texto"] == "AGILIZE"]
        t = max((o["tamanho_px"] for o in ass), default=0)
        marca.append({"pagina": pg, "assinatura_px": t, "nivel": "alto" if t >= 100 else "medio" if t >= 56 else "selo" if t >= 48 else "baixo"})
    tipos = {}
    for c in inv["camadas"]:
        tipos[c["tipo"]] = tipos.get(c["tipo"], 0) + 1
    comp = PSD.comparar(psd_f, psd_r, W)
    comp["diferencas_estruturais"] = comp["diferencas_estruturais"][:30]
    q = {"tamanhos_por_papel": tam_ok, "textos_fora_da_margem_segura": fora, "contrastes": contrastes,
         "contraste_minimo": min(c["razao"] for c in contrastes), "presenca_da_marca": marca,
         "marca_medio_ou_alto": sum(1 for m in marca if m["nivel"] in ("medio", "alto")),
         "editabilidade": {"camadas": len(inv["camadas"]), "por_tipo": tipos, "achatado": len(inv["camadas"]) <= 1},
         "final_x_revisao": {"nivel": comp["nivel"], "pixels_iguais": comp["pixels"]["pixels_iguais"],
                             "paginas": comp["pixels"].get("paginas"), "estrutural_igual": comp["estrutural_igual"],
                             "resumo_estrutural": comp["resumo_estrutural"]},
         "verificacoes_modo_final": prod["pecas"][0]["verificacoes"], "classificacao": prod["classificacao"],
         "ambiente_photoshop": prod["pecas"][0].get("ambiente_photoshop"), "assinaturas_psd": prod["pecas"][0].get("assinaturas_psd")}
    with open(os.path.join(pac, "qualidade.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(q, f, ensure_ascii=False, indent=1)
    with open(os.path.join(pac, "legenda.txt"), "x", encoding="utf-8", newline="\n") as f:
        f.write(LEGENDA + "\n\n" + " ".join(HASHTAGS) + "\n")
    ok = all(v["ok"] for v in tam_ok.values()) and not fora and all(c["ok"] for c in contrastes) and q["marca_medio_ou_alto"] >= 3
    resumo = {"pacote": os.path.relpath(pac, RAIZ).replace("\\", "/"), "previas": prev, "celular": cel, "psd": os.path.relpath(psd_f, RAIZ).replace("\\", "/"),
              "psd_sha256": sha(psd_f), "qualidade_ok": ok, "contraste_minimo": q["contraste_minimo"], "marca_medio_ou_alto": q["marca_medio_ou_alto"],
              "camadas": q["editabilidade"]["camadas"], "final_x_revisao": q["final_x_revisao"]["nivel"],
              "aprovacao_visual": "pendente", "publicacao": "bloqueada"}
    with open(os.path.join(pac, "resumo.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
