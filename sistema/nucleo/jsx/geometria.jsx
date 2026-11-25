// Geometria e unidades - espelho de python\nucleo\geometria.py. Retangulo = {x, y, largura, altura} em px.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.geometria = (function (N) {
    var V = N.validacao;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var UNIDADES = ["px", "pt", "mm", "cm", "in"];
    var POR_POLEGADA = { "pt": 72.0, "mm": 25.4, "cm": 2.54, "in": 1.0 };
    function arredondar(x, casas) {
        var f, s;
        if (typeof casas === "undefined" || casas === null) { casas = 0; }
        V.numero(x, "valor"); V.inteiro(casas, "casas", 0, 10);
        f = Math.pow(10, casas);
        s = x < 0 ? -1 : 1;
        return s * Math.floor(Math.abs(x) * f + 0.5) / f;
    }
    function converter(valor, de, para, ppi) {
        var pol, i, par = [["de", de], ["para", para]];
        if (typeof ppi === "undefined" || ppi === null) { ppi = 72; }
        V.numero(valor, "valor");
        for (i = 0; i < par.length; i++) {
            V.texto(par[i][1], par[i][0]);
            if (!N.base.contem(UNIDADES, par[i][1])) {
                throw E("UNIDADE_INVALIDA", "unidade '" + par[i][1] + "' desconhecida", { "campo": par[i][0], "valor": par[i][1], "opcoes": N.base.copiar(UNIDADES) });
            }
        }
        V.numero(ppi, "ppi", 1);
        if (de === para) { return valor; }
        pol = (de === "px") ? valor / ppi : valor / POR_POLEGADA[de];
        return (para === "px") ? pol * ppi : pol * POR_POLEGADA[para];
    }
    function retangulo(x, y, largura, altura) {
        V.numero(x, "x"); V.numero(y, "y"); V.numero(largura, "largura"); V.numero(altura, "altura");
        if (largura < 0 || altura < 0) {
            throw E("GEOMETRIA_INVALIDA", "largura e altura n\u00e3o podem ser negativas", { "largura": largura, "altura": altura });
        }
        return { "x": x, "y": y, "largura": largura, "altura": altura };
    }
    function validar_retangulo(r, nome) {
        V.objeto(r, nome || "retangulo", ["x", "y", "largura", "altura"]);
        return retangulo(r.x, r.y, r.largura, r.altura);
    }
    function de_limites(esquerda, topo, direita, base) {
        V.numero(esquerda, "esquerda"); V.numero(topo, "topo"); V.numero(direita, "direita"); V.numero(base, "base");
        if (direita < esquerda || base < topo) {
            throw E("GEOMETRIA_INVALIDA", "limites invertidos", { "esquerda": esquerda, "topo": topo, "direita": direita, "base": base });
        }
        return { "x": esquerda, "y": topo, "largura": direita - esquerda, "altura": base - topo };
    }
    function limites(r) {
        r = validar_retangulo(r);
        return { "esquerda": r.x, "topo": r.y, "direita": r.x + r.largura, "base": r.y + r.altura };
    }
    function centro(r) {
        r = validar_retangulo(r);
        return { "x": r.x + r.largura / 2.0, "y": r.y + r.altura / 2.0 };
    }
    function deslocar(r, dx, dy) {
        r = validar_retangulo(r); V.numero(dx, "dx"); V.numero(dy, "dy");
        return { "x": r.x + dx, "y": r.y + dy, "largura": r.largura, "altura": r.altura };
    }
    function uniao(rets) {
        var i, l, e, t, d, b;
        V.lista(rets, "retangulos", 1);
        for (i = 0; i < rets.length; i++) {
            l = limites(rets[i]);
            if (i === 0) { e = l.esquerda; t = l.topo; d = l.direita; b = l.base; }
            else {
                e = Math.min(e, l.esquerda); t = Math.min(t, l.topo);
                d = Math.max(d, l.direita); b = Math.max(b, l.base);
            }
        }
        return de_limites(e, t, d, b);
    }
    function intersecao(a, b) {
        var la = limites(a), lb = limites(b);
        var e = Math.max(la.esquerda, lb.esquerda), t = Math.max(la.topo, lb.topo);
        var d = Math.min(la.direita, lb.direita), ba = Math.min(la.base, lb.base);
        if (d <= e || ba <= t) { return null; }
        return de_limites(e, t, d, ba);
    }
    function contem(externo, interno) {
        var le = limites(externo), li = limites(interno);
        return li.esquerda >= le.esquerda && li.topo >= le.topo && li.direita <= le.direita && li.base <= le.base;
    }
    function escala_para_caber(largura, altura, max_largura, max_altura, ampliacao_max_pct) {
        if (typeof ampliacao_max_pct === "undefined" || ampliacao_max_pct === null) { ampliacao_max_pct = 100; }
        V.numero(largura, "largura"); V.numero(altura, "altura");
        if (largura <= 0 || altura <= 0) {
            throw E("GEOMETRIA_INVALIDA", "tamanho original deve ser positivo", { "largura": largura, "altura": altura });
        }
        V.numero(max_largura, "max_largura", 0); V.numero(max_altura, "max_altura", 0);
        V.numero(ampliacao_max_pct, "ampliacao_max_pct", 0);
        return Math.min(max_largura / largura, max_altura / altura, ampliacao_max_pct / 100.0);
    }
    return {
        UNIDADES: UNIDADES, arredondar: arredondar, converter: converter, retangulo: retangulo,
        validar_retangulo: validar_retangulo, de_limites: de_limites, limites: limites, centro: centro,
        deslocar: deslocar, uniao: uniao, intersecao: intersecao, contem: contem, escala_para_caber: escala_para_caber
    };
})(NUCLEO);
