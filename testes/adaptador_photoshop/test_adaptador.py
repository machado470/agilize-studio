"""Testes do adaptador Photoshop (P1.3.3).   py -m unittest testes\\adaptador_photoshop\\test_adaptador.py -v

A  · estáticos e limites (sem Photoshop): ES3/ASCII, nenhuma execução de código vindo de dados, tetos, paridade JScript.
B  · validação obrigatória no Python (sem Photoshop): positivos e negativos.
C  · REAIS no Photoshop 2021 (documentos temporários, descartáveis, na pasta de resultados ignorada pelo Git).
     Pulados se o Photoshop não responder por COM.
"""
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoio  # noqa: E402
from apoio import RAIZ, REL_RESULTADOS, RESULTADOS  # noqa: E402
from nucleo import erros, jsonc, log  # noqa: E402
from adaptador_photoshop import limites as LIM, validar as VAL, executar as EXE  # noqa: E402
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo"))
import verificar_es3  # noqa: E402

ADP = os.path.join(RAIZ, "sistema", "adaptadores", "photoshop")
JSX = os.path.join(ADP, "jsx")
CARIMBO = "20261125-120000"


def cod(fn, *a):
    try:
        fn(*a)
    except erros.NucleoErro as e:
        return e.codigo, e.contexto
    return None, None


def _ler(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


class _Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(RESULTADOS, exist_ok=True)
        cls.tmp = tempfile.mkdtemp(prefix="sint_", dir=RESULTADOS)
        cls.rel = REL_RESULTADOS + "/" + os.path.basename(cls.tmp)
        cls.img = apoio.png(os.path.join(cls.tmp, "objeto.png"), 64, 64)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def demo(self, nome="demo"):
        return apoio.trabalho_demo(self.rel, nome, self.rel + "/objeto.png")


# ====================================================================== A · estáticos e limites
class A_EstaticosELimites(unittest.TestCase):
    def arquivos(self):
        return sorted(glob.glob(os.path.join(JSX, "*.jsx"))) + [os.path.join(ADP, "executar_trabalho.jsx")]

    def test_01_es3_ascii_lf_e_sintaxe_es3(self):
        for p in self.arquivos():
            with open(p, "rb") as f:
                b = f.read()
            b.decode("ascii")
            self.assertNotIn(b"\r", b, p)
            cod_ = verificar_es3.remover_textos_e_comentarios(b.decode("ascii"))
            for pad, nome in verificar_es3.PROIBIDOS_ES5:
                self.assertIsNone(re.search(pad, cod_), "%s: %s" % (os.path.basename(p), nome))

    def test_02_nenhum_codigo_vindo_de_dados_e_executado(self):
        """sem eval/Function/scripts externos; $.evalFile só na entrada, sobre os ordem.txt fixos do repositório."""
        proibidos = [r"\beval\s*\(", r"\bnew\s+Function\b", r"\bFunction\s*\(", r"\bdoScript\b", r"\bdoJavaScript", r"\.execute\s*\(",
                     r"\bapp\.system\b", r"\bsystem\s*\(", r"\bBridgeTalk\b", r"\$\.evalFile"]
        for p in self.arquivos():
            cod_ = verificar_es3.remover_textos_e_comentarios(_ler(p))
            for pad in proibidos:
                achou = re.findall(pad, cod_)
                if pad == r"\$\.evalFile" and p.endswith("executar_trabalho.jsx"):
                    self.assertEqual(len(achou), 1, p)            # a única carga, de arquivos listados no ordem.txt
                else:
                    self.assertEqual(achou, [], "%s: %s" % (os.path.basename(p), pad))
        # a entrada não usa os argumentos para achar código: raiz = local do próprio script
        ent = _ler(os.path.join(ADP, "executar_trabalho.jsx"))
        self.assertIn("new File($.fileName).parent", ent)
        self.assertIn("OPERACOES[o.op]", _ler(os.path.join(JSX, "ps-executar.jsx")))
        with open(os.path.join(JSX, "ordem.txt"), encoding="ascii") as f:
            ordem = [l.strip() for l in f if l.strip() and not l.startswith("#")]
        self.assertEqual(sorted(ordem), sorted(os.path.basename(p) for p in glob.glob(os.path.join(JSX, "*.jsx"))))

    def test_03_lista_fechada_de_operacoes_igual_no_contrato_no_python_e_no_es3(self):
        contrato = json.loads(_ler(VAL.CONTRATO))
        no_contrato = sorted(contrato["properties"]["operacoes"]["items"]["properties"]["op"]["enum"])
        es3 = _ler(os.path.join(JSX, "ps-elementos.jsx"))
        despacho = sorted(re.findall(r'"(\w+)": \w+[,\s]', es3[es3.index("var OPERACOES"):]))
        self.assertEqual(no_contrato, sorted(VAL.CAMPOS)); self.assertEqual(no_contrato, despacho)
        val_es3 = _ler(os.path.join(JSX, "ps-validar.jsx"))
        for op, campos in VAL.CAMPOS.items():                 # o ES3 aceita exatamente os campos do Python (sem 'pagina'; 'referencia' resolvida)
            m = re.search(r'"%s": \[([^\]]*)\]' % op, val_es3)
            es = set(re.findall(r'"(\w+)"', m.group(1)))
            py = set(campos) - {"pagina"}
            if "referencia" in py:                            # P1.3.5: 'referencia_retangulo' também chega resolvida em 'referencia_ret'
                py = (py - {"referencia", "referencia_retangulo"}) | {"referencia_ret"}
            self.assertEqual(es, py, op)

    def test_04_limites_conservadores_e_tetos_iguais_nos_dois_lados(self):
        L = LIM.carregar()
        self.assertLessEqual(L["lado_max_px"], 30000)                  # PSD não salva acima de 30000 (medido)
        self.assertLessEqual(L["texto_tamanho_max_px"], 1296)
        es3 = _ler(os.path.join(JSX, "ps-validar.jsx"))
        teto = dict((k, int(v)) for k, v in re.findall(r'"(\w+)": (\d+)', es3[es3.index("var TETO"):es3.index("};", es3.index("var TETO"))]))
        self.assertEqual(teto, LIM.TETO)
        for k, v in LIM.TETO.items():
            self.assertLessEqual(L[k], v, k)

    def test_05_teto_absoluto_vence_limites_afrouxados(self):
        with open(LIM.ARQUIVO, encoding="utf-8") as f:
            L = json.load(f)
        L["lado_max_px"] = 40000
        p = os.path.join(tempfile.mkdtemp(), "limites.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(L, f)
        orig = LIM.ARQUIVO
        try:
            LIM.ARQUIVO = p
            self.assertRaises(ValueError, LIM.carregar)
        finally:
            LIM.ARQUIVO = orig
            shutil.rmtree(os.path.dirname(p))

    def test_06_memoria_estimada_igual_no_python_e_no_es3_jscript(self):
        exe = shutil.which("cscript") or os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32", "cscript.exe")
        if not os.path.exists(exe):
            self.skipTest("cscript indisponível")
        # P1.3.5: fórmula por área. O JScript não tem 'File' (cscript): a imagem aqui é um caminho inexistente, que os dois
        # lados contam como o documento inteiro (a leitura do cabeçalho PNG é conferida no teste 27).
        R = lambda x, y, w, h: {"x": x, "y": y, "largura": w, "altura": h}
        casos = [({"largura": 2400, "altura": 1200}, [{"op": "luz", "retangulo": R(100, -50, 700, 400), "desfoque_px": 40, "recortar_em": R(0, 0, 1200, 1200)},
                                                       {"op": "imagem", "ajuste": "cobrir", "caixa": R(1300, 100, 500, 500), "arquivo": "Z:/nao/existe.png"},
                                                       {"op": "mascara"}, {"op": "texto"}, {"op": "luz", "retangulo": R(-500, -500, 4000, 3000), "desfoque_px": 10}]),
                 ({"largura": 20000, "altura": 3000}, [{"op": "efeito"}] * 7 + [{"op": "efeito", "recortar_em": R(0, 0, 1000, 3000)}]),
                 ({"largura": 1, "altura": 1}, [{"op": "grupo"}])]
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(RAIZ, "sistema", "nucleo", "jsx", "ordem.txt"), encoding="ascii") as f:
                nuc = [l.strip() for l in f if l.strip() and not l.startswith("#")]
            host = os.path.join(d, "host.js")
            with open(host, "w", encoding="ascii") as f:
                f.write("var C = %s, r = [], i;\nfor (i = 0; i < C.length; i++) { r.push(PSA.validar.memoria_estimada_mb(C[i][0], C[i][1])); }\n"
                        "WScript.Echo(NUCLEO.json.serializar(r));\n" % jsonc.serializar(casos))
            fontes = [os.path.join(RAIZ, "sistema", "nucleo", "jsx", n) for n in nuc] + [os.path.join(JSX, "ps-base.jsx"), os.path.join(JSX, "ps-validar.jsx"), host]
            with open(os.path.join(d, "t.wsf"), "w", encoding="ascii") as f:
                f.write("<job>\n" + "".join('<script language="JScript" src="%s"/>\n' % s for s in fontes) + "</job>\n")
            r = subprocess.run([exe, "//nologo", os.path.join(d, "t.wsf")], capture_output=True, timeout=120)
            es3 = json.loads(r.stdout.decode("ascii").strip())
            self.assertEqual(es3, [LIM.memoria_estimada_mb(c[0], c[1]) for c in casos])
        finally:
            shutil.rmtree(d)

    def test_07_adaptador_nao_tem_valores_de_marca_nem_da_r4(self):
        proib = re.compile(r"#[0-9A-Fa-f]{6}|agilize|grotesk|barlow|inter-|cobre|ficticia|menta|1080|1350|\b96\b", re.I)
        for p in self.arquivos():
            cod_ = verificar_es3.remover_textos_e_comentarios(_ler(p))
            textos = re.findall(r'"((?:[^"\\]|\\.)*)"', re.sub(r"//[^\n]*", "", _ler(p)))
            for t in textos:
                if "AGILIZE-STUDIO" in t or t.startswith(("AGILIZE_", "agilize-studio/")):
                    continue                                          # marca de propriedade do documento (nome do studio)
                self.assertIsNone(proib.search(t), "%s: %r" % (os.path.basename(p), t))
            self.assertIsNone(re.search(r"\b(1080|1350)\b", cod_), p)
        for p in glob.glob(os.path.join(ADP, "python", "adaptador_photoshop", "*.py")):
            self.assertIsNone(re.search(r"#[0-9A-Fa-f]{6}|laranja|cobre|grotesk", _ler(p), re.I), p)


# ====================================================================== B · validação obrigatória (Python)
class B_ValidacaoPython(_Base):
    def ok(self, t):
        return VAL.validar(t, CARIMBO)

    def falha(self, t, codigo=None, trecho=None):
        c, ctx = cod(VAL.validar, t, CARIMBO)
        self.assertIsNotNone(c, "aceitou")
        if codigo:
            self.assertEqual(c, codigo, ctx)
        if trecho:
            self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False))
        return c, ctx

    def test_10_demo_valida_tokens_resolvidos_e_coordenadas_absolutas(self):
        r, rel = self.ok(self.demo())
        self.assertEqual(r["esquema"], VAL.ESQUEMA_RESOLVIDO)
        self.assertEqual(r["marca"]["id"], "ficticia-teste")
        self.assertIsNone(re.search(r"\{[a-z0-9-]+\}", jsonc.serializar(r["operacoes"])))   # nenhum token sobrou
        ops = {o["id"]: o for o in r["operacoes"]}
        self.assertEqual(ops["p01-manchete-01"]["fonte"], "Georgia-Bold")
        self.assertEqual(ops["p01-cartao-01"]["preenchimento"]["cor"], "#F4F1EA")
        self.assertEqual(ops["p02-base-01"]["retangulo"]["x"], 1200)        # página 2 começa em 1200 (formato da marca)
        self.assertEqual(ops["p02-alinhar-01"]["referencia_ret"], {"x": 1200, "y": 0, "largura": 1200, "altura": 1200})
        self.assertEqual(ops["p01-alinhar-01"]["referencia_ret"]["x"], 64)    # zona segura = margem-segura da marca
        self.assertNotIn("pagina", ops["p01-cartao-01"])
        self.assertTrue(r["execucao"].startswith(CARIMBO))
        self.assertEqual(self.ok(self.demo())[0], r)                         # determinístico

    def test_11_dimensoes_area_paginas_resolucao_e_memoria(self):
        for mexer, trecho in [(lambda t: t["documento"].update(largura=20002, paginas=2), "largura"),
                              (lambda t: t["documento"].update(largura=10000, altura=8000, paginas=2), "área"),
                              (lambda t: t["documento"].update(largura=21 * 100, paginas=21), "paginas"),
                              (lambda t: t["documento"].update(resolucao=50), "resolucao"),
                              (lambda t: t["documento"].update(resolucao=601), "resolucao"),
                              (lambda t: t["documento"].update(largura=2401), "múltiplo")]:
            t = self.demo(); mexer(t)
            self.falha(t, "FORA_DO_LIMITE", trecho)
        t = self.demo(); t["documento"].update(largura=7000, altura=7000, paginas=1)
        t["operacoes"] = [o for o in t["operacoes"] if not o["id"].startswith("p02")] + \
            [{"op": "luz", "id": "p01-luz-%02d" % i, "retangulo": {"x": 0, "y": 0, "largura": 7000, "altura": 7000}, "cor": "#000000", "desfoque_px": 1} for i in range(2, 8)]
        # (P1.3.5: a memória conta a ÁREA de cada camada; 6 luzes do tamanho do documento ainda passam do limite)
        self.falha(t, "FORA_DO_LIMITE", "memória")
        t = self.demo(); t["operacoes"] += [{"op": "grupo", "id": "p01-g-%02d" % (i % 100), "nome": str(i)} for i in range(401)]
        self.falha(t)

    def test_12_contrato_lista_fechada_e_campos_desconhecidos(self):
        for mexer in [lambda t: t["operacoes"].append({"op": "script", "id": "p01-x-01", "codigo": "app.quit()"}),
                      lambda t: t["operacoes"][0].update(codigo="app.quit()"),
                      lambda t: t.update(script="alert(1)"),
                      lambda t: t["documento"].update(cor_de_fundo="#000000")]:
            t = self.demo(); mexer(t)
            self.falha(t, "CONFIG_INVALIDA")
        t = self.demo(); t["operacoes"][1]["texto"] = "não cabe em forma"            # campo de outra operação
        self.falha(t, "CONFIG_INVALIDA", "não pertencem a 'forma'")

    def test_13_ids_pais_alvos_e_obrigatorios(self):
        casos = [(lambda t: t["operacoes"][2].update(id="p01-base-01"), "repetido"),
                 (lambda t: t["operacoes"][1].update(pai="p01-conteudo-01"), "não é um grupo criado antes"),
                 (lambda t: t["operacoes"][5].update(alvo="p02-base-01"), "não foi criado antes"),
                 (lambda t: t["operacoes"].append({"op": "recorte", "id": "p02-recorte-01", "alvo": "p02-fundo-01"}), "não vale para grupo"),
                 (lambda t: t["operacoes"][4].pop("preenchimento"), "obrigatório"),
                 (lambda t: t["operacoes"][4].update(tipo="sombra"), "não vale para 'forma'"),
                 (lambda t: t["operacoes"].append({"op": "grupo", "id": "p03-x-01"}), "página 3"),
                 (lambda t: t["operacoes"].append({"op": "transformar", "id": "p02-t-01", "alvo": "p02-base-01"}), "nada a transformar")]
        for mexer, trecho in casos:
            t = self.demo(); mexer(t)
            self.falha(t, None, trecho)

    def test_14_cores_texto_e_tipografia_da_marca(self):
        manchete = 12
        casos = [(lambda t: t["operacoes"][4]["preenchimento"].update(cor="#GGGGGG"), "cor inválida"),
                 (lambda t: t["operacoes"][1]["preenchimento"]["gradiente"]["paradas"].reverse(), "fora de ordem"),
                 (lambda t: t["operacoes"][manchete].update(texto="a\x00b"), "controle"),
                 (lambda t: t["operacoes"][manchete].update(texto="x" * 2001), "2000"),
                 (lambda t: t["operacoes"][manchete].update(tamanho_px=60), "ABAIXO_DO_MINIMO"),     # mínimo da manchete da marca fictícia = 72
                 (lambda t: t["operacoes"][manchete]["caber"].update(minimo_px=40), "abaixo do mínimo da marca"),
                 (lambda t: t["operacoes"][manchete].update(papel_tipografico="inexistente"), "sem regra"),
                 (lambda t: t["operacoes"][manchete].pop("x"), "OU 'caixa'"),
                 (lambda t: t["operacoes"][manchete].update(rastreamento=1001), "rastreamento"),
                 (lambda t: t["operacoes"][manchete].update(tamanho_px=1297), "tamanho_px")]
        self.assertEqual(self.demo()["operacoes"][manchete]["id"], "p01-manchete-01")
        for mexer, trecho in casos:
            t = self.demo(); mexer(t)
            self.falha(t, None, trecho)
        t = self.demo(); t["operacoes"][4]["preenchimento"]["cor"] = "{cor-que-nao-existe}"
        self.falha(t, "TOKEN_INEXISTENTE")

    def test_15_caminhos_de_saida_e_entrada(self):
        for pasta, motivo in [("C:/Windows/Temp", "caminho_absoluto"), (REL_RESULTADOS + "/../../../marcas", None),
                              ("marcas/agilize", "fora_das_raizes"), ("sistema", "fora_das_raizes"), ("..", None)]:
            t = self.demo(); t["saida"]["pasta"] = pasta
            c, ctx = self.falha(t)
            if motivo:
                self.assertEqual(ctx.get("motivo"), motivo, pasta)
        orig = LIM.carregar
        try:                                                     # mesmo se alguém incluir uma raiz, pasta protegida vence
            LIM.carregar = lambda: dict(orig(), raizes_saida=["sistema", "testes/adaptador_photoshop/resultados"])
            t = self.demo(); t["saida"]["pasta"] = "sistema/qualquer"
            self.assertEqual(self.falha(t)[1]["motivo"], "pasta_protegida")
        finally:
            LIM.carregar = orig
        for arq, trecho in [("marcas/agilize/identidade/marca.json", "fora das raízes"), (self.rel + "/nao-existe.png", "não encontrada"),
                            ("testes/adaptador_photoshop/test_adaptador.py", "extensão")]:
            t = self.demo(); t["operacoes"][8]["arquivo"] = arq
            self.falha(t, "CONFIG_INVALIDA", trecho)

    def test_16_sobrescrita_proibida(self):
        t = self.demo("ja-existe")
        with open(os.path.join(self.tmp, "ja-existe.psd"), "x") as f:
            f.write("ocupado")
        c, ctx = self.falha(t, "VALOR_INVALIDO")
        self.assertEqual(ctx["motivo"], "sobrescrita")
        t = self.demo("ja-existe-2")
        with open(os.path.join(self.tmp, "ja-existe-2.previa.jpg"), "x") as f:
            f.write("ocupado")
        self.falha(t, "VALOR_INVALIDO", "sobrescrita")

    def test_17_referencias_que_exigem_marca(self):
        t = self.demo(); t.pop("marca")
        self.falha(t)                                            # sem marca, '{cor-...}' não resolve e o contrato recusa
        t = self.demo()
        t2 = VAL.validar(t, CARIMBO)[0]
        t3 = VAL.validar(apoio.trabalho_demo_p135(self.rel, "demo-p135", self.rel + "/objeto.png"), CARIMBO)[0]
        cobertas = {o["op"] for o in t2["operacoes"]} | {o["op"] for o in t3["operacoes"]}
        self.assertEqual(cobertas, set(VAL.CAMPOS))                # as duas demonstrações (P1.3.3 + P1.3.5) cobrem as 12 operações


# ====================================================================== C · reais no Photoshop
@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and apoio.photoshop_disponivel(), "Photoshop 22 indisponível por COM")
class C_PhotoshopReal(unittest.TestCase):
    USUARIO = "DOCUMENTO-DO-USUARIO-TESTE"

    @classmethod
    def setUpClass(cls):
        os.makedirs(RESULTADOS, exist_ok=True)
        cls.dir = tempfile.mkdtemp(prefix="real_", dir=RESULTADOS)
        cls.rel = REL_RESULTADOS + "/" + os.path.basename(cls.dir)
        apoio.png(os.path.join(cls.dir, "objeto.png"), 600, 600)
        apoio.png_corrompido(os.path.join(cls.dir, "corrompido.png"))
        cls.estado_inicial = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        assert apoio.rodar_jsx_de_teste("documento_usuario.jsx", "criar", cls.USUARIO) == "criado"
        cls.estado_usuario = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        cls.runs = {}
        for nome in ("a", "b"):
            os.makedirs(os.path.join(cls.dir, nome))
            t = apoio.trabalho_demo(cls.rel + "/" + nome, "demo", cls.rel + "/objeto.png")
            cls.runs[nome] = EXE.executar(t, CARIMBO)
        os.makedirs(os.path.join(cls.dir, "falha"))
        t = apoio.trabalho_demo(cls.rel + "/falha", "demo", cls.rel + "/corrompido.png")
        cls.runs["falha"] = EXE.executar(t, CARIMBO)
        cls.estado_final = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))

    @classmethod
    def tearDownClass(cls):
        apoio.rodar_jsx_de_teste("documento_usuario.jsx", "fechar", cls.USUARIO)   # só o documento criado pelo teste

    def es3_direto(self, mexer, nome, hash_errado=False):
        """manda ao ES3 um trabalho RESOLVIDO adulterado, pulando o Python: o ES3 tem de recusar antes de criar documento."""
        base = json.loads(_ler(os.path.join(self.dir, "a", "demo.trabalho.json")))
        pasta = os.path.join(self.dir, "es3-" + nome); os.makedirs(pasta)
        base["saida"]["pasta"] = pasta.replace("\\", "/")
        mexer(base)
        p = os.path.join(pasta, "trabalho.json")
        texto = jsonc.serializar(base)
        with open(p, "x", encoding="utf-8") as f:
            f.write(texto)
        r = EXE.chamar_photoshop(p, "00000000" if hash_errado else log.hash_curto(texto))
        self.assertFalse(r["ok"], nome)
        self.assertIn(r["etapa"], ("integridade", "validacao_es3"), r)
        self.assertNotIn("documento_id", r)                                       # nenhum documento foi criado
        self.assertEqual(r["documentos_abertos_depois"], r["documentos_abertos_antes"])
        self.assertTrue(r["documentos_preexistentes_intactos"])
        self.assertEqual(sorted(os.listdir(pasta)), ["trabalho.json"])           # nada gravado
        return r["erro"]

    # ---------------------------------------------------------------- criação, editabilidade, organização
    def test_20_execucao_completa_marca_ficticia(self):
        m, r = self.runs["a"]
        self.assertEqual(m["status"], "ok", r.get("erro"))
        self.assertEqual(sorted(m["arquivos_finais"]), ["demo.pagina-01.jpg", "demo.pagina-02.jpg", "demo.previa.jpg", "demo.psd"])
        self.assertEqual(m["parciais"], [])
        self.assertTrue(r["programa"].startswith("Photoshop 22.5"))

    def test_21_textos_editaveis_e_tipografia(self):
        inv = json.loads(_ler(os.path.join(self.dir, "a", "demo.inventario.json")))
        cam = {c["id"]: c for c in inv["camadas"]}
        man, apoio_, lit = cam["p01-manchete-01"], cam["p01-apoio-01"], cam["p02-literal-01"]
        for c in (man, apoio_, lit):
            self.assertEqual(c["tipo"], "texto")                                  # camada de texto real, não rasterizada
        self.assertEqual(man["texto"]["conteudo"], "TEXTO EDITÁVEL DE TESTE")
        self.assertEqual(man["texto"]["fonte"], "Georgia-Bold")                   # fonte da marca fictícia
        self.assertGreaterEqual(man["texto"]["tamanho_px"], 72)                   # 'caber' reduziu, mas não abaixo do mínimo
        self.assertLessEqual(man["caixa"]["largura"], 1072 + 0.5)                 # coube na zona segura
        self.assertAlmostEqual(man["caixa"]["x"] + man["caixa"]["largura"] / 2, 600, delta=1)   # centralizado na zona segura
        self.assertTrue(apoio_["texto"]["paragrafo"]); self.assertEqual(apoio_["texto"]["alinhamento"], "CENTER")
        self.assertEqual(apoio_["texto"]["tamanho_px"], 34)
        self.assertEqual(lit["texto"]["conteudo"], "app.quit(); $.evalFile('x.jsx')")   # texto que parece código fica texto

    def test_22_grupos_formas_gradiente_objeto_inteligente_mascaras_e_efeitos(self):
        inv = json.loads(_ler(os.path.join(self.dir, "a", "demo.inventario.json")))
        cam = {c["id"]: c for c in inv["camadas"]}
        self.assertNotIn(None, cam)                                               # toda camada tem id estável
        self.assertEqual([c["id"] for c in inv["camadas"] if c["profundidade"] == 0], ["p02-fundo-01", "p01-conteudo-01", "p01-fundo-01"])
        self.assertEqual(cam["p01-cartao-01"]["pai"], "p01-conteudo-01")
        self.assertEqual(cam["p01-base-01"]["tipo"], "forma_gradiente")
        for i in ("p01-cartao-01", "p01-detalhe-01", "p02-estrela-01"):
            self.assertEqual(cam[i]["tipo"], "forma"); self.assertTrue(cam[i]["mascara_vetorial"])   # forma vetorial editável
        so = cam["p01-objeto-01"]
        self.assertEqual(so["tipo"], "objeto_inteligente")
        self.assertEqual({k: so["objeto_inteligente"][k] for k in ("largura_nativa", "altura_nativa")}, {"largura_nativa": 600, "altura_nativa": 600})
        self.assertEqual(so["objeto_inteligente"]["filtros_inteligentes"], 0)    # P1.3.5: sem desfoque, sem filtro
        self.assertLessEqual(so["caixa"]["largura"], 420 + 1)                     # 'conter' na caixa de 420, sem ampliar
        self.assertTrue(so["mascara_de_camada"])
        self.assertTrue(cam["p01-detalhe-01"]["recorte"])
        ordem = [c["id"] for c in inv["camadas"]]
        self.assertGreater(ordem.index("p01-sombra-02"), ordem.index("p01-objeto-01"))   # sombra em camada própria, abaixo do objeto
        self.assertEqual(cam["p01-sombra-02"]["tipo"], "pixels")
        self.assertEqual(cam["p01-brilho-01"]["modo"], "SCREEN")
        self.assertAlmostEqual(cam["p01-sombra-01"]["opacidade"], 45, delta=0.5)

    def test_23_posicionamento_alinhamento_e_transformacao(self):
        inv = json.loads(_ler(os.path.join(self.dir, "a", "demo.inventario.json")))
        cam = {c["id"]: c for c in inv["camadas"]}
        lit = cam["p02-literal-01"]["caixa"]
        self.assertAlmostEqual(lit["x"] + lit["largura"] / 2, 1800, delta=1)    # centro da página 2
        so = cam["p01-objeto-01"]["caixa"]
        self.assertAlmostEqual(so["x"] + so["largura"] / 2, 600 + 210, delta=1)  # centro da caixa da imagem
        est = cam["p02-estrela-01"]["caixa"]
        self.assertLess(est["largura"], 600)                                     # escala 90 %
        self.assertEqual(self.runs["a"][1]["escalas_de_imagem"]["p01-objeto-01"]["escala_pct"], 70)   # 420/600

    def test_24_salvar_e_reabrir_psd(self):
        """reabertura pelo extrator da regressão (P1.3.1): confere o SHA-256 antes/depois e lê textos e objetos do PSD salvo."""
        psd = os.path.join(self.dir, "a", "demo.psd"); saida = os.path.join(self.dir, "reaberto")
        r = apoio._exclusao().rodar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",   # P1.3.7: sob a trava
                                     os.path.join(ADP, "regressao", "extrair_referencia.ps1"), "-Psd", psd, "-Saida", saida, "-LarguraSlide", "1200", "-SemRender"],
                                    "teste_extrair_referencia", 600)
        self.assertEqual(r.returncode, 0, r.stdout.decode("utf-8", "replace"))
        inv = json.loads(_ler(os.path.join(saida, "inventario.json")))
        textos = {t["conteudo"] for p in inv["paginas"] for t in p["textos"]}
        self.assertIn("TEXTO EDITÁVEL DE TESTE", textos)
        self.assertIn("app.quit(); $.evalFile('x.jsx')", textos)
        self.assertTrue(any(o["tipo"] == "objeto-inteligente" for p in inv["paginas"] for o in p["objetos"]))
        self.assertEqual(inv["documento"], {"largura": 2400, "altura": 1200, "resolucao": 72})

    def test_25_reprodutivel_entre_execucoes(self):
        """mesmo trabalho, duas execuções: inventários iguais e prévias idênticas pela comparação de imagens da regressão."""
        import imagens
        ia = json.loads(_ler(os.path.join(self.dir, "a", "demo.inventario.json")))
        ib = json.loads(_ler(os.path.join(self.dir, "b", "demo.inventario.json")))
        tira = lambda inv: [{k: v for k, v in c.items() if k != "layer_id"} for c in inv["camadas"]]
        self.assertEqual(tira(ia), tira(ib))
        with open(os.path.join(RAIZ, "sistema", "regressao", "tolerancias.json"), encoding="utf-8") as f:
            tol = json.load(f)
        for n in ("demo.pagina-01.jpg", "demo.pagina-02.jpg"):
            res = imagens.comparar(os.path.join(self.dir, "a", n), os.path.join(self.dir, "b", n), tol["imagem"])
            self.assertEqual(res["status"], "igual", (n, res["alteracoes"]))

    # ---------------------------------------------------------------- segurança
    def test_26_documentos_existentes_preservados(self):
        u0 = [d for d in self.estado_usuario if d["nome"] == self.USUARIO][0]
        u1 = [d for d in self.estado_final if d["nome"] == self.USUARIO]
        self.assertEqual(len(u1), 1)                                              # continua aberto
        self.assertEqual((u1[0]["camadas"], u1[0]["salvo"]), (u0["camadas"], u0["salvo"]))   # não foi alterado nem salvo
        self.assertTrue(u1[0]["ativo"])                                           # e voltou a ser o documento ativo
        self.assertEqual(len(self.estado_final), len(self.estado_usuario))       # nenhum documento da execução ficou aberto
        for k in ("a", "b", "falha"):
            self.assertTrue(self.runs[k][1]["documentos_preexistentes_intactos"], k)
            self.assertTrue(self.runs[k][1]["preferencias_restauradas"], k)   # réguas, unidades, diálogos, aspas
            self.assertEqual(self.runs[k][1]["documentos_abertos_depois"], self.runs[k][1]["documentos_abertos_antes"], k)

    def test_27_recuperacao_segura_apos_falha(self):
        m, r = self.runs["falha"]
        self.assertEqual(m["status"], "falha")
        self.assertFalse(r["ok"]); self.assertIn("imagem p01-objeto-01", r["etapa"])   # falhou no meio, depois de criar o documento
        self.assertIn("documento_id", r)
        self.assertTrue(r.get("fechado_apos_falha"))                               # o documento da execução foi fechado sem salvar
        self.assertEqual(m["arquivos_finais"], {})
        pasta = os.path.join(self.dir, "falha")
        self.assertEqual([a for a in os.listdir(pasta) if a.endswith((".psd", ".jpg"))], [])   # nenhum PSD/prévia (nem parcial)
        self.assertTrue(os.path.isfile(os.path.join(pasta, "demo.manifesto.json")))

    def test_28_es3_recusa_entradas_invalidas_sem_criar_documento(self):
        e = self.es3_direto(lambda t: t["documento"].update(largura=40000, largura_pagina=20000), "grande")
        self.assertEqual(e["codigo"], "FORA_DO_LIMITE")
        e = self.es3_direto(lambda t: t["operacoes"].append({"op": "script", "id": "p01-x-01"}), "operacao")
        self.assertEqual(e["contexto"]["motivo"], "operacao_desconhecida")
        e = self.es3_direto(lambda t: t["operacoes"][12].update(codigo="app.quit()"), "campo")
        self.assertEqual(e["codigo"], "VALOR_INVALIDO")
        e = self.es3_direto(lambda t: t["operacoes"][12].update(fonte="FonteQueNaoExiste-Bold"), "fonte")
        self.assertEqual(e["contexto"]["motivo"], "fonte_ausente")
        e = self.es3_direto(lambda t: None, "hash", hash_errado=True)
        self.assertEqual(e["contexto"]["motivo"], "hash_divergente")
        e = self.es3_direto(lambda t: t["documento"].update(largura=100000, largura_pagina=50000), "teto")
        self.assertEqual(e["codigo"], "FORA_DO_LIMITE")

    def test_29_es3_recusa_saida_fora_das_raizes_e_sobrescrita(self):
        alvo = os.path.join(os.path.expanduser("~"), "Documents", "Carrosséis", "AGILIZE").replace("\\", "/")
        antes = sorted(os.listdir(alvo))
        e = self.es3_direto(lambda t: t["saida"].update(pasta=alvo), "fora")
        self.assertEqual(e["contexto"]["motivo"], "fora_das_raizes")
        self.assertEqual(sorted(os.listdir(alvo)), antes)                         # nada gravado na pasta da R3/R4
        pasta_a = os.path.join(self.dir, "a").replace("\\", "/")
        e = self.es3_direto(lambda t: t["saida"].update(pasta=pasta_a), "sobrescrita")   # demo.psd já existe em 'a'
        self.assertEqual(e["contexto"]["motivo"], "sobrescrita")

    def test_30_resolucao_diferente_de_72_mantem_tamanho_do_texto(self):
        os.makedirs(os.path.join(self.dir, "ppi"))
        t = {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "ppi", "saida": {"pasta": self.rel + "/ppi", "nome": "ppi"},
             "documento": {"largura": 800, "altura": 400, "resolucao": 144, "fundo": "branco"},
             "operacoes": [{"op": "texto", "id": "p01-texto-01", "texto": "Tamanho 50 px a 144 ppi", "fonte": "Verdana", "tamanho_px": 50,
                            "cor": "#202020", "x": 40, "y": 200},
                           {"op": "texto", "id": "p01-texto-02", "texto": "Caixa", "fonte": "Verdana", "tamanho_px": 30, "cor": "#202020",
                            "caixa": {"x": 40, "y": 260, "largura": 300, "altura": 100}}]}
        m, r = EXE.executar(t, CARIMBO)
        self.assertEqual(m["status"], "ok", r.get("erro"))
        cam = {c["id"]: c for c in r["inventario"]["camadas"]}
        self.assertAlmostEqual(cam["p01-texto-01"]["texto"]["tamanho_px"], 50, delta=0.01)
        self.assertAlmostEqual(cam["p01-texto-02"]["texto"]["tamanho_px"], 30, delta=0.01)
        self.assertEqual(r["inventario"]["documento"]["resolucao"], 144)


# ====================================================================== P1.3.5 · operações novas (sem Photoshop)
class B2_OperacoesP135(_Base):
    def p135(self, nome="demo-p135"):
        return apoio.trabalho_demo_p135(self.rel, nome, self.rel + "/objeto.png")

    def falha(self, t, codigo="CONFIG_INVALIDA", trecho=None):
        c, ctx = cod(VAL.validar, t, CARIMBO)
        self.assertEqual(c, codigo, ctx)
        if trecho:
            self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False))

    def op(self, t, oid):
        return next(o for o in t["operacoes"] if o["id"] == oid)

    def test_31_demonstracao_valida_e_resolvida(self):
        r, rel = VAL.validar(self.p135(), CARIMBO)
        ops = {o["id"]: o for o in r["operacoes"]}
        self.assertEqual(ops["p01-alinhar-01"]["referencia_ret"]["x"], ops["p01-alinhar-01"]["referencia_ret"]["x"])
        self.assertNotIn("referencia_retangulo", ops["p01-alinhar-01"])        # resolvido para o ES3
        self.assertEqual(len(ops["p01-icone-01"]["partes"]), 3)
        self.assertEqual(rel["avisos"], [])

    def test_32_cabecalho_png_e_memoria_por_area(self):
        self.assertEqual(LIM.tamanho_png(os.path.join(self.tmp, "objeto.png")), (64, 64))
        self.assertIsNone(LIM.tamanho_png(os.path.join(self.tmp, "nao-existe.png")))
        d = {"largura": 1000, "altura": 1000}
        base = LIM.memoria_estimada_mb(d, [])
        um = LIM.memoria_estimada_mb(d, [{"op": "luz", "retangulo": {"x": 0, "y": 0, "largura": 100, "altura": 100}, "desfoque_px": 0}])
        self.assertAlmostEqual(um - base, 100 * 100 * 4 * 2 / 1048576)          # só a área da luz
        recortada = LIM.memoria_estimada_mb(d, [{"op": "luz", "retangulo": {"x": -500, "y": -500, "largura": 3000, "altura": 3000}, "desfoque_px": 50,
                                                 "recortar_em": {"x": 0, "y": 0, "largura": 200, "altura": 200}}])
        self.assertAlmostEqual(recortada - base, 200 * 200 * 4 * 2 / 1048576)   # o recorte limita a área

    def test_33_recusas_das_operacoes_novas(self):
        casos = [
            (lambda t: self.op(t, "p01-icone-01").pop("partes"), "partes"),
            (lambda t: self.op(t, "p01-icone-01")["partes"].append({"tipo": "estrela", "retangulo": {"x": 0, "y": 0, "largura": 1, "altura": 1}}), "estrela"),
            (lambda t: self.op(t, "p01-icone-01")["partes"][0].update(codigo="app.quit()"), "codigo"),
            (lambda t: self.op(t, "p01-icone-01").update(contorno_px=3), "composta"),
            (lambda t: self.op(t, "p01-anel-01").update(contorno_px=400), "metade"),
            (lambda t: self.op(t, "p01-base-01").update(partes=[]), "partes"),
            (lambda t: self.op(t, "p01-faixa-01").update(forma="estrela"), "estrela"),
            (lambda t: self.op(t, "p01-faixa-01").update(raio_px=10), "raio_px"),
            (lambda t: self.op(t, "p01-sombra-01").update(abaixo_de="p01-fundo-01"), "abaixo_de"),
            (lambda t: self.op(t, "p01-sombra-01").update(abaixo_de="p01-zzz-01"), "abaixo_de"),
            (lambda t: self.op(t, "p01-encostar-01").update(em="p01-zzz-01"), "'em'"),
            (lambda t: self.op(t, "p01-encostar-01").update(em="p01-palavra-02"), "si mesmo"),
            (lambda t: self.op(t, "p01-risco-01").update(alvo="p01-base-01"), "risco"),
            (lambda t: self.op(t, "p01-risco-01").update(espessura_px=0), None),
            (lambda t: self.op(t, "p01-alinhar-01").pop("referencia_retangulo"), "referencia_retangulo"),
            (lambda t: self.op(t, "p01-vinheta-02").update(inverter="sim"), None),
            (lambda t: self.op(t, "p01-objeto-01").update(desfoque_px=999), "desfoque"),
        ]
        for mexer, trecho in casos:
            t = self.p135(); mexer(t)
            c, ctx = cod(VAL.validar, t, CARIMBO)
            self.assertIn(c, ("CONFIG_INVALIDA", "TIPO_INVALIDO", "VALOR_INVALIDO", "FORA_DO_LIMITE"), (trecho, c, ctx))
            if trecho:
                self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False), ctx)


# ====================================================================== P1.3.5 · REAIS no Photoshop
@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and apoio.photoshop_disponivel(), "Photoshop 22 indisponível por COM")
class D_PhotoshopRealP135(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(RESULTADOS, exist_ok=True)
        cls.dir = tempfile.mkdtemp(prefix="p135_", dir=RESULTADOS)
        cls.rel = REL_RESULTADOS + "/" + os.path.basename(cls.dir)
        apoio.png(os.path.join(cls.dir, "objeto.png"), 600, 600)
        cls.runs = {}
        for nome in ("a", "b"):
            os.makedirs(os.path.join(cls.dir, nome))
            cls.runs[nome] = EXE.executar(apoio.trabalho_demo_p135(cls.rel + "/" + nome, "p135", cls.rel + "/objeto.png"), CARIMBO)
        cls.inv = json.loads(_ler(os.path.join(cls.dir, "a", "p135.inventario.json")))
        cls.cam = {c["id"]: c for c in cls.inv["camadas"]}
        cls.ordem = [c["id"] for c in cls.inv["camadas"]]
        from PIL import Image
        cls.img = Image.open(os.path.join(cls.dir, "a", "p135.previa.jpg")).convert("RGB")

    def test_40_execucao_ok(self):
        for nome in ("a", "b"):
            m, r = self.runs[nome]
            self.assertEqual(m["status"], "ok", r.get("erro"))
            self.assertEqual(m["parciais"], [])

    def test_41_forma_composta_e_uma_unica_camada_vetorial(self):
        c = self.cam["p01-icone-01"]
        self.assertEqual(c["tipo"], "forma"); self.assertTrue(c["mascara_vetorial"])
        self.assertAlmostEqual(c["caixa"]["x"], 120, delta=1); self.assertAlmostEqual(c["caixa"]["largura"], 180, delta=1)   # partes SOMADAS
        self.assertAlmostEqual(c["caixa"]["altura"], 200, delta=1)

    def test_42_contorno_e_anel_vetorial_vazado(self):
        c = self.cam["p01-anel-01"]
        self.assertEqual(c["tipo"], "forma"); self.assertTrue(c["mascara_vetorial"])
        W = self.img.size[0]
        centro, anel = self.img.getpixel((W // 2, W // 2)), self.img.getpixel((W // 2 - 297, W // 2))
        self.assertGreater(sum(anel), sum(centro) + 60)                          # o miolo é vazado: aparece o fundo

    def test_43_mascara_invertida_vinheta(self):
        self.assertTrue(self.cam["p01-vinheta-01"]["mascara_de_camada"])
        W = self.img.size[0]
        canto, meio = self.img.getpixel((20, W // 2)), self.img.getpixel((W // 2 - 150, W // 2 + 150))
        self.assertLess(sum(canto), sum(meio))                                   # escurece fora, preserva dentro

    def test_44_desfoque_e_filtro_inteligente(self):
        so = self.cam["p01-objeto-01"]
        self.assertEqual(so["tipo"], "objeto_inteligente")
        self.assertGreaterEqual(so["objeto_inteligente"]["filtros_inteligentes"], 1)

    def test_45_luz_retangular_abaixo_do_alvo(self):
        self.assertEqual(self.ordem.index("p01-sombra-01"), self.ordem.index("p01-objeto-01") + 1)
        self.assertEqual(self.cam["p01-sombra-01"]["tipo"], "pixels")

    def test_46_encostar_e_risco_medidos(self):
        a, b = self.cam["p01-palavra-01"]["caixa"], self.cam["p01-palavra-02"]["caixa"]
        self.assertAlmostEqual(b["y"], a["y"], delta=1)                          # mesma linha (topo das maiúsculas; o Q tem cauda)
        self.assertTrue(20 <= b["x"] - (a["x"] + a["largura"]) <= 40)             # origem encostada a 28 px da tinta anterior
        n, r = self.cam["p01-negado-01"]["caixa"], self.cam["p01-risco-01"]["caixa"]
        self.assertEqual(self.cam["p01-risco-01"]["tipo"], "forma")
        self.assertAlmostEqual(r["y"] + r["altura"] / 2, n["y"] + n["altura"] / 2, delta=1)
        self.assertAlmostEqual(r["largura"], n["largura"] + 16, delta=1)
        self.assertEqual(self.ordem.index("p01-risco-01") + 1, self.ordem.index("p01-negado-01"))   # logo acima do texto
        self.assertAlmostEqual(n["x"] + n["largura"] / 2, self.img.size[0] / 2, delta=1)            # alinhado ao retângulo

    def test_47_repetivel_entre_execucoes(self):
        ia = json.loads(_ler(os.path.join(self.dir, "a", "p135.inventario.json")))
        ib = json.loads(_ler(os.path.join(self.dir, "b", "p135.inventario.json")))
        tira = lambda inv: [{k: v for k, v in c.items() if k != "layer_id"} for c in inv["camadas"]]
        self.assertEqual(tira(ia), tira(ib))
        from PIL import Image, ImageChops
        a = Image.open(os.path.join(self.dir, "a", "p135.previa.jpg")).convert("RGB")
        b = Image.open(os.path.join(self.dir, "b", "p135.previa.jpg")).convert("RGB")
        self.assertIsNone(ImageChops.difference(a, b).getbbox())                 # prévias idênticas pixel a pixel


if __name__ == "__main__":
    unittest.main()
