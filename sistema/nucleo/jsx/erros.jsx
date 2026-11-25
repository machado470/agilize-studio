// Erros estruturados - mesmo catalogo de python\nucleo\erros.py
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.erros = (function (N) {
    var CODIGOS = {
        "CAMPO_AUSENTE": "campo obrigat\u00f3rio ausente",
        "TIPO_INVALIDO": "tipo de valor inv\u00e1lido",
        "VALOR_INVALIDO": "valor inv\u00e1lido",
        "FORA_DO_LIMITE": "valor fora do limite permitido",
        "GEOMETRIA_INVALIDA": "geometria imposs\u00edvel",
        "UNIDADE_INVALIDA": "unidade de medida desconhecida",
        "JSON_INVALIDO": "texto JSON inv\u00e1lido",
        "ARQUIVO_AUSENTE": "arquivo n\u00e3o encontrado",
        "ESQUEMA_INCOMPATIVEL": "configura\u00e7\u00e3o de outro esquema/vers\u00e3o",
        "CONFIG_INVALIDA": "configura\u00e7\u00e3o n\u00e3o atende ao contrato",
        "TOKEN_INEXISTENTE": "token n\u00e3o existe nesta marca",
        "TOKEN_PROVISORIO": "token provis\u00f3rio n\u00e3o autorizado",
        "CAMPANHA_INEXISTENTE": "campanha n\u00e3o existe nesta marca",
        "REGRA_DA_MARCA_PROTEGIDA": "campanha tentou substituir regra da marca",
        "TEXTO_NAO_CABE": "texto n\u00e3o cabe sem ficar abaixo do m\u00ednimo",
        "ID_INVALIDO": "identificador fora do padr\u00e3o",
        "ELEMENTO_DUPLICADO": "identificador j\u00e1 registrado",
        "ELEMENTO_INEXISTENTE": "identificador n\u00e3o registrado",
        "CODIGO_DESCONHECIDO": "c\u00f3digo de erro fora do cat\u00e1logo",
        "ERRO_EXTERNO": "erro fora do n\u00facleo (programa, sistema)"
    };
    function NucleoErro(codigo, mensagem, contexto) {
        if (!N.base.tem(CODIGOS, codigo)) {
            contexto = { "codigo_pedido": codigo };
            mensagem = "c\u00f3digo fora do cat\u00e1logo: " + codigo;
            codigo = "CODIGO_DESCONHECIDO";
        }
        this.nucleo_erro = true;
        this.codigo = codigo;
        this.mensagem = mensagem;
        this.contexto = N.base.copiar(contexto || {});
        this.name = "NucleoErro";
        this.message = codigo + ": " + mensagem;
    }
    NucleoErro.prototype.toString = function () { return this.message; };
    function erro(codigo, mensagem, contexto) { return new NucleoErro(codigo, mensagem, contexto); }
    function normalizar(e) {
        var ctx = {};
        if (e && e.nucleo_erro) {
            return { "codigo": e.codigo, "mensagem": e.mensagem, "contexto": N.base.copiar(e.contexto) };
        }
        if (e && typeof e.line !== "undefined") { ctx.linha = e.line; }
        if (e && typeof e.number !== "undefined") { ctx.numero = e.number; }
        if (e && typeof e.name !== "undefined") { ctx.tipo = String(e.name); }
        return { "codigo": "ERRO_EXTERNO", "mensagem": (e && typeof e.message !== "undefined") ? String(e.message) : String(e), "contexto": ctx };
    }
    function capturar(fn, args) {
        try {
            return { "ok": true, "valor": fn.apply(null, args || []) };
        } catch (e) {
            return { "ok": false, "erro": normalizar(e) };
        }
    }
    function codigos() { return N.base.chaves_ordenadas(CODIGOS); }
    return { NucleoErro: NucleoErro, erro: erro, normalizar: normalizar, capturar: capturar, codigos: codigos };
})(NUCLEO);
