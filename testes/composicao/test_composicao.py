"""Testes do motor de estilos e composição (P1.3.4).   py -m unittest testes\\composicao\\test_composicao.py -v

A · sintéticos (sem Photoshop): contratos, receitas, herança, isolamento entre marcas, proteção das regras da marca,
    conteúdo × receita, determinismo, compatibilidade com a validação do adaptador, classificação da entrega.
B · REAIS no Photoshop 2021 (peças técnicas pequenas com a marca fictícia). Pulados sem Photoshop por COM.
"""
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile, unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "testes", "adaptador_photoshop"))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "composicoes", "python"))
import apoio  # noqa: E402
from compositor import carregar as C, compilar as K, produzir as PR  # noqa: E402
from nucleo import erros, jsonc  # noqa: E402
from adaptador_photoshop import validar as VAL  # noqa: E402
sys.path.insert(0, os.path.join(RAIZ, "sistema", "identidade"))
import identidade  # noqa: E402

FIX = os.path.join(AQUI, "fixtures")
ESTILOS = [os.path.join(FIX, "estilos")]
TOKENS_AGILIZE = "marcas/agilize/identidade/gerados/tokens.json"
ATIVO = "testes/composicao/resultados/ativos/protagonista.png"
SAIDA_REL = "testes/adaptador_photoshop/resultados/composicao"


def _json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def briefing(letra, estilo=None, pasta="sintetico"):
    b = _json(os.path.join(FIX, "briefings", "briefing-%s.json" % letra))
    b["saida"]["pasta"] = SAIDA_REL + "/" + pasta
    if estilo:
        b["estilo"] = estilo
    return b


def estilo(eid):
    return _json(os.path.join(FIX, "estilos", eid, "estilo.json"))


def cod(fn, *a):
    try:
        fn(*a)
    except erros.NucleoErro as e:
        return e.codigo, e.contexto
    return None, None


def textos(trab):
    return sorted(o["texto"] for o in trab["operacoes"] if o["op"] == "texto")


def ativo():
    p = os.path.join(RAIZ, ATIVO)
    if not os.path.isfile(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        apoio.png(p, 700, 700)


class _ComEstilosTemporarios(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="estilos_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def salvar(self, d):
        os.makedirs(os.path.join(self.tmp, d["id"]), exist_ok=True)
        with open(os.path.join(self.tmp, d["id"], "estilo.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        return [self.tmp] + ESTILOS

    def compila(self, b, pastas, formato="quadrado"):
        return cod(K.compilar, b, formato, pastas)


# ====================================================================== A · sintéticos
class A_ContratosEReceitas(unittest.TestCase):
    def test_01_contratos_utilizaveis_e_receitas_validas(self):
        for p in glob.glob(os.path.join(C.CONTRATOS, "*.json")):
            self.assertEqual(identidade.palavras_nao_suportadas(_json(p)), [], p)
        for t in C.TIPOS_DE_PAGINA:
            r = C.carregar_receita(t)
            self.assertGreaterEqual(len(r["variantes"]), 2, t)              # nenhuma receita impõe aparência única
            for v in r["variantes"].values():
                for z in v["zonas"].values():
                    self.assertLessEqual(z["x"] + z["largura"], 1.0001); self.assertLessEqual(z["y"] + z["altura"], 1.0001)
                    self.assertGreaterEqual(z["y"], 0.12); self.assertLessEqual(z["y"] + z["altura"], 0.9001)   # faixas da assinatura livres

    def test_02_receitas_e_estilos_sem_codigo_e_sem_valores_de_marca_no_motor(self):
        for p in glob.glob(os.path.join(RAIZ, "sistema", "composicoes", "python", "compositor", "*.py")):
            with open(p, encoding="utf-8") as f:
                s = f.read()
            self.assertIsNone(re.search(r"\b(eval|exec)\s*\(|__import__|importlib|getattr\(", s), p)
            # P1.3.7: nomes de cor/fonte como PALAVRA inteira ('menta' casava com 'incremental', sem valor de marca nenhum)
            self.assertIsNone(re.search(r"#[0-9A-Fa-f]{6}|\b(laranja|menta|carvao|georgia|verdana)\b|agilize(?!-studio/)", s, re.I), p)
        self.assertIsNotNone(re.search(r"\b(laranja|menta)\b", "cor menta", re.I))           # a regra ainda pega a cor
        for p in glob.glob(os.path.join(C.RECEITAS, "*.json")):
            with open(p, encoding="utf-8") as f:
                s = f.read()
            self.assertIsNone(re.search(r"#[0-9A-Fa-f]{6}|\{[a-z-]+\}|fonte|tamanho_px", s), p)   # receita não tem cor, token, fonte nem corpo


class A_EstilosEConteudo(_ComEstilosTemporarios):
    def setUp(self):
        super().setUp(); ativo()

    def test_03_mesmo_conteudo_estilos_diferentes(self):
        a, ra = K.compilar(briefing("a", "noturno-teste"), "quadrado", ESTILOS)
        b, rb = K.compilar(briefing("a", "editorial-teste"), "quadrado", ESTILOS)
        self.assertNotEqual(ra["assinatura_trabalho"], rb["assinatura_trabalho"])
        self.assertNotEqual([v["variante"] for v in ra["variantes"]], [v["variante"] for v in rb["variantes"]])
        conj = lambda t: {x.upper() for x in textos(t) if not x.isdigit()}
        self.assertEqual(conj(a), conj(b))                                   # o mesmo conteúdo nos dois estilos
        cores = lambda t: {o.get("cor") or o.get("preenchimento", {}).get("cor") for o in t["operacoes"]} - {None}
        self.assertNotEqual(cores(a), cores(b))

    def test_04_mesmo_estilo_conteudos_diferentes(self):
        a, _ = K.compilar(briefing("a", "noturno-teste"), "quadrado", ESTILOS)
        b, _ = K.compilar(briefing("b", "noturno-teste"), "quadrado", ESTILOS)
        self.assertNotEqual(textos(a), textos(b))
        base = lambda t: [(o["preenchimento"]["gradiente"]["paradas"]) for o in t["operacoes"] if o["op"] == "forma" and "-base-" in o["id"] and "gradiente" in o["preenchimento"]]
        self.assertEqual(base(a)[0], base(b)[0])                         # mesma identidade de estilo
        fontes = lambda t: {o["fonte"] for o in t["operacoes"] if o["op"] == "texto"}
        self.assertEqual(fontes(a), fontes(b))
        self.assertEqual(estilo("noturno-teste"), _json(os.path.join(FIX, "estilos", "noturno-teste", "estilo.json")))   # o estilo não mudou

    def test_05_deterministico(self):
        b1 = briefing("a", "noturno-teste")
        b2 = json.loads(json.dumps(b1, sort_keys=True))                   # outra ordem de chaves na entrada
        t1, r1 = K.compilar(b1, "quadrado", ESTILOS); t2, r2 = K.compilar(b2, "quadrado", ESTILOS)
        self.assertEqual(jsonc.serializar(t1), jsonc.serializar(t2)); self.assertEqual(r1, r2)
        ids = [o["id"] for o in t1["operacoes"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_06_heranca_e_ciclos(self):
        base, cadeia = C.carregar_estilo("noturno-variacao-teste", ESTILOS)
        self.assertEqual(cadeia, ["noturno-variacao-teste", "noturno-teste"])
        n, _ = C.carregar_estilo("noturno-teste", ESTILOS)
        self.assertEqual(base["paleta"]["destaque"], "{cor-menta-escura}"); self.assertEqual(base["tipografia"], n["tipografia"])
        self.assertEqual(base["composicao"]["capa"], "imagem-acima"); self.assertEqual(base["composicao"]["metodo"], n["composicao"]["metodo"])
        p = self.salvar({"esquema": "agilize-studio/estilo@1", "id": "ciclo-a", "herda": "ciclo-b"})
        self.salvar({"esquema": "agilize-studio/estilo@1", "id": "ciclo-b", "herda": "ciclo-a"})
        c, ctx = cod(C.carregar_estilo, "ciclo-a", p)
        self.assertEqual((c, ctx["motivo"]), ("CONFIG_INVALIDA", "heranca_circular"))
        self.salvar({"esquema": "agilize-studio/estilo@1", "id": "auto", "herda": "auto"})
        self.assertEqual(cod(C.carregar_estilo, "auto", p)[1]["motivo"], "heranca_circular")
        self.salvar({"esquema": "agilize-studio/estilo@1", "id": "orfao", "herda": "nao-existe"})
        self.assertEqual(cod(C.carregar_estilo, "orfao", p)[0], "ARQUIVO_AUSENTE")

    def test_07_isolamento_entre_marcas(self):
        b = briefing("a", "noturno-teste"); b["marca"]["tokens"] = TOKENS_AGILIZE; b["formatos"] = ["feed-retrato"]
        c, ctx = cod(K.compilar, b, "feed-retrato", ESTILOS)
        self.assertEqual((c, ctx["motivo"]), ("CONFIG_INVALIDA", "estilo_de_outra_marca"))
        e = estilo("noturno-teste"); e.pop("marcas"); e["id"] = "sem-marca"; e["espacamento"]["margem_px"] = 96; p = self.salvar(e)
        b["estilo"] = "sem-marca"; b["formatos"] = ["feed-retrato"]
        c, ctx = self.compila(b, p, "feed-retrato")
        self.assertIn(c, ("CONFIG_INVALIDA", "REGRA_DA_MARCA_PROTEGIDA"))
        self.assertIn("TOKEN_INEXISTENTE", json.dumps(ctx, ensure_ascii=False))     # {cor-menta} não existe na AGILIZE
        b = briefing("a", "noturno-teste"); e = estilo("noturno-teste"); e["id"] = "usa-campanha"
        e["tipografia"]["titulo"]["fonte"] = "{fonte-display-ps-700}"; p = self.salvar(e); b["estilo"] = "usa-campanha"
        self.assertEqual(self.compila(b, p)[0], "CONFIG_INVALIDA")                 # fonte de campanha sem a campanha escolhida
        b["marca"]["campanha"] = "lancamento"
        t, _ = K.compilar(b, "quadrado", p)
        self.assertIn("TrebuchetMS-Bold", {o["fonte"] for o in t["operacoes"] if o["op"] == "texto"})   # com a campanha, resolve

    def test_08_regras_obrigatorias_da_marca_protegidas(self):
        b = briefing("a")
        for mexer, trecho in [(lambda e: e["tipografia"]["titulo"].update(tamanho_px=60), "ABAIXO_DO_MINIMO"),
                              (lambda e: e["tipografia"]["titulo"].update(tamanho_px=160), "ACIMA_DO_MAXIMO"),
                              (lambda e: e["espacamento"].update(margem_px=40), "margem segura")]:
            e = estilo("noturno-teste"); e["id"] = "viola"; mexer(e); p = self.salvar(e); b["estilo"] = "viola"
            c, ctx = self.compila(b, p)
            self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA"); self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False))
        for mexer in [lambda e: e["tipografia"]["titulo"].update(fonte="Arial-BoldMT"),          # fonte fora dos tokens
                      lambda e: e["tipografia"]["titulo"].update(fonte="{cor-menta}"),          # token de outro tipo
                      lambda e: e["tipografia"]["titulo"].update(fonte="{camp-lancamento-fonte-display-ps-700}"),
                      lambda e: e.update(tokens={"cor-menta": "#000000"}),                       # estilo não define tokens
                      lambda e: e["paleta"].update(destaque="app.quit()")]:
            e = estilo("noturno-teste"); e["id"] = "viola"; mexer(e); p = self.salvar(e)
            self.assertEqual(self.compila(b, p)[0], "CONFIG_INVALIDA")
        # contraste APROVADO (AGILIZE) é regra; o mesmo estilo serve à fictícia e é barrado pela AGILIZE
        e = estilo("noturno-teste"); e.pop("marcas"); e["id"] = "agnostico"
        e["paleta"] = {"fundo": "{cor-preto}", "fundo_2": "{cor-preto}", "texto": "{cor-branco}", "texto_apoio": "{cor-branco}", "destaque": "{cor-laranja}",
                       "superficie": "{cor-preto}", "texto_na_superficie": "{cor-branco}", "sombra": "#000000"}
        e["espacamento"]["margem_px"] = 96                                      # margem segura da AGILIZE
        for papel in e["tipografia"].values():
            papel["tamanho_px"] = max(papel["tamanho_px"], 40)
        p = self.salvar(e); ba = briefing("a", "agnostico"); ba["marca"]["tokens"] = TOKENS_AGILIZE; ba["formatos"] = ["feed-retrato"]
        ba["paginas"][1]["texto"] = "Apoio curto."; ba["paginas"][2]["texto"] = "Outro apoio curto."   # a AGILIZE limita o apoio a 2 linhas
        t, _ = K.compilar(ba, "feed-retrato", p)                                # válido com a AGILIZE
        self.assertIn("SpaceGrotesk-Bold", {o["fonte"] for o in t["operacoes"] if o["op"] == "texto"})
        e["paleta"]["texto"] = "{cor-laranja}"; e["paleta"]["fundo"] = e["paleta"]["fundo_2"] = "{cor-laranja-2}"; self.salvar(e)
        c, ctx = self.compila(ba, p, "feed-retrato")
        self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA"); self.assertIn("contraste", json.dumps(ctx, ensure_ascii=False))
        e = estilo("noturno-teste"); e.pop("marcas"); e["id"] = "agnostico"; e["paleta"] = dict(json.loads(json.dumps(e["paleta"])))
        e["paleta"].update({"fundo": "{cor-preto}", "fundo_2": "{cor-preto}", "texto": "{cor-branco}", "texto_apoio": "{cor-branco}", "destaque": "{cor-laranja}",
                            "superficie": "{cor-preto}", "texto_na_superficie": "{cor-branco}"})
        e["espacamento"]["margem_px"] = 96
        self.salvar(e)                                                         # apoio de 30 px: ok na fictícia (28), abaixo da AGILIZE (34)
        c, ctx = self.compila(ba, p, "feed-retrato")
        self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA"); self.assertIn("apoio", json.dumps(ctx, ensure_ascii=False))

    def test_09_conteudo_incompativel_ou_que_nao_cabe(self):
        casos = [(lambda b: b["paginas"][0].update(itens=["x", "y"]), "não existe na receita"),
                 (lambda b: b["paginas"][1].update(imagem=ATIVO), None),                      # noturno tem zona: aceita
                 (lambda b: b["paginas"][0].pop("titulo"), "obrigatório"),
                 (lambda b: b["paginas"][3].update(itens=["a"] * 7), "itens"),
                 (lambda b: b["paginas"][0].update(titulo="x" * 81), "caracteres"),
                 (lambda b: b["paginas"][2].update(texto="Texto com {cor-menta} no meio"), "reservado"),
                 (lambda b: b["paginas"][0].update(titulo="UMA LINHA MUITO MUITO MUITO LONGA"), "TEXTO_NAO_CABE"),
                 (lambda b: b["paginas"][1].update(titulo="a\nb\nc"), "TEXTO_NAO_CABE"),       # 3 linhas de 96 px numa zona de 229 px
                 (lambda b: b["paginas"][2].update(texto="palavra " * 70), "máximo da marca")]       # ~9 linhas: barra no limite de linhas da marca
        for mexer, trecho in casos:
            b = briefing("a", "noturno-teste"); mexer(b)
            c, ctx = cod(K.compilar, b, "quadrado", ESTILOS)
            if trecho is None:
                self.assertIsNone(c, ctx); continue
            self.assertIsNotNone(c, trecho); self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False))
        b = briefing("a", "editorial-teste"); b["paginas"][1]["imagem"] = ATIVO          # 'so-texto' não tem lugar para imagem
        c, ctx = cod(K.compilar, b, "quadrado", ESTILOS)
        self.assertIn("não tem lugar", json.dumps(ctx, ensure_ascii=False))
        b = briefing("a", "noturno-teste"); b["paginas"][2]["texto"] = "Frase de apoio média. " * 10
        c, ctx = cod(K.compilar, b, "quadrado", ESTILOS)
        self.assertEqual(c, "REGRA_DA_MARCA_PROTEGIDA"); self.assertIn("máximo da marca", json.dumps(ctx, ensure_ascii=False))   # max_linhas do apoio

    def test_10_imagem_ausente_omitir_ou_falhar(self):
        b = briefing("a", "noturno-teste"); b["paginas"][0]["imagem"] = "testes/composicao/resultados/ativos/nao-existe.png"
        t, r = K.compilar(b, "quadrado", ESTILOS)
        self.assertNotIn("imagem", {o["op"] for o in t["operacoes"]}); self.assertTrue(any("omitido" in a for a in r["avisos"]))
        e = estilo("noturno-teste"); e["id"] = "exige-imagem"; e["protagonista"]["ausente"] = "falhar"; p = self.salvar(e)
        b["estilo"] = "exige-imagem"
        c, ctx = self.compila(b, p)
        self.assertEqual(c, "CONFIG_INVALIDA"); self.assertIn("imagem ausente", json.dumps(ctx, ensure_ascii=False))

    def test_11_estilos_invalidos_recusados(self):
        b = briefing("a")
        for mexer, trecho in [(lambda e: e.update(script="alert(1)"), "campo desconhecido"),
                              (lambda e: e["fundo"].update(tipo="video"), "fora de"),
                              (lambda e: e["composicao"].update(capa="inexistente"), "não existe na receita"),
                              (lambda e: e["composicao"].pop("metodo"), "não escolheu variante"),
                              (lambda e: e["paleta"].pop("fundo_2"), "fundo_2"),
                              (lambda e: e["protagonista"].update(ajuste="cobrir", mascara="elipse"), "incompatíveis"),
                              (lambda e: e["decoracao"].append({"tipo": "faixa", "caixa": {"x": 0.9, "y": 0, "largura": 0.3, "altura": 0.1}, "cor": "destaque", "opacidade": 50}), "passa da página"),
                              (lambda e: e["itens"].pop("cor_marcador"), "marcador exige"),
                              (lambda e: e["tipografia"]["texto"].update(papel_marca="inexistente"), "não existe nas regras"),
                              (lambda e: e["por_formato"].update(quadrado={"tipografia": {"titulo": {"tamanho_px": 20}}}), "ABAIXO_DO_MINIMO"),
                              (lambda e: e["por_tipo"].update(capa={"desconhecido": 1}), "campo desconhecido"),
                              (lambda e: e["decoracao"].append({"tipo": "pontos", "caixa": {"x": 0, "y": 0, "largura": 1, "altura": 1}, "cor": "destaque", "opacidade": 10, "espaco_px": 20}), "máximo 80")]:
            e = estilo("noturno-teste"); e["id"] = "invalido"; mexer(e); p = self.salvar(e); b["estilo"] = "invalido"
            c, ctx = self.compila(b, p)
            self.assertIsNotNone(c, trecho); self.assertIn(trecho, json.dumps(ctx, ensure_ascii=False), trecho)

    def test_12_compativel_com_a_validacao_obrigatoria_do_adaptador(self):
        for letra in ("a", "b"):
            for est in ("noturno-teste", "editorial-teste", "noturno-variacao-teste"):
                b = briefing(letra, est)
                for fm in b["formatos"]:
                    t, _ = K.compilar(b, fm, ESTILOS)
                    r, rel = VAL.validar(t, "20261125-120000")                  # mesmas proteções da P1.3.3, sem duplicar
                    self.assertLessEqual(rel["memoria_estimada_mb"], 1536)
                    ops = {o["op"] for o in r["operacoes"]}
                    self.assertTrue(ops <= set(VAL.CAMPOS), ops)
                    for o in t["operacoes"]:                                      # círculo continua círculo na paisagem
                        if o.get("nome") == "CIRCULO":
                            self.assertEqual(o["retangulo"]["largura"], o["retangulo"]["altura"], (est, fm))

    def test_13_adaptador_e_nucleo_intocados(self):
        # P1.3.5: a P1.3.5 AMPLIOU o adaptador de propósito (operações para a R4), então "git diff vazio" deixou de ser a
        # prova certa. A propriedade continua a mesma e é conferida direto: os estilos desta suíte geram SÓ operações e
        # campos que o adaptador da P1.3.3 (commit 2fcefd4) já aceitava — estilo novo não exigiu adaptador novo.
        BASE = ["nome"]
        P133 = {"grupo": BASE + ["pai"],
                "texto": BASE + ["pai", "pagina", "texto", "fonte", "tamanho_px", "cor", "x", "y", "caixa", "alinhamento", "rastreamento",
                                 "entrelinha_px", "caber", "opacidade", "modo_mistura", "papel_tipografico"],
                "forma": BASE + ["pai", "pagina", "tipo", "retangulo", "raio_px", "pontos", "preenchimento", "opacidade", "modo_mistura"],
                "imagem": BASE + ["pai", "pagina", "arquivo", "caixa", "ajuste", "ampliacao_max_pct", "opacidade", "modo_mistura"],
                "mascara": BASE + ["alvo", "pagina", "tipo", "retangulo", "suavizar_px"], "recorte": BASE + ["alvo"],
                "efeito": BASE + ["alvo", "pagina", "tipo", "cor", "dx", "dy", "desfoque_px", "opacidade", "modo_mistura", "posicao", "recortar_em"],
                "luz": BASE + ["pai", "pagina", "retangulo", "cor", "desfoque_px", "opacidade", "modo_mistura", "recortar_em"],
                "transformar": BASE + ["alvo", "pagina", "escala_pct", "rotacao_graus", "mover_para", "dx", "dy"],
                "alinhar": BASE + ["alvo", "pagina", "referencia", "horizontal", "vertical"]}
        def assinatura_dirs():
            import hashlib
            out = {}
            for d in ("sistema/nucleo", "sistema/identidade", "marcas"):
                for r_, _, fs in os.walk(os.path.join(RAIZ, d)):
                    if "__pycache__" in r_:
                        continue
                    for f_ in fs:
                        with open(os.path.join(r_, f_), "rb") as h:
                            out[os.path.relpath(os.path.join(r_, f_), RAIZ)] = hashlib.sha256(h.read()).hexdigest()
            return out
        antes = assinatura_dirs()
        for letra in ("a", "b"):
            for est in ("noturno-teste", "editorial-teste", "noturno-variacao-teste"):
                b = briefing(letra, est)
                for fm in b["formatos"]:
                    t, _ = K.compilar(b, fm, ESTILOS)
                    for o in t["operacoes"]:
                        self.assertIn(o["op"], P133, (est, o["op"]))
                        self.assertTrue(set(o) - {"op", "id"} <= set(P133[o["op"]]), (est, o["op"], set(o) - set(P133[o["op"]])))
        # P1.3.9: a propriedade é "o compositor NÃO altera núcleo, identidade nem marcas ao compilar". O 'git diff' vazio
        # reprovava qualquer etapa que mudasse esses arquivos de propósito (antes do commit); agora a prova é direta:
        # SHA-256 de cada arquivo antes e depois de compilar todos os estilos de teste. A identidade PERMANENTE da marca
        # é fixada por hash em testes/identidade/test_identidade.py (test_21 e test_27).
        self.assertEqual(assinatura_dirs(), antes)


class A_Entrega(unittest.TestCase):
    def setUp(self):
        ativo()
        self.tmp = tempfile.mkdtemp(prefix="entrega_", dir=os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados"))
        self.rel = os.path.relpath(self.tmp, RAIZ).replace("\\", "/")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def b(self):
        b = briefing("b", "noturno-teste"); b["saida"]["pasta"] = self.rel
        return b

    def test_14_entrega_so_e_valida_com_todas_as_pecas(self):
        chamadas = []
        def ok(trab, carimbo):
            chamadas.append(trab["id"]); return {"status": "ok", "execucao": "x", "arquivos_finais": {trab["saida"]["nome"] + ".psd": "h"}}, {}
        e = PR.produzir(self.b(), ESTILOS, "20261125-120000", executar=ok)
        self.assertEqual((e["classificacao"], e["valida_como_saida_tecnica"], e["aprovada_para_publicacao"]), ("saida_tecnica_concluida", True, False))
        self.assertEqual(e["aprovacao"]["status"], "pendente"); self.assertEqual(len(chamadas), 2)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "briefing-b.entrega.json")))
        self.assertEqual(cod(PR.produzir, self.b(), ESTILOS, "20261125-120000", ok)[1]["motivo"], "sobrescrita")   # não sobrescreve

    def test_15_falha_em_uma_peca_invalida_a_entrega_inteira(self):
        def segunda_falha(trab, carimbo):
            if trab["id"].endswith("paisagem"):
                return {"status": "falha", "execucao": "x", "arquivos_finais": {}}, {"erro": {"codigo": "ERRO_EXTERNO"}}
            return {"status": "ok", "execucao": "x", "arquivos_finais": {"a.psd": "h"}}, {}
        e = PR.produzir(self.b(), ESTILOS, "20261125-120000", executar=segunda_falha)
        self.assertEqual((e["classificacao"], e["valida_como_saida_tecnica"]), ("incompleta", False))
        self.assertEqual([p["status"] for p in e["pecas"]], ["ok", "falha"])
        b = self.b(); b["saida"]["nome"] = "explode"
        def excecao(trab, carimbo):
            raise OSError("disco cheio durante a gravação")
        e = PR.produzir(b, ESTILOS, "20261125-120000", executar=excecao)
        self.assertEqual(e["classificacao"], "incompleta"); self.assertEqual(e["pecas"][0]["erro"], "OSError")
        self.assertFalse(glob.glob(os.path.join(self.tmp, "*.parcial")))         # o registro foi gravado inteiro, de uma vez

    def test_16_estilo_invalido_nao_produz_nada(self):
        chamadas = []
        b = self.b(); b["paginas"][0]["titulo"] = "x" * 200
        self.assertIsNotNone(cod(PR.produzir, b, ESTILOS, "20261125-120000", lambda t, c: chamadas.append(1))[0])
        self.assertEqual(chamadas, []); self.assertEqual(os.listdir(self.tmp), [])


# ====================================================================== B · reais no Photoshop
@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and apoio.photoshop_disponivel(), "Photoshop 22 indisponível por COM")
class B_PhotoshopReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ativo()
        base = os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados", "composicao")
        os.makedirs(base, exist_ok=True)
        cls.dir = tempfile.mkdtemp(prefix="real_", dir=base)
        cls.rel = os.path.relpath(cls.dir, RAIZ).replace("\\", "/")
        corrompido = os.path.join(cls.dir, "corrompido.png"); apoio.png_corrompido(corrompido)
        cls.E = {}
        for nome, letra, est in [("a-noturno", "a", "noturno-teste"), ("a-noturno-2", "a", "noturno-teste"),
                                 ("a-editorial", "a", "editorial-teste"), ("b-noturno", "b", "noturno-teste")]:
            b = briefing(letra, est); b["saida"]["pasta"] = cls.rel + "/" + nome
            cls.E[nome] = PR.produzir(b, ESTILOS, "20261125-120000")
        b = briefing("a", "noturno-teste"); b["saida"]["pasta"] = cls.rel + "/falha"
        b["paginas"][0]["imagem"] = os.path.relpath(corrompido, RAIZ).replace("\\", "/")
        cls.E["falha"] = PR.produzir(b, ESTILOS, "20261125-120000")

    def inv(self, nome, peca):
        return _json(os.path.join(self.dir, nome, peca + ".inventario.json"))

    def test_20_pecas_tecnicas_concluidas_e_nao_aprovadas(self):
        for k in ("a-noturno", "a-noturno-2", "a-editorial", "b-noturno"):
            e = self.E[k]
            self.assertEqual(e["classificacao"], "saida_tecnica_concluida", (k, e["pecas"]))
            self.assertFalse(e["aprovada_para_publicacao"])
        self.assertEqual([p["formato"] for p in self.E["b-noturno"]["pecas"]], ["quadrado", "paisagem"])

    def test_21_mesmo_conteudo_estilos_diferentes_no_photoshop(self):
        import imagens
        n, e = self.inv("a-noturno", "briefing-a-quadrado"), self.inv("a-editorial", "briefing-a-quadrado")
        tx = lambda inv: {c["texto"]["conteudo"].upper().replace("\r", " ") for c in inv["camadas"] if c["tipo"] == "texto" and not c["texto"]["conteudo"].isdigit()}   # conjunto: a assinatura aparece em mais ou menos páginas conforme o estilo
        self.assertEqual(tx(n), tx(e))                                             # mesmo conteúdo
        fontes = lambda inv: {c["texto"]["fonte"] for c in inv["camadas"] if c["tipo"] == "texto"}
        self.assertTrue(fontes(n) and fontes(e))
        with open(os.path.join(RAIZ, "sistema", "regressao", "tolerancias.json"), encoding="utf-8") as f:
            tol = json.load(f)["imagem"]
        r = imagens.comparar(os.path.join(self.dir, "a-noturno", "briefing-a-quadrado.pagina-01.jpg"),
                             os.path.join(self.dir, "a-editorial", "briefing-a-quadrado.pagina-01.jpg"), tol)
        self.assertEqual(r["status"], "alterado")                                  # aparência diferente

    def test_22_mesmo_estilo_conteudos_diferentes_e_variacao_por_formato(self):
        a, b = self.inv("a-noturno", "briefing-a-quadrado"), self.inv("b-noturno", "briefing-b-quadrado")
        cor_texto = lambda inv: {c["texto"]["cor"] for c in inv["camadas"] if c["tipo"] == "texto" and "-titulo-" in (c["id"] or "")}
        self.assertEqual(cor_texto(a), cor_texto(b))
        p = self.inv("b-noturno", "briefing-b-paisagem")
        self.assertEqual((p["documento"]["largura"], p["documento"]["altura"]), (1600 * 4, 900))
        tam = {c["texto"]["tamanho_px"] for c in p["camadas"] if c["tipo"] == "texto" and "-titulo-" in (c["id"] or "")}
        self.assertTrue(all(72 <= t <= 80 for t in tam), tam)                     # por_formato: título 80 na paisagem (caber ≥ mínimo 72)

    def test_23_textos_editaveis_ids_estaveis_e_minimos_respeitados(self):
        inv = self.inv("a-noturno", "briefing-a-quadrado")
        self.assertNotIn(None, [c["id"] for c in inv["camadas"]])
        textos_ = [c for c in inv["camadas"] if c["tipo"] == "texto"]
        self.assertGreater(len(textos_), 15)
        minimos = {"titulo": 72, "texto": 28, "item": 28, "assinatura": 32}
        for c in textos_:
            papel = c["id"].split("-")[1]
            if papel in minimos:
                self.assertGreaterEqual(c["texto"]["tamanho_px"], minimos[papel] - 0.01, c["id"])
        self.assertTrue(any(c["tipo"] == "objeto_inteligente" for c in inv["camadas"]))

    def test_24_execucoes_identicas(self):
        import imagens
        with open(os.path.join(RAIZ, "sistema", "regressao", "tolerancias.json"), encoding="utf-8") as f:
            tol = json.load(f)["imagem"]
        for i in range(1, 7):
            n = "briefing-a-quadrado.pagina-%02d.jpg" % i
            r = imagens.comparar(os.path.join(self.dir, "a-noturno", n), os.path.join(self.dir, "a-noturno-2", n), tol)
            self.assertEqual(r["status"], "igual", n)
        ops = lambda k: _json(os.path.join(self.dir, k, "briefing-a-quadrado.trabalho.json"))["operacoes"]   # a pasta de saída difere; as operações não
        self.assertEqual(ops("a-noturno"), ops("a-noturno-2"))

    def test_25_falha_real_gera_entrega_incompleta_sem_arquivo_final(self):
        e = self.E["falha"]
        self.assertEqual((e["classificacao"], e["valida_como_saida_tecnica"]), ("incompleta", False))
        self.assertEqual(e["pecas"][0]["arquivos_finais"], {})
        self.assertEqual([a for a in os.listdir(os.path.join(self.dir, "falha")) if a.endswith((".psd", ".jpg"))], [])


if __name__ == "__main__":
    unittest.main()
