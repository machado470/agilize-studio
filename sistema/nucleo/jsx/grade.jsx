// Paginas, margens, zonas seguras e grade - espelho de python\nucleo\grade.py
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.grade = (function (N) {
    var V = N.validacao, G = N.geometria;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var LADOS = ["esquerda", "topo", "direita", "base"];
    function margens(m) {
        var r = {}, i;
        if (typeof m === "number") {
            V.numero(m, "margens", 0);
            return { "esquerda": m, "topo": m, "direita": m, "base": m };
        }
        V.objeto(m, "margens", LADOS);
        for (i = 0; i < LADOS.length; i++) { r[LADOS[i]] = V.numero(m[LADOS[i]], "margens." + LADOS[i], 0); }
        return r;
    }
    function pagina(numero, largura, altura) {
        V.inteiro(numero, "numero", 1); V.numero(largura, "largura", 1); V.numero(altura, "altura", 1);
        return G.retangulo((numero - 1) * largura, 0, largura, altura);
    }
    function area_util(pag, m) {
        var p = G.validar_retangulo(pag, "pagina"), mm = margens(m);
        var lg = p.largura - mm.esquerda - mm.direita, al = p.altura - mm.topo - mm.base;
        if (lg <= 0 || al <= 0) { throw E("GEOMETRIA_INVALIDA", "margens maiores que a p\u00e1gina", { "pagina": p, "margens": mm }); }
        return G.retangulo(p.x + mm.esquerda, p.y + mm.topo, lg, al);
    }
    function colunas(area, quantidade, medianiz) {
        var a = G.validar_retangulo(area, "area"), lg, i, r = [];
        V.inteiro(quantidade, "quantidade", 1); V.numero(medianiz, "medianiz", 0);
        lg = (a.largura - medianiz * (quantidade - 1)) / quantidade;
        if (lg <= 0) { throw E("GEOMETRIA_INVALIDA", "colunas n\u00e3o cabem na \u00e1rea", { "quantidade": quantidade, "medianiz": medianiz }); }
        for (i = 0; i < quantidade; i++) { r.push(G.retangulo(a.x + i * (lg + medianiz), a.y, lg, a.altura)); }
        return r;
    }
    function vao(cols, inicio, quantidade) {
        var fim, a, b;
        V.lista(cols, "colunas", 1); V.inteiro(inicio, "inicio", 1); V.inteiro(quantidade, "quantidade", 1);
        fim = inicio + quantidade - 1;
        if (fim > cols.length) { throw E("FORA_DO_LIMITE", "v\u00e3o passa da \u00faltima coluna", { "inicio": inicio, "quantidade": quantidade, "colunas": cols.length }); }
        a = G.validar_retangulo(cols[inicio - 1]); b = G.validar_retangulo(cols[fim - 1]);
        return G.de_limites(a.x, a.y, b.x + b.largura, b.y + b.altura);
    }
    function verificar_dentro(r, zona) {
        var lr = G.limites(r), lz = G.limites(zona), i, out = [];
        var exc = { "esquerda": lz.esquerda - lr.esquerda, "topo": lz.topo - lr.topo,
                    "direita": lr.direita - lz.direita, "base": lr.base - lz.base };
        for (i = 0; i < LADOS.length; i++) {
            if (exc[LADOS[i]] > 0) { out.push({ "lado": LADOS[i], "excesso": exc[LADOS[i]] }); }
        }
        return out;
    }
    function paginas_tocadas(r, largura_pagina) {
        var rr = G.validar_retangulo(r), p1, p2, fim, out = [], i;
        V.numero(largura_pagina, "largura_pagina", 1);
        p1 = Math.floor(rr.x / largura_pagina) + 1;
        fim = rr.x + rr.largura;
        p2 = (rr.largura === 0) ? p1 : Math.ceil(fim / largura_pagina);
        for (i = p1; i <= Math.max(p1, p2); i++) { out.push(i); }
        return out;
    }
    function montar_formato(config, resolvedor) {
        var fm, n, lg, al, mg, gr, pags = [], i, p, z;
        V.objeto(config, "formato", ["id", "formato_marca", "paginas"]);
        fm = V.texto(config.formato_marca, "formato.formato_marca", true);
        n = V.inteiro(config.paginas, "formato.paginas", 1);
        lg = V.numero(resolvedor.valor("formato-" + fm + "-largura"), "largura", 1);
        al = V.numero(resolvedor.valor("formato-" + fm + "-altura"), "altura", 1);
        mg = resolvedor.valor(config.margem_token || "margem-segura");
        gr = config.grade || { "colunas": 1, "medianiz_px": 0 };
        V.objeto(gr, "formato.grade", ["colunas", "medianiz_px"]);
        for (i = 1; i <= n; i++) {
            p = pagina(i, lg, al); z = area_util(p, mg);
            pags.push({ "numero": i, "pagina": p, "zona_segura": z, "colunas": colunas(z, gr.colunas, gr.medianiz_px) });
        }
        return { "id": config.id, "marca": resolvedor.marca(), "largura": lg, "altura": al,
                 "documento": G.retangulo(0, 0, lg * n, al), "paginas": pags };
    }
    return {
        LADOS: LADOS, margens: margens, pagina: pagina, area_util: area_util, colunas: colunas, vao: vao,
        verificar_dentro: verificar_dentro, paginas_tocadas: paginas_tocadas, montar_formato: montar_formato
    };
})(NUCLEO);
