"""Valida a identidade de uma marca: esquema, semântica (referências, faixas, contraste, fontes) e derivados.

Uso:  py sistema\\identidade\\validar.py marcas\\<marca> [--sem-derivados] [--sem-fontes]
Saída 0 = sem erros (avisos não reprovam) · 1 = erros.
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
    if not erros:
        e2, avisos = idt.validar_semantica(dados, checar_fontes="--sem-fontes" not in argv)
        erros += e2
    else:
        avisos = []
    if not erros and "--sem-derivados" not in argv:
        erros += idt.comparar_gerados(marca_dir, dados, bruto)
    print("%s · %s · fonte %s" % (dados.get("marca", {}).get("nome", "?"), "VÁLIDA" if not erros else "COM ERROS", idt.hash_fonte(bruto)[:16]))
    for e in erros: print("  ERRO  " + e)
    for a in avisos: print("  AVISO " + a)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
