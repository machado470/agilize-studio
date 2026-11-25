// Resolucao de tokens - espelho de python\nucleo\tokens.py. Entrada = tokens.json GERADO por
// sistema\identidade (lido pelo adaptador e analisado com NUCLEO.json). Um resolvedor = uma marca.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.tokens = (function (N) {
    var V = N.validacao, B = N.base;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var CAMADAS = ["oficial", "padrao", "padrao (proposto)", "campanha", "provisorio"];
    var RE_NOME = /^[a-z0-9][a-z0-9\-]*$/;
    var CATEGORIAS_DE_CAMPANHA = ["cor-", "fonte-"];   // unicas familias que o gerador cria por campanha
    function categoria_de_campanha(resto) {
        var j;
        for (j = 0; j < CATEGORIAS_DE_CAMPANHA.length; j++) { if (B.comeca(resto, CATEGORIAS_DE_CAMPANHA[j])) { return true; } }
        return false;
    }
    function como_texto(x) {
        if (typeof x === "string") { return x; }
        if (typeof x === "number") { return N.json.numero_texto(x); }
        throw E("TIPO_INVALIDO", "token n\u00e3o textual dentro de um texto", { "valor": String(x) });
    }
    function criar_resolvedor(dados, opcoes) {
        var marca, T, k, ks, i, op, prov, camp = null, pref = null, mine = [], base;
        V.objeto(dados, "tokens_json", ["marca", "tokens"]);
        marca = V.texto(dados.marca, "tokens_json.marca", true);
        V.objeto(dados.tokens, "tokens_json.tokens");
        T = B.copiar(dados.tokens);                    // copia: ninguem altera a marca por fora
        ks = B.chaves(T);
        for (i = 0; i < ks.length; i++) {
            V.objeto(T[ks[i]], "token '" + ks[i] + "'", ["valor", "camada"]);
            V.um_de(T[ks[i]].camada, "token '" + ks[i] + "'.camada", CAMADAS);
        }
        op = (opcoes === null || typeof opcoes === "undefined") ? {} : opcoes;
        V.objeto(op, "opcoes");
        prov = op.permitir_provisorio === true;
        if (op.campanha !== null && typeof op.campanha !== "undefined") {
            camp = V.texto(op.campanha, "opcoes.campanha", true);
            pref = "camp-" + camp + "-";
            for (i = 0; i < ks.length; i++) { if (B.comeca(ks[i], pref)) { mine.push(ks[i]); } }
            if (mine.length === 0) {
                throw E("CAMPANHA_INEXISTENTE", "a marca '" + marca + "' n\u00e3o tem a campanha '" + camp + "'", { "marca": marca, "campanha": camp });
            }
            for (i = 0; i < mine.length; i++) {
                base = mine[i].substring(pref.length);
                if (B.tem(T, base) && B.comeca(T[base].camada, "padrao")) {
                    throw E("REGRA_DA_MARCA_PROTEGIDA", "a campanha '" + camp + "' tenta substituir '" + base + "'", { "campanha": camp, "token": base });
                }
            }
            // P1.3.2a: so 'camp-<id>-cor-*' e 'camp-<id>-fonte-*' existem; outro resto = outra campanha com id que comeca por este
            for (i = 0; i < mine.length; i++) {
                base = mine[i].substring(pref.length);
                if (!categoria_de_campanha(base)) {
                    throw E("CONFIG_INVALIDA", "token '" + mine[i] + "' torna a campanha '" + camp + "' amb\u00edgua (outra campanha com id que come\u00e7a por '" + camp + "-'?)",
                        { "campanha": camp, "token": mine[i], "motivo": "campanha_ambigua" });
                }
            }
        }
        function base_visivel(k) { return T[k].camada !== "campanha" && T[k].camada !== "provisorio"; }
        function detalhe(nome) {
            var chave = null, t;
            V.texto(nome, "nome", true);
            if (!RE_NOME.test(nome)) { throw E("VALOR_INVALIDO", "nome de token inv\u00e1lido: " + nome, { "nome": nome }); }
            if (B.comeca(nome, "camp-") || B.comeca(nome, "prov-")) {
                throw E("VALOR_INVALIDO", "pe\u00e7a pelo nome base; campanha e provis\u00f3rio s\u00e3o escolhidos nas op\u00e7\u00f5es", { "nome": nome });
            }
            if (pref !== null && B.tem(T, pref + nome)) { chave = pref + nome; }
            else if (B.tem(T, nome) && base_visivel(nome)) { chave = nome; }
            else if (B.tem(T, "prov-" + nome)) {
                if (!prov) { throw E("TOKEN_PROVISORIO", "'" + nome + "' s\u00f3 existe como provis\u00f3rio", { "nome": nome, "marca": marca }); }
                chave = "prov-" + nome;
            }
            if (chave === null) { throw E("TOKEN_INEXISTENTE", "'" + nome + "' n\u00e3o existe na marca '" + marca + "'", { "nome": nome, "marca": marca }); }
            t = T[chave];
            return { "nome": nome, "chave": chave, "valor": B.copiar(t.valor), "tipo": B.tem(t, "tipo") ? t.tipo : null,
                     "camada": t.camada, "origem": B.tem(t, "origem") ? t.origem : "" };
        }
        function valor(nome) { return detalhe(nome).valor; }
        function existe(nome) {
            try { detalhe(nome); return true; } catch (e) { return false; }
        }
        function nomes() {
            var s = {}, j;
            for (j = 0; j < ks.length; j++) {
                k = ks[j];
                if (pref !== null && B.comeca(k, pref)) { s[k.substring(pref.length)] = true; }
                else if (base_visivel(k)) { s[k] = true; }
                else if (prov && B.comeca(k, "prov-")) { s[k.substring(5)] = true; }
            }
            return B.chaves_ordenadas(s);
        }
        function resolver_referencias(obj) {
            var r, j, kk, m;
            if (B.eh_lista(obj)) {
                r = [];
                for (j = 0; j < obj.length; j++) { r.push(resolver_referencias(obj[j])); }
                return r;
            }
            if (B.eh_objeto(obj)) {
                r = {};
                for (kk in obj) { if (B.tem(obj, kk)) { r[kk] = resolver_referencias(obj[kk]); } }
                return r;
            }
            if (typeof obj === "string") {
                m = /^\{([a-z0-9][a-z0-9\-]*)\}$/.exec(obj);
                if (m) { return valor(m[1]); }
                return obj.replace(/\{([a-z0-9][a-z0-9\-]*)\}/g, function (todo, nome) { return como_texto(valor(nome)); });
            }
            return B.copiar(obj);
        }
        return {
            marca: function () { return marca; }, campanha: function () { return camp; },
            detalhe: detalhe, valor: valor, existe: existe, nomes: nomes, resolver_referencias: resolver_referencias
        };
    }
    return { CAMADAS: CAMADAS, CATEGORIAS_DE_CAMPANHA: CATEGORIAS_DE_CAMPANHA, criar_resolvedor: criar_resolvedor };
})(NUCLEO);
