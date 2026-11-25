// Identificacao e organizacao de elementos - espelho de python\nucleo\elementos.py
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.elementos = (function (N) {
    var V = N.validacao, B = N.base;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    // dobra de acentos explicita, igual a do Python (mesma ordem de caracteres)
    var DE = "\u00c1\u00c0\u00c2\u00c3\u00c4\u00c5\u00e1\u00e0\u00e2\u00e3\u00e4\u00e5\u00c7\u00e7\u00c9\u00c8\u00ca\u00cb\u00e9\u00e8\u00ea\u00eb\u00cd\u00cc\u00ce\u00cf\u00ed\u00ec\u00ee\u00ef\u00d1\u00f1\u00d3\u00d2\u00d4\u00d5\u00d6\u00d8\u00f3\u00f2\u00f4\u00f5\u00f6\u00f8\u00da\u00d9\u00db\u00dc\u00fa\u00f9\u00fb\u00fc\u00dd\u00fd\u00ff";
    var PARA = "AAAAAAaaaaaaCcEEEEeeeeIIIIiiiiNnOOOOOOooooooUUUUuuuuYyy";
    var RE_ID = /^p([0-9]{2,})-([a-z0-9]+(-[a-z0-9]+)*)-([0-9]{2,})$/;
    function slug(texto) {
        var s = "", i, c, j, cc;
        V.texto(texto, "texto");
        for (i = 0; i < texto.length; i++) {
            c = texto.charAt(i); j = DE.indexOf(c);
            if (j >= 0) { c = PARA.charAt(j); }
            cc = c.charCodeAt(0);
            if (cc >= 0x41 && cc <= 0x5A) { c = String.fromCharCode(cc + 0x20); }   // A-Z ASCII -> a-z
            s += c;
        }
        s = s.replace(/[^a-z0-9]+/g, "-").replace(/^-+/, "").replace(/-+$/, "");
        if (s === "") { throw E("VALOR_INVALIDO", "texto sem letras ou n\u00fameros utiliz\u00e1veis", { "texto": texto }); }
        return s;
    }
    function id_elemento(pagina, papel, indice) {
        V.inteiro(pagina, "pagina", 1); V.inteiro(indice, "indice", 1);
        return "p" + B.dois(pagina) + "-" + slug(papel) + "-" + B.dois(indice);
    }
    function ler_id(i) {
        var m;
        V.texto(i, "id");
        m = RE_ID.exec(i);
        if (!m) { throw E("ID_INVALIDO", "id fora do padr\u00e3o pNN-papel-NN: " + i, { "id": i }); }
        return { "pagina": parseInt(m[1], 10), "papel": m[2], "indice": parseInt(m[4], 10) };
    }
    function criar_registro() {
        var R = {}, n = 0;
        function registrar(elemento) {
            var info, z, e;
            V.objeto(elemento, "elemento", ["id"]);
            info = ler_id(elemento.id);
            if (B.tem(R, elemento.id)) { throw E("ELEMENTO_DUPLICADO", "id j\u00e1 registrado: " + elemento.id, { "id": elemento.id }); }
            z = (B.tem(elemento, "z") && elemento.z !== null) ? elemento.z : 0;
            V.inteiro(z, "elemento.z");
            e = B.copiar(elemento); e.z = z; e.pagina = info.pagina; e.papel = info.papel;
            R[e.id] = e; n++;
            return B.copiar(e);
        }
        function obter(i) {
            V.texto(i, "id");
            if (!B.tem(R, i)) { throw E("ELEMENTO_INEXISTENTE", "id n\u00e3o registrado: " + i, { "id": i }); }
            return B.copiar(R[i]);
        }
        function listar() {
            var ks = B.chaves(R), out = [], i;
            for (i = 0; i < ks.length; i++) { out.push(B.copiar(R[ks[i]])); }
            out.sort(function (a, b) {
                if (a.pagina !== b.pagina) { return a.pagina - b.pagina; }
                if (a.z !== b.z) { return a.z - b.z; }
                return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
            });
            return out;
        }
        function por_pagina() {
            var l = listar(), out = {}, i, k;
            for (i = 0; i < l.length; i++) {
                k = "p" + B.dois(l[i].pagina);
                if (!B.tem(out, k)) { out[k] = []; }
                out[k].push(l[i].id);
            }
            return out;
        }
        function quantidade() { return n; }
        return { registrar: registrar, obter: obter, listar: listar, por_pagina: por_pagina, quantidade: quantidade };
    }
    return { slug: slug, id_elemento: id_elemento, ler_id: ler_id, criar_registro: criar_registro };
})(NUCLEO);
