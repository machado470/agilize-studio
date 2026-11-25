// Cores - espelho de python\nucleo\cores.py. Luminancia/contraste com a MESMA formula de
// sistema\identidade\identidade.py (WCAG 2, limiar 0.03928); paridade conferida pelos vetores.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.cores = (function (N) {
    var V = N.validacao;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var HEXA = "0123456789ABCDEF";
    function normalizar_hex(h) {
        var s;
        V.texto(h, "cor");
        if (!/^#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$/.test(h)) { throw E("VALOR_INVALIDO", "cor hex inv\u00e1lida: " + h, { "valor": h }); }
        s = h.charAt(0) === "#" ? h.substring(1) : h;
        if (s.length === 3) {
            s = s.charAt(0) + s.charAt(0) + s.charAt(1) + s.charAt(1) + s.charAt(2) + s.charAt(2);
        }
        return "#" + s.toUpperCase();
    }
    function hex_para_rgb(h) {
        var s = normalizar_hex(h);
        return [parseInt(s.substring(1, 3), 16), parseInt(s.substring(3, 5), 16), parseInt(s.substring(5, 7), 16)];
    }
    function rgb_para_hex(rgb) {
        var i, r = "#";
        V.lista(rgb, "rgb", 3);
        if (rgb.length !== 3) { throw E("VALOR_INVALIDO", "rgb deve ter 3 canais", { "valor": N.base.copiar(rgb) }); }
        for (i = 0; i < 3; i++) {
            V.inteiro(rgb[i], "rgb[" + i + "]", 0, 255);
            r += HEXA.charAt((rgb[i] >> 4) & 15) + HEXA.charAt(rgb[i] & 15);
        }
        return r;
    }
    function canal(x) {
        x = x / 255.0;
        return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    }
    function luminancia(h) {
        var c = hex_para_rgb(h);
        return 0.2126 * canal(c[0]) + 0.7152 * canal(c[1]) + 0.0722 * canal(c[2]);
    }
    function contraste(a, b) {
        var la = luminancia(a), lb = luminancia(b), t;
        if (lb > la) { t = la; la = lb; lb = t; }
        return (la + 0.05) / (lb + 0.05);
    }
    function atende_contraste(frente, fundo, minimo) {
        var c;
        V.numero(minimo, "minimo", 1, 21);
        c = contraste(frente, fundo);
        return { "razao": N.geometria.arredondar(c, 2), "minimo": minimo, "ok": c >= minimo };
    }
    function misturar(a, b, t) {
        var ra, rb, i, r = [];
        V.numero(t, "t", 0, 1);
        ra = hex_para_rgb(a); rb = hex_para_rgb(b);
        for (i = 0; i < 3; i++) { r.push(N.geometria.arredondar(ra[i] + (rb[i] - ra[i]) * t, 0)); }
        return rgb_para_hex(r);
    }
    return {
        normalizar_hex: normalizar_hex, hex_para_rgb: hex_para_rgb, rgb_para_hex: rgb_para_hex,
        luminancia: luminancia, contraste: contraste, atende_contraste: atende_contraste, misturar: misturar
    };
})(NUCLEO);
