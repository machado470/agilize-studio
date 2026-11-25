// Adaptador Photoshop (P1.3.3) - base. ES3 puro + DOM/Action Manager do Photoshop 2021.
// Consome o nucleo compartilhado (NUCLEO): validacao, cores, geometria, erros, json. Unico global novo: PSA.
// Nada aqui conhece marca, campanha ou a R4: cores, fontes e medidas chegam no trabalho ja resolvido.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.VERSAO = "1.0.0";
PSA.base = (function (N) {
    var V = N.validacao;
    function E(codigo, msg, ctx) { return N.erros.erro(codigo, msg, ctx); }
    function cT(s) { return app.charIDToTypeID(s); }
    function sT(s) { return app.stringIDToTypeID(s); }
    function px(u) { return u.as("px"); }
    function U(v) { return new UnitValue(v, "px"); }
    function cor(hex) {
        var h = N.cores.normalizar_hex(hex), c = new SolidColor();
        c.rgb.hexValue = h.substring(1);
        return c;
    }
    function rgb_desc(hex) {
        var r = N.cores.hex_para_rgb(hex), d = new ActionDescriptor();
        d.putDouble(cT("Rd  "), r[0]); d.putDouble(cT("Grn "), r[1]); d.putDouble(cT("Bl  "), r[2]);
        return d;
    }
    // caixa de uma camada como retangulo do nucleo {x, y, largura, altura}
    function caixa(ly) {
        var b = ly.bounds;
        return { "x": px(b[0]), "y": px(b[1]), "largura": px(b[2]) - px(b[0]), "altura": px(b[3]) - px(b[1]) };
    }
    var MODOS = {
        "normal": "NORMAL", "multiplicar": "MULTIPLY", "tela": "SCREEN", "sobrepor": "OVERLAY",
        "luz_suave": "SOFTLIGHT", "escurecer": "DARKEN", "clarear": "LIGHTEN"
    };
    function modo(nome) {
        if (nome === null || typeof nome === "undefined") { return BlendMode.NORMAL; }
        V.um_de(nome, "modo_mistura", B_chaves(MODOS));
        return BlendMode[MODOS[nome]];
    }
    function B_chaves(o) { return N.base.chaves_ordenadas(o); }
    function opcional(o, k, padrao) { return (o !== null && typeof o === "object" && N.base.tem(o, k) && o[k] !== null) ? o[k] : padrao; }
    // id do Photoshop (estavel durante a sessao) de documento e camada
    function id_documento(doc) {
        var a = app.activeDocument, r, v;
        if (a !== doc) { app.activeDocument = doc; }
        r = new ActionReference(); r.putEnumerated(cT("Dcmn"), cT("Ordn"), cT("Trgt"));
        v = executeActionGet(r).getInteger(sT("documentID"));
        if (a !== doc) { app.activeDocument = a; }
        return v;
    }
    function id_camada(doc, ly) {
        doc.activeLayer = ly;
        var r = new ActionReference(); r.putEnumerated(cT("Lyr "), cT("Ordn"), cT("Trgt"));
        return executeActionGet(r).getInteger(sT("layerID"));
    }
    function descritor_camada(layer_id) {
        var r = new ActionReference(); r.putIdentifier(cT("Lyr "), layer_id);
        return executeActionGet(r);
    }
    // pontos de poligonos usados em selecoes (mascaras, luz): elipse aproximada por 'n' lados
    function pontos_elipse(cx, cy, rx, ry, n) {
        var p = [], i, a;
        n = n || 96;
        for (i = 0; i < n; i++) { a = 2 * Math.PI * i / n; p.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); }
        return p;
    }
    function pontos_retangulo(r) { return [[r.x, r.y], [r.x + r.largura, r.y], [r.x + r.largura, r.y + r.altura], [r.x, r.y + r.altura]]; }
    function pontos_da_forma(tipo, r) {
        if (tipo === "elipse") { return pontos_elipse(r.x + r.largura / 2, r.y + r.altura / 2, r.largura / 2, r.altura / 2, 120); }
        return pontos_retangulo(r);
    }
    function ler_texto(arquivo) {
        var f = new File(arquivo), t;
        if (!f.exists) { throw E("ARQUIVO_AUSENTE", "n\u00e3o encontrado: " + f.fsName, { "caminho": f.fsName }); }
        f.encoding = "UTF-8";
        if (!f.open("r")) { throw E("ARQUIVO_AUSENTE", "n\u00e3o foi poss\u00edvel abrir: " + f.fsName, { "caminho": f.fsName }); }
        t = f.read(); f.close();
        return t;
    }
    return {
        E: E, cT: cT, sT: sT, px: px, U: U, cor: cor, rgb_desc: rgb_desc, caixa: caixa, modo: modo, opcional: opcional,
        id_documento: id_documento, id_camada: id_camada, descritor_camada: descritor_camada,
        pontos_elipse: pontos_elipse, pontos_retangulo: pontos_retangulo, pontos_da_forma: pontos_da_forma, ler_texto: ler_texto
    };
})(NUCLEO);
