// Adaptador Photoshop (P1.3.3) - saida segura: PSD, previas tecnicas e inventario.
// Tudo e gravado primeiro com o sufixo '.parcial' e so vira arquivo final (renomeado) quando a execucao inteira deu certo.
// Nunca sobrescreve: se um destino existir, falha antes de gravar.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.saida = (function (N, P) {
    var B = P.base, E = B.E, px = B.px, op_ = B.opcional;
    function novo_arquivo(caminho) {
        var f = new File(caminho);
        if (f.exists) { throw E("VALOR_INVALIDO", "j\u00e1 existe (sobrescrita proibida): " + f.fsName, { "arquivo": f.fsName, "motivo": "sobrescrita" }); }
        return f;
    }
    function salvar_psd(ctx) {
        var f = novo_arquivo(ctx.base + ".parcial.psd"), so = new PhotoshopSaveOptions();
        so.layers = true; so.embedColorProfile = true; so.alphaChannels = true; so.annotations = false; so.spotColors = true;
        ctx.doc.saveAs(f, so, true, Extension.LOWERCASE);   // como copia: o documento aberto segue o da execucao
        ctx.parciais.push({ "parcial": f.fsName, "final": ctx.base + ".psd" });
    }
    function jpeg(doc, caminho) {
        var f = novo_arquivo(caminho), jo = new JPEGSaveOptions();
        jo.quality = 10; jo.embedColorProfile = true;
        doc.saveAs(f, jo, true, Extension.LOWERCASE);
        return f;
    }
    function reduzir(doc, largura_max) {
        var w = px(doc.width), h = px(doc.height), k;
        if (w <= largura_max) { return; }
        k = largura_max / w;
        doc.resizeImage(B.U(Math.round(w * k)), B.U(Math.max(1, Math.round(h * k))), doc.resolution, ResampleMethod.BICUBIC);
    }
    function previas(ctx, T) {
        var pv = op_(T, "previa", {}), lmax = op_(pv, "largura_max", 1600), lista = op_(pv, "paginas", null), plano, pg, i, n, nome;
        plano = ctx.doc.duplicate("PSA_PREVIA_" + ctx.execucao, true);
        try {
            if (op_(pv, "por_pagina", true) && T.documento.paginas > 1) {
                for (i = 0; i < T.documento.paginas; i++) {
                    if (lista !== null && !N.base.contem(lista, i + 1)) { continue; }   // P1.3.7: so as previas pedidas
                    if (ctx.pulso) { ctx.pulso("previas pagina " + (i + 1)); }   // P1.3.6: pulso/cancelamento entre paginas
                    pg = plano.duplicate("PSA_PAGINA", true);
                    try {
                        pg.crop([B.U(i * T.documento.largura_pagina), B.U(0), B.U((i + 1) * T.documento.largura_pagina), pg.height]);
                        reduzir(pg, lmax);
                        n = (i < 9 ? "0" : "") + (i + 1); nome = ctx.base + ".pagina-" + n;
                        jpeg(pg, nome + ".parcial.jpg");
                        ctx.parciais.push({ "parcial": nome + ".parcial.jpg", "final": nome + ".jpg" });
                    } finally { pg.close(SaveOptions.DONOTSAVECHANGES); }
                }
            }
            reduzir(plano, lmax);
            jpeg(plano, ctx.base + ".previa.parcial.jpg");
            ctx.parciais.push({ "parcial": ctx.base + ".previa.parcial.jpg", "final": ctx.base + ".previa.jpg" });
        } finally { plano.close(SaveOptions.DONOTSAVECHANGES); }
        app.activeDocument = ctx.doc;
    }
    // renomeia os parciais para os nomes finais; se algum falhar, nada e declarado final
    function finalizar(ctx) {
        var i, f, nomes = [];
        for (i = 0; i < ctx.parciais.length; i++) {
            if (new File(ctx.parciais[i]["final"]).exists) { throw E("VALOR_INVALIDO", "destino final apareceu durante a execu\u00e7\u00e3o", { "arquivo": ctx.parciais[i]["final"], "motivo": "sobrescrita" }); }
        }
        for (i = 0; i < ctx.parciais.length; i++) {
            f = new File(ctx.parciais[i].parcial);
            if (!f.rename(new File(ctx.parciais[i]["final"]).name)) { throw E("ERRO_EXTERNO", "n\u00e3o foi poss\u00edvel finalizar " + f.fsName, {}); }
            nomes.push(new File(ctx.parciais[i]["final"]).fsName);
        }
        return nomes;
    }

    // ---------------------------------------------------------------- inventario (somente leitura)
    function tipo_de(ly) {
        if (ly.typename === "LayerSet") { return "grupo"; }
        if (ly.kind === LayerKind.TEXT) { return "texto"; }
        if (ly.kind === LayerKind.SMARTOBJECT) { return "objeto_inteligente"; }
        if (ly.kind === LayerKind.SOLIDFILL) { return "forma"; }
        if (ly.kind === LayerKind.GRADIENTFILL) { return "forma_gradiente"; }
        return "pixels";
    }
    function tenta(f, padrao) { try { return f(); } catch (e) { return padrao; } }
    // P1.3.5: quantos filtros inteligentes o objeto inteligente tem (desfoque nao destrutivo)
    function filtros(d) {
        var k = app.stringIDToTypeID("filterFX"), so = app.stringIDToTypeID("smartObject"), o;
        if (d.hasKey(k)) { return d.getList(k).count; }
        if (d.hasKey(so)) { o = d.getObjectValue(so); if (o.hasKey(k)) { return o.getList(k).count; } }
        return 0;
    }
    function item(doc, ly, pai, prof) {
        var lid = B.id_camada(doc, ly), d = B.descritor_camada(lid), r, t, so;
        r = { "nome": ly.name, "id": P.elementos.ler_nome(ly.name), "pai": pai, "profundidade": prof, "tipo": tipo_de(ly),
              "layer_id": lid, "visivel": ly.visible, "opacidade": N.geometria.arredondar(ly.opacity, 2),
              "caixa": tenta(function () { var c = B.caixa(ly); return { "x": N.geometria.arredondar(c.x, 2), "y": N.geometria.arredondar(c.y, 2), "largura": N.geometria.arredondar(c.largura, 2), "altura": N.geometria.arredondar(c.altura, 2) }; }, null),
              "mascara_de_camada": tenta(function () { return d.getBoolean(app.stringIDToTypeID("hasUserMask")); }, false),
              "mascara_vetorial": tenta(function () { return d.getBoolean(app.stringIDToTypeID("hasVectorMask")); }, false),
              "recorte": ly.typename === "ArtLayer" ? ly.grouped : false,
              "modo": String(ly.blendMode).replace("BlendMode.", "") };
        if (r.tipo === "texto") {
            t = ly.textItem;
            r.texto = { "conteudo": t.contents, "fonte": t.font, "tamanho_px": N.geometria.arredondar(t.size.as("px"), 3),
                        "cor": "#" + t.color.rgb.hexValue, "rastreamento": tenta(function () { return t.tracking; }, null),
                        "alinhamento": tenta(function () { return String(t.justification).replace("Justification.", ""); }, "LEFT"),
                        "paragrafo": t.kind === TextType.PARAGRAPHTEXT };
        }
        if (r.tipo === "objeto_inteligente") {
            so = P.elementos.tamanho_nativo({ "doc": doc }, ly);
            r.objeto_inteligente = { "largura_nativa": so.largura, "altura_nativa": so.altura,
                                     "filtros_inteligentes": tenta(function () { return filtros(d); }, 0) };
        }
        return r;
    }
    function inventario(doc) {
        var out = [];
        function andar(c, pai, prof) {
            var i, l, it;
            for (i = 0; i < c.layers.length; i++) {             // de cima para baixo, como no painel de camadas
                l = c.layers[i];
                it = item(doc, l, pai, prof);
                out.push(it);
                if (l.typename === "LayerSet") { andar(l, it.id, prof + 1); }
            }
        }
        andar(doc, null, 0);
        return { "esquema": "agilize-studio/inventario-adaptador@1", "documento": { "largura": px(doc.width), "altura": px(doc.height), "resolucao": doc.resolution },
                 "camadas": out };
    }
    return { salvar_psd: salvar_psd, previas: previas, finalizar: finalizar, inventario: inventario, tipo_de: tipo_de };
})(NUCLEO, PSA);
