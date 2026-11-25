// Executor dos vetores compartilhados no ES3 (independente do motor). O host fornece ler_json(caminho_relativo).
// Saída no mesmo formato de testes\nucleo\vetores_py.py.  ES3 puro e ASCII.
function executar_vetores(N, vetores, ler_json) {
    var B = N.base, res = [], i;
    function preparar(x) {
        var r, k, ks;
        if (B.eh_lista(x)) {
            r = [];
            for (k = 0; k < x.length; k++) { r.push(preparar(x[k])); }
            return r;
        }
        if (B.eh_objeto(x)) {
            ks = B.chaves(x);
            if (ks.length === 1 && ks[0] === "$arquivo") { return ler_json(x["$arquivo"]); }
            if (ks.length === 1 && ks[0] === "$resolvedor") {
                return N.tokens.criar_resolvedor(ler_json(x["$resolvedor"].arquivo), x["$resolvedor"].opcoes);
            }
            if (ks.length === 1 && ks[0] === "$double") { return montar_double(x["$double"]); }
            if (ks.length === 1 && ks[0] === "$erro") { return N.erros.erro(x["$erro"][0], x["$erro"][1], x["$erro"][2]); }
            r = {};
            for (k = 0; k < ks.length; k++) { r[ks[k]] = preparar(x[ks[k]]); }
            return r;
        }
        return x;
    }
    function montar_double(p) {         // sinal * (hi*2^26 + lo) * 2^e, exato (sem ler texto)
        var v = p[1] * 67108864 + p[2], e = p[3];
        while (e > 0) { v = v * 2; e--; }
        while (e < 0) { v = v / 2; e++; }
        return p[0] * v;
    }
    function codigo(e) { return N.erros.normalizar(e).codigo; }
    for (i = 0; i < vetores.length; i++) {
        var v = vetores[i], partes = v.f.split("."), fn, r, obj, j, saida;
        try {
            fn = N[partes[0]][partes[1]];
            if (typeof fn !== "function") { throw N.erros.erro("VALOR_INVALIDO", "funcao inexistente: " + v.f); }
            r = fn.apply(null, preparar(v.a));
            if (B.tem(v, "m")) {
                obj = r; r = [];
                for (j = 0; j < v.m.length; j++) {
                    try {
                        saida = obj[v.m[j][0]].apply(obj, preparar(v.m[j][1]));
                        r.push({ "r": (typeof saida === "undefined") ? null : saida });
                    } catch (e2) { r.push({ "erro": codigo(e2) }); }
                }
            }
            res.push({ "id": v.id, "r": (typeof r === "undefined") ? null : r });
        } catch (e) {
            res.push({ "id": v.id, "erro": codigo(e) });
        }
    }
    return res;
}
