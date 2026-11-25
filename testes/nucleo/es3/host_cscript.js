// Host Windows Script Host (JScript, motor ES3 sem nenhuma API da Adobe) para os vetores do nucleo.
// Uso (montado pelo teste): cscript //nologo //E:JScript vetores.wsf <raiz> <saida.json> <repeticoes>
// So le arquivos e grava a saida; o nucleo nao usa nada daqui.
var FSO = new ActiveXObject("Scripting.FileSystemObject");
function ler_utf8(caminho) {
    var s = new ActiveXObject("ADODB.Stream"), t;
    s.Type = 2; s.Charset = "utf-8"; s.Open(); s.LoadFromFile(caminho);
    t = s.ReadText(); s.Close();
    return t;
}
var RAIZ = WScript.Arguments(0), SAIDA = WScript.Arguments(1), REPETICOES = parseInt(WScript.Arguments(2), 10);
function ler_json(rel) { return NUCLEO.json.analisar(ler_utf8(RAIZ + "\\" + rel.replace(/\//g, "\\"))); }
function principal() {
    var pasta = FSO.GetFolder(RAIZ + "\\testes\\nucleo\\vetores"), nomes = [], en, k, vetores = [], lote, saidas = [], n;
    for (en = new Enumerator(pasta.Files); !en.atEnd(); en.moveNext()) {
        if (/\.json$/i.test(en.item().Name)) { nomes.push(en.item().Name); }
    }
    nomes.sort();
    for (k = 0; k < nomes.length; k++) {
        lote = ler_json("testes\\nucleo\\vetores\\" + nomes[k]).vetores;
        for (n = 0; n < lote.length; n++) { vetores.push(lote[n]); }
    }
    for (k = 0; k < REPETICOES; k++) { saidas.push(NUCLEO.json.serializar(executar_vetores(NUCLEO, vetores, ler_json))); }
    var iguais = true;
    for (k = 1; k < saidas.length; k++) { if (saidas[k] !== saidas[0]) { iguais = false; } }
    var motor = "JScript " + ScriptEngineMajorVersion() + "." + ScriptEngineMinorVersion() + "." + ScriptEngineBuildVersion();
    var arq = FSO.CreateTextFile(SAIDA, false, false);
    arq.Write("{\"motor\":" + NUCLEO.json.serializar(motor) + ",\"nucleo\":" + NUCLEO.json.serializar(NUCLEO.VERSAO) +
              ",\"repeticoes\":" + REPETICOES + ",\"repeticoes_identicas\":" + (iguais ? "true" : "false") + ",\"resultados\":" + saidas[0] + "}");
    arq.Close();
}
try { principal(); }
catch (e) {
    var msg = (e && e.message) ? e.message : String(e);
    if (e && e.nucleo_erro) { msg = e.codigo + ": " + e.mensagem; }
    var f2 = FSO.CreateTextFile(SAIDA, true, false); f2.Write("{\"falha\":" + NUCLEO.json.serializar(msg) + "}"); f2.Close();
    WScript.Echo("FALHA: " + msg); WScript.Quit(1);
}
