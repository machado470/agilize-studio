// Configuracoes no ES3: so analise do JSON + conferencia de esquema/versao. A validacao completa do
// contrato roda no Python ANTES de chamar o programa (python\nucleo\config.py) - ver README.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.config = (function (N) {
    var V = N.validacao;
    function analisar(texto, esquema_id) {
        var dados;
        V.texto(esquema_id, "esquema_id", true);
        dados = N.json.analisar(texto);
        V.objeto(dados, "config");
        if (dados.esquema !== esquema_id) {
            throw N.erros.erro("ESQUEMA_INCOMPATIVEL", "esperado '" + esquema_id + "'",
                { "esperado": esquema_id, "recebido": (typeof dados.esquema === "undefined") ? null : dados.esquema });
        }
        return dados;
    }
    return { analisar: analisar };
})(NUCLEO);
