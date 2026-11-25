// Validacao de parametros - espelho de python\nucleo\validacao.py (null/undefined = ausente)
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.validacao = (function (N) {
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    function ausente(v, nome) {
        if (v === null || typeof v === "undefined") { throw E("CAMPO_AUSENTE", "'" + nome + "' \u00e9 obrigat\u00f3rio", { "campo": nome }); }
    }
    function numero(v, nome, minimo, maximo) {
        ausente(v, nome);
        if (typeof v !== "number") { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser n\u00famero", { "campo": nome }); }
        if (!isFinite(v)) { throw E("VALOR_INVALIDO", "'" + nome + "' deve ser finito", { "campo": nome }); }
        if (minimo !== null && typeof minimo !== "undefined" && v < minimo) {
            throw E("FORA_DO_LIMITE", "'" + nome + "' menor que " + minimo, { "campo": nome, "valor": v, "minimo": minimo });
        }
        if (maximo !== null && typeof maximo !== "undefined" && v > maximo) {
            throw E("FORA_DO_LIMITE", "'" + nome + "' maior que " + maximo, { "campo": nome, "valor": v, "maximo": maximo });
        }
        return v;
    }
    function inteiro(v, nome, minimo, maximo) {
        numero(v, nome, minimo, maximo);
        if (Math.floor(v) !== v) { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser inteiro", { "campo": nome, "valor": v }); }
        return v;
    }
    function texto(v, nome, nao_vazio) {
        ausente(v, nome);
        if (typeof v !== "string") { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser texto", { "campo": nome }); }
        if (nao_vazio && N.base.aparar(v) === "") { throw E("VALOR_INVALIDO", "'" + nome + "' n\u00e3o pode ser vazio", { "campo": nome }); }
        return v;
    }
    function booleano(v, nome) {
        ausente(v, nome);
        if (typeof v !== "boolean") { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser verdadeiro/falso", { "campo": nome }); }
        return v;
    }
    function um_de(v, nome, opcoes) {
        ausente(v, nome);
        if (N.base.contem(opcoes, v)) { return v; }
        throw E("VALOR_INVALIDO", "'" + nome + "' fora das op\u00e7\u00f5es", { "campo": nome, "valor": v, "opcoes": N.base.copiar(opcoes) });
    }
    function objeto(v, nome, obrigatorios) {
        var i, c;
        ausente(v, nome);
        if (!N.base.eh_objeto(v)) { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser objeto", { "campo": nome }); }
        obrigatorios = obrigatorios || [];
        for (i = 0; i < obrigatorios.length; i++) {
            c = obrigatorios[i];
            if (!N.base.tem(v, c) || v[c] === null || typeof v[c] === "undefined") {
                throw E("CAMPO_AUSENTE", "'" + nome + "." + c + "' \u00e9 obrigat\u00f3rio", { "campo": nome + "." + c });
            }
        }
        return v;
    }
    function lista(v, nome, min_itens) {
        ausente(v, nome);
        if (!N.base.eh_lista(v)) { throw E("TIPO_INVALIDO", "'" + nome + "' deve ser lista", { "campo": nome }); }
        min_itens = min_itens || 0;
        if (v.length < min_itens) { throw E("FORA_DO_LIMITE", "'" + nome + "' precisa de " + min_itens + " item(ns)", { "campo": nome, "minimo": min_itens }); }
        return v;
    }
    return { numero: numero, inteiro: inteiro, texto: texto, booleano: booleano, um_de: um_de, objeto: objeto, lista: lista };
})(NUCLEO);
