"""Verificação estática dos .jsx do núcleo: ES3, ASCII, sem APIs da Adobe/host, sem fontes de
não determinismo, só o global NUCLEO.  Uso: py sistema\\nucleo\\verificar_es3.py [pasta]  (saída 1 = problemas)

É uma checagem por padrões (não um analisador completo de JavaScript). A prova de execução fica nos
testes: JScript 5.8 (ES3, sem nenhum programa Adobe) e Photoshop 2021 (ExtendScript)."""
import glob, os, re, sys

PROIBIDOS_ES5 = [
    (r"\blet\s", "let (ES6)"), (r"\bconst\s", "const (ES6)"), (r"=>", "arrow function (ES6)"), (r"`", "template (ES6)"),
    (r"\bclass\s+\w", "class (ES6)"), (r"\.(forEach|map|filter|reduce|reduceRight|some|every|lastIndexOf)\s*\(", "método de lista ES5"),
    (r"\bObject\.(keys|create|defineProperty|defineProperties|freeze|seal|getPrototypeOf|getOwnPropertyNames)\b", "Object.* ES5"),
    (r"\bArray\.isArray\b", "Array.isArray (ES5)"), (r"\bJSON\.", "JSON nativo (inexistente no PS 2021)"),
    (r"\.trim\s*\(", "trim (ES5)"), (r"\.bind\s*\(", "bind (ES5)"), (r"\bDate\.now\b", "Date.now (ES5)"),
    (r"\.toISOString\b", "toISOString (ES5)"), (r"\"use strict\"", "modo estrito (ES5)"),
    (r",\s*[\]}]", "vírgula sobrando antes de ] ou } (quebra no JScript/ES3)"),
    (r"\.(default|class|delete|new|in|for|if|function|return|var|this|typeof|void|while|with|catch|finally|throw|try|switch|case|break|continue|do|else|instanceof|enum|export|extends|import|super|const|debugger|boolean|int|char|float|double|long|short|byte|goto|native|package|private|protected|public|static|synchronized|throws|transient|volatile|abstract|final|implements|interface)\b(?!\s*:)",
     "palavra reservada como propriedade com ponto (ES3)"),
    (r"[{,]\s*(default|class|delete|new|in|for|if|function|return|var|this|typeof|void|while|with|catch|finally|throw|try|switch|case|break|continue|do|else|instanceof|enum|export|extends|import|super|const|debugger)\s*:",
     "palavra reservada como chave sem aspas (ES3)"),
]
PROIBIDOS_HOST = [
    (r"\bapp\b", "app (Photoshop/Illustrator)"), (r"\bactiveDocument\b", "activeDocument"), (r"\bdocuments\b", "documents"),
    (r"\bexecuteAction(Get)?\b", "executeAction"), (r"\bAction(Descriptor|Reference|List)\b", "Action*"),
    (r"\b(charIDToTypeID|stringIDToTypeID|typeIDToStringID|typeIDToCharID)\b", "IDs de ação"),
    (r"\b(SolidColor|RGBColor|CMYKColor|ArtLayer|LayerSet|UnitValue|PathItem|TextFrame|Swatch)\b", "objeto do DOM Adobe"),
    (r"\$\.", "$ (ExtendScript)"), (r"\b(File|Folder|Socket|BridgeTalk|XML)\s*\(", "E/S do host"), (r"#(include|target|targetengine|script)\b", "diretiva ExtendScript"),
    (r"\b(WScript|ActiveXObject|Enumerator|GetObject)\b", "API do Windows Script Host"),
    (r"\b(window|document|require|module|exports|process)\b", "API de navegador/Node"),
    (r"\b(Photoshop|Illustrator|InDesign|After ?Effects|Premiere)\b", "nome de programa no código"),
]
PROIBIDOS_DET = [(r"\bMath\.random\b", "Math.random"), (r"\bnew\s+Date\b", "new Date"), (r"\bDate\s*\(", "Date()"), (r"\beval\s*\(", "eval")]


def remover_textos_e_comentarios(s):
    """troca o conteúdo de textos entre aspas e comentários por espaços (mantém posições e linhas)."""
    out, i, st, classe = [], 0, None, False
    while i < len(s):
        c, n2 = s[i], s[i:i + 2]
        if st is None:
            if n2 == "//": st = "lc"; out.append("  "); i += 2; continue
            if n2 == "/*": st = "bc"; out.append("  "); i += 2; continue
            if c in "\"'": st = c; out.append(c); i += 1; continue
            if c == "/":
                ant = "".join(out).rstrip()[-1:]
                if ant == "" or ant in "(,=:[!&|?{};+-*%<>~^":   # início de expressão → literal de regex
                    st, classe = "re", False; out.append("/"); i += 1; continue
            out.append(c)
        elif st == "re":
            if c == "\\": out.append("  "); i += 2; continue
            if c == "[": classe = True
            elif c == "]": classe = False
            elif c == "/" and not classe: st = None; out.append("/"); i += 1; continue
            out.append(" ")
        elif st in "\"'":
            if c == "\\": out.append("  "); i += 2; continue
            if c == st: st = None; out.append(c); i += 1; continue
            out.append(" " if c != "\n" else "\n")
        elif st == "lc":
            if c == "\n": st = None; out.append("\n")
            else: out.append(" ")
        else:
            if n2 == "*/": st = None; out.append("  "); i += 2; continue
            out.append("\n" if c == "\n" else " ")
        i += 1
    return "".join(out)


def verificar_arquivo(p):
    problemas = []
    with open(p, "rb") as f:
        bruto = f.read()
    try:
        s = bruto.decode("ascii")
    except UnicodeDecodeError as e:
        return ["%s: não é ASCII puro (byte %d) — use \\uXXXX nos textos" % (os.path.basename(p), e.start)]
    if "\r" in s:
        problemas.append("%s: fim de linha CRLF (o repositório usa LF)" % os.path.basename(p))
    codigo = remover_textos_e_comentarios(s)
    for grupo in (PROIBIDOS_ES5, PROIBIDOS_HOST, PROIBIDOS_DET):
        for pad, nome in grupo:
            for m in re.finditer(pad, codigo):
                linha = codigo.count("\n", 0, m.start()) + 1
                problemas.append("%s:%d: %s" % (os.path.basename(p), linha, nome))
    # globais: no nível de topo só pode haver 'var NUCLEO = ...' e 'NUCLEO.<nome> = ...'
    for n, linha in enumerate(codigo.split("\n"), 1):
        if linha and not linha[0].isspace():
            if not re.match(r"(var NUCLEO = |NUCLEO\.\w+ = |\}\)\((NUCLEO)?\);\s*$)", linha):
                problemas.append("%s:%d: código de topo fora do padrão (só o global NUCLEO é permitido): %s" % (os.path.basename(p), n, linha.strip()[:60]))
    return problemas


def verificar(pasta):
    with open(os.path.join(pasta, "ordem.txt"), encoding="ascii") as f:
        ordem = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    arquivos = sorted(os.path.basename(x) for x in glob.glob(os.path.join(pasta, "*.jsx")))
    problemas = []
    if sorted(ordem) != arquivos:
        problemas.append("ordem.txt não lista exatamente os .jsx da pasta: %s × %s" % (ordem, arquivos))
    for a in arquivos:
        problemas += verificar_arquivo(os.path.join(pasta, a))
    return problemas


if __name__ == "__main__":
    pasta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "jsx")
    ps = verificar(pasta)
    for p in ps:
        print("PROBLEMA  " + p)
    print("%d problema(s) em %s" % (len(ps), pasta))
    sys.exit(1 if ps else 0)
