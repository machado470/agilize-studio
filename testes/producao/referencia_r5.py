r"""Candidata a REFERÊNCIA VISUAL da R5 (P1.3.8) — NÃO homologada: aguarda a aprovação visual do dono.

  py -X utf8 testes\producao\referencia_r5.py

Produz, numa pasta NOVA dentro de projetos\...\2026-11-20-seguidores-x-clientes\psd\ (fora do Git; nada existente é
tocado; o PSD original da R5 só é LIDO):
  A\ e B\           duas produções no MODO FINAL (montagem completa, sem cache), com manifesto de produção;
  pacote\previas\   as cinco prévias individuais e a panorâmica (cópias conferidas por SHA-256 da produção A);
  pacote\celular\   simulação de leitura em celular (moldura genérica) de cada slide e a folha com os cinco;
  pacote\inventario.json, pacote\manifestos\ (entrega, produção, adaptador, trabalho de A e B);
  pacote\comparacoes.json   A × B e A × R5 original nos três níveis (binário, estrutural, pixels);
  pacote\relatorio.md       resumo legível: hashes, diferenças, desempenho, pendências.
Toda chamada ao Photoshop passa pelo executor (trava, limites, registro)."""
import datetime, hashlib, json, os, shutil, sys, time

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
for p in (os.path.join(RAIZ, "sistema", "composicoes", "python"), os.path.join(RAIZ, "sistema", "nucleo", "python"),
          os.path.join(RAIZ, "sistema", "executar", "python"), os.path.join(RAIZ, "sistema", "regressao")):
    if p not in sys.path:
        sys.path.insert(0, p)
from compositor import modos as MO, carregar as C  # noqa: E402
import psd as PSD  # noqa: E402
import celular  # noqa: E402

PROJ = "projetos/agilize/carrosseis/2026-11-20-seguidores-x-clientes"
ORIGINAL = PROJ + "/psd/20261126-000006/seguidores-x-clientes-r5-feed-retrato.psd"
SHA_ORIGINAL = "3b82027bb84844ab91a9b476a3830d913f8c25a59f46641496d0dd134bd281f0"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def copiar(o, d):
    os.makedirs(os.path.dirname(d), exist_ok=True)
    with open(o, "rb") as fo, open(d, "xb") as fd:
        shutil.copyfileobj(fo, fd)
    assert sha(o) == sha(d), d
    return sha(d)


def main():
    assert sha(os.path.join(RAIZ, ORIGINAL)) == SHA_ORIGINAL, "o PSD original da R5 mudou: pare e investigue"
    carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    base_rel = PROJ + "/psd/%s-referencia-candidata" % carimbo
    base = os.path.join(RAIZ, base_rel)
    os.makedirs(base)
    with open(os.path.join(RAIZ, PROJ, "briefing.json"), encoding="utf-8") as f:
        briefing = json.load(f)
    nome = briefing["saida"]["nome"]
    tempos, prods = {}, {}
    for rot in ("A", "B"):
        b = json.loads(json.dumps(briefing)); b["saida"] = {"pasta": base_rel + "/" + rot, "nome": nome}
        t = time.perf_counter()
        prods[rot] = MO.produzir_final(b, carimbo=carimbo)
        tempos["final_" + rot] = round(time.perf_counter() - t, 1)
        print(rot, prods[rot]["classificacao"], tempos["final_" + rot], "s", flush=True)
    fmt = briefing["formatos"][0]
    W = C.formato(fmt)["largura"] if hasattr(C, "formato") else None
    psd = {r: os.path.join(base, r, "%s-%s.psd" % (nome, fmt)) for r in ("A", "B")}
    if not os.path.isfile(psd["A"]):
        psd = {r: os.path.join(base, r, next(n for n in prods[r]["pecas"][0]["arquivos"] if n.endswith(".psd"))) for r in ("A", "B")}
    W = W or prods["A"]["pecas"][0]["assinaturas_psd"]["documento"]["largura"] // len(briefing["paginas"])
    t = time.perf_counter()
    comp = {"A_x_B": PSD.comparar(psd["A"], psd["B"], W), "A_x_R5_original": PSD.comparar(psd["A"], os.path.join(RAIZ, ORIGINAL), W)}
    tempos["comparacoes_tres_niveis"] = round(time.perf_counter() - t, 1)
    pac = os.path.join(base, "pacote")
    pa = os.path.join(base, "A")
    prev = {}
    for n in sorted(os.listdir(pa)):
        if n.endswith(".jpg"):
            prev[n] = copiar(os.path.join(pa, n), os.path.join(pac, "previas", n))
    paginas = [os.path.join(pac, "previas", n) for n in sorted(prev) if ".pagina-" in n]
    t = time.perf_counter()
    cel = celular.gerar(paginas, os.path.join(pac, "celular"))
    tempos["simulacao_celular"] = round(time.perf_counter() - t, 1)
    base_nome = os.path.basename(psd["A"])[:-4]
    copiar(os.path.join(pa, base_nome + ".inventario.json"), os.path.join(pac, "inventario.json"))
    for r in ("A", "B"):
        for suf in (".entrega.json", ".producao.json"):
            copiar(os.path.join(base, r, nome + suf), os.path.join(pac, "manifestos", r + "-" + nome + suf))
        for suf in (".manifesto.json", ".trabalho.json"):
            copiar(os.path.join(base, r, base_nome + suf), os.path.join(pac, "manifestos", r + "-" + base_nome + suf))
    for c in comp.values():
        c["diferencas_estruturais"] = c["diferencas_estruturais"][:60]
    with open(os.path.join(pac, "comparacoes.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump({"comparacoes": comp, "tempos_s": tempos}, f, ensure_ascii=False, indent=1)
    sa, sb = (prods[r]["pecas"][0]["assinaturas_psd"] for r in ("A", "B"))
    linhas = ["# R5 · candidata a referência visual (%s)" % carimbo, "",
              "**Estado: CANDIDATA — NÃO homologada.** Aguarda a aprovação visual do dono. Publicação bloqueada.", "",
              "Modo final (montagem completa, sem cache), duas produções independentes (A e B).", "",
              "| | A | B |", "|---|---|---|",
              "| classificação | %s | %s |" % (prods["A"]["classificacao"], prods["B"]["classificacao"]),
              "| tempo (s) | %s | %s |" % (tempos["final_A"], tempos["final_B"]),
              "| PSD SHA-256 | `%s` | `%s` |" % (sa["binaria"][:16], sb["binaria"][:16]),
              "| assinatura estrutural | `%s` | `%s` |" % (sa["estrutural"][:16], sb["estrutural"][:16]),
              "| assinatura de pixels | `%s` | `%s` |" % (sa["pixels"][:16], sb["pixels"][:16]),
              "| camadas | %d | %d |" % (sa["camadas"], sb["camadas"]),
              "| perfil de cor | %s | %s |" % (sa["perfil_icc"], sb["perfil_icc"]), "",
              "## Comparações (três níveis)", ""]
    for k, c in comp.items():
        linhas.append("- **%s** → nível `%s` · binário igual: %s · estrutural igual: %s · pixels iguais: %s · metadados voláteis diferentes: %s"
                      % (k, c["nivel"], c["binario_igual"], c["estrutural_igual"], c["pixels"]["pixels_iguais"],
                         ", ".join(sorted(x for x in c["metadados_volateis_diferentes"] if not x.startswith("_"))) or "nenhum"))
    linhas += ["", "## Prévias (SHA-256)", ""] + ["- `%s` %s" % (v[:16], n) for n, v in sorted(prev.items())]
    linhas += ["", "## Simulação em celular", "", "Moldura genérica (sem interface de rede social real): " + ", ".join(cel), "",
               "## Desempenho (s)", ""] + ["- %s: %s" % (k, v) for k, v in tempos.items()]
    with open(os.path.join(pac, "relatorio.md"), "x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")
    assert sha(os.path.join(RAIZ, ORIGINAL)) == SHA_ORIGINAL
    print(json.dumps({"pasta": base_rel, "tempos": tempos, "A_x_B": comp["A_x_B"]["nivel"], "A_x_R5": comp["A_x_R5_original"]["nivel"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
