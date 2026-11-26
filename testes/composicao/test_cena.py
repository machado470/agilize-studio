"""Testes da composição por CENA e da R4 reconstruída (P1.3.5).   py -m unittest testes\\composicao\\test_cena.py -v

A · sem Photoshop: o briefing da R4 compila de forma determinística; proteções da marca (contraste, mínimos, margem);
    recusas (componente inexistente/circular, papel, cor, parâmetro, linhas, ênfase, formato, imagem, variante ambígua);
    textura de grão reproduzível; o compositor e a cena não guardam valores da marca nem da R4.
B · REAL no Photoshop: a R4 reconstruída é montada DUAS vezes; as montagens têm de ser idênticas e a entrega nunca
    aparece como aprovada para publicação.
"""
import copy, glob, hashlib, json, os, re, shutil, sys, tempfile, unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "composicoes", "python"))
from compositor import carregar as C, compilar as K, produzir as PR, texturas as TX, cena as CENA  # noqa: E402
from nucleo import erros  # noqa: E402
from adaptador_photoshop import validar as VAL  # noqa: E402
sys.path.insert(0, os.path.join(RAIZ, "testes", "adaptador_photoshop"))
import apoio  # noqa: E402

PROJ = os.path.join(RAIZ, "projetos", "agilize", "carrosseis", "2026-11-20-seguidores-x-clientes")
REL_PROJ = "projetos/agilize/carrosseis/2026-11-20-seguidores-x-clientes"
ESTILO = os.path.join(RAIZ, "sistema", "estilos", "agilize-campanha-cobre", "estilo.json")


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def briefing():
    return ler(os.path.join(PROJ, "briefing.json"))


def cod(fn, *a):
    try:
        fn(*a)
    except erros.NucleoErro as e:
        return e.codigo, json.dumps(e.contexto, ensure_ascii=False)
    return None, ""


class _ComEstiloTemporario(unittest.TestCase):
    """copia o estilo da campanha para uma pasta temporária (com outro id) para mexer sem tocar no original."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cena_")
        self.est = ler(ESTILO)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def compilar_com(self, mexer=None, mexer_briefing=None):
        e = copy.deepcopy(self.est); e["id"] = "cobre-teste"
        if mexer:
            mexer(e)
        os.makedirs(os.path.join(self.tmp, "cobre-teste"), exist_ok=True)
        with open(os.path.join(self.tmp, "cobre-teste", "estilo.json"), "w", encoding="utf-8") as f:
            json.dump(e, f, ensure_ascii=False)
        b = briefing(); b["estilo"] = "cobre-teste"
        if mexer_briefing:
            mexer_briefing(b)
        return cod(K.compilar, b, "feed-retrato", [self.tmp])


# ====================================================================== A · sem Photoshop
class A_Cena(_ComEstiloTemporario):
    def test_01_r4_compila_deterministica_e_passa_no_adaptador(self):
        t1, r1 = K.compilar(briefing(), "feed-retrato")
        t2, r2 = K.compilar(briefing(), "feed-retrato")
        self.assertEqual(json.dumps(t1, sort_keys=True), json.dumps(t2, sort_keys=True))
        self.assertEqual(r1["assinatura_trabalho"], r2["assinatura_trabalho"])
        self.assertEqual(r1["avisos"], [])
        self.assertEqual([v["variante"] for v in r1["variantes"]],
                         ["cobre-ima-sobre-manchete", "cobre-celular-notificacoes", "cobre-pessoa-escolhida", "cobre-escada-alvo", "cobre-botao-clique"])
        paginas = [o for o in t1["operacoes"] if o["op"] == "grupo" and "pai" not in o]
        self.assertEqual([o["nome"] for o in paginas], ["Slide %02d" % i for i in range(1, 6)])   # 1 grupo por página (regressão)
        for tx in r1["texturas"]:
            TX.garantir_grao(os.path.join(RAIZ, os.path.dirname(tx["arquivo"])), tx["largura"], tx["altura"], tx["semente"], tx["desvio"])
        t1["saida"]["pasta"] = apoio.REL_RESULTADOS
        t1["saida"]["nome"] = "nao-existe-cena-%s" % hashlib.sha1(os.urandom(8)).hexdigest()[:8]
        _, rel = VAL.validar(t1, "20261125-120000")                              # mesmas proteções do adaptador, sem duplicar
        self.assertLessEqual(rel["memoria_estimada_mb"], 1536)

    def test_02_textos_respeitam_papeis_e_minimos_da_marca(self):
        t, _ = K.compilar(briefing(), "feed-retrato")
        textos = [o for o in t["operacoes"] if o["op"] == "texto"]
        self.assertEqual(len(textos), 40)
        regras = {"manchete": 90, "destaque": 140, "apoio": 34, "rotulo": 18, "assinatura": 40}   # tokens 'tipo-*-min' da AGILIZE
        for o in textos:
            self.assertIn(o["papel_tipografico"], regras, o["texto"])
            self.assertGreaterEqual(o["tamanho_px"], regras[o["papel_tipografico"]], o["texto"])
            self.assertIn("caber", o, o["texto"])                                # nunca reduz abaixo do mínimo da marca
            self.assertGreaterEqual(o["caber"]["minimo_px"], regras[o["papel_tipografico"]])
        fontes = {o["fonte"] for o in textos}
        self.assertEqual(fontes, {"BarlowCondensed-ExtraBold", "BarlowCondensed-Black", "SpaceGrotesk-Bold", "Inter-SemiBold", "Inter-Medium"})

    def test_03_contraste_aprovado_protege_os_numeros_das_placas(self):
        # a R4 usava números BRANCOS sobre #FF6B00 (2,86:1): o estilo que tentar isso é recusado pela regra da marca
        c, ctx = self.compilar_com(lambda e: e["tipografia"]["numero"].update(cor="branco"))
        self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA", ctx); self.assertIn("2.86", ctx)

    def test_04_estilo_nao_reduz_abaixo_do_minimo_nem_troca_fonte(self):
        c, ctx = self.compilar_com(lambda e: e["tipografia"]["rotulo"].update(tamanho_px=12))
        self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA", ctx)
        c, ctx = self.compilar_com(lambda e: e["tipografia"]["rotulo"].update(fonte="{fonte-inexistente}"))
        self.assertEqual(c, "CONFIG_INVALIDA", ctx)
        c, ctx = self.compilar_com(lambda e: e["paleta"].update(laranja="{cor-que-nao-existe}"))
        self.assertEqual(c, "CONFIG_INVALIDA", ctx)

    def test_05_referencias_inexistentes_recusadas(self):
        casos = [
            (lambda e: e["componentes"]["notificacao"]["camadas"][1].update(cor="roxo"), "não está na paleta"),
            (lambda e: e["componentes"]["placa-3d"]["camadas"][4].update(papel="papel_fantasma"), "não existe"),
            (lambda e: e["componentes"]["tela-app"]["camadas"].append({"nome": "X", "componente": "nao-existe", "ret": [[0, 0, 0]] * 4}), "inexistente"),
            (lambda e: e["componentes"]["notificacao"]["camadas"][1].update(opacidade_de="fantasma"), "parametros_numericos"),
            (lambda e: e["componentes"]["selo-marca"]["camadas"][1]["encostar"].update(em="FANTASMA"), "camada anterior"),
            (lambda e: e["componentes"]["icone-venda"]["camadas"][0].update(texto="COMPRE JÁ"), "glifos"),
            (lambda e: e["enfase"]["destaque"].update(papel="nao_ha"), "não existe"),
            (lambda e: e["fundo"]["foco"]["luzes"][0].update(cor="roxo"), "não está na paleta"),
            (lambda e: e["por_tipo"]["capa"]["protagonista"]["efeitos"][0].update(cor="roxo"), "não está na paleta"),
            (lambda e: e["componentes"]["placa-3d"]["camadas"][1].update(codigo="app.quit()"), "codigo"),
        ]
        for mexer, trecho in casos:
            c, ctx = self.compilar_com(mexer)
            self.assertEqual(c, "CONFIG_INVALIDA", (trecho, ctx)); self.assertIn(trecho, ctx)

    def test_06_dependencia_circular_entre_componentes(self):
        def ciclo(e):
            e["componentes"]["selo-marca"]["camadas"].append({"nome": "VOLTA", "componente": "tela-app", "ret": [[0, 0, 0], [0, 0, 0], [1, 0, 0], [0, 1, 0]]})
        c, ctx = self.compilar_com(ciclo)
        self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("dependência circular", ctx)
        c, ctx = self.compilar_com(lambda e: e["componentes"]["icone-curtida"]["camadas"].append(
            {"nome": "EU", "componente": "icone-$icone", "ret": [[0, 0, 0], [0, 0, 0], [1, 0, 0], [0, 1, 0]]}))
        self.assertIn("dependência circular", ctx)

    def test_07_conteudo_incompativel_com_a_cena(self):
        def linhas_demais(b):
            b["paginas"][0]["titulo"] += "\nLINHA EXTRA"
        c, ctx = self.compilar_com(mexer_briefing=linhas_demais)
        self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("TEXTO_NAO_CABE", ctx)
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][1]["itens"].pop())
        self.assertEqual(c, "CONFIG_INVALIDA")
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][1]["icones"].pop())
        self.assertIn("um ícone por item", ctx)
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][0].update(subtitulo="Sem lugar na capa"))
        self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("subtitulo", ctx)
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][2]["enfase"].append({"campo": "titulo", "linha": 9, "tipo": "destaque"}))
        self.assertIn("não existe", ctx)
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][2]["enfase"].append({"campo": "titulo", "linha": 1, "palavras": [1], "tipo": "destaque"}))
        self.assertIn("alinhada à esquerda", ctx)                                  # ênfase por palavra numa linha centralizada
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][3]["enfase"][0].update(palavras=[1, 3]))
        self.assertIn("contínua", ctx)
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b["paginas"][0].update(imagem=REL_PROJ + "/ativos/nao-existe.png"))
        self.assertIn("imagem ausente", ctx)                                     # o estilo exige o protagonista ('falhar')
        c, ctx = self.compilar_com(mexer_briefing=lambda b: b.pop("contato"))
        self.assertIn("contato", ctx)

    def test_08_formato_diferente_da_base_da_cena_e_recusado(self):
        b = briefing(); b["formatos"] = ["quadrado"]
        c, ctx = cod(K.compilar, b, "quadrado")
        self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("composta para 1080x1350", ctx)

    def test_09_variante_ambigua_entre_receitas_e_recusada(self):
        d = tempfile.mkdtemp(prefix="rec_", dir=os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados"))
        try:
            r = ler(os.path.join(C.RECEITAS, "capa.json"))
            r["variantes"]["cobre-ima-sobre-manchete"] = r["variantes"]["lateral"]
            with open(os.path.join(d, "capa.json"), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False)
            b = briefing(); b["receitas"] = [REL_PROJ + "/receitas", os.path.relpath(d, RAIZ).replace("\\", "/")]
            c, ctx = cod(K.compilar, b, "feed-retrato")
            self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("variante_ambigua", ctx)
            b["receitas"] = ["../fora"]
            self.assertEqual(cod(K.compilar, b, "feed-retrato")[0], "VALOR_INVALIDO")
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_10_mesmo_estilo_com_outro_conteudo(self):
        b = briefing()
        b["paginas"][0]["titulo"] = "SEU NEGÓCIO NÃO\nPRECISA DE MAIS\nCURTIDAS.\nPRECISA DE\nVENDAS."
        b["paginas"][3]["itens"] = ["MARCA", "PRESENÇA", "CONTEÚDO", "ANÚNCIOS", "VENDAS"]
        t, r = K.compilar(b, "feed-retrato")
        textos = {o["texto"] for o in t["operacoes"] if o["op"] == "texto"}
        self.assertIn("CURTIDAS.", textos); self.assertIn("ANÚNCIOS", textos)
        t0, r0 = K.compilar(briefing(), "feed-retrato")
        geo = lambda tt: [(o["op"], o.get("retangulo"), o.get("caixa")) for o in tt["operacoes"] if o["op"] in ("forma", "imagem", "luz")]
        self.assertEqual(geo(t), geo(t0))                                        # o estilo/cena não mudou: mesma geometria

    def test_11_textura_de_grao_reproduzivel_e_nunca_sobrescrita(self):
        a = TX.grao(64, 48, 7, 28.3); b = TX.grao(64, 48, 7, 28.3)
        self.assertEqual(a, b); self.assertNotEqual(a, TX.grao(64, 48, 8, 28.3))
        self.assertEqual(a[25], 2)                                               # PNG RGB (não tons de cinza: medido no PS)
        p, sha = TX.garantir_grao(self.tmp, 64, 48, 7, 28.3)
        self.assertEqual(sha, hashlib.sha256(a).hexdigest())
        self.assertEqual(TX.garantir_grao(self.tmp, 64, 48, 7, 28.3), (p, sha))  # já existe e confere
        with open(p, "r+b") as f:
            f.seek(60); f.write(b"\x00")
        c, ctx = cod(TX.garantir_grao, self.tmp, 64, 48, 7, 28.3)
        self.assertEqual(c, "VALOR_INVALIDO"); self.assertIn("textura_divergente", ctx)
        self.assertEqual(cod(TX.grao, 0, 10, 1, 1)[0], "FORA_DO_LIMITE")

    def test_12_compositor_e_cena_sem_valores_da_marca_ou_da_r4(self):
        proib = re.compile(r"#[0-9A-Fa-f]{6}|agilize(?!-studio/)|barlow|grotesk|cobre|\b1080\b|\b1350\b|\b96\b|curtida|seguidor", re.I)
        for n in ("cena.py", "compilar.py", "texturas.py", "carregar.py", "produzir.py"):
            with open(os.path.join(RAIZ, "sistema", "composicoes", "python", "compositor", n), encoding="utf-8") as f:
                cod_ = re.sub(r'"""[\s\S]*?"""|#[^\n]*', "", f.read())
            self.assertIsNone(proib.search(cod_), (n, proib.search(cod_) and proib.search(cod_).group(0)))

    def test_13_regra_particular_fica_na_configuracao(self):
        """receitas genéricas não ganharam variante da campanha; a cena da R4 vive nas receitas do PROJETO."""
        for n in glob.glob(os.path.join(C.RECEITAS, "*.json")):
            r = ler(n)
            self.assertFalse(any("cena" in v for v in r["variantes"].values()), n)
            self.assertFalse(any(k.startswith("cobre") for k in r["variantes"]), n)
        self.assertTrue(all("cena" in v for n in glob.glob(os.path.join(PROJ, "receitas", "*.json")) for v in ler(n)["variantes"].values()))


# ====================================================================== B · REAL no Photoshop
@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and apoio.photoshop_disponivel(), "Photoshop 22 indisponível por COM")
class B_R4ReconstruidaReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs(apoio.RESULTADOS, exist_ok=True)
        cls.dir = tempfile.mkdtemp(prefix="r4rec_", dir=apoio.RESULTADOS)
        cls.entregas = {}
        for k in ("a", "b"):
            b = briefing(); b["saida"]["pasta"] = os.path.relpath(os.path.join(cls.dir, k), RAIZ).replace("\\", "/")
            cls.entregas[k] = PR.produzir(b, None, "20261125-120000")

    def test_20_montagem_completa_e_nao_aprovada(self):
        for e in self.entregas.values():
            self.assertEqual(e["classificacao"], "saida_tecnica_concluida")
            self.assertFalse(e["aprovada_para_publicacao"])
            self.assertEqual(e["aprovacao"]["status"], "pendente")

    def test_21_duas_montagens_identicas(self):
        from PIL import Image, ImageChops
        inv = {}
        for k in ("a", "b"):
            inv[k] = ler(glob.glob(os.path.join(self.dir, k, "*.inventario.json"))[0])
        tira = lambda i: [{x: v for x, v in c.items() if x != "layer_id"} for c in i["camadas"]]
        self.assertEqual(tira(inv["a"]), tira(inv["b"]))
        for n in range(1, 6):
            a = Image.open(glob.glob(os.path.join(self.dir, "a", "*.pagina-%02d.jpg" % n))[0]).convert("RGB")
            b = Image.open(glob.glob(os.path.join(self.dir, "b", "*.pagina-%02d.jpg" % n))[0]).convert("RGB")
            self.assertIsNone(ImageChops.difference(a, b).getbbox(), n)          # grão fixo: prévias idênticas pixel a pixel

    def test_22_editabilidade_e_minimos_medidos(self):
        inv = ler(glob.glob(os.path.join(self.dir, "a", "*.inventario.json"))[0])
        tipos = {}
        for c in inv["camadas"]:
            tipos[c["tipo"]] = tipos.get(c["tipo"], 0) + 1
        self.assertEqual(tipos["texto"], 40)                                     # todos os textos editáveis
        self.assertGreaterEqual(tipos["objeto_inteligente"], 12)                 # 5 protagonistas + 2 ecos + 5 grãos
        self.assertGreater(tipos["forma"], 60)                                   # formas vetoriais (anéis, placas, ícones...)
        textos = [c for c in inv["camadas"] if c["tipo"] == "texto"]
        minimos = {"Inter-SemiBold": 34, "Inter-Medium": 18}
        for c in textos:
            self.assertGreaterEqual(c["texto"]["tamanho_px"], 18)
        ecos = [c for c in inv["camadas"] if c["nome"].endswith("| SILHUETA 1") or c["nome"].endswith("| SILHUETA 2")]
        self.assertEqual(len(ecos), 2)
        for c in ecos:
            self.assertGreaterEqual(c["objeto_inteligente"]["filtros_inteligentes"], 1)   # desfoque reversível


if __name__ == "__main__":
    unittest.main()
