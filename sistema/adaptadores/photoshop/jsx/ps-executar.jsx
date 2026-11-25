// Adaptador Photoshop (P1.3.3) - execucao de UM trabalho ja validado pelo Python.
// Garantias: (1) o texto do trabalho tem de bater com o hash calculado pelo Python; (2) validacao defensiva
// antes de criar o documento; (3) so operacoes da lista fechada (nenhum codigo do trabalho e executado);
// (4) documentos ja abertos nao sao tocados e o ativo e devolvido; (5) so o documento desta execucao e fechado;
// (6) falha = nenhum arquivo final (so '.parcial'); (7) preferencias do Photoshop restauradas.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.executar = (function (N, P) {
    var B = P.base, E = B.E;
    var MARCA_DOC = "AGILIZE-STUDIO adaptador-photoshop execucao=";

    function abertos() {
        var r = [], i;
        for (i = 0; i < app.documents.length; i++) { r.push({ "doc": app.documents[i], "id": B.id_documento(app.documents[i]), "nome": app.documents[i].name }); }
        return r;
    }
    function fechar_da_execucao(ctx) {
        var i;
        if (!ctx.doc_id) { return false; }
        for (i = app.documents.length - 1; i >= 0; i--) {
            if (B.id_documento(app.documents[i]) === ctx.doc_id) {
                if (app.documents[i].info.instructions !== MARCA_DOC + ctx.execucao) {
                    throw E("ERRO_EXTERNO", "documento com o id da execu\u00e7\u00e3o sem a marca da execu\u00e7\u00e3o: n\u00e3o fechado", {});
                }
                app.documents[i].close(SaveOptions.DONOTSAVECHANGES);
                return true;
            }
        }
        return false;
    }
    function executar(texto, hash_esperado, raiz, pasta_adaptador) {
        var r = { "ok": false, "programa": "Photoshop " + app.version, "etapa": "inicio" }, prefs, antes, ativo, T, L, ctx = null, i, o, val, inicial = null;
        prefs = { "reguas": app.preferences.rulerUnits, "tipo": app.preferences.typeUnits, "dialogos": app.displayDialogs, "aspas": app.preferences.smartQuotes };
        antes = abertos();
        ativo = app.documents.length > 0 ? app.activeDocument : null;
        r.documentos_abertos_antes = antes.length;
        try {
            app.displayDialogs = DialogModes.NO;
            app.preferences.rulerUnits = Units.PIXELS; app.preferences.typeUnits = TypeUnits.PIXELS;
            app.preferences.smartQuotes = false;                 // o texto fica exatamente como pedido (medido: o PS trocava ' por aspas curvas)
            r.etapa = "integridade";
            if (N.log.hash_curto(texto) !== hash_esperado) {
                throw E("VALOR_INVALIDO", "o trabalho n\u00e3o \u00e9 o que o Python validou (hash diferente)", { "motivo": "hash_divergente" });
            }
            r.etapa = "validacao_es3";
            T = N.json.analisar(texto);
            L = P.validar.carregar_limites(pasta_adaptador);
            val = P.validar.validar(T, raiz, L);
            r.execucao = T.execucao; r.memoria_estimada_mb = val.memoria_estimada_mb;
            r.etapa = "documento";
            ctx = { "doc": null, "doc_id": null, "mapa": {}, "ordem": [], "escalas": {}, "parciais": [], "execucao": T.execucao,
                    "base": T.saida.pasta + "/" + T.saida.nome, "kf": 72 / T.documento.resolucao };
            ctx.doc = app.documents.add(T.documento.largura, T.documento.altura, T.documento.resolucao, "AGILIZE_" + T.saida.nome + "_" + T.execucao,
                                        NewDocumentMode.RGB, B.opcional(T.documento, "fundo", "transparente") === "branco" ? DocumentFill.WHITE : DocumentFill.TRANSPARENT);
            ctx.doc.info.instructions = MARCA_DOC + T.execucao;
            ctx.doc_id = B.id_documento(ctx.doc);
            r.documento_id = ctx.doc_id;
            inicial = ctx.doc.layers.length === 1 && ctx.doc.layers[0].typename === "ArtLayer" && !ctx.doc.layers[0].isBackgroundLayer ? ctx.doc.layers[0] : null;
            for (i = 0; i < T.operacoes.length; i++) {
                o = T.operacoes[i];
                r.etapa = "operacao " + (i + 1) + " (" + o.op + " " + o.id + ")";
                app.activeDocument = ctx.doc;
                P.elementos.OPERACOES[o.op](ctx, o);         // despacho por nome da lista fechada; nunca eval
            }
            ctx.doc.selection.deselect();
            // a camada vazia que o Photoshop cria num documento transparente sai, se continuou vazia
            if (inicial !== null && ctx.doc.layers.length > 1 && B.caixa(inicial).largura === 0) { inicial.remove(); }
            r.etapa = "inventario"; r.inventario = P.saida.inventario(ctx.doc);
            r.escalas_de_imagem = ctx.escalas;
            r.etapa = "psd"; P.saida.salvar_psd(ctx);
            r.etapa = "previas"; P.saida.previas(ctx, T);
            r.etapa = "fechar"; fechar_da_execucao(ctx); ctx.doc_id = null;
            r.etapa = "finalizar"; r.arquivos = P.saida.finalizar(ctx);
            r.ok = true; r.etapa = "concluido";
        } catch (e) {
            r.erro = N.erros.normalizar(e);
            if (!r.erro.contexto) { r.erro.contexto = {}; }
            if (typeof e.line !== "undefined") { r.erro.contexto.linha_es3 = e.line; }
            r.parciais_deixados = [];
            if (ctx) { for (i = 0; i < ctx.parciais.length; i++) { if (new File(ctx.parciais[i].parcial).exists) { r.parciais_deixados.push(ctx.parciais[i].parcial); } } }
        }
        // limpeza: so o documento desta execucao; preferencias e documento ativo de volta
        try { if (ctx && ctx.doc_id) { r.fechado_apos_falha = fechar_da_execucao(ctx); } } catch (e2) { r.erro_limpeza = N.erros.normalizar(e2); }
        app.preferences.rulerUnits = prefs.reguas; app.preferences.typeUnits = prefs.tipo; app.displayDialogs = prefs.dialogos; app.preferences.smartQuotes = prefs.aspas;
        r.preferencias_restauradas = app.preferences.rulerUnits === prefs.reguas && app.preferences.typeUnits === prefs.tipo &&
                                     app.displayDialogs === prefs.dialogos && app.preferences.smartQuotes === prefs.aspas;
        r.documentos_preexistentes_intactos = true;
        for (i = 0; i < antes.length; i++) {
            try { if (antes[i].doc.name !== antes[i].nome) { r.documentos_preexistentes_intactos = false; } } catch (e3) { r.documentos_preexistentes_intactos = false; }
        }
        try { if (ativo) { app.activeDocument = ativo; } } catch (e4) { r.documentos_preexistentes_intactos = false; }
        r.documentos_abertos_depois = app.documents.length;
        return r;
    }
    return { executar: executar, MARCA_DOC: MARCA_DOC };
})(NUCLEO, PSA);
