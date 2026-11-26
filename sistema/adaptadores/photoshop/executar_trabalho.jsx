// Ponto de entrada do adaptador Photoshop (P1.3.3), chamado por executar_trabalho.ps1 via COM DoJavaScriptFile.
// Argumentos: [0] caminho do trabalho RESOLVIDO (gravado pelo Python) - [1] hash FNV-1a calculado pelo Python -
// [2] (opcional, P1.3.6) pasta de controle do executor em '<raiz>/.execucoes/<id>' (pulso e cancelamento).
// Seguranca: a raiz e os arquivos de codigo carregados saem da localizacao DESTE script (nunca dos argumentos ou
// do trabalho); o trabalho e so dados (JSON), lido e analisado pelo NUCLEO.json - nada nele e executado.
// A carga fica no nivel de cima porque $.evalFile dentro de funcao nao cria os nomes globais (medido no PS 22.5).
var PSA_ENTRADA = { "args": arguments, "pasta": new File($.fileName).parent, "erro": null };
PSA_ENTRADA.raiz = PSA_ENTRADA.pasta.parent.parent.parent;
PSA_ENTRADA.ler = function (caminho) {
    var x = new File(caminho), t;
    x.encoding = "UTF-8";
    if (!x.open("r")) { return null; }
    t = x.read(); x.close();
    return t;
};
PSA_ENTRADA.lista = function (dir) {
    var ordem = PSA_ENTRADA.ler(dir + "/ordem.txt"), linhas, i, nome, r = [];
    if (ordem === null) { throw new Error("ordem.txt ausente em " + dir); }
    linhas = ordem.split(/\r?\n/);
    for (i = 0; i < linhas.length; i++) {
        nome = linhas[i].replace(/^\s+|\s+$/g, "");
        if (nome === "" || nome.charAt(0) === "#") { continue; }
        if (!/^[a-z0-9\-]+\.jsx$/.test(nome)) { throw new Error("nome invalido em ordem.txt: " + nome); }
        r.push(new File(dir + "/" + nome));
    }
    return r;
};
try {
    PSA_ENTRADA.arquivos = PSA_ENTRADA.lista(PSA_ENTRADA.raiz.fsName + "/sistema/nucleo/jsx").concat(PSA_ENTRADA.lista(PSA_ENTRADA.pasta.fsName + "/jsx"));
    for (PSA_ENTRADA.i = 0; PSA_ENTRADA.i < PSA_ENTRADA.arquivos.length; PSA_ENTRADA.i++) {
        $.evalFile(PSA_ENTRADA.arquivos[PSA_ENTRADA.i]);          // so arquivos do repositorio listados nos ordem.txt fixos
    }
} catch (e) { PSA_ENTRADA.erro = String(e.message); }
(function (E) {
    var texto;
    if (E.erro !== null) {
        return "{\"ok\":false,\"etapa\":\"carga\",\"erro\":{\"codigo\":\"ERRO_EXTERNO\",\"mensagem\":\"" + E.erro.replace(/["\\]/g, "'") + "\",\"contexto\":{}}}";
    }
    texto = E.ler(E.args[0]);
    if (texto === null) { return NUCLEO.json.serializar({ "ok": false, "etapa": "leitura", "erro": { "codigo": "ARQUIVO_AUSENTE", "mensagem": "trabalho ilegivel", "contexto": {} } }); }
    return NUCLEO.json.serializar(PSA.executar.executar(texto, String(E.args[1]), E.raiz.fsName, E.pasta.fsName, E.args.length > 2 ? String(E.args[2]) : null));
})(PSA_ENTRADA);
