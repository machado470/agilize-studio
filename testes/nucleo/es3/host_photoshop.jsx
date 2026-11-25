// Host Photoshop (ExtendScript) para os vetores do nucleo. NAO abre, cria nem salva documentos:
// so carrega o nucleo com $.evalFile, le os vetores e devolve o resultado como texto.
// Chamado por testes\nucleo\executar_es3_photoshop.ps1 via DoJavaScriptFile(arquivo, [raiz, repeticoes]).
var __raiz = (typeof arguments !== "undefined" && arguments.length > 0) ? String(arguments[0]) : "";
var __repeticoes = (typeof arguments !== "undefined" && arguments.length > 1) ? parseInt(arguments[1], 10) : 2;
function __ler(caminho) {
    var f = new File(caminho), t;
    f.encoding = "UTF-8";
    if (!f.open("r")) { throw new Error("nao abriu: " + caminho); }
    t = f.read(); f.close();
    return t;
}
function __executar() {
    var docs_antes = app.documents.length, ordem, linhas, i, nome, vetores = [], pasta, arqs, nomes = [], lote, n, saidas = [], k, iguais = true;
    ordem = __ler(__raiz + "/sistema/nucleo/jsx/ordem.txt");
    linhas = ordem.split("\n");
    for (i = 0; i < linhas.length; i++) {
        nome = linhas[i].replace(/\r/g, "").replace(/^\s+|\s+$/g, "");
        if (nome === "" || nome.charAt(0) === "#") { continue; }
        $.evalFile(new File(__raiz + "/sistema/nucleo/jsx/" + nome));
    }
    $.evalFile(new File(__raiz + "/testes/nucleo/es3/executor.js"));
    function ler_json(rel) { return NUCLEO.json.analisar(__ler(__raiz + "/" + rel)); }
    pasta = new Folder(__raiz + "/testes/nucleo/vetores");
    arqs = pasta.getFiles("*.json");
    for (i = 0; i < arqs.length; i++) { nomes.push(arqs[i].name); }
    nomes.sort();
    for (i = 0; i < nomes.length; i++) {
        lote = ler_json("testes/nucleo/vetores/" + nomes[i]).vetores;
        for (n = 0; n < lote.length; n++) { vetores.push(lote[n]); }
    }
    for (k = 0; k < __repeticoes; k++) { saidas.push(NUCLEO.json.serializar(executar_vetores(NUCLEO, vetores, ler_json))); }
    for (k = 1; k < saidas.length; k++) { if (saidas[k] !== saidas[0]) { iguais = false; } }
    return "{\"motor\":" + NUCLEO.json.serializar("ExtendScript " + $.version + " (" + $.engineName + ")") +
           ",\"programa\":" + NUCLEO.json.serializar("Photoshop " + app.version) +
           ",\"nucleo\":" + NUCLEO.json.serializar(NUCLEO.VERSAO) +
           ",\"documentos_abertos_antes\":" + docs_antes + ",\"documentos_abertos_depois\":" + app.documents.length +
           ",\"repeticoes\":" + __repeticoes + ",\"repeticoes_identicas\":" + (iguais ? "true" : "false") +
           ",\"resultados\":" + saidas[0] + "}";
}
var __saida;
try { __saida = __executar(); } catch (e) { __saida = "{\"falha\":\"" + String(e).replace(/["\\]/g, "'") + " linha " + e.line + "\"}"; }
__saida;
