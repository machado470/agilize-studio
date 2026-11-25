"""Gera os derivados da identidade de uma marca a partir de marca.json.

Uso:  py sistema\\identidade\\gerar.py marcas\\<marca>          → valida e grava em identidade\\gerados\\
      py sistema\\identidade\\gerar.py marcas\\<marca> --conferir → só compara (não grava); saída 1 se divergir
Não grava nada se o marca.json tiver erro de esquema ou de semântica.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import identidade as idt  # noqa: E402


def main(argv):
    if not argv:
        print(__doc__); return 2
    marca_dir = os.path.abspath(argv[0])
    dados, bruto = idt.carregar(marca_dir)
    erros = idt.validar_esquema(dados)
    avisos = []
    if not erros:                       # P1.3.2a: a semântica supõe o esquema válido (antes: KeyError em vez do relatório)
        e2, avisos = idt.validar_semantica(dados)
        erros += e2
    if erros:
        print("NÃO GERADO — marca.json com %d erro(s):" % len(erros))
        for e in erros: print("  ERRO  " + e)
        return 1
    if "--conferir" in argv:
        dif = idt.comparar_gerados(marca_dir, dados, bruto)
        print("derivados em dia com marca.json" if not dif else "\n".join("  DIVERGE  " + d for d in dif))
        return 1 if dif else 0
    pasta = os.path.join(marca_dir, "identidade", "gerados"); os.makedirs(pasta, exist_ok=True)
    for nome, conteudo in idt.gerar(dados, bruto).items():
        with open(os.path.join(pasta, nome), "wb") as f:
            f.write(conteudo)
        print("gerado  %-22s %7d bytes" % (nome, len(conteudo)))
    for a in avisos: print("  AVISO " + a)
    print("fonte sha256 %s" % idt.hash_fonte(bruto)[:16])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
