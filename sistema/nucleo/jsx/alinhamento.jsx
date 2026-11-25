// Alinhamento, distribuicao e empilhamento - espelho de python\nucleo\alinhamento.py
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.alinhamento = (function (N) {
    var V = N.validacao, G = N.geometria;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var HORIZONTAL = ["esquerda", "centro", "direita"], VERTICAL = ["topo", "meio", "base"];
    function alinhar(r, referencia, horizontal, vertical) {
        var a = G.validar_retangulo(r), ref = G.validar_retangulo(referencia, "referencia"), x = a.x, y = a.y;
        if (horizontal !== null && typeof horizontal !== "undefined") {
            V.um_de(horizontal, "horizontal", HORIZONTAL);
            if (horizontal === "esquerda") { x = ref.x; }
            else if (horizontal === "centro") { x = ref.x + (ref.largura - a.largura) / 2.0; }
            else { x = ref.x + ref.largura - a.largura; }
        }
        if (vertical !== null && typeof vertical !== "undefined") {
            V.um_de(vertical, "vertical", VERTICAL);
            if (vertical === "topo") { y = ref.y; }
            else if (vertical === "meio") { y = ref.y + (ref.altura - a.altura) / 2.0; }
            else { y = ref.y + ref.altura - a.altura; }
        }
        return G.retangulo(x, y, a.largura, a.altura);
    }
    function distribuir(rets, eixo, inicio, fim, modo) {
        var rs = [], i, tam, n, total = 0, pos = [], esp, p, q, saida = [];
        if (modo === null || typeof modo === "undefined") { modo = "espaco"; }
        V.lista(rets, "retangulos", 1); V.um_de(eixo, "eixo", ["x", "y"]);
        V.numero(inicio, "inicio"); V.numero(fim, "fim"); V.um_de(modo, "modo", ["espaco", "centros"]);
        if (fim < inicio) { throw E("GEOMETRIA_INVALIDA", "fim antes do in\u00edcio", { "inicio": inicio, "fim": fim }); }
        for (i = 0; i < rets.length; i++) { rs.push(G.validar_retangulo(rets[i])); }
        tam = (eixo === "x") ? "largura" : "altura";
        n = rs.length;
        if (modo === "espaco") {
            for (i = 0; i < n; i++) { total = total + rs[i][tam]; }
            if (total > fim - inicio) { throw E("GEOMETRIA_INVALIDA", "os elementos n\u00e3o cabem no intervalo", { "total": total, "intervalo": fim - inicio }); }
            if (n === 1) { pos.push(inicio + (fim - inicio - total) / 2.0); }
            else {
                esp = (fim - inicio - total) / (n - 1); p = inicio;
                for (i = 0; i < n; i++) { pos.push(p); p = p + rs[i][tam] + esp; }
            }
        } else {
            for (i = 0; i < n; i++) { pos.push(inicio + (fim - inicio) * (2 * i + 1) / (2.0 * n) - rs[i][tam] / 2.0); }
        }
        for (i = 0; i < n; i++) { q = N.base.copiar(rs[i]); q[eixo] = pos[i]; saida.push(q); }
        return saida;
    }
    function empilhar(alturas, topo, espacamento) {
        var ys = [], y = topo, i;
        V.lista(alturas, "alturas", 1); V.numero(topo, "topo"); V.numero(espacamento, "espacamento", 0);
        y = topo;
        for (i = 0; i < alturas.length; i++) {
            V.numero(alturas[i], "alturas[" + i + "]", 0); ys.push(y); y = y + alturas[i] + espacamento;
        }
        return ys;
    }
    return { alinhar: alinhar, distribuir: distribuir, empilhar: empilhar };
})(NUCLEO);
