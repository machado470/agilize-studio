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
    // P1.3.6 - controle pelo EXECUTOR (opcional): pasta '<raiz>/.execucoes/<id>' recebida no 3o argumento.
    // O ES3 so faz tres coisas nela: grava o pulso (etapa atual), olha se existe 'cancelar' e, so em teste, le
    // 'simular_falha.txt' (prefixo de etapa em que deve falhar). Sem a pasta, o comportamento e o da P1.3.5.
    function controle_abrir(dir, raiz) {
        var c = { "dir": null, "seq": 0, "simular": null, "t0": new Date().getTime(), "ultima": null, "t_ultima": 0, "etapas": {} }, f, a, b, s;
        if (dir === null || typeof dir === "undefined" || String(dir) === "" || String(dir) === "undefined") { return c; }
        f = new Folder(String(dir));
        a = String(f.fsName).replace(/\\/g, "/").toLowerCase();
        b = String(new Folder(raiz + "/.execucoes").fsName).replace(/\\/g, "/").toLowerCase() + "/";
        if (a.indexOf(b) !== 0 || a.indexOf("..") >= 0 || a.substring(b.length).indexOf("/") >= 0 || !f.exists) {
            throw E("VALOR_INVALIDO", "pasta de controle fora de .execucoes", { "motivo": "controle_invalido" });
        }
        c.dir = f.fsName;
        s = new File(c.dir + "/simular_falha.txt");
        if (s.exists) { s.encoding = "UTF-8"; if (s.open("r")) { c.simular = s.read().replace(/^\s+|\s+$/g, ""); s.close(); } }
        return c;
    }
    function pulso(c, texto) {
        var p;
        if (c === null || c.dir === null) { return; }
        c.seq++;
        p = new File(c.dir + "/pulso.txt"); p.encoding = "UTF-8";
        if (p.open("w")) { p.write(c.seq + "|" + new Date().getTime() + "|" + texto); p.close(); }
    }
    // P1.3.7: tempo por TIPO de etapa (1a palavra: operacao, recompor, inventario, psd, previas, ...)
    function marcar(c, nome) {
        var agora = new Date().getTime(), k = c.ultima;
        if (k !== null) { c.etapas[k] = (N.base.tem(c.etapas, k) ? c.etapas[k] : 0) + (agora - c.t_ultima); }
        c.ultima = nome === null ? null : nome.split(" ")[0]; c.t_ultima = agora;
    }
    function etapa(c, r, nome) {
        r.etapa = nome;
        if (c === null || c.dir === null) { return; }
        marcar(c, nome);
        pulso(c, nome);
        if (new File(c.dir + "/cancelar").exists) {
            throw E("ERRO_EXTERNO", "execu\u00e7\u00e3o cancelada pelo executor", { "motivo": "cancelado", "etapa": nome });
        }
        if (c.simular !== null && c.simular !== "" && nome.indexOf(c.simular) === 0) {
            throw E("ERRO_EXTERNO", "falha simulada pelo executor (teste)", { "motivo": "falha_simulada", "etapa": nome });
        }
    }
    function executar(texto, hash_esperado, raiz, pasta_adaptador, dir_controle) {
        var r = { "ok": false, "programa": "Photoshop " + app.version, "etapa": "inicio" }, prefs, antes, ativo, T, L, ctx = null, i, o, val, inicial = null, C = null, t1, RC = false;
        prefs = { "reguas": app.preferences.rulerUnits, "tipo": app.preferences.typeUnits, "dialogos": app.displayDialogs, "aspas": app.preferences.smartQuotes,
                  "interp": app.preferences.interpolation };
        antes = abertos();
        ativo = app.documents.length > 0 ? app.activeDocument : null;
        r.documentos_abertos_antes = antes.length;
        try {
            app.displayDialogs = DialogModes.NO;
            app.preferences.rulerUnits = Units.PIXELS; app.preferences.typeUnits = TypeUnits.PIXELS;
            app.preferences.smartQuotes = false;                 // o texto fica exatamente como pedido (medido: o PS trocava ' por aspas curvas)
            app.preferences.interpolation = ResampleMethod.BICUBICAUTOMATIC;   // P1.3.8: reamostragem fixa (nao depende da preferencia do usuario)
            C = controle_abrir(dir_controle, raiz);
            r.controlado = C.dir !== null;
            etapa(C, r, "integridade");
            if (N.log.hash_curto(texto) !== hash_esperado) {
                throw E("VALOR_INVALIDO", "o trabalho n\u00e3o \u00e9 o que o Python validou (hash diferente)", { "motivo": "hash_divergente" });
            }
            etapa(C, r, "validacao_es3");
            T = N.json.analisar(texto);
            L = P.validar.carregar_limites(pasta_adaptador);
            RC = T !== null && typeof T === "object" && T.esquema === P.recompor.ESQUEMA;   // P1.3.7: recomposicao de slides
            val = RC ? P.recompor.validar(T, raiz, L) : P.validar.validar(T, raiz, L);
            r.execucao = T.execucao; r.memoria_estimada_mb = val.memoria_estimada_mb;
            etapa(C, r, "documento");
            ctx = { "doc": null, "doc_id": null, "mapa": {}, "ordem": [], "escalas": {}, "parciais": [], "execucao": T.execucao,
                    "base": T.saida.pasta + "/" + T.saida.nome, "kf": 72 / T.documento.resolucao };
            ctx.doc = app.documents.add(T.documento.largura, T.documento.altura, T.documento.resolucao, "AGILIZE_" + T.saida.nome + "_" + T.execucao,
                                        NewDocumentMode.RGB, B.opcional(T.documento, "fundo", "transparente") === "branco" ? DocumentFill.WHITE : DocumentFill.TRANSPARENT,
                                        1.0, BitsPerChannelType.EIGHT, "sRGB IEC61966-2.1");   // P1.3.8: perfil explicito (nao o de trabalho)
            r.ambiente = { "configuracao_de_cor": String(app.colorSettings), "interpolacao": String(app.preferences.interpolation),
                           "perfil_documento": String(ctx.doc.colorProfileName), "bits": String(ctx.doc.bitsPerChannel), "suavizacao_texto": "AntiAlias.CRISP" };
            ctx.doc.info.instructions = MARCA_DOC + T.execucao;
            ctx.doc_id = B.id_documento(ctx.doc);
            r.documento_id = ctx.doc_id;
            inicial = ctx.doc.layers.length === 1 && ctx.doc.layers[0].typename === "ArtLayer" && !ctx.doc.layers[0].isBackgroundLayer ? ctx.doc.layers[0] : null;
            ctx.pulso = function (t) { etapa(C, r, t); };
            r.tempos_ms = [];                                 // P1.3.6: duracao de cada operacao (rastreabilidade)
            if (RC) { r.recomposicao = P.recompor.montar(ctx, T, ctx.pulso); }
            for (i = 0; !RC && i < T.operacoes.length; i++) {
                o = T.operacoes[i];
                etapa(C, r, "operacao " + (i + 1) + " (" + o.op + " " + o.id + ")");
                app.activeDocument = ctx.doc;
                t1 = new Date().getTime();
                P.elementos.OPERACOES[o.op](ctx, o);         // despacho por nome da lista fechada; nunca eval
                r.tempos_ms.push([o.id, new Date().getTime() - t1]);
            }
            ctx.doc.selection.deselect();
            // a camada vazia que o Photoshop cria num documento transparente sai, se continuou vazia
            if (inicial !== null && ctx.doc.layers.length > 1 && B.caixa(inicial).largura === 0) { inicial.remove(); }
            etapa(C, r, "inventario"); r.inventario = P.saida.inventario(ctx.doc);
            r.escalas_de_imagem = ctx.escalas;
            etapa(C, r, "psd"); P.saida.salvar_psd(ctx);
            etapa(C, r, "previas"); P.saida.previas(ctx, T);
            r.etapa = "fechar"; if (C !== null && C.dir !== null) { marcar(C, "fechar"); }
            fechar_da_execucao(ctx); ctx.doc_id = null;
            etapa(C, r, "finalizar"); r.arquivos = P.saida.finalizar(ctx);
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
        app.preferences.interpolation = prefs.interp;
        r.preferencias_restauradas = app.preferences.rulerUnits === prefs.reguas && app.preferences.typeUnits === prefs.tipo &&
                                     app.displayDialogs === prefs.dialogos && app.preferences.smartQuotes === prefs.aspas &&
                                     app.preferences.interpolation === prefs.interp;
        r.documentos_preexistentes_intactos = true;
        for (i = 0; i < antes.length; i++) {
            try { if (antes[i].doc.name !== antes[i].nome) { r.documentos_preexistentes_intactos = false; } } catch (e3) { r.documentos_preexistentes_intactos = false; }
        }
        try { if (ativo) { app.activeDocument = ativo; } } catch (e4) { r.documentos_preexistentes_intactos = false; }
        r.documentos_abertos_depois = app.documents.length;
        if (C !== null && C.dir !== null) { marcar(C, null); r.etapas_ms = C.etapas; }
        if (C !== null) { r.duracao_ms = new Date().getTime() - C.t0; try { pulso(C, "fim " + (r.ok ? "ok" : "falha")); } catch (e5) { r.erro_pulso = true; } }
        return r;
    }
    return { executar: executar, MARCA_DOC: MARCA_DOC };
})(NUCLEO, PSA);
