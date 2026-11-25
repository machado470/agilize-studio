// AGILIZE STUDIO - nucleo compartilhado (P1.3.2) - ES3 puro: sem APIs da Adobe, sem JSON nativo,
// sem metodos ES5 (forEach, map, indexOf de lista, trim, Object.keys, Array.isArray).
// Carregue os arquivos na ordem de ordem.txt. Unico nome global criado: NUCLEO.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.VERSAO = "1.0.0";
NUCLEO.base = (function () {
    function eh_lista(v) { return Object.prototype.toString.call(v) === "[object Array]"; }
    function eh_objeto(v) { return v !== null && typeof v === "object" && !eh_lista(v); }
    function eh_numero(v) { return typeof v === "number"; }
    function tem(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
    function chaves(o) {
        var r = [], k;
        for (k in o) { if (tem(o, k)) { r.push(k); } }
        return r;
    }
    function chaves_ordenadas(o) {
        var r = chaves(o);
        r.sort(function (a, b) { return a < b ? -1 : (a > b ? 1 : 0); });
        return r;
    }
    function copiar(v) {
        var r, i, k;
        if (eh_lista(v)) {
            r = [];
            for (i = 0; i < v.length; i++) { r.push(copiar(v[i])); }
            return r;
        }
        if (eh_objeto(v)) {
            r = {};
            for (k in v) { if (tem(v, k)) { r[k] = copiar(v[k]); } }
            return r;
        }
        return v;
    }
    function contem(lista, v) {
        var i;
        for (i = 0; i < lista.length; i++) {
            if (lista[i] === v) { return true; }
        }
        return false;
    }
    function dois(n) { return n < 10 ? "0" + String(n) : String(n); }
    function comeca(s, p) { return s.substring(0, p.length) === p; }
    function termina(s, p) { return s.length >= p.length && s.substring(s.length - p.length) === p; }
    function aparar(s) { return s.replace(/^[ \t\r\n]+/, "").replace(/[ \t\r\n]+$/, ""); }
    return {
        eh_lista: eh_lista, eh_objeto: eh_objeto, eh_numero: eh_numero, tem: tem, chaves: chaves,
        chaves_ordenadas: chaves_ordenadas, copiar: copiar, contem: contem, dois: dois,
        comeca: comeca, termina: termina, aparar: aparar
    };
})();
