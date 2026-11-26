#target photoshop
// Adaptador Photoshop · regressão (P1.3.1) — SOMENTE LEITURA do PSD.
// Gera: <saida>/inventario.json (agilize-studio/inventario@1) e <saida>/slide-NN.png (render sem perdas de cada slide).
// Argumentos (via COM DoJavaScriptFile): [0] caminho do PSD · [1] pasta de saída (já criada) · [2] largura do slide (px) · [3] "render" ou "sem-render"
// Nunca salva o PSD: se o arquivo já estava aberto, trabalha numa duplicata; se foi aberto aqui, fecha sem salvar.
app.displayDialogs = DialogModes.NO;
var ARG = (typeof arguments != "undefined") ? arguments : [];
var PSD = new File(ARG[0]), SAIDA = new Folder(ARG[1]), LARG = parseInt(ARG[2], 10) || 1080, RENDER = ARG[3] != "sem-render";

function js(v) {   // serializador JSON mínimo (ExtendScript ES3 não tem JSON)
  if (v === null || v === undefined) return "null";
  var t = typeof v;
  if (t == "number") return isFinite(v) ? String(Math.round(v * 1000) / 1000) : "null";
  if (t == "boolean") return v ? "true" : "false";
  if (t == "string") {
    var s = "", c;
    for (var i = 0; i < v.length; i++) { c = v.charCodeAt(i);
      if (c == 34) s += "\\\""; else if (c == 92) s += "\\\\"; else if (c < 32 || c > 126) s += "\\u" + ("0000" + c.toString(16)).slice(-4); else s += v.charAt(i); }
    return "\"" + s + "\"";
  }
  if (v instanceof Array) { var a = []; for (var k = 0; k < v.length; k++) a.push(js(v[k])); return "[" + a.join(",") + "]"; }
  var o = []; for (var p in v) if (v.hasOwnProperty(p)) o.push(js(p) + ":" + js(v[p])); return "{" + o.join(",") + "}";
}
function px(u) { return u.as("px"); }
function caixa(b, x0) { return [px(b[0]) - x0, px(b[1]), px(b[2]) - x0, px(b[3])]; }
function tenta(f, padrao) { try { return f(); } catch (e) { return padrao; } }
// P1.3.5: o adaptador nomeia cada camada "<id técnico> | <nome legível>" (ex.: "p01-pagina-01 | Slide 01"). O inventário
// usa o nome LEGÍVEL (o id fica em 'id_tecnico'), para comparar páginas, grupos e objetos com PSDs feitos de outra forma.
// Nomes sem esse padrão (R3/R4 e PSDs manuais) ficam exatamente como estão.
function legivel(nome) { var m = /^p\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*-\d{2} \| ([\s\S]*)$/.exec(nome); return m ? m[1] : nome; }
function tecnico(nome) { var m = /^(p\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*-\d{2}) \| /.exec(nome); return m ? m[1] : null; }

var doc = null, abertoAqui = false;
for (var d = 0; d < app.documents.length; d++) if (tenta(function () { return app.documents[d].fullName.fsName; }, "") == PSD.fsName) doc = app.documents[d];
if (doc) { doc = doc.duplicate("REGRESSAO_LEITURA", false); abertoAqui = true; }   // não mexe no documento do usuário
else { doc = app.open(PSD); abertoAqui = true; }
var unidadeAntiga = app.preferences.rulerUnits; app.preferences.rulerUnits = Units.PIXELS;

var paginas = [], conjuntos = [];
for (var s = doc.layerSets.length - 1; s >= 0; s--) conjuntos.push(doc.layerSets[s]);   // ordem de baixo para cima = ordem dos slides
for (var i = 0; i < conjuntos.length; i++) {
  var g = conjuntos[i], x0 = i * LARG, textos = [], objetos = [], total = 0;
  var visto = {};
  function caminhoUnico(base) { if (!visto[base]) { visto[base] = 1; return base; } visto[base]++; return base + "#" + visto[base]; }
  function anda(c, pref) {
    for (var k = c.layers.length - 1; k >= 0; k--) {   // de baixo para cima
      var l = c.layers[k], cam = caminhoUnico(pref + "/" + legivel(l.name));
      if (l.typename == "LayerSet") {
        objetos.push({ caminho: cam, nome: legivel(l.name), id_tecnico: tecnico(l.name), tipo: "grupo", visivel: l.visible, caixa: caixa(l.bounds, x0) });
        anda(l, cam); continue;
      }
      total++;
      if (l.kind == LayerKind.TEXT) {
        var ti = l.textItem;
        textos.push({ caminho: cam, conteudo: tenta(function () { return ti.contents; }, ""), fonte: tenta(function () { return ti.font; }, ""),
          tamanho: tenta(function () { return ti.size.as("px"); }, 0), cor: tenta(function () { return "#" + ti.color.rgb.hexValue; }, null),
          rastreamento: tenta(function () { return ti.tracking; }, null), alinhamento: tenta(function () { return String(ti.justification).replace("Justification.", ""); }, null),
          opacidade: l.opacity, visivel: l.visible, caixa: caixa(l.bounds, x0) });
      } else if (l.kind == LayerKind.SMARTOBJECT) {
        objetos.push({ caminho: cam, nome: legivel(l.name), id_tecnico: tecnico(l.name), tipo: "objeto-inteligente", visivel: l.visible, caixa: caixa(l.bounds, x0) });
      }
    }
  }
  anda(g, legivel(g.name));
  paginas.push({ id: legivel(g.name), indice: i, largura: LARG, altura: px(doc.height), camadas_total: total, textos: textos, objetos: objetos });
}
var inv = { esquema: "agilize-studio/inventario@1", programa: "photoshop", versao_programa: app.version, origem: PSD.fsName,
  documento: { largura: px(doc.width), altura: px(doc.height), resolucao: doc.resolution }, paginas: paginas };
var f = new File(SAIDA.fsName + "/inventario.json"); f.encoding = "UTF-8"; f.open("w"); f.write(js(inv)); f.close();

var renders = 0;
if (RENDER) {
  var plano = doc.duplicate("REGRESSAO_PLANO", true);   // cópia achatada; o original não muda
  for (var r = 0; r < paginas.length; r++) {
    var sl = plano.duplicate("REGRESSAO_SLIDE", true);
    sl.crop([new UnitValue(r * LARG, "px"), new UnitValue(0, "px"), new UnitValue((r + 1) * LARG, "px"), sl.height]);
    var po = new PNGSaveOptions(); po.compression = 6; po.interlaced = false;
    sl.saveAs(new File(SAIDA.fsName + "/slide-" + (r < 9 ? "0" : "") + (r + 1) + ".png"), po, true, Extension.LOWERCASE);
    sl.close(SaveOptions.DONOTSAVECHANGES); renders++;
  }
  plano.close(SaveOptions.DONOTSAVECHANGES);
}
app.preferences.rulerUnits = unidadeAntiga;
if (abertoAqui) doc.close(SaveOptions.DONOTSAVECHANGES);
"ok · páginas " + paginas.length + " · renders " + renders;
