// Adaptador Photoshop (P1.3.3) - validacao DEFENSIVA no ES3, antes de criar qualquer documento.
// A validacao completa e obrigatoria e do Python (adaptador_photoshop.validar). Esta repete o que protege o
// Photoshop e os arquivos: limites (do arquivo fixo limites.json + tetos absolutos do codigo), lista fechada de
// operacoes, ids e referencias, fontes instaladas, arquivos de entrada e de saida. Nada aqui vem do trabalho.
var PSA = (typeof PSA !== "undefined") ? PSA : {};
PSA.validar = (function (N, P) {
    var B = P.base, E = B.E, V = N.validacao, op_ = B.opcional;
    // tetos absolutos (medidos no PS 22.5.1): o PSD nao salva acima de 30000 px por lado. Valem mesmo que o
    // limites.json seja afrouxado por engano.
    var TETO = { "lado_max_px": 30000, "area_max_px": 300000000, "paginas_max": 100, "resolucao_max": 3000,
                 "memoria_estimada_max_mb": 4096, "operacoes_max": 2000, "texto_tamanho_max_px": 1296 };
    var ESQUEMA = "agilize-studio/trabalho-photoshop-resolvido@1";
    var CAMPOS = {
        "grupo": ["nome", "pai"],
        "texto": ["nome", "pai", "texto", "fonte", "tamanho_px", "cor", "x", "y", "caixa", "alinhamento", "rastreamento", "entrelinha_px", "caber", "opacidade", "modo_mistura", "papel_tipografico"],
        "forma": ["nome", "pai", "tipo", "retangulo", "raio_px", "pontos", "partes", "contorno_px", "preenchimento", "opacidade", "modo_mistura"],
        "imagem": ["nome", "pai", "arquivo", "caixa", "ajuste", "ampliacao_max_pct", "desfoque_px", "opacidade", "modo_mistura"],
        "mascara": ["nome", "alvo", "tipo", "retangulo", "suavizar_px", "inverter"],
        "recorte": ["nome", "alvo"],
        "efeito": ["nome", "alvo", "tipo", "cor", "dx", "dy", "desfoque_px", "opacidade", "modo_mistura", "posicao", "recortar_em"],
        "luz": ["nome", "pai", "retangulo", "forma", "raio_px", "cor", "desfoque_px", "opacidade", "modo_mistura", "recortar_em", "abaixo_de"],
        "transformar": ["nome", "alvo", "escala_pct", "rotacao_graus", "mover_para", "dx", "dy"],
        "alinhar": ["nome", "alvo", "referencia_ret", "horizontal", "vertical"],
        "encostar": ["nome", "alvo", "em", "espaco_px"],
        "risco": ["nome", "alvo", "cor", "espessura_px", "folga_px", "opacidade"]
    };
    var PARTES_MAX = 12;
    function lim(L, k) { return N.base.tem(TETO, k) ? Math.min(L[k], TETO[k]) : L[k]; }
    function carregar_limites(pasta_adaptador) {
        var L = N.json.analisar(B.ler_texto(pasta_adaptador + "/limites.json"));
        V.objeto(L, "limites", ["lado_max_px", "area_max_px", "paginas_max", "resolucao_min", "resolucao_max", "memoria_estimada_max_mb",
                                "operacoes_max", "texto_caracteres_max", "texto_tamanho_min_px", "texto_tamanho_max_px", "desfoque_max_px",
                                "imagem_bytes_max", "imagem_extensoes", "raizes_saida", "raizes_entrada", "protegidas"]);
        return L;
    }
    // mesma formula do Python (adaptador_photoshop.limites.memoria_estimada_mb, P1.3.5): por AREA ocupada, x 2 (historico)
    function inter(a, b) { return Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1])); }
    function r4(r) { return [r.x, r.y, r.x + r.largura, r.y + r.altura]; }
    // largura x altura do cabecalho IHDR de um PNG (leitura binaria de 24 bytes); null para outro formato
    function tamanho_png(caminho) {
        var f, s, i, b = [];
        try {
            f = new File(caminho);
            f.encoding = "BINARY";
            if (!f.open("r")) { return null; }
            s = f.read(24); f.close();
        } catch (e) { return null; }
        if (s.length !== 24) { return null; }
        for (i = 0; i < 24; i++) { b.push(s.charCodeAt(i) & 255); }
        if (b[0] !== 137 || b[1] !== 80 || b[2] !== 78 || b[3] !== 71 || b[12] !== 73 || b[13] !== 72 || b[14] !== 68 || b[15] !== 82) { return null; }
        return [((b[16] * 256 + b[17]) * 256 + b[18]) * 256 + b[19], ((b[20] * 256 + b[21]) * 256 + b[22]) * 256 + b[23]];
    }
    function memoria_estimada_mb(doc, ops) {
        var D = [0, 0, doc.largura, doc.altura], ad = doc.largura * doc.altura, px = ad, masc = 0, i, o, t, r, b, a, n;
        for (i = 0; i < ops.length; i++) {
            o = ops[i]; t = o.op;
            if (t === "luz") {
                r = r4(o.retangulo); b = 3 * op_(o, "desfoque_px", 0);
                r = [r[0] - b, r[1] - b, r[2] + b, r[3] + b];
                a = op_(o, "recortar_em", null) !== null ? inter(r, r4(o.recortar_em)) : inter(r, D);
                px += Math.min(a, inter(r, D));
            } else if (t === "efeito") {
                px += op_(o, "recortar_em", null) !== null ? inter(r4(o.recortar_em), D) : ad;
            } else if (t === "imagem") {
                px += inter(r4(o.caixa), D);
                n = tamanho_png(o.arquivo);
                px += n ? Math.min(n[0] * n[1], ad * 4) : ad;
            }
            if (t === "mascara" || (t === "imagem" && op_(o, "ajuste", "conter") === "cobrir")) { masc += ad; }
        }
        return (4 * px + masc) * 2 / 1048576;
    }
    function caminho_normal(s) { return String(s).replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase(); }
    function absoluta(raiz, rel) {
        if (rel.charAt(0) === "~") { return caminho_normal(new Folder("~").fsName + rel.substring(1)); }
        return caminho_normal(raiz + "/" + rel);
    }
    function dentro(c, base) { return c === base || c.substring(0, base.length + 1) === base + "/"; }
    function conferir_caminho(raiz, L, caminho, lista, nome) {
        var c = caminho_normal(new File(caminho).fsName), i, ok = false;
        if (/(^|\/)\.\.(\/|$)/.test(caminho_normal(caminho))) { throw E("VALOR_INVALIDO", nome + ": '..' n\u00e3o \u00e9 permitido", { "caminho": caminho }); }
        for (i = 0; i < lista.length; i++) { if (dentro(c, absoluta(raiz, lista[i]))) { ok = true; } }
        if (!ok) { throw E("VALOR_INVALIDO", nome + " fora das ra\u00edzes permitidas: " + caminho, { "caminho": caminho, "motivo": "fora_das_raizes" }); }
        for (i = 0; i < L.protegidas.length; i++) {
            if (dentro(c, absoluta(raiz, L.protegidas[i])) && lista === L.raizes_saida) {
                throw E("VALOR_INVALIDO", nome + " dentro de pasta protegida: " + caminho, { "caminho": caminho, "motivo": "pasta_protegida" });
            }
        }
        return c;
    }
    function fontes_instaladas() {
        var s = {}, i;
        for (i = 0; i < app.fonts.length; i++) { s[app.fonts[i].postScriptName] = true; }
        return s;
    }
    function arquivos_de_saida(saida, paginas) {
        var base = saida.pasta + "/" + saida.nome, r = [base + ".psd", base + ".parcial.psd", base + ".previa.jpg", base + ".previa.parcial.jpg"], i, n;
        for (i = 1; i <= paginas; i++) { n = (i < 10 ? "0" : "") + i; r.push(base + ".pagina-" + n + ".jpg"); r.push(base + ".pagina-" + n + ".parcial.jpg"); }
        return r;
    }
    function validar(T, raiz, L) {
        var d, ops, i, o, vistos = {}, grupos = {}, fontes = null, k, f, fi, ext, campos, mb, saida;
        V.objeto(T, "trabalho", ["esquema", "id", "execucao", "saida", "documento", "operacoes"]);
        if (T.esquema !== ESQUEMA) { throw E("ESQUEMA_INCOMPATIVEL", "esperado '" + ESQUEMA + "'", { "esperado": ESQUEMA, "recebido": T.esquema }); }
        d = T.documento;
        V.objeto(d, "documento", ["largura", "altura", "resolucao", "paginas", "largura_pagina"]);
        V.inteiro(d.largura, "documento.largura", L.lado_min_px, lim(L, "lado_max_px"));
        V.inteiro(d.altura, "documento.altura", L.lado_min_px, lim(L, "lado_max_px"));
        V.inteiro(d.paginas, "documento.paginas", 1, lim(L, "paginas_max"));
        V.numero(d.resolucao, "documento.resolucao", L.resolucao_min, lim(L, "resolucao_max"));
        if (d.largura * d.altura > lim(L, "area_max_px")) { throw E("FORA_DO_LIMITE", "\u00e1rea do documento acima do limite", { "area": d.largura * d.altura, "limite": lim(L, "area_max_px") }); }
        if (d.largura_pagina * d.paginas !== d.largura) { throw E("GEOMETRIA_INVALIDA", "largura \u2260 p\u00e1ginas \u00d7 largura da p\u00e1gina", {}); }
        ops = T.operacoes;
        V.lista(ops, "operacoes", 1);
        if (ops.length > lim(L, "operacoes_max")) { throw E("FORA_DO_LIMITE", "opera\u00e7\u00f5es demais", { "quantidade": ops.length }); }
        mb = memoria_estimada_mb(d, ops);
        if (mb > lim(L, "memoria_estimada_max_mb")) { throw E("FORA_DO_LIMITE", "mem\u00f3ria estimada acima do limite", { "estimada_mb": Math.round(mb), "limite_mb": lim(L, "memoria_estimada_max_mb") }); }
        saida = T.saida;
        V.objeto(saida, "saida", ["pasta", "nome"]);
        conferir_caminho(raiz, L, saida.pasta, L.raizes_saida, "pasta de sa\u00edda");
        if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(saida.nome)) { throw E("VALOR_INVALIDO", "nome de sa\u00edda inv\u00e1lido", { "nome": saida.nome }); }
        if (!new Folder(saida.pasta).exists) { throw E("ARQUIVO_AUSENTE", "pasta de sa\u00edda inexistente", { "pasta": saida.pasta }); }
        f = arquivos_de_saida(saida, d.paginas);
        for (i = 0; i < f.length; i++) {
            if (new File(f[i]).exists) { throw E("VALOR_INVALIDO", "sa\u00edda j\u00e1 existe (sobrescrita proibida): " + f[i], { "arquivo": f[i], "motivo": "sobrescrita" }); }
        }
        for (i = 0; i < ops.length; i++) {
            o = ops[i];
            V.objeto(o, "operacoes[" + i + "]", ["op", "id"]);
            if (!N.base.tem(CAMPOS, o.op)) { throw E("VALOR_INVALIDO", "opera\u00e7\u00e3o desconhecida: " + o.op, { "op": String(o.op), "motivo": "operacao_desconhecida" }); }
            N.elementos.ler_id(o.id);
            if (N.base.tem(vistos, o.id)) { throw E("ELEMENTO_DUPLICADO", "id repetido: " + o.id, { "id": o.id }); }
            campos = CAMPOS[o.op];
            for (k in o) {
                if (N.base.tem(o, k) && k !== "op" && k !== "id" && !N.base.contem(campos, k)) {
                    throw E("VALOR_INVALIDO", "campo '" + k + "' n\u00e3o pertence a '" + o.op + "'", { "id": o.id, "campo": k });
                }
            }
            if (op_(o, "pai", null) !== null && !N.base.tem(grupos, o.pai)) { throw E("ELEMENTO_INEXISTENTE", "pai n\u00e3o \u00e9 um grupo criado antes: " + o.pai, { "id": o.id }); }
            if (N.base.contem(campos, "alvo")) {
                if (!N.base.tem(vistos, o.alvo) || N.base.tem(grupos, o.alvo) && (o.op === "recorte" || o.op === "efeito")) {
                    throw E("ELEMENTO_INEXISTENTE", "alvo inv\u00e1lido: " + o.alvo, { "id": o.id });
                }
            }
            if (o.op === "texto") {
                V.texto(o.texto, o.id + ".texto");
                if (o.texto.length > L.texto_caracteres_max) { throw E("FORA_DO_LIMITE", "texto longo demais", { "id": o.id }); }
                V.numero(o.tamanho_px, o.id + ".tamanho_px", L.texto_tamanho_min_px, lim(L, "texto_tamanho_max_px"));
                N.cores.normalizar_hex(o.cor);
                if (fontes === null) { fontes = fontes_instaladas(); }
                if (!N.base.tem(fontes, o.fonte)) { throw E("VALOR_INVALIDO", "fonte n\u00e3o instalada: " + o.fonte, { "id": o.id, "fonte": o.fonte, "motivo": "fonte_ausente" }); }
            }
            if (o.op === "imagem") {
                fi = new File(o.arquivo);
                conferir_caminho(raiz, L, o.arquivo, L.raizes_entrada, "imagem");
                if (!fi.exists) { throw E("ARQUIVO_AUSENTE", "imagem n\u00e3o encontrada: " + o.arquivo, { "id": o.id }); }
                ext = (/\.([^.]+)$/.exec(fi.name) || ["", ""])[1].toLowerCase();
                if (!N.base.contem(L.imagem_extensoes, ext)) { throw E("VALOR_INVALIDO", "extens\u00e3o n\u00e3o permitida: " + ext, { "id": o.id }); }
                if (fi.length > L.imagem_bytes_max) { throw E("FORA_DO_LIMITE", "imagem grande demais", { "id": o.id, "bytes": fi.length }); }
            }
            if (o.op === "forma" && o.tipo === "composta") {
                V.lista(o.partes, o.id + ".partes", 1);
                if (o.partes.length > PARTES_MAX) { throw E("FORA_DO_LIMITE", "partes demais", { "id": o.id }); }
                for (k = 0; k < o.partes.length; k++) { V.um_de(o.partes[k].tipo, o.id + ".partes.tipo", ["retangulo", "retangulo_arredondado", "elipse", "poligono"]); }
            }
            if (op_(o, "contorno_px", null) !== null) { V.numero(o.contorno_px, o.id + ".contorno_px", 0.01, 500); }
            if (o.op === "luz") { V.um_de(op_(o, "forma", "elipse"), o.id + ".forma", ["elipse", "retangulo", "retangulo_arredondado"]); }
            if (op_(o, "abaixo_de", null) !== null && (!N.base.tem(vistos, o.abaixo_de) || N.base.tem(grupos, o.abaixo_de))) {
                throw E("ELEMENTO_INEXISTENTE", "abaixo_de inv\u00e1lido: " + o.abaixo_de, { "id": o.id });
            }
            if (o.op === "encostar" && !N.base.tem(vistos, o.em)) { throw E("ELEMENTO_INEXISTENTE", "em inv\u00e1lido: " + o.em, { "id": o.id }); }
            if (o.op === "risco") {
                if (vistos[o.alvo] !== "texto") { throw E("VALOR_INVALIDO", "risco s\u00f3 vale para texto", { "id": o.id }); }
                V.numero(o.espessura_px, o.id + ".espessura_px", 0.01, 200); V.numero(op_(o, "folga_px", 0), o.id + ".folga_px", 0, 200);
            }
            if (op_(o, "desfoque_px", 0) > L.desfoque_max_px) { throw E("FORA_DO_LIMITE", "desfoque acima do limite", { "id": o.id }); }
            if (op_(o, "cor", null) !== null) { N.cores.normalizar_hex(o.cor); }
            vistos[o.id] = o.op;
            if (o.op === "grupo") { grupos[o.id] = true; }
        }
        return { "memoria_estimada_mb": N.geometria.arredondar(mb, 1), "arquivos_de_saida": f };
    }
    return { ESQUEMA: ESQUEMA, TETO: TETO, carregar_limites: carregar_limites, validar: validar, memoria_estimada_mb: memoria_estimada_mb,
             arquivos_de_saida: arquivos_de_saida, caminho_normal: caminho_normal,
             conferir_caminho: conferir_caminho, lim: lim };                 // P1.3.7: usados pela recomposicao
})(NUCLEO, PSA);
