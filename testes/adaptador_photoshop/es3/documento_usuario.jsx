// APOIO DE TESTE (P1.3.3): simula um documento que o usuario ja tinha aberto antes da execucao do adaptador.
// Argumentos: [0] acao ("criar" | "estado" | "fechar") - [1] nome do documento de teste.
// "fechar" so fecha um documento com este nome E com a marca deste apoio (nunca um documento real do usuario).
var MARCA_TESTE = "AGILIZE-STUDIO apoio-de-teste documento-do-usuario";
(function (A) {
    var acao = String(A[0]), nome = String(A[1]), d, i, ly, r = [];
    function esc(s) { return String(s).replace(/["\\]/g, "'"); }
    if (acao === "criar") {
        d = app.documents.add(300, 200, 72, nome, NewDocumentMode.RGB, DocumentFill.WHITE);
        d.info.instructions = MARCA_TESTE;
        ly = d.artLayers.add(); ly.name = "camada do usuario";
        d.selection.selectAll(); d.selection.fill(app.foregroundColor); d.selection.deselect();
        return "criado";
    }
    if (acao === "fechar") {
        for (i = app.documents.length - 1; i >= 0; i--) {
            if (app.documents[i].name === nome && app.documents[i].info.instructions === MARCA_TESTE) { app.documents[i].close(SaveOptions.DONOTSAVECHANGES); return "fechado"; }
        }
        return "nao-encontrado";
    }
    for (i = 0; i < app.documents.length; i++) {
        d = app.documents[i];
        r.push("{\"nome\":\"" + esc(d.name) + "\",\"camadas\":" + d.layers.length + ",\"ativo\":" + (d === app.activeDocument) +
               ",\"marca\":\"" + esc(d.info.instructions) + "\",\"salvo\":" + d.saved + "}");
    }
    return "[" + r.join(",") + "]";
})(arguments);
