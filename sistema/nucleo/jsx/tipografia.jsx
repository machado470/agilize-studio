// Regras tipograficas - espelho de python\nucleo\tipografia.py (limites vem dos tokens 'tipo-*' da marca)
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.tipografia = (function (N) {
    var V = N.validacao, B = N.base;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var SUFIXOS = ["ideal-max", "max-linhas", "min", "max", "ideal"];
    function regras_de_tokens(resolvedor) {
        var regras = {}, nomes = resolvedor.nomes(), i, j, nome, suf, papel;
        for (i = 0; i < nomes.length; i++) {
            nome = nomes[i];
            if (!B.comeca(nome, "tipo-")) { continue; }
            for (j = 0; j < SUFIXOS.length; j++) {
                suf = SUFIXOS[j];
                if (B.termina(nome, "-" + suf) && nome.length > 5 + suf.length + 1) {
                    papel = nome.substring(5, nome.length - suf.length - 1);
                    if (!B.tem(regras, papel)) { regras[papel] = {}; }
                    regras[papel][suf.replace("-", "_")] = resolvedor.valor(nome);
                    break;
                }
            }
        }
        return regras;
    }
    function regra(regras, papel) {
        V.objeto(regras, "regras"); V.texto(papel, "papel", true);
        if (!B.tem(regras, papel)) { throw E("VALOR_INVALIDO", "papel tipogr\u00e1fico sem regra na marca: " + papel, { "papel": papel, "papeis": B.chaves_ordenadas(regras) }); }
        return regras[papel];
    }
    function achado(nivel, codigo, papel, valor, limite) {
        return { "nivel": nivel, "codigo": codigo, "papel": papel, "valor": valor, "limite": limite };
    }
    function verificar_tamanho(regras, papel, tamanho_px) {
        var r = regra(regras, papel), out = [];
        V.numero(tamanho_px, "tamanho_px", 0);
        if (B.tem(r, "min") && tamanho_px < r.min) { out.push(achado("erro", "ABAIXO_DO_MINIMO", papel, tamanho_px, r.min)); }
        if (B.tem(r, "max") && tamanho_px > r.max) { out.push(achado("erro", "ACIMA_DO_MAXIMO", papel, tamanho_px, r.max)); }
        else if (B.tem(r, "ideal_max") && tamanho_px > r.ideal_max) { out.push(achado("aviso", "ACIMA_DO_IDEAL", papel, tamanho_px, r.ideal_max)); }
        return out;
    }
    function verificar_linhas(regras, papel, linhas) {
        var r = regra(regras, papel);
        V.inteiro(linhas, "linhas", 0);
        if (B.tem(r, "max_linhas") && linhas > r.max_linhas) { return [achado("erro", "LINHAS_DEMAIS", papel, linhas, r.max_linhas)]; }
        return [];
    }
    function ajustar_ao_espaco(tamanho, largura_medida, largura_disponivel, minimo, passo) {
        var par, i, alvo, ajustado, AR = N.geometria.arredondar;
        if (passo === null || typeof passo === "undefined") { passo = 1; }
        V.numero(tamanho, "tamanho"); V.numero(largura_medida, "largura_medida"); V.numero(largura_disponivel, "largura_disponivel");
        V.numero(minimo, "minimo", 0); V.numero(passo, "passo");
        par = [["tamanho", tamanho], ["largura_medida", largura_medida], ["largura_disponivel", largura_disponivel], ["passo", passo]];
        for (i = 0; i < par.length; i++) {
            if (par[i][1] <= 0) { throw E("FORA_DO_LIMITE", "'" + par[i][0] + "' deve ser positivo", { "campo": par[i][0], "valor": par[i][1] }); }
        }
        if (largura_medida <= largura_disponivel) { return tamanho; }
        alvo = tamanho * largura_disponivel / largura_medida;
        ajustado = AR(Math.floor(alvo / passo) * passo, 4);
        if (ajustado < minimo) {
            throw E("TEXTO_NAO_CABE", "o texto precisaria de " + AR(alvo, 2) + " px (m\u00ednimo " + minimo + ")", { "necessario": AR(alvo, 4), "minimo": minimo });
        }
        return ajustado;
    }
    function rastreamento_px(milesimos_em, tamanho_px) {
        V.numero(milesimos_em, "milesimos_em"); V.numero(tamanho_px, "tamanho_px", 0);
        return milesimos_em * tamanho_px / 1000.0;
    }
    function entrelinha_px(tamanho_px, fator) {
        V.numero(tamanho_px, "tamanho_px", 0); V.numero(fator, "fator", 0);
        return N.geometria.arredondar(tamanho_px * fator, 2);
    }
    return {
        regras_de_tokens: regras_de_tokens, verificar_tamanho: verificar_tamanho, verificar_linhas: verificar_linhas,
        ajustar_ao_espaco: ajustar_ao_espaco, rastreamento_px: rastreamento_px, entrelinha_px: entrelinha_px
    };
})(NUCLEO);
