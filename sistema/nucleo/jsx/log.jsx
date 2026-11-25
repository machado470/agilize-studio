// Log estruturado e rastreabilidade - espelho de python\nucleo\log.py. O nucleo nao le o relogio:
// carimbo e instante vem do chamador (adaptador). Hash curto = FNV-1a 32 bits sobre UTF-8.
var NUCLEO = (typeof NUCLEO !== "undefined") ? NUCLEO : {};
NUCLEO.log = (function (N) {
    var V = N.validacao, B = N.base;
    function E(c, m, x) { return N.erros.erro(c, m, x); }
    var NIVEIS = ["info", "aviso", "erro"];
    function utf8(s) {
        var b = [], i, c, d;
        for (i = 0; i < s.length; i++) {
            c = s.charCodeAt(i);
            if (c >= 0xD800 && c <= 0xDBFF && i + 1 < s.length) {
                d = s.charCodeAt(i + 1);
                if (d >= 0xDC00 && d <= 0xDFFF) { c = 0x10000 + ((c - 0xD800) * 1024) + (d - 0xDC00); i++; }
            }
            if (c < 0x80) { b.push(c); }
            else if (c < 0x800) { b.push(0xC0 | (c >> 6), 0x80 | (c & 63)); }
            else if (c < 0x10000) { b.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63)); }
            else { b.push(0xF0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63)); }
        }
        return b;
    }
    function hash_curto(texto) {
        var h = 0x811C9DC5, b, i, s;
        V.texto(texto, "texto");
        b = utf8(texto);
        for (i = 0; i < b.length; i++) {
            h = h ^ b[i];
            // h * 16777619 mod 2^32 sem perder precisao (o numero do JS so tem 53 bits)
            h = (h + (h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24)) >>> 0;
        }
        s = (h >>> 0).toString(16);
        while (s.length < 8) { s = "0" + s; }
        return s;
    }
    function id_execucao(carimbo, entrada) {
        V.texto(carimbo, "carimbo");
        if (!/^[0-9]{8}-[0-9]{6}$/.test(carimbo)) { throw E("VALOR_INVALIDO", "carimbo deve ser AAAAMMDD-HHMMSS", { "carimbo": carimbo }); }
        return carimbo + "-" + hash_curto(V.texto(entrada, "entrada"));
    }
    function criar_log(id_exec, relogio) {
        var ent = [];
        V.texto(id_exec, "id_execucao");
        if (!/^[0-9]{8}-[0-9]{6}-[0-9a-f]{8}$/.test(id_exec)) { throw E("VALOR_INVALIDO", "id de execu\u00e7\u00e3o fora do padr\u00e3o", { "id_execucao": id_exec }); }
        function registrar(nivel, etapa, evento, dados) {
            var e;
            V.um_de(nivel, "nivel", NIVEIS); V.texto(etapa, "etapa", true); V.texto(evento, "evento", true);
            if (dados !== null && typeof dados !== "undefined") { V.objeto(dados, "dados"); }
            e = { "seq": ent.length + 1, "id_execucao": id_exec, "nivel": nivel, "etapa": etapa, "evento": evento,
                  "dados": B.copiar((dados === null || typeof dados === "undefined") ? {} : dados) };
            if (typeof relogio === "function") { e.instante = V.texto(relogio(), "instante"); }
            ent.push(e);
            return B.copiar(e);
        }
        function registrar_erro(etapa, excecao) {
            var n = N.erros.normalizar(excecao);
            return registrar("erro", etapa, n.codigo, n);
        }
        function entradas() { return B.copiar(ent); }
        function contagem() {
            var c = { "info": 0, "aviso": 0, "erro": 0 }, i;
            for (i = 0; i < ent.length; i++) { c[ent[i].nivel]++; }
            return c;
        }
        function jsonl() {
            var s = "", i;
            for (i = 0; i < ent.length; i++) { s += N.json.serializar(ent[i]) + "\n"; }
            return s;
        }
        return { registrar: registrar, registrar_erro: registrar_erro, entradas: entradas, contagem: contagem, jsonl: jsonl };
    }
    return { NIVEIS: NIVEIS, hash_curto: hash_curto, id_execucao: id_execucao, criar_log: criar_log };
})(NUCLEO);
