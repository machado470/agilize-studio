// Apoio de TESTE (P1.3.7): simula o usuario abrindo um PSD de slide; fecha so esse documento; lista os nomes abertos.
// Argumentos: [0] abrir | fechar | listar - [1] caminho do PSD. Nunca salva nada. Devolve sempre um texto nao vazio.
(function (a) {
    var acao = String(a[0]), alvo = a.length > 1 ? String(a[1]) : "", i, n = [];
    function normal(s) { return String(s).split(String.fromCharCode(92)).join("/").toLowerCase(); }
    function mesmo(d) { try { return normal(d.fullName.fsName) === normal(new File(alvo).fsName); } catch (e) { return false; } }
    if (acao === "abrir") { app.open(new File(alvo)); return "aberto"; }
    if (acao === "fechar") {
        for (i = app.documents.length - 1; i >= 0; i--) { if (mesmo(app.documents[i])) { app.documents[i].close(SaveOptions.DONOTSAVECHANGES); return "fechado"; } }
        return "nao_aberto";
    }
    for (i = 0; i < app.documents.length; i++) { n.push(app.documents[i].name); }
    return "docs:" + n.join("|");
})(arguments);
