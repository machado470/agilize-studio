// Adaptador Photoshop (P1.3.3) - operacoes de elementos. Cada funcao recebe o contexto da execucao
// (ctx: documento, mapa id -> camada) e UMA operacao ja validada pelo Python (e de novo pelo ES3 em ps-validar).
// Regra: textos editaveis, formas vetoriais, imagens como objetos inteligentes, efeitos em camadas separadas.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.elementos = (function (N, P) {
    var B = P.base, E = B.E, cT = B.cT, sT = B.sT, U = B.U, px = B.px, op_ = B.opcional;
    var SEP = " | ";                                        // nome da camada = "<id> | <nome legivel>"

    function nome_camada(o, padrao) { return o.id + SEP + op_(o, "nome", padrao); }
    function ler_nome(nome) {
        var i = nome.indexOf(SEP);
        return i > 0 ? nome.substring(0, i) : null;
    }
    function pai_de(ctx, o) { return op_(o, "pai", null) === null ? ctx.doc : ctx.mapa[o.pai]; }
    function alvo_de(ctx, o) {
        if (!N.base.tem(ctx.mapa, o.alvo)) { throw E("ELEMENTO_INEXISTENTE", "alvo n\u00e3o criado: " + o.alvo, { "alvo": o.alvo }); }
        return ctx.mapa[o.alvo];
    }
    // coloca a camada recem-criada no topo do grupo pai (ou do documento)
    function no_pai(ctx, ly, o) {
        var p = pai_de(ctx, o);
        if (p !== ctx.doc) { ly.move(p, ElementPlacement.PLACEATBEGINNING); }
        return ly;
    }
    function registrar(ctx, o, ly) {
        ly.name = nome_camada(o, o.op);
        ctx.mapa[o.id] = ly;
        ctx.ordem.push(o.id);
        return ly;
    }
    function aparencia(ly, o) {
        if (op_(o, "opacidade", null) !== null) { ly.opacity = o.opacidade; }
        if (op_(o, "modo_mistura", null) !== null) { ly.blendMode = B.modo(o.modo_mistura); }
    }
    function selecionar(ctx, pts, suavizar) {
        ctx.doc.selection.select(pts, SelectionType.REPLACE, 0, true);
        if (suavizar) { ctx.doc.selection.feather(suavizar); }
    }
    function recortar_area(ctx, ly, r) {
        if (!r) { return; }
        ctx.doc.activeLayer = ly;
        selecionar(ctx, B.pontos_retangulo(r), 0);
        ctx.doc.selection.invert(); ctx.doc.selection.clear(); ctx.doc.selection.deselect();
    }

    // ---------------------------------------------------------------- grupo
    function grupo(ctx, o) {
        var p = pai_de(ctx, o), g = p.layerSets.add();
        return registrar(ctx, o, g);
    }

    // ---------------------------------------------------------------- texto (sempre editavel)
    var JUST = { "esquerda": "LEFT", "centro": "CENTER", "direita": "RIGHT" };
    function aplicar_tamanho(ctx, t, tam) {
        t.size = U(tam * ctx.kf);                            // kf corrige a conversao px <-> pt quando a resolucao nao e 72
    }
    function texto(ctx, o) {
        var p = pai_de(ctx, o), ly = p.artLayers.add(), t, i, w, novo;
        ly.kind = LayerKind.TEXT;
        t = ly.textItem;
        if (op_(o, "caixa", null) !== null) {
            t.kind = TextType.PARAGRAPHTEXT;
            t.position = [U(o.caixa.x), U(o.caixa.y)];
            t.width = U(o.caixa.largura * ctx.kf); t.height = U(o.caixa.altura * ctx.kf);
        } else {
            t.position = [U(o.x), U(o.y)];                   // texto de ponto: [x, linha de base]
        }
        t.contents = o.texto.replace(/\r\n|\n/g, "\r");      // texto literal; nunca interpretado como codigo
        t.font = o.fonte;
        aplicar_tamanho(ctx, t, o.tamanho_px);
        t.color = B.cor(o.cor);
        t.tracking = op_(o, "rastreamento", 0);
        t.justification = Justification[JUST[op_(o, "alinhamento", "esquerda")]];
        if (op_(o, "entrelinha_px", null) !== null) { t.useAutoLeading = false; t.leading = U(o.entrelinha_px * ctx.kf); }
        if (op_(o, "caber", null) !== null && op_(o, "caixa", null) === null) {
            // mede no Photoshop, decide no nucleo (nunca amplia; abaixo do minimo -> TEXTO_NAO_CABE)
            for (i = 0; i < 4; i++) {
                w = B.caixa(ly).largura;
                if (w <= o.caber.largura_max_px) { break; }
                novo = N.tipografia.ajustar_ao_espaco(t.size.as("px") / ctx.kf, w, o.caber.largura_max_px, o.caber.minimo_px, 0.5);
                aplicar_tamanho(ctx, t, novo);
            }
            if (B.caixa(ly).largura > o.caber.largura_max_px + 0.5) {
                throw E("TEXTO_NAO_CABE", "o texto n\u00e3o coube em " + o.caber.largura_max_px + " px", { "id": o.id });
            }
        }
        aparencia(ly, o);
        no_pai(ctx, ly, o);
        return registrar(ctx, o, ly);
    }

    // ---------------------------------------------------------------- formas vetoriais (camadas de forma editaveis)
    var K = 0.5522847498;                                   // constante de Bezier para quarto de circulo
    function pp(a, esq, dir) {
        var p = new PathPointInfo();
        p.kind = (esq[0] === a[0] && esq[1] === a[1] && dir[0] === a[0] && dir[1] === a[1]) ? PointKind.CORNERPOINT : PointKind.SMOOTHPOINT;
        p.anchor = a; p.leftDirection = dir; p.rightDirection = esq;   // no PS 22.5 leftDirection = alca de saida (medido)
        return p;
    }
    function canto(a) { return pp(a, a, a); }
    function pontos_vetor(o) {
        var r = o.retangulo, l, t, rr, bb, cx, cy, rx, ry, k, pts = [], i;
        if (o.tipo === "poligono") {
            for (i = 0; i < o.pontos.length; i++) { pts.push(canto([o.pontos[i].x, o.pontos[i].y])); }
            return pts;
        }
        l = r.x; t = r.y; rr = r.x + r.largura; bb = r.y + r.altura;
        if (o.tipo === "retangulo") { return [canto([l, t]), canto([rr, t]), canto([rr, bb]), canto([l, bb])]; }
        if (o.tipo === "elipse") {
            cx = (l + rr) / 2; cy = (t + bb) / 2; rx = r.largura / 2; ry = r.altura / 2;
            return [pp([cx, t], [cx + K * rx, t], [cx - K * rx, t]), pp([l, cy], [l, cy - K * ry], [l, cy + K * ry]),
                    pp([cx, bb], [cx - K * rx, bb], [cx + K * rx, bb]), pp([rr, cy], [rr, cy + K * ry], [rr, cy - K * ry])];
        }
        k = Math.min(op_(o, "raio_px", 0), r.largura / 2, r.altura / 2);
        if (k <= 0) { return [canto([l, t]), canto([rr, t]), canto([rr, bb]), canto([l, bb])]; }
        return [pp([l + k, t], [l + k - K * k, t], [l + k, t]), pp([rr - k, t], [rr - k, t], [rr - k + K * k, t]),
                pp([rr, t + k], [rr, t + k - K * k], [rr, t + k]), pp([rr, bb - k], [rr, bb - k], [rr, bb - k + K * k]),
                pp([rr - k, bb], [rr - k + K * k, bb], [rr - k, bb]), pp([l + k, bb], [l + k, bb], [l + k - K * k, bb]),
                pp([l, bb - k], [l, bb - k + K * k], [l, bb - k]), pp([l, t + k], [l, t + k], [l, t + k - K * k])];
    }
    function caminho_temporario(ctx, pontos) {
        var sp = new SubPathInfo();
        sp.operation = ShapeOperation.SHAPEXOR; sp.closed = true; sp.entireSubPath = pontos;
        return ctx.doc.pathItems.add("PSA_caminho_temporario", [sp]);
    }
    function conteudo_cor(hex) {
        var c = new ActionDescriptor(), d = new ActionDescriptor();
        d.putObject(cT("Clr "), cT("RGBC"), B.rgb_desc(hex));
        c.putObject(cT("Type"), sT("solidColorLayer"), d);
        return c;
    }
    function conteudo_gradiente(gr) {
        var g = new ActionDescriptor(), cl = new ActionList(), tl = new ActionList(), i, s, t, gl, c;
        g.putString(cT("Nm  "), "PSA"); g.putEnumerated(cT("GrdF"), cT("GrdF"), cT("CstS")); g.putDouble(cT("Intr"), 4096);
        for (i = 0; i < gr.paradas.length; i++) {
            s = new ActionDescriptor();
            s.putObject(cT("Clr "), cT("RGBC"), B.rgb_desc(gr.paradas[i].cor)); s.putEnumerated(cT("Type"), cT("Clry"), cT("UsrS"));
            s.putInteger(cT("Lctn"), Math.round(gr.paradas[i].posicao * 4096)); s.putInteger(cT("Mdpn"), 50);
            cl.putObject(cT("Clrt"), s);
            t = new ActionDescriptor(); t.putUnitDouble(cT("Opct"), cT("#Prc"), 100);
            t.putInteger(cT("Lctn"), Math.round(gr.paradas[i].posicao * 4096)); t.putInteger(cT("Mdpn"), 50);
            tl.putObject(cT("TrnS"), t);
        }
        g.putList(cT("Clrs"), cl); g.putList(cT("Trns"), tl);
        gl = new ActionDescriptor();
        gl.putUnitDouble(cT("Angl"), cT("#Ang"), op_(gr, "angulo", 90));
        gl.putEnumerated(cT("Type"), cT("GrdT"), op_(gr, "tipo", "linear") === "radial" ? cT("Rdl ") : cT("Lnr "));
        gl.putObject(cT("Grad"), cT("Grdn"), g);
        c = new ActionDescriptor(); c.putObject(cT("Type"), sT("gradientLayer"), gl);
        return c;
    }
    function forma(ctx, o) {
        var cam = caminho_temporario(ctx, pontos_vetor(o)), d = new ActionDescriptor(), r = new ActionReference(), ly;
        try {
            r.putClass(sT("contentLayer")); d.putReference(cT("null"), r);
            d.putObject(cT("Usng"), sT("contentLayer"),
                        op_(o.preenchimento, "gradiente", null) !== null ? conteudo_gradiente(o.preenchimento.gradiente) : conteudo_cor(o.preenchimento.cor));
            executeAction(cT("Mk  "), d, DialogModes.NO);
        } finally {
            cam.remove();                                    // o caminho vira mascara vetorial da camada; o temporario sai
        }
        ly = ctx.doc.activeLayer;
        aparencia(ly, o);
        no_pai(ctx, ly, o);
        return registrar(ctx, o, ly);
    }

    // ---------------------------------------------------------------- imagem como objeto inteligente
    function tamanho_nativo(ctx, ly) {
        var d = B.descritor_camada(B.id_camada(ctx.doc, ly)), so = d.getObjectValue(sT("smartObjectMore")), sz = so.getObjectValue(sT("size"));
        return { "largura": sz.getDouble(sT("width")), "altura": sz.getDouble(sT("height")) };
    }
    function imagem(ctx, o) {
        var d = new ActionDescriptor(), ly, nat, cx, k, amp, b, pct, cobrir;
        d.putPath(cT("null"), new File(o.arquivo));
        executeAction(cT("Plc "), d, DialogModes.NO);       // coloca vinculado ao documento como objeto inteligente incorporado
        ly = ctx.doc.activeLayer;
        if (ly.kind !== LayerKind.SMARTOBJECT) { throw E("ERRO_EXTERNO", "o Photoshop n\u00e3o criou objeto inteligente", { "id": o.id }); }
        nat = tamanho_nativo(ctx, ly);
        cx = o.caixa; amp = op_(o, "ampliacao_max_pct", 100); cobrir = op_(o, "ajuste", "conter") === "cobrir";
        k = cobrir ? Math.min(Math.max(cx.largura / nat.largura, cx.altura / nat.altura), amp / 100)
                   : N.geometria.escala_para_caber(nat.largura, nat.altura, cx.largura, cx.altura, amp);
        b = B.caixa(ly);
        pct = k * nat.largura / b.largura * 100;            // o Place pode ter reduzido a imagem para caber no documento
        ly.resize(pct, pct, AnchorPosition.MIDDLECENTER);
        b = B.caixa(ly);
        ly.translate(U(cx.x + cx.largura / 2 - (b.x + b.largura / 2)), U(cx.y + cx.altura / 2 - (b.y + b.altura / 2)));
        ctx.escalas[o.id] = { "nativo": nat, "escala_pct": N.geometria.arredondar(k * 100, 4) };
        aparencia(ly, o);
        no_pai(ctx, ly, o);
        registrar(ctx, o, ly);
        if (cobrir) { mascara_de_selecao(ctx, ly, B.pontos_retangulo(cx), 0); }
        return ly;
    }

    // ---------------------------------------------------------------- mascaras e recortes
    function mascara_de_selecao(ctx, ly, pts, suavizar) {
        var d = new ActionDescriptor(), r = new ActionReference();
        ctx.doc.activeLayer = ly;
        selecionar(ctx, pts, suavizar);
        d.putClass(cT("Nw  "), cT("Chnl"));
        r.putEnumerated(cT("Chnl"), cT("Chnl"), cT("Msk ")); d.putReference(cT("At  "), r);
        d.putEnumerated(cT("Usng"), cT("UsrM"), cT("RvlS"));
        executeAction(cT("Mk  "), d, DialogModes.NO);
        ctx.doc.selection.deselect();
    }
    function mascara(ctx, o) {
        var ly = alvo_de(ctx, o);
        mascara_de_selecao(ctx, ly, B.pontos_da_forma(o.tipo, o.retangulo), op_(o, "suavizar_px", 0));
        ctx.ordem.push(o.id);
        ctx.mapa[o.id] = ly;                                 // o id da mascara aponta para a camada mascarada
        return ly;
    }
    function recorte(ctx, o) {
        var ly = alvo_de(ctx, o);
        if (ly.typename !== "ArtLayer") { throw E("VALOR_INVALIDO", "recorte s\u00f3 vale para camada, n\u00e3o para grupo", { "alvo": o.alvo }); }
        ly.grouped = true;                                   // mascara de recorte na camada de baixo
        ctx.ordem.push(o.id);
        ctx.mapa[o.id] = ly;
        return ly;
    }

    // ---------------------------------------------------------------- efeitos em camadas independentes
    function selecionar_silhueta(ctx, ly) {
        var d = new ActionDescriptor(), r = new ActionReference(), t = new ActionReference();
        ctx.doc.activeLayer = ly;
        r.putProperty(cT("Chnl"), cT("fsel")); d.putReference(cT("null"), r);
        if (ly.kind === LayerKind.SOLIDFILL || ly.kind === LayerKind.GRADIENTFILL) {
            t.putEnumerated(cT("Path"), cT("Path"), sT("vectorMask")); t.putEnumerated(cT("Lyr "), cT("Ordn"), cT("Trgt"));
        } else {
            t.putEnumerated(cT("Chnl"), cT("Chnl"), cT("Trsp"));
        }
        d.putReference(cT("T   "), t);
        executeAction(cT("setd"), d, DialogModes.NO);
    }
    function efeito(ctx, o) {
        var alvo = alvo_de(ctx, o), s;
        if (alvo.typename !== "ArtLayer") { throw E("VALOR_INVALIDO", "efeito s\u00f3 vale para camada, n\u00e3o para grupo", { "alvo": o.alvo }); }
        selecionar_silhueta(ctx, alvo);
        s = ctx.doc.artLayers.add();
        ctx.doc.activeLayer = s;
        ctx.doc.selection.fill(B.cor(o.cor)); ctx.doc.selection.deselect();
        s.translate(U(op_(o, "dx", 0)), U(op_(o, "dy", 0)));
        if (op_(o, "desfoque_px", 0) > 0) { s.applyGaussianBlur(o.desfoque_px); }
        recortar_area(ctx, s, op_(o, "recortar_em", null));
        s.opacity = op_(o, "opacidade", 100);
        s.blendMode = B.modo(op_(o, "modo_mistura", o.tipo === "brilho" ? "tela" : "multiplicar"));
        s.move(alvo, op_(o, "posicao", o.tipo === "brilho" ? "abaixo" : "abaixo") === "acima" ? ElementPlacement.PLACEBEFORE : ElementPlacement.PLACEAFTER);
        return registrar(ctx, o, s);
    }
    function luz(ctx, o) {
        var p = pai_de(ctx, o), ly = p.artLayers.add(), r = o.retangulo;
        ctx.doc.activeLayer = ly;
        selecionar(ctx, B.pontos_elipse(r.x + r.largura / 2, r.y + r.altura / 2, r.largura / 2, r.altura / 2, 120), 0);
        ctx.doc.selection.fill(B.cor(o.cor)); ctx.doc.selection.deselect();
        if (o.desfoque_px > 0) { ly.applyGaussianBlur(o.desfoque_px); }
        recortar_area(ctx, ly, op_(o, "recortar_em", null));
        ly.opacity = op_(o, "opacidade", 100);
        ly.blendMode = B.modo(op_(o, "modo_mistura", "tela"));
        return registrar(ctx, o, ly);
    }

    // ---------------------------------------------------------------- posicao, escala, transformacao, alinhamento
    function transformar(ctx, o) {
        var ly = alvo_de(ctx, o), b;
        if (op_(o, "escala_pct", null) !== null) { ly.resize(o.escala_pct, o.escala_pct, AnchorPosition.MIDDLECENTER); }
        if (op_(o, "rotacao_graus", null) !== null) { ly.rotate(o.rotacao_graus, AnchorPosition.MIDDLECENTER); }
        if (op_(o, "mover_para", null) !== null) {
            b = B.caixa(ly);
            ly.translate(U(o.mover_para.x - b.x), U(o.mover_para.y - b.y));
        }
        if (op_(o, "dx", null) !== null || op_(o, "dy", null) !== null) { ly.translate(U(op_(o, "dx", 0)), U(op_(o, "dy", 0))); }
        ctx.ordem.push(o.id);
        return ly;
    }
    function alinhar(ctx, o) {
        var ly = alvo_de(ctx, o), b = B.caixa(ly),
            novo = N.alinhamento.alinhar(b, o.referencia_ret, op_(o, "horizontal", null), op_(o, "vertical", null));
        ly.translate(U(novo.x - b.x), U(novo.y - b.y));
        ctx.ordem.push(o.id);
        return ly;
    }

    var OPERACOES = {
        "grupo": grupo, "texto": texto, "forma": forma, "imagem": imagem, "mascara": mascara, "recorte": recorte,
        "efeito": efeito, "luz": luz, "transformar": transformar, "alinhar": alinhar
    };
    return { OPERACOES: OPERACOES, SEP: SEP, ler_nome: ler_nome, tamanho_nativo: tamanho_nativo };
})(NUCLEO, PSA);
