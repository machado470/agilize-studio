"""Testes do núcleo compartilhado (P1.3.2).  py -m unittest testes\\nucleo\\test_nucleo.py -v

Compatibilidade ES3:
  COMPROVADA  — JScript 5.8 (Windows Script Host; ES3, sem nenhum programa Adobe): roda aqui, a cada execução.
  COMPROVADA  — ExtendScript do Photoshop 2021 (22.5): pela evidência gravada por testes\\nucleo\\executar_es3_photoshop.ps1,
                aceita só se os arquivos usados forem idênticos aos atuais (SHA-256); senão o teste é PULADO com aviso.
  PRESUMIDA   — Illustrator (não pode ser aberto nesta etapa): mesmo motor ExtendScript, nada executado nele.
"""
import ast, glob, json, os, re, shutil, subprocess, sys, tempfile, unittest, hashlib

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PY = os.path.join(RAIZ, "sistema", "nucleo", "python")
JSX = os.path.join(RAIZ, "sistema", "nucleo", "jsx")
sys.path.insert(0, PY)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "nucleo"))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "identidade"))

import vetores_py as vp                                    # noqa: E402
import verificar_es3                                       # noqa: E402
import identidade                                          # noqa: E402
from nucleo import (erros, validacao, jsonc, cores, geometria, grade, alinhamento,   # noqa: E402
                    tipografia, tokens, elementos, log, config)

TOKENS_AGILIZE = os.path.join(RAIZ, "marcas", "agilize", "identidade", "gerados", "tokens.json")
FIX = os.path.join(RAIZ, "testes", "nucleo", "fixtures")


def _texto(p, enc):
    with open(p, encoding=enc) as f:
        return f.read()


def _bytes(p):
    with open(p, "rb") as f:
        return f.read()


def _gravar(p, t, enc):
    with open(p, "w", encoding=enc, newline="") as f:
        f.write(t)


def ler(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def cod(fn, *a):
    try:
        fn(*a)
    except erros.NucleoErro as e:
        return e.codigo
    return None


class T1_Vetores(unittest.TestCase):
    def test_01_python_cumpre_todos_os_vetores(self):
        vs = vp.carregar_vetores()
        self.assertGreater(len(vs), 500)
        self.assertEqual(vp.conferir(vs, vp.executar(vs)), [])

    def test_02_vetores_tem_positivos_e_negativos_em_todos_os_modulos(self):
        vs = vp.carregar_vetores(); mods = {}
        for v in vs:
            m = v["f"].split(".")[0]
            neg = "erro" in v or ("m" in v and any("erro" in x for x in v["r"]))
            pos = "erro" not in v and (("m" not in v) or any("r" in x for x in v["r"]))
            if neg: mods.setdefault(m, set()).add("neg")
            if pos: mods.setdefault(m, set()).add("pos")
        for m in ["validacao", "json", "cores", "geometria", "grade", "alinhamento", "tipografia", "tokens", "elementos", "log", "config"]:
            self.assertEqual(mods.get(m), {"pos", "neg"}, m)

    def test_03_ids_unicos(self):
        ids = [v["id"] for v in vp.carregar_vetores()]
        self.assertEqual(len(ids), len(set(ids)))


class T2_Determinismo(unittest.TestCase):
    def test_04_python_repetido_da_bytes_iguais(self):
        vs = vp.carregar_vetores()
        self.assertEqual(jsonc.serializar(vp.executar(vs)), jsonc.serializar(vp.executar(vs)))

    def test_05_nucleo_python_nao_le_relogio_nem_sorteia(self):
        for p in glob.glob(os.path.join(PY, "nucleo", "*.py")):
            arv = ast.parse(_texto(p, "utf-8"))
            for no in ast.walk(arv):
                if isinstance(no, (ast.Import, ast.ImportFrom)):
                    nomes = [a.name for a in no.names] + ([no.module] if isinstance(no, ast.ImportFrom) and no.module else [])
                    for n in nomes:
                        self.assertNotIn(n.split(".")[0], {"random", "time", "datetime", "uuid", "secrets"}, p)

    def test_06_log_com_relogio_injetado_e_jsonl_estavel(self):
        instantes = iter(["2026-11-25T07:00:00", "2026-11-25T07:00:01"])
        lg = log.criar_log(log.id_execucao("20261125-070000", "entrada"), lambda: next(instantes))
        lg.registrar("info", "a", "b", {"x": 1.5}); lg.registrar_erro("c", ValueError("falhou"))
        e = lg.entradas()
        self.assertEqual([x["instante"] for x in e], ["2026-11-25T07:00:00", "2026-11-25T07:00:01"])
        self.assertEqual(e[1]["evento"], "ERRO_EXTERNO"); self.assertEqual(e[1]["dados"]["contexto"]["tipo"], "ValueError")
        self.assertEqual(lg.jsonl(), lg.jsonl())
        self.assertTrue(lg.jsonl().endswith("\n") and lg.jsonl().count("\n") == 2)
        self.assertEqual(log.id_execucao("20261125-070000", "entrada"), log.id_execucao("20261125-070000", "entrada"))
        self.assertNotEqual(log.id_execucao("20261125-070000", "entrada"), log.id_execucao("20261125-070000", "entrada2"))


class T3_IsolamentoEntreMarcas(unittest.TestCase):
    def setUp(self):
        self.A = ler(TOKENS_AGILIZE); self.B = ler(os.path.join(FIX, "tokens-marca-b.json"))

    def test_07_resolvedores_simultaneos_nao_se_misturam(self):
        ra, rb = tokens.criar_resolvedor(self.A), tokens.criar_resolvedor(self.B)
        self.assertEqual((ra.marca(), rb.marca()), ("agilize", "marca-b"))
        self.assertEqual(ra.valor("margem-segura"), 96); self.assertEqual(rb.valor("margem-segura"), 64)
        self.assertFalse(ra.existe("cor-principal")); self.assertFalse(rb.existe("cor-laranja"))
        self.assertTrue(set(ra.nomes()).isdisjoint({"cor-principal", "cor-fundo"}))

    def test_08_alterar_a_fonte_ou_o_retorno_nao_afeta_o_resolvedor(self):
        r = tokens.criar_resolvedor(self.A)
        self.A["tokens"]["margem-segura"]["valor"] = 1
        self.assertEqual(r.valor("margem-segura"), 96)
        d = r.detalhe("cor-laranja"); d["valor"] = "#000000"
        self.assertEqual(r.valor("cor-laranja"), "#FF6B00")

    def test_09_campanha_e_isolada_e_nao_cruza_marcas(self):
        self.assertEqual(cod(tokens.criar_resolvedor, self.B, {"campanha": "v3-campanha-cobre"}), "CAMPANHA_INEXISTENTE")
        self.assertEqual(cod(tokens.criar_resolvedor, self.A, {"campanha": "verao"}), "CAMPANHA_INEXISTENTE")
        self.assertEqual(cod(tokens.criar_resolvedor(self.A).valor, "cor-base"), "TOKEN_INEXISTENTE")   # sem campanha, sem escolha criativa
        self.assertEqual(tokens.criar_resolvedor(self.A, {"campanha": "v3-campanha-cobre"}).valor("cor-base"), "#2A1205")

    def test_10_regra_da_marca_e_protegida_contra_a_campanha(self):
        inv = ler(os.path.join(FIX, "tokens-campanha-invasora.json"))
        self.assertEqual(cod(tokens.criar_resolvedor, inv, {"campanha": "x"}), "REGRA_DA_MARCA_PROTEGIDA")
        ra = tokens.criar_resolvedor(self.A, {"campanha": "v3-campanha-cobre"})
        for n in ra.nomes():                                   # nada de 'padrao' vem da campanha
            d = ra.detalhe(n)
            if d["camada"] == "campanha":
                self.assertFalse(n.startswith(("tipo-", "margem", "contraste", "formato-", "marca-", "ampliacao")), n)

    def test_11_modelo_de_marca_reusa_o_gerador_e_resolve_isolado(self):
        dados, _ = identidade.carregar(os.path.join(RAIZ, "marcas", "_modelo-de-marca"))
        tj = {"marca": dados["marca"]["id"], "tokens": identidade.tokens(dados)}   # mesmo gerador da P1.2, em memória
        r = tokens.criar_resolvedor(tj)
        self.assertNotEqual(r.marca(), "agilize")
        self.assertFalse(r.existe("cor-laranja"))
        self.assertIn("margem-segura", r.nomes())
        self.assertIsInstance(tipografia.regras_de_tokens(r), dict)

    def test_12_nucleo_nao_tem_valores_de_marca_nem_da_r4(self):
        """nenhuma cor, fonte, nome de marca/campanha ou medida da R4 fixa no código do núcleo."""
        proibidos_num = {1080, 1350, 5400, 96, 888, 1158, 90, 170, 34, 42, 140, 240}
        proibidos_txt = re.compile(r"#[0-9A-Fa-f]{6}\b|agilize|grotesk|barlow|\binter-|cobre|seguidores|v3-|_grupoagilize", re.I)
        for p in glob.glob(os.path.join(PY, "nucleo", "*.py")):
            arv = ast.parse(_texto(p, "utf-8"))
            docs = {id(n.body[0].value) for n in ast.walk(arv) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                    and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            for no in ast.walk(arv):
                if isinstance(no, ast.Constant) and id(no) not in docs:
                    if isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
                        self.assertNotIn(no.value, proibidos_num, "%s: %r" % (os.path.basename(p), no.value))
                    if isinstance(no.value, str):
                        self.assertIsNone(proibidos_txt.search(no.value), "%s: %r" % (os.path.basename(p), no.value))
        for p in glob.glob(os.path.join(JSX, "*.jsx")):
            bruto = _texto(p, "ascii")
            cod_ = verificar_es3.remover_textos_e_comentarios(bruto)
            for m in re.finditer(r"(?<![\w.])(\d+)(?![\w.])", cod_):
                self.assertNotIn(int(m.group(1)), proibidos_num, "%s: %s" % (os.path.basename(p), m.group(1)))
            textos = re.findall(r'"((?:[^"\\]|\\.)*)"', re.sub(r"//[^\n]*", "", bruto))
            for t in textos:
                self.assertIsNone(proibidos_txt.search(t), "%s: %r" % (os.path.basename(p), t))


class T4_SemApisAdobe(unittest.TestCase):
    PERMITIDOS = {"math", "re", "copy", "json", "os", "sys", "identidade"}

    def test_13_python_so_importa_biblioteca_padrao_e_identidade(self):
        for p in glob.glob(os.path.join(PY, "nucleo", "*.py")):
            arv = ast.parse(_texto(p, "utf-8"))
            for no in ast.walk(arv):
                if isinstance(no, ast.Import):
                    for a in no.names:
                        self.assertIn(a.name.split(".")[0], self.PERMITIDOS, p)
                if isinstance(no, ast.ImportFrom) and no.level == 0:
                    self.assertIn(no.module.split(".")[0], self.PERMITIDOS, p)

    def test_14_importar_o_nucleo_nao_carrega_nada_de_automacao(self):
        cod_ = ("import sys; sys.path[:0]=[%r,%r]; import nucleo.config, nucleo.grade, nucleo.tipografia, nucleo.alinhamento, "
                "nucleo.elementos, nucleo.log; m=set(sys.modules); "
                "print(sorted(x for x in m if x.split('.')[0] in ('win32com','pythoncom','comtypes','ctypes','subprocess','PIL','openai')))") % (PY, os.path.join(RAIZ, "sistema", "identidade"))
        saida = subprocess.run([sys.executable, "-I", "-c", cod_], capture_output=True, text=True, timeout=60)
        self.assertEqual(saida.stdout.strip(), "[]", saida.stderr)

    def test_15_es3_estatico_sem_problemas(self):
        self.assertEqual(verificar_es3.verificar(JSX), [])

    def test_16_verificador_es3_pega_infracoes(self):
        d = tempfile.mkdtemp(prefix="es3neg_")
        try:
            with open(os.path.join(d, "ruim.jsx"), "w", encoding="ascii", newline="\n") as f:
                f.write('var NUCLEO = {};\nNUCLEO.x = (function () {\n    var a = [1, 2,];\n    var d = app.activeDocument;\n'
                        '    let b = Object.keys({}); var c = JSON.parse("1"); var r = Math.random();\n'
                        '    return { default: 1, g: a.forEach(function () {}) };\n})();\nvar VAZOU = 1;\n')
            with open(os.path.join(d, "ordem.txt"), "w", encoding="ascii") as f:
                f.write("ruim.jsx\n")
            texto = "\n".join(verificar_es3.verificar(d))
            for esperado in ["vírgula", "app (", "activeDocument", "let", "Object.*", "JSON nativo", "Math.random", "chave sem aspas", "método de lista", "código de topo"]:
                self.assertIn(esperado, texto)
        finally:
            shutil.rmtree(d)


def _cscript():
    exe = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "cscript.exe")
    return exe if os.path.isfile(exe) else None


class T5_ES3_JScript(unittest.TestCase):
    """Execução real em um motor ES3 sem nenhum programa Adobe (comprova o isolamento e a sintaxe ES3)."""

    @classmethod
    def setUpClass(cls):
        cls.exe = _cscript()
        if not cls.exe:
            raise unittest.SkipTest("cscript.exe indisponível: compatibilidade JScript PRESUMIDA")
        cls.dir = tempfile.mkdtemp(prefix="nucleo_es3_")
        ordem = [l.strip() for l in _texto(os.path.join(JSX, "ordem.txt"), "ascii").splitlines() if l.strip() and not l.startswith("#")]
        fontes = [os.path.join(JSX, n) for n in ordem]
        es3 = os.path.join(RAIZ, "testes", "nucleo", "es3")
        with open(os.path.join(cls.dir, "vetores.wsf"), "w", encoding="ascii") as f:
            f.write("<job>\n" + "".join('<script language="JScript" src="%s"/>\n' % s for s in fontes +
                    [os.path.join(es3, "executor.js"), os.path.join(es3, "host_cscript.js")]) + "</job>\n")
        # globais: roda TODOS os vetores e depois testa cada identificador que aparece no código do núcleo;
        # o que não existia antes de carregar o núcleo e passou a existir = global criado (só NUCLEO é permitido)
        idents = set()
        for n in ordem:
            idents |= set(re.findall(r"[A-Za-z_$][\w$]*", verificar_es3.remover_textos_e_comentarios(_texto(os.path.join(JSX, n), "ascii"))))
        idents -= {"var", "function", "return", "if", "else", "for", "while", "true", "false", "null", "typeof", "new", "try", "catch",
                   "throw", "break", "continue", "in", "this", "undefined", "do", "switch", "case", "default", "delete", "instanceof", "void"}
        lista = ",".join('"%s"' % i for i in sorted(idents))
        with open(os.path.join(cls.dir, "antes.js"), "w", encoding="ascii") as f:
            f.write("var __IDS = [%s], __ANTES = {};\n"
                    "function __existe(n) { try { return eval('typeof ' + n) !== 'undefined'; } catch (e) { return false; } }\n"
                    "for (var __i = 0; __i < __IDS.length; __i++) { if (__existe(__IDS[__i])) { __ANTES[__IDS[__i]] = 1; } }\n" % lista)
        with open(os.path.join(cls.dir, "depois.js"), "w", encoding="ascii") as f:
            f.write("var __NOVOS = [];\n"
                    "for (var __j = 0; __j < __IDS.length; __j++) { if (!__ANTES[__IDS[__j]] && __existe(__IDS[__j])) { __NOVOS.push(__IDS[__j]); } }\n"
                    "WScript.Echo('NOVOS=' + __NOVOS.sort().join(','));\n")
        with open(os.path.join(cls.dir, "globais.wsf"), "w", encoding="ascii") as f:
            f.write("<job>\n" + "".join('<script language="JScript" src="%s"/>\n' % s for s in [os.path.join(cls.dir, "antes.js")] + fontes +
                    [os.path.join(es3, "executor.js"), os.path.join(es3, "host_cscript.js"), os.path.join(cls.dir, "depois.js")]) + "</job>\n")
        cls.saidas = []
        for i in range(2):                                   # dois processos separados
            out = os.path.join(cls.dir, "saida%d.json" % i)
            r = subprocess.run([cls.exe, "//nologo", os.path.join(cls.dir, "vetores.wsf"), RAIZ, out, "2"], capture_output=True, timeout=600)
            if r.returncode != 0:
                raise AssertionError("cscript falhou: %s" % (r.stdout + r.stderr).decode("cp850", "replace"))
            cls.saidas.append(_texto(out, "ascii"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_17_jscript_cumpre_todos_os_vetores(self):
        d = json.loads(self.saidas[0])
        self.assertTrue(d["motor"].startswith("JScript"))
        self.assertEqual(vp.conferir(vp.carregar_vetores(), d["resultados"]), [])

    def test_18_jscript_igual_ao_python_byte_a_byte(self):
        s = self.saidas[0]; r = s[s.index('"resultados":') + 13:-1]
        self.assertEqual(r, jsonc.serializar(vp.executar(vp.carregar_vetores())))

    def test_19_jscript_deterministico_entre_repeticoes_e_processos(self):
        self.assertTrue(json.loads(self.saidas[0])["repeticoes_identicas"])
        self.assertEqual(self.saidas[0], self.saidas[1])

    def test_20_jscript_so_cria_o_global_nucleo(self):
        """depois de carregar o núcleo E rodar todos os vetores, o único identificador novo é NUCLEO
        (pega também variável sem 'var' dentro de função, que no ES3 vira global ao ser executada)."""
        out = os.path.join(self.dir, "saida_globais.json")
        r = subprocess.run([self.exe, "//nologo", os.path.join(self.dir, "globais.wsf"), RAIZ, out, "1"], capture_output=True, timeout=600)
        self.assertEqual(r.stdout.decode("ascii", "replace").strip(), "NOVOS=NUCLEO")


class T6_ES3_Photoshop(unittest.TestCase):
    """Evidência gravada pelo Photoshop 2021 real (testes\\nucleo\\executar_es3_photoshop.ps1)."""

    @classmethod
    def setUpClass(cls):
        pastas = sorted(glob.glob(os.path.join(RAIZ, "testes", "nucleo", "resultados", "photoshop_*")))
        if not pastas:
            raise unittest.SkipTest("sem evidência do Photoshop: compatibilidade ExtendScript PRESUMIDA (rode executar_es3_photoshop.ps1)")
        cls.pasta = pastas[-1]
        ent = ler(os.path.join(cls.pasta, "entradas.json"))
        divergentes = []
        for rel, h in ent.items():
            p = os.path.join(RAIZ, rel)
            if not os.path.isfile(p) or hashlib.sha256(_bytes(p)).hexdigest() != h:
                divergentes.append(rel)
        atuais = [p for p in glob.glob(os.path.join(JSX, "*")) + glob.glob(os.path.join(RAIZ, "testes", "nucleo", "vetores", "*.json"))]
        faltando = [os.path.relpath(p, RAIZ).replace("\\", "/") for p in atuais if os.path.relpath(p, RAIZ).replace("\\", "/") not in ent]
        if divergentes or faltando:
            raise unittest.SkipTest("evidência do Photoshop DESATUALIZADA (%s): rode executar_es3_photoshop.ps1" % ", ".join((divergentes + faltando)[:4]))
        cls.texto = _texto(os.path.join(cls.pasta, "resultado.json"), "utf-8")
        cls.d = json.loads(cls.texto)

    def test_21_photoshop_cumpre_todos_os_vetores(self):
        self.assertNotIn("falha", self.d)
        self.assertTrue(self.d["programa"].startswith("Photoshop 22.5"), self.d["programa"])
        self.assertEqual(vp.conferir(vp.carregar_vetores(), self.d["resultados"]), [])

    def test_22_photoshop_igual_ao_python_byte_a_byte(self):
        r = self.texto[self.texto.index('"resultados":') + 13:-1]
        self.assertEqual(r, jsonc.serializar(vp.executar(vp.carregar_vetores())))

    def test_23_photoshop_deterministico_e_sem_documentos(self):
        self.assertTrue(self.d["repeticoes_identicas"])
        self.assertEqual((self.d["documentos_abertos_antes"], self.d["documentos_abertos_depois"]), (0, 0))


class T7_Configuracao(unittest.TestCase):
    def test_24_contrato_valido_e_integracao_com_tokens_e_grade(self):
        c = config.carregar(os.path.join(FIX, "formato-valido.json"), "formato-producao.v1")
        f = grade.montar_formato(c, tokens.criar_resolvedor(ler(TOKENS_AGILIZE)))
        self.assertEqual(len(f["paginas"]), 3)
        self.assertEqual(f["documento"]["largura"], 3 * f["largura"])
        for p in f["paginas"]:
            self.assertTrue(geometria.contem(p["pagina"], p["zona_segura"]))
            for col in p["colunas"]:
                self.assertEqual(grade.verificar_dentro(col, p["zona_segura"]), [])
            self.assertEqual(grade.paginas_tocadas(p["zona_segura"], f["largura"]), [p["numero"]])

    def test_25_contrato_recusa_ausentes_tipos_e_versao(self):
        self.assertEqual(cod(config.carregar, os.path.join(FIX, "formato-sem-paginas.json"), "formato-producao.v1"), "CONFIG_INVALIDA")
        self.assertEqual(cod(config.carregar, os.path.join(FIX, "formato-esquema-errado.json"), "formato-producao.v1"), "ESQUEMA_INCOMPATIVEL")
        try:
            config.carregar(os.path.join(FIX, "formato-tipos-errados.json"), "formato-producao.v1"); self.fail("aceitou")
        except erros.NucleoErro as e:
            self.assertEqual(e.codigo, "CONFIG_INVALIDA")
            t = " | ".join(e.contexto["erros"])
            for trecho in ["config.id", "config.paginas", "config.grade"]:
                self.assertIn(trecho, t)
        self.assertEqual(cod(config.carregar, os.path.join(FIX, "nao-existe.json"), "formato-producao.v1"), "ARQUIVO_AUSENTE")
        self.assertEqual(cod(config.contrato, "nao-existe.v9"), "ARQUIVO_AUSENTE")

    def test_26_leitura_com_bom_e_json_quebrado_com_linha(self):
        d = tempfile.mkdtemp(prefix="cfg_")
        try:
            p1 = os.path.join(d, "bom.json"); p2 = os.path.join(d, "quebrado.json")
            _gravar(p1, '{"esquema": "agilize-studio/formato-producao@1", "id": "a", "formato_marca": "b", "paginas": 1}', "utf-8-sig")
            _gravar(p2, '{\n "esquema": "x",\n "id": ,\n}', "utf-8")
            self.assertEqual(config.carregar(p1, "formato-producao.v1")["id"], "a")
            try:
                config.ler_json(p2); self.fail("aceitou")
            except erros.NucleoErro as e:
                self.assertEqual((e.codigo, e.contexto["linha"]), ("JSON_INVALIDO", 3))
        finally:
            shutil.rmtree(d)

    def test_27_contrato_e_um_json_schema_valido_para_o_validador_reutilizado(self):
        esq = config.contrato("formato-producao.v1")
        self.assertEqual(esq["$id"], "agilize-studio/formato-producao@1")
        erros_ = []; identidade._checar({"esquema": esq["$id"], "id": "ok", "formato_marca": "feed-retrato", "paginas": 1}, esq, esq, "x", erros_)
        self.assertEqual(erros_, [])


class T8_ErrosEConsistencia(unittest.TestCase):
    def test_28_catalogo_de_erros_identico_nas_duas_linguagens(self):
        texto = _texto(os.path.join(JSX, "erros.jsx"), "ascii")
        es3 = sorted(re.findall(r'^\s+"([A-Z_]+)": "', texto, re.M))
        self.assertEqual(es3, erros.codigos())

    def test_29_capturar_e_normalizar_nunca_lancam(self):
        r = erros.capturar(lambda: 1 / 0)
        self.assertEqual((r["ok"], r["erro"]["codigo"], r["erro"]["contexto"]["tipo"]), (False, "ERRO_EXTERNO", "ZeroDivisionError"))
        self.assertEqual(erros.capturar(lambda a: a + 1, [1]), {"ok": True, "valor": 2})
        self.assertEqual(erros.NucleoErro("NAO_EXISTE", "x").codigo, "CODIGO_DESCONHECIDO")

    def test_30_contraste_do_nucleo_e_o_mesmo_da_identidade(self):
        """reuso, não cópia: as razões de contraste conferem com as que validaram a marca na P1.2."""
        t = ler(TOKENS_AGILIZE)["tokens"]
        hexes = sorted({v["valor"] for v in t.values() if v["tipo"] == "cor"})
        for a in hexes:
            for b in hexes:
                self.assertEqual(cores.contraste(a, b), identidade.contraste(a, b))

    def test_31_cores_e_unidades_consistentes_ida_e_volta(self):
        for h in ["#000000", "#FFFFFF", "#123456", "#FF6B00", "#ABCDEF"]:
            self.assertEqual(cores.rgb_para_hex(cores.hex_para_rgb(h)), h)
        for u in geometria.UNIDADES:
            for w in geometria.UNIDADES:
                ida = geometria.converter(123.25, u, w, 300)
                self.assertAlmostEqual(geometria.converter(ida, w, u, 300), 123.25, places=9)
        self.assertEqual(geometria.converter(72, "pt", "px", 72), 72)       # 72 ppi: 1 pt = 1 px

    def test_32_margens_e_posicionamento_nos_limites(self):
        pag = grade.pagina(1, 1000, 800)
        self.assertEqual(grade.area_util(pag, 399)["largura"], 202)
        self.assertEqual(cod(grade.area_util, pag, 400), "GEOMETRIA_INVALIDA")    # altura chega a 0
        z = grade.area_util(pag, 50)
        dentro = geometria.retangulo(50, 50, 900, 700)
        self.assertEqual(grade.verificar_dentro(dentro, z), [])
        self.assertEqual(grade.verificar_dentro(geometria.deslocar(dentro, 0.5, 0), z), [{"lado": "direita", "excesso": 0.5}])
        self.assertEqual(grade.paginas_tocadas(geometria.retangulo(999.5, 0, 1, 1), 1000), [1, 2])
        self.assertEqual(grade.paginas_tocadas(geometria.retangulo(999, 0, 1, 1), 1000), [1])


# ------------------------------------------------------------------ P1.3.2a · consolidação
FICTICIA_TOKENS = os.path.join(RAIZ, "testes", "identidade", "fixtures", "marca-ficticia", "identidade", "gerados", "tokens.json")
VETORES_P132 = {   # os 543 vetores da P1.3.2 ficam intocados (SHA-256 dos arquivos aprovados)
    "01-base.json": "2fd3d925cc5ed992183e87fc524be59e2c035dfa54281f4e8eedaee1556a5cde",
    "02-cores-geometria.json": "29c9d6f222367ff47f3b4d0b0c253c981db0f8a553eee9b5fd232338381fea2e",
    "03-grade-alinhamento-tipografia.json": "cef152681930fa39976f0f209c64a718e7967a2db8f8a77d21de7f705730aa61",
    "04-tokens-elementos-log.json": "e07ae5ce575b9fb72a58ef3c5c047a41535a7c8203db0f29c468b2bbaf6ab563",
    "05-numeros.json": "ef6a2ecb5ed75570c88601236a97a4c834d1c4c4e93e6c6e6e0467097aad8054",
}
CFG = {"esquema": "agilize-studio/formato-producao@1", "id": "t", "formato_marca": "quadrado", "paginas": 1}


def _cfg(**k):
    d = dict(CFG); d.update(k); return d


def _validar(d):
    return config.validar(d, config.contrato("formato-producao.v1"))


class T9_ConsolidacaoP132a(unittest.TestCase):
    def test_33_vetores_da_p132_preservados(self):
        n = 0
        for nome, h in VETORES_P132.items():
            p = os.path.join(RAIZ, "testes", "nucleo", "vetores", nome)
            self.assertEqual(hashlib.sha256(_bytes(p)).hexdigest(), h, nome)
            n += len(jsonc.analisar(_texto(p, "utf-8"))["vetores"])
        self.assertEqual(n, 543)
        self.assertGreater(len(vp.carregar_vetores()), 543)

    def test_34_contrato_maximos_nos_limites(self):
        for k, ok, ruim in [("paginas", [1, 20], [0, 21]), ]:
            for x in ok: self.assertEqual(_validar(_cfg(**{k: x}))[k], x)
            for x in ruim: self.assertEqual(cod(_validar, _cfg(**{k: x})), "CONFIG_INVALIDA", x)
        for col, med, aceita in [(1, 0, True), (24, 1000, True), (25, 0, False), (0, 0, False), (2, 1000.5, False), (2, -0.5, False)]:
            r = cod(_validar, _cfg(grade={"colunas": col, "medianiz_px": med}))
            self.assertEqual(r is None, aceita, (col, med, r))
        self.assertEqual(cod(_validar, _cfg(id="x" * 65)), "CONFIG_INVALIDA")
        self.assertIsNone(cod(_validar, _cfg(id="x" * 64)))

    def test_35_contrato_recusa_campos_desconhecidos_e_aceita_anotacoes(self):
        try:
            _validar(_cfg(paginass=2)); self.fail("aceitou campo desconhecido")
        except erros.NucleoErro as e:
            self.assertIn("campo desconhecido 'paginass'", " ".join(e.contexto["erros"]))
        self.assertEqual(cod(_validar, _cfg(grade={"colunas": 2, "medianiz_px": 8, "cor": "x"})), "CONFIG_INVALIDA")
        self.assertIsNone(cod(_validar, _cfg(_nota="anotação", grade={"colunas": 2, "medianiz_px": 8, "_por_que": "x"})))
        for f in ["formato-valido.json"]:                                            # contrato existente segue aceito
            self.assertEqual(config.carregar(os.path.join(FIX, f), "formato-producao.v1")["paginas"], 3)

    def test_36_contrato_com_regra_nao_suportada_e_recusado(self):
        esq = config.contrato("formato-producao.v1"); esq["properties"]["paginas"]["multipleOf"] = 2
        try:
            config.validar(_cfg(), esq); self.fail("aceitou contrato com regra ignorada")
        except erros.NucleoErro as e:
            self.assertEqual((e.codigo, e.contexto["motivo"]), ("CONFIG_INVALIDA", "contrato_nao_suportado"))
        for p in glob.glob(os.path.join(RAIZ, "sistema", "nucleo", "contratos", "*.json")):
            self.assertEqual(identidade.palavras_nao_suportadas(ler(p)), [], p)

    def test_37_campanhas_parecidas_resolvem_sem_ambiguidade(self):
        fi, ag = ler(FICTICIA_TOKENS), ler(TOKENS_AGILIZE)
        f = {c: tokens.criar_resolvedor(fi, {"campanha": c}).valor("cor-fundo") for c in ("lancamento", "relancamento", "lancamento2")}
        self.assertEqual(f, {"lancamento": "#102030", "relancamento": "#203040", "lancamento2": "#304050"})
        self.assertFalse(tokens.criar_resolvedor(fi, {"campanha": "relancamento"}).existe("fonte-display"))
        same = "v3-campanha-cobre"                                                  # mesmo id, marcas diferentes
        rf, ra = tokens.criar_resolvedor(fi, {"campanha": same}), tokens.criar_resolvedor(ag, {"campanha": same})
        self.assertEqual((rf.valor("cor-base"), ra.valor("cor-base")), ("#0F2A3A", "#2A1205"))
        self.assertEqual((rf.valor("margem-segura"), ra.valor("margem-segura")), (64, 96))
        pre = ler(os.path.join(FIX, "tokens-campanhas-prefixo.json"))
        try:
            tokens.criar_resolvedor(pre, {"campanha": "promo"}); self.fail("resolveu campanha ambígua")
        except erros.NucleoErro as e:
            self.assertEqual((e.codigo, e.contexto["motivo"]), ("CONFIG_INVALIDA", "campanha_ambigua"))
        self.assertEqual(tokens.criar_resolvedor(pre, {"campanha": "promo-natal"}).valor("cor-fundo"), "#00AA00")
        inv = ler(FICTICIA_TOKENS); inv["tokens"]["camp-lancamento-margem-segura"] = {"valor": 1, "camada": "campanha"}
        self.assertEqual(cod(tokens.criar_resolvedor, inv, {"campanha": "lancamento"}), "REGRA_DA_MARCA_PROTEGIDA")   # proteção vem antes

    def test_38_marca_ficticia_funciona_sem_adaptacao_no_nucleo(self):
        r = tokens.criar_resolvedor(ler(FICTICIA_TOKENS))
        for fm, (l, a) in {"quadrado": (1200, 1200), "paisagem": (1600, 900)}.items():
            f = grade.montar_formato(_cfg(formato_marca=fm, paginas=3, grade={"colunas": 2, "medianiz_px": 10}), r)
            self.assertEqual((f["largura"], f["altura"], f["documento"]["largura"]), (l, a, 3 * l))
            self.assertEqual(f["paginas"][0]["zona_segura"]["x"], 64)
        reg = tipografia.regras_de_tokens(r)
        self.assertEqual(tipografia.verificar_tamanho(reg, "manchete", 72), [])
        self.assertEqual(tipografia.verificar_tamanho(reg, "manchete", 71.9)[0]["codigo"], "ABAIXO_DO_MINIMO")
        self.assertTrue(cores.atende_contraste("#F4F1EA", r.valor("cor-carvao"), r.valor("contraste-apoio-min"))["ok"])
        for p in glob.glob(os.path.join(PY, "nucleo", "*.py")) + glob.glob(os.path.join(JSX, "*.jsx")):
            self.assertIsNone(re.search(r"\b(ficticia|menta|carvao|promo)\b", _texto(p, "utf-8"), re.I), p)

    def test_39_json_recusa_chave_repetida_e_proto(self):
        for t in ['{"a":1,"a":2}', '{"x":{"b":1,"b":1}}', '{"__proto__":{}}']:
            self.assertEqual(cod(jsonc.analisar, t), "JSON_INVALIDO", t)
        d = tempfile.mkdtemp(prefix="cfg_")
        try:
            p = os.path.join(d, "dup.json")
            _gravar(p, '{"esquema": "agilize-studio/formato-producao@1", "id": "a", "formato_marca": "b", "paginas": 1, "paginas": 99}', "utf-8")
            self.assertEqual(cod(config.carregar, p, "formato-producao.v1"), "JSON_INVALIDO")   # antes: ficava com o último valor
        finally:
            shutil.rmtree(d)

    def test_41_inteiros_grandes_saem_como_no_es3(self):
        """antes da P1.3.2a o Python escrevia 2^53+1 e 10^22 por extenso; o ES3 só tem o double (saídas medidas no JScript 5.8)."""
        es3 = {2 ** 53: "9007199254740992", 2 ** 53 + 1: "9007199254740992", -(2 ** 53 + 1): "-9007199254740992",
               2 ** 60: "1152921504606847000", 10 ** 21: "1e+21", 10 ** 22: "1e+22", 1080: "1080"}
        for x, s in es3.items():
            self.assertEqual(jsonc.numero_texto(x), s, x)
        self.assertEqual(cod(jsonc.numero_texto, 10 ** 400), "VALOR_INVALIDO")
        self.assertEqual(jsonc.serializar({"n": 2 ** 53 + 1}), '{"n":9007199254740992}')

    def test_40_desempenho_de_operacoes_graficas_comuns(self):
        """guarda contra regressão grosseira (limites folgados; os números medidos estão no README)."""
        import time
        r = tokens.criar_resolvedor(ler(TOKENS_AGILIZE))
        t0 = time.perf_counter()
        for _ in range(200):
            f = grade.montar_formato({"esquema": CFG["esquema"], "id": "t", "formato_marca": "feed-retrato", "paginas": 20,
                                      "grade": {"colunas": 4, "medianiz_px": 12}}, r)
            z = f["paginas"][0]["zona_segura"]
            rets = [geometria.retangulo(i * 3, i * 2, 40, 30) for i in range(15)]
            alinhamento.distribuir(rets, "x", z["x"], z["x"] + z["largura"])
            for q in rets: grade.verificar_dentro(q, z)
            jsonc.serializar(f)
        self.assertLess(time.perf_counter() - t0, 10.0)


if __name__ == "__main__":
    unittest.main()
