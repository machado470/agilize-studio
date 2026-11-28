r"""P-047 · SIMULAÇÃO da política de backup com deduplicação (somente leitura — nada é copiado, movido ou apagado).

  py -X utf8 sistema\backup\simular_deduplicacao.py "C:\Users\...\Backups\AGILIZE" [saida.json]

Lê o 'manifesto.csv' de cada backup (arquivo, origem, bytes, sha256, modificado), classifica cada arquivo nas
categorias A–H da proposta (docs\P-047-POLITICA-DE-BACKUP.md) e calcula, com os SHA-256 REAIS:
  · o tamanho atual de todos os backups;
  · o armazém deduplicado (cada conteúdo uma única vez), com e sem a categoria H (reproduzível);
  · o custo incremental de cada backup novo (só os conteúdos que ainda não existiam no armazém);
  · conteúdos que seriam compartilhados por mais backups (os mais críticos para a verificação de integridade).
Nenhum arquivo de backup é aberto além dos manifestos."""
import csv, json, os, re, sys
from collections import defaultdict

CATEGORIAS = [   # a PRIMEIRA regra que casa vale (caminho relativo dentro do backup)
    ("H", "cache_ou_resultado_reproduzivel", r"^studio/AGILIZE/testes/[^/]+/resultados/|/cache-slides/|^studio/AGILIZE/biblioteca/comum/raster/texturas/|/__pycache__/"),
    ("G", "evidencia_de_teste_ou_execucao", r"^studio/AGILIZE/\.execucoes/"),
    ("E", "referencia_de_regressao", r"^studio/AGILIZE/testes/regressao/referencias/"),
    ("A", "codigo_e_historico_git", r"^studio/AGILIZE/\.git/|^studio/AGILIZE/(sistema|testes)/"),
    ("B", "identidade_visual", r"^studio/AGILIZE/marcas/|^trabalho/AGILIZE/(marca\.|base\.css|padrao-visual|historico|logo/)|^fontes/"),
    ("D", "ativo_original", r"/ativos/|^trabalho/AGILIZE/referencias/|^studio/AGILIZE/biblioteca/"),
    ("C", "projeto_editavel", r"^studio/AGILIZE/projetos/|^trabalho/AGILIZE/"),
    ("F", "documentacao_e_memoria", r"\.md$|^studio/AGILIZE/docs/|^memoria/|^skills/"),
    ("A", "codigo_e_historico_git", r".*"),
]
# evidências de testes que a política MANTÉM (G): registros e resumos; logs e incompletos de execuções comuns são H
G_MANTER = re.compile(r"/registro\.json$|/baterias/[^/]+/resumo\.json$|/_travas/|/incompletos/")


def categoria(rel):
    for c, nome, rx in CATEGORIAS:
        if re.search(rx, rel):
            if c == "G" and not G_MANTER.search(rel):
                return "H", "log_reproduzivel_de_execucao"
            return c, nome
    return "A", "codigo_e_historico_git"


def main(pasta, saida=None):
    backups = sorted(d for d in os.listdir(pasta) if os.path.isfile(os.path.join(pasta, d, "manifesto.csv")))
    armazem_tudo, armazem_sem_h = {}, {}
    ref = defaultdict(int)
    linhas, total_atual = [], 0
    por_cat = defaultdict(int)
    for b in backups:
        atual = novo_tudo = novo_sem_h = 0
        with open(os.path.join(pasta, b, "manifesto.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                n, sha, rel = int(r["bytes"]), r["sha256"], r["arquivo"]
                c, _ = categoria(rel)
                atual += n
                if sha not in armazem_tudo:
                    armazem_tudo[sha] = n; novo_tudo += n
                if c != "H":
                    ref[sha] += 1
                    if sha not in armazem_sem_h:
                        armazem_sem_h[sha] = n; novo_sem_h += n
                        por_cat[c] += n
        total_atual += atual
        linhas.append({"backup": b, "atual_MB": round(atual / 1e6, 1), "incremental_dedup_com_H_MB": round(novo_tudo / 1e6, 1),
                       "incremental_politica_MB": round(novo_sem_h / 1e6, 1)})
    pol = sum(armazem_sem_h.values())
    res = {"backups": linhas, "total_atual_GB": round(total_atual / 1e9, 2),
           "so_deduplicacao_GB": round(sum(armazem_tudo.values()) / 1e9, 2),
           "politica_dedup_sem_reproduziveis_GB": round(pol / 1e9, 2),
           "economia_politica_pct": round(100 * (1 - pol / total_atual), 1),
           "armazem_por_categoria_MB": {k: round(v / 1e6, 1) for k, v in sorted(por_cat.items())},
           "conteudos_unicos": len(armazem_sem_h),
           "conteudos_compartilhados_por_mais_de_5_backups": sum(1 for v in ref.values() if v > 5)}
    texto = json.dumps(res, ensure_ascii=False, indent=1)
    if saida:
        with open(saida, "x", encoding="utf-8", newline="\n") as f:
            f.write(texto + "\n")
    print(texto)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
