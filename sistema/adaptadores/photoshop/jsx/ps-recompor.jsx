// Adaptador Photoshop (P1.3.7) - RECOMPOSICAO do PSD panoramico a partir de PSDs de slide ja montados e conferidos.
// Cada slide foi montado num documento proprio (a pagina + uma pagina de folga de cada lado que tem vizinha, para as
// luzes e desfoques verem a mesma tela da montagem completa). Aqui cada camada de cima do slide e DUPLICADA para o
// documento panoramico (texto, forma, mascara e objeto inteligente continuam editaveis: nada e achatado), deslocada
// para a posicao da pagina e renomeada para o id da posicao ("p01-..." -> "p03-...", "Slide 01" -> "Slide 03").
// Seguranca: os PSDs de slide so sao LIDOS (abertos e fechados sem salvar); um slide ja aberto pelo usuario e recusado
// (fechar o documento dele seria perder trabalho); caminhos so dentro das raizes de entrada; nada vem do trabalho
// alem de dados.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.recompor = (function (N, P) {
    var B = P.base, E = B.E, V = N.validacao, VL = P.validar;
    var ESQUEMA = "agilize-studio/recomposicao-photoshop-resolvido@1";
    var PREFIXO = /^p[0-9]{2}$/;

    function validar(T, raiz, L) {
        var d, i, s, f, saida, mb, ext, maior = 0, arqs;
        V.objeto(T, "recomposicao", ["esquema", "id", "execucao", "saida", "documento", "slides"]);
        if (T.esquema !== ESQUEMA) { throw E("ESQUEMA_INCOMPATIVEL", "esperado '" + ESQUEMA + "'", { "esperado": ESQUEMA, "recebido": T.esquema }); }
        d = T.documento;
        V.objeto(d, "documento", ["largura", "altura", "resolucao", "paginas", "largura_pagina"]);
        V.inteiro(d.largura, "documento.largura", L.lado_min_px, VL.lim(L, "lado_max_px"));
        V.inteiro(d.altura, "documento.altura", L.lado_min_px, VL.lim(L, "lado_max_px"));
        V.inteiro(d.paginas, "documento.paginas", 1, VL.lim(L, "paginas_max"));
        V.numero(d.resolucao, "documento.resolucao", L.resolucao_min, VL.lim(L, "resolucao_max"));
        if (d.largura * d.altura > VL.lim(L, "area_max_px")) { throw E("FORA_DO_LIMITE", "\u00e1rea do documento acima do limite", { "area": d.largura * d.altura }); }
        if (d.largura_pagina * d.paginas !== d.largura) { throw E("GEOMETRIA_INVALIDA", "largura \u2260 p\u00e1ginas \u00d7 largura da p\u00e1gina", {}); }
        V.lista(T.slides, "slides", 1);
        if (T.slides.length !== d.paginas) { throw E("GEOMETRIA_INVALIDA", "um slide por p\u00e1gina", { "slides": T.slides.length, "paginas": d.paginas }); }
        for (i = 0; i < T.slides.length; i++) {
            s = T.slides[i];
            V.objeto(s, "slides[" + i + "]", ["pagina", "arquivo", "largura", "altura", "origem_x", "deslocamento_x", "id_de", "id_para", "nome_de", "nome_para"]);
            if (s.pagina !== i + 1) { throw E("VALOR_INVALIDO", "slides fora de ordem", { "indice": i, "pagina": s.pagina }); }
            VL.conferir_caminho(raiz, L, s.arquivo, L.raizes_entrada, "slide");
            f = new File(s.arquivo);
            if (!f.exists) { throw E("ARQUIVO_AUSENTE", "PSD do slide n\u00e3o encontrado: " + s.arquivo, { "pagina": s.pagina }); }
            ext = (/\.([^.]+)$/.exec(f.name) || ["", ""])[1].toLowerCase();
            if (ext !== "psd") { throw E("VALOR_INVALIDO", "o slide tem de ser um PSD", { "pagina": s.pagina }); }
            V.inteiro(s.largura, "slides.largura", L.lado_min_px, VL.lim(L, "lado_max_px"));
            if (s.altura !== d.altura) { throw E("GEOMETRIA_INVALIDA", "altura do slide \u2260 altura do documento", { "pagina": s.pagina }); }
            V.inteiro(s.origem_x, "slides.origem_x", 0, s.largura - d.largura_pagina);
            if (s.deslocamento_x !== (s.pagina - 1) * d.largura_pagina - s.origem_x) { throw E("GEOMETRIA_INVALIDA", "deslocamento do slide n\u00e3o leva a p\u00e1gina ao lugar dela", { "pagina": s.pagina }); }
            if (!PREFIXO.test(s.id_de) || !PREFIXO.test(s.id_para)) { throw E("VALOR_INVALIDO", "prefixo de id inv\u00e1lido", { "pagina": s.pagina }); }
            V.texto(s.nome_de, "slides.nome_de"); V.texto(s.nome_para, "slides.nome_para");
            if (s.largura * s.altura > maior) { maior = s.largura * s.altura; }
        }
        // memoria: o panorama + UM slide aberto por vez (fechado antes do proximo), x 2 como no adaptador
        mb = (d.largura * d.altura + maior) * 4 * 2 / 1048576;
        if (mb > VL.lim(L, "memoria_estimada_max_mb")) { throw E("FORA_DO_LIMITE", "mem\u00f3ria estimada acima do limite", { "estimada_mb": Math.round(mb) }); }
        saida = T.saida;
        V.objeto(saida, "saida", ["pasta", "nome"]);
        VL.conferir_caminho(raiz, L, saida.pasta, L.raizes_saida, "pasta de sa\u00edda");
        if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(saida.nome)) { throw E("VALOR_INVALIDO", "nome de sa\u00edda inv\u00e1lido", { "nome": saida.nome }); }
        if (!new Folder(saida.pasta).exists) { throw E("ARQUIVO_AUSENTE", "pasta de sa\u00edda inexistente", { "pasta": saida.pasta }); }
        arqs = VL.arquivos_de_saida(saida, d.paginas);
        for (i = 0; i < arqs.length; i++) {
            if (new File(arqs[i]).exists) { throw E("VALOR_INVALIDO", "sa\u00edda j\u00e1 existe (sobrescrita proibida): " + arqs[i], { "arquivo": arqs[i], "motivo": "sobrescrita" }); }
        }
        return { "memoria_estimada_mb": N.geometria.arredondar(mb, 1), "arquivos_de_saida": arqs };
    }

    // ha documento aberto com este arquivo? (um documento novo, nunca salvo, nao tem fullName: o acesso lanca)
    function aberto(caminho) {
        var c = VL.caminho_normal(new File(caminho).fsName), i, fn;
        for (i = 0; i < app.documents.length; i++) {
            try { fn = VL.caminho_normal(app.documents[i].fullName.fsName); } catch (e) { fn = null; }
            if (fn === c) { return true; }
        }
        return false;
    }
    // "<id> | <nome>": troca o prefixo da pagina no id e o nome da pagina; o resto do nome nao muda
    function renomear(ly, s, conta) {
        var SEP = P.elementos.SEP, nome = ly.name, i = nome.indexOf(SEP), id, resto, novo, j;
        if (i > 0) {
            id = nome.substring(0, i); resto = nome.substring(i + SEP.length);
            if (id.substring(0, s.id_de.length + 1) === s.id_de + "-") { id = s.id_para + id.substring(s.id_de.length); }
            if (resto === s.nome_de) { resto = s.nome_para; }
            novo = id + SEP + resto;
            if (novo !== nome) { ly.name = novo; conta.n++; }
        }
        if (ly.typename === "LayerSet") {
            for (j = 0; j < ly.layers.length; j++) { renomear(ly.layers[j], s, conta); }
        }
    }
    function montar(ctx, T, pulso) {
        var i, s, src, k, novos, conta, t1, rel = [];
        for (i = 0; i < T.slides.length; i++) {
            s = T.slides[i];
            pulso("recompor slide " + s.pagina + " abrir");
            if (aberto(s.arquivo)) {
                throw E("ERRO_EXTERNO", "o PSD do slide " + s.pagina + " est\u00e1 aberto no Photoshop; feche-o e repita (nada foi alterado)", { "pagina": s.pagina, "motivo": "slide_aberto" });
            }
            t1 = new Date().getTime();
            src = app.open(new File(s.arquivo));
            novos = [];
            try {
                if (B.px(src.width) !== s.largura || B.px(src.height) !== s.altura) {
                    throw E("GEOMETRIA_INVALIDA", "o PSD do slide " + s.pagina + " n\u00e3o tem o tamanho declarado", { "pagina": s.pagina });
                }
                pulso("recompor slide " + s.pagina + " copiar");
                for (k = src.layers.length - 1; k >= 0; k--) {          // de baixo para cima: a ordem do painel se mantem
                    app.activeDocument = src;
                    novos.push(src.layers[k].duplicate(ctx.doc, ElementPlacement.PLACEATBEGINNING));
                }
            } finally {
                src.close(SaveOptions.DONOTSAVECHANGES);                 // so leitura: o PSD do slide nunca e salvo
            }
            app.activeDocument = ctx.doc;
            pulso("recompor slide " + s.pagina + " posicionar");
            conta = { "n": 0 };
            for (k = 0; k < novos.length; k++) {
                if (s.deslocamento_x !== 0) { novos[k].translate(B.U(s.deslocamento_x), B.U(0)); }
                renomear(novos[k], s, conta);
            }
            rel.push({ "pagina": s.pagina, "camadas_de_cima": novos.length, "renomeadas": conta.n, "ms": new Date().getTime() - t1 });
        }
        return rel;
    }
    return { ESQUEMA: ESQUEMA, validar: validar, montar: montar };
})(NUCLEO, PSA);
