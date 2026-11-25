// JSON para ES3 (o Photoshop 2021 nao tem JSON nativo). analisar = JSON estrito, sem eval.
// serializar = forma canonica: chaves em ordem, ASCII puro (\uXXXX) - igual a python\nucleo\jsonc.py
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.json = (function (N) {
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var HEX = "0123456789abcdef";
    function hex4(c) {
        return "\\u" + HEX.charAt((c >> 12) & 15) + HEX.charAt((c >> 8) & 15) + HEX.charAt((c >> 4) & 15) + HEX.charAt(c & 15);
    }
    function texto_json(s) {
        var r = "\"", i, c, ch;
        for (i = 0; i < s.length; i++) {
            ch = s.charAt(i); c = s.charCodeAt(i);
            if (ch === "\"") { r += "\\\""; }
            else if (ch === "\\") { r += "\\\\"; }
            else if (c === 10) { r += "\\n"; }
            else if (c === 13) { r += "\\r"; }
            else if (c === 9) { r += "\\t"; }
            else if (c === 8) { r += "\\b"; }
            else if (c === 12) { r += "\\f"; }
            else if (c < 32 || c > 127) { r += hex4(c); }
            else { r += ch; }
        }
        return r + "\"";
    }
    // Numero -> texto no formato do Number#toString do ECMAScript: os digitos MAIS CURTOS que identificam o
    // numero (igual ao repr do Python; ver jsonc.numero_texto). Algoritmo de Steele & White / Burger & Dybvig
    // ("free-format"), todo em inteiros exatos. Nao usa String/toPrecision/Number para os digitos: no ExtendScript
    // do Photoshop 22.5 (medido em 2026-11-25) String para em 15 digitos, toPrecision erra negativos e a leitura
    // de textos com 16-17 digitos nem sempre e exata.
    var BASE = 10000000;
    function g_de(m) {                            // inteiro exato < 2^53 -> limbs base 1e7 (menos significativo primeiro)
        var g = [];
        while (m > 0) { g.push(m % BASE); m = Math.floor(m / BASE); }
        return g;
    }
    function g_vezes(g, k) {                      // novo g * k (k pequeno)
        var r = [], i, x, vai = 0;
        for (i = 0; i < g.length; i++) { x = g[i] * k + vai; r.push(x % BASE); vai = Math.floor(x / BASE); }
        while (vai > 0) { r.push(vai % BASE); vai = Math.floor(vai / BASE); }
        return r;
    }
    function g_vezes_pot(g, base, e) {            // g * base^e, por multiplicacoes pequenas exatas
        while (e > 0) { g = g_vezes(g, base); e--; }
        return g;
    }
    function g_soma(a, b) {
        var r = [], i, x, vai = 0, n = Math.max(a.length, b.length);
        for (i = 0; i < n; i++) { x = (i < a.length ? a[i] : 0) + (i < b.length ? b[i] : 0) + vai; r.push(x % BASE); vai = x >= BASE ? 1 : 0; }
        if (vai) { r.push(vai); }
        return r;
    }
    function g_sub(a, b) {                        // a - b, com a >= b
        var r = [], i, x, emp = 0;
        for (i = 0; i < a.length; i++) {
            x = a[i] - (i < b.length ? b[i] : 0) - emp;
            if (x < 0) { x += BASE; emp = 1; } else { emp = 0; }
            r.push(x);
        }
        while (r.length > 0 && r[r.length - 1] === 0) { r.pop(); }
        return r;
    }
    function g_cmp(a, b) {
        var i;
        if (a.length !== b.length) { return a.length < b.length ? -1 : 1; }
        for (i = a.length - 1; i >= 0; i--) { if (a[i] !== b[i]) { return a[i] < b[i] ? -1 : 1; } }
        return 0;
    }
    function digitos_curtos(x) {                  // x > 0 finito -> {d: "digitos", n: k} com x ~ 0.d1d2... x 10^k
        var f = x, e = 0, par, r, s, mm, mp, k, d, dig = "", t1, t2;
        while (f >= 9007199254740992) { f = f / 2; e++; }               // divisoes por 2 exatas
        while (f !== Math.floor(f)) { f = f * 2; e--; }                 // multiplicacoes por 2 exatas
        while (f < 4503599627370496 && e > -1074) { f = f * 2; e--; }   // normaliza: 2^52 <= f < 2^53
        par = (f % 2) === 0;                       // mantissa par: limites inclusivos (leitura meio-para-par)
        if (e >= 0) {
            if (f !== 4503599627370496) { r = g_vezes_pot(g_de(f), 2, e + 1); s = [2]; mp = g_vezes_pot([1], 2, e); mm = mp; }
            else { r = g_vezes_pot(g_de(f), 2, e + 2); s = [4]; mp = g_vezes_pot([1], 2, e + 1); mm = g_vezes_pot([1], 2, e); }
        } else {
            if (e === -1074 || f !== 4503599627370496) { r = g_vezes(g_de(f), 2); s = g_vezes_pot([1], 2, 1 - e); mp = [1]; mm = [1]; }
            else { r = g_vezes(g_de(f), 4); s = g_vezes_pot([1], 2, 2 - e); mp = [2]; mm = [1]; }
        }
        k = Math.ceil(Math.log(x) / Math.LN10 - 1e-10);
        if (k >= 0) { s = g_vezes_pot(s, 10, k); }
        else { r = g_vezes_pot(r, 10, -k); mp = g_vezes_pot(mp, 10, -k); mm = g_vezes_pot(mm, 10, -k); }
        // corrige a estimativa de k: s*10^(k-1) <= r+m+ < s*10^k  (com <= / < trocados se par)
        while (par ? g_cmp(g_soma(r, mp), s) >= 0 : g_cmp(g_soma(r, mp), s) > 0) { s = g_vezes(s, 10); k++; }
        while (par ? g_cmp(g_vezes(g_soma(r, mp), 10), s) < 0 : g_cmp(g_vezes(g_soma(r, mp), 10), s) <= 0) {
            r = g_vezes(r, 10); mp = g_vezes(mp, 10); mm = g_vezes(mm, 10); k--;
        }
        while (true) {
            r = g_vezes(r, 10); mp = g_vezes(mp, 10); mm = g_vezes(mm, 10);
            d = 0;
            while (g_cmp(r, s) >= 0) { r = g_sub(r, s); d++; }
            t1 = par ? g_cmp(r, mm) <= 0 : g_cmp(r, mm) < 0;
            t2 = par ? g_cmp(g_soma(r, mp), s) >= 0 : g_cmp(g_soma(r, mp), s) > 0;
            if (!t1 && !t2) { dig += String(d); continue; }
            if (t1 && !t2) { dig += String(d); }
            else if (!t1 && t2) { dig += String(d + 1); }
            else { dig += String(g_cmp(g_vezes(r, 2), s) < 0 ? d : d + 1); }
            break;
        }
        return { "d": dig, "n": k };
    }
    function numero_texto(v) {
        var neg, x, c, d, n, k, e, r;
        if (typeof v !== "number") { throw E("TIPO_INVALIDO", "esperado n\u00famero"); }
        if (!isFinite(v)) { throw E("VALOR_INVALIDO", "JSON n\u00e3o aceita NaN/Infinito"); }
        if (v === 0) { return "0"; }
        neg = v < 0; x = neg ? -v : v;
        if (x === Math.floor(x) && x < 1e15) { return (neg ? "-" : "") + String(x); }   // inteiro: 15 digitos bastam
        c = digitos_curtos(x);
        d = c.d.replace(/0+$/, ""); n = c.n; k = d.length;
        if (k <= n && n <= 21) {
            r = d;
            while (r.length < n) { r += "0"; }
        } else if (0 < n && n <= 21) {
            r = d.substring(0, n) + "." + d.substring(n);
        } else if (-6 < n && n <= 0) {
            r = "0.";
            for (e = 0; e < -n; e++) { r += "0"; }
            r += d;
        } else {
            e = n - 1;
            r = d.charAt(0) + (k > 1 ? "." + d.substring(1) : "") + "e" + (e >= 0 ? "+" : "-") + String(e < 0 ? -e : e);
        }
        return (neg ? "-" : "") + r;
    }
    // Texto JSON de numero -> numero, com arredondamento correto. Caminho rapido de Clinger (ate 15 digitos e
    // expoente decimal de -22 a 22: UMA operacao IEEE, exata). Fora dele: palpite do motor + correcao exata para
    // o double mais proximo (comparacao com os pontos medios em inteiros grandes). Medido no ExtendScript do
    // PS 22.5: Number("123456789.12345679") devolve o double vizinho; perto de 1e-308 devolve 0.
    // Faixa aceita (igual no Python): 0 ou 1e-300 <= |x| <= 1e300.
    var P53 = 9007199254740992, P52 = 4503599627370496;
    function montar(f, e) {                       // f * 2^e exato (intermediarios sempre >= resultado: sem subnormais)
        var x = f;
        while (e > 0) { x = x * 2; e--; }
        while (e < 0) { x = x / 2; e++; }
        return x;
    }
    function decompor(x) {                        // x > 0 normal -> {f, e} com 2^52 <= f < 2^53 e x = f * 2^e
        var f = x, e = 0;
        while (f >= P53) { f = f / 2; e++; }
        while (f < P52) { f = f * 2; e--; }
        while (f !== Math.floor(f)) { f = f * 2; e--; }
        return { "f": f, "e": e };
    }
    function cmp_dec_bin(D, k, P, q) {            // compara D*10^k com P*2^q (D, P inteiros grandes)
        var esq = D, dir = P;
        if (k >= 0) { esq = g_vezes_pot(esq, 10, k); } else { dir = g_vezes_pot(dir, 10, -k); }
        if (q >= 0) { dir = g_vezes_pot(dir, 2, q); } else { esq = g_vezes_pot(esq, 2, -q); }
        return g_cmp(esq, dir);
    }
    function ler_numero(txt, falha) {
        var neg = txt.charAt(0) === "-", s = neg ? txt.substring(1) : txt, ie, mant, ex, ponto, dig, k, i, D, x, a, c, U, L, voltas, absx;
        ie = s.search(/[eE]/);
        mant = ie >= 0 ? s.substring(0, ie) : s;
        ex = ie >= 0 ? parseInt(s.substring(ie + 1), 10) : 0;
        ponto = mant.indexOf(".");
        dig = ponto >= 0 ? mant.substring(0, ponto) + mant.substring(ponto + 1) : mant;
        k = ex - (ponto >= 0 ? mant.length - ponto - 1 : 0);
        dig = dig.replace(/^0+/, "");
        if (dig === "") { return neg ? -0 : 0; }
        while (dig.charAt(dig.length - 1) === "0") { dig = dig.substring(0, dig.length - 1); k++; }
        if (dig.length <= 15 && k >= -22 && k <= 22) {
            x = 0;
            for (i = 0; i < dig.length; i++) { x = x * 10 + (dig.charCodeAt(i) - 48); }
            a = 1;
            for (i = 0; i < (k < 0 ? -k : k); i++) { a = a * 10; }
            x = k < 0 ? x / a : x * a;
        } else {
            // palpite SEM Number(): 15 primeiros digitos exatos * potencias de 10 exatas (erro de poucos ulps)
            if (dig.length + k > 301 || dig.length + k < -299) { throw falha("n\u00famero fora da faixa suportada (1e-300 a 1e300)"); }
            x = 0;
            for (i = 0; i < dig.length && i < 15; i++) { x = x * 10 + (dig.charCodeAt(i) - 48); }
            a = k + (dig.length > 15 ? dig.length - 15 : 0);
            while (a > 22) { x = x * 1e22; a -= 22; }
            while (a < -22) { x = x / 1e22; a += 22; }
            c = 1;
            for (i = 0; i < (a < 0 ? -a : a); i++) { c = c * 10; }
            x = a < 0 ? x / c : x * c;
            if (!(x > 0 && x < Infinity)) { throw falha("n\u00famero fora da faixa suportada (1e-300 a 1e300)"); }   // a faixa exata e conferida no fim
            D = [];
            for (i = dig.length; i > 0; i -= 7) { D.push(parseInt(dig.substring(Math.max(0, i - 7), i), 10)); }
            for (voltas = 0; voltas < 64; voltas++) {
                c = decompor(x);
                U = g_soma(g_vezes(g_de(c.f), 2), [1]);                                   // (2f+1) * 2^(e-1)
                a = cmp_dec_bin(D, k, U, c.e - 1);
                if (a > 0 || (a === 0 && c.f % 2 === 1)) {
                    x = (c.f + 1 === P53) ? montar(P52, c.e + 1) : montar(c.f + 1, c.e);
                    if (a === 0) { break; }
                    continue;
                }
                if (c.f === P52) { L = g_sub(g_vezes(g_de(c.f), 4), [1]); a = cmp_dec_bin(D, k, L, c.e - 2); }   // (4f-1) * 2^(e-2)
                else { L = g_sub(g_vezes(g_de(c.f), 2), [1]); a = cmp_dec_bin(D, k, L, c.e - 1); }             // (2f-1) * 2^(e-1)
                if (a < 0 || (a === 0 && c.f % 2 === 1)) {
                    x = (c.f === P52) ? montar(P53 - 1, c.e - 1) : montar(c.f - 1, c.e);
                    if (a === 0) { break; }
                    continue;
                }
                break;
            }
        }
        absx = x;
        if (absx !== 0 && !(absx >= 1e-300 && absx <= 1e300)) { throw falha("n\u00famero fora da faixa suportada (1e-300 a 1e300)"); }
        return neg ? -x : x;
    }
    function serializar(v) {
        var i, ks, partes;
        if (v === null) { return "null"; }
        if (v === true) { return "true"; }
        if (v === false) { return "false"; }
        if (typeof v === "number") { return numero_texto(v); }
        if (typeof v === "string") { return texto_json(v); }
        if (N.base.eh_lista(v)) {
            partes = [];
            for (i = 0; i < v.length; i++) { partes.push(serializar(v[i])); }
            return "[" + partes.join(",") + "]";
        }
        if (N.base.eh_objeto(v)) {
            ks = N.base.chaves_ordenadas(v); partes = [];
            for (i = 0; i < ks.length; i++) {
                if (typeof v[ks[i]] !== "undefined" && typeof v[ks[i]] !== "function") {
                    partes.push(texto_json(ks[i]) + ":" + serializar(v[ks[i]]));
                }
            }
            return "{" + partes.join(",") + "}";
        }
        throw E("TIPO_INVALIDO", "valor n\u00e3o serializ\u00e1vel", { "tipo": typeof v });
    }

    function analisar(t) {
        var p = 0, r;
        if (typeof t !== "string") { throw E("TIPO_INVALIDO", "JSON deve ser texto"); }
        if (t.charCodeAt(0) === 0xFEFF) { t = t.substring(1); }
        function falha(m) { return E("JSON_INVALIDO", m + " (posi\u00e7\u00e3o " + p + ")", { "posicao": p }); }
        function espaco() {
            var c = t.charAt(p);
            while (c === " " || c === "\t" || c === "\n" || c === "\r") { p++; c = t.charAt(p); }
        }
        function valor() {
            var c;
            espaco(); c = t.charAt(p);
            if (c === "{") { return objeto(); }
            if (c === "[") { return lista(); }
            if (c === "\"") { return texto(); }
            if (c === "-" || (c >= "0" && c <= "9")) { return numero(); }
            if (t.substring(p, p + 4) === "true") { p += 4; return true; }
            if (t.substring(p, p + 5) === "false") { p += 5; return false; }
            if (t.substring(p, p + 4) === "null") { p += 4; return null; }
            throw falha("valor inesperado");
        }
        function objeto() {
            var o = {}, k;
            p++; espaco();
            if (t.charAt(p) === "}") { p++; return o; }
            while (true) {
                espaco();
                if (t.charAt(p) !== "\"") { throw falha("esperado nome entre aspas"); }
                k = texto(); espaco();
                if (t.charAt(p) !== ":") { throw falha("esperado ':'"); }
                if (k === "__proto__") { throw falha("chave '__proto__' n\u00e3o permitida"); }
                if (N.base.tem(o, k)) { throw falha("chave repetida: " + k.substring(0, 40)); }
                p++;
                o[k] = valor(); espaco();
                if (t.charAt(p) === ",") { p++; continue; }
                if (t.charAt(p) === "}") { p++; return o; }
                throw falha("esperado ',' ou '}'");
            }
        }
        function lista() {
            var a = [];
            p++; espaco();
            if (t.charAt(p) === "]") { p++; return a; }
            while (true) {
                a.push(valor()); espaco();
                if (t.charAt(p) === ",") { p++; continue; }
                if (t.charAt(p) === "]") { p++; return a; }
                throw falha("esperado ',' ou ']'");
            }
        }
        function texto() {
            var s = "", c, h;
            p++;
            while (p < t.length) {
                c = t.charAt(p);
                if (c === "\"") { p++; return s; }
                if (c === "\\") {
                    p++; c = t.charAt(p);
                    if (c === "\"" || c === "\\" || c === "/") { s += c; }
                    else if (c === "n") { s += "\n"; }
                    else if (c === "r") { s += "\r"; }
                    else if (c === "t") { s += "\t"; }
                    else if (c === "b") { s += "\b"; }
                    else if (c === "f") { s += "\f"; }
                    else if (c === "u") {
                        h = t.substring(p + 1, p + 5);
                        if (!/^[0-9a-fA-F]{4}$/.test(h)) { throw falha("escape de unicode inv\u00e1lido"); }
                        s += String.fromCharCode(parseInt(h, 16)); p += 4;
                    } else { throw falha("escape inv\u00e1lido"); }
                    p++;
                } else {
                    if (t.charCodeAt(p) < 32) { throw falha("caractere de controle dentro de texto"); }
                    s += c; p++;
                }
            }
            throw falha("texto sem fim");
        }
        function numero() {
            var m = /^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+\-]?[0-9]+)?/.exec(t.substring(p));
            if (!m) { throw falha("n\u00famero inv\u00e1lido"); }
            p += m[0].length;
            return ler_numero(m[0], falha);
        }
        r = valor();
        espaco();
        if (p < t.length) { throw falha("conte\u00fado depois do fim"); }
        return r;
    }
    return { serializar: serializar, analisar: analisar, numero_texto: numero_texto };
})(NUCLEO);
