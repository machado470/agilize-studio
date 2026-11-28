"""Testes da identidade (P1.2). Rodar:  py -m unittest testes\\identidade\\test_identidade.py -v   (na raiz AGILIZE)
Tudo acontece em memória ou em pastas temporárias; os arquivos reais não são alterados.
"""
import copy, json, os, re, shutil, sys, tempfile, unittest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "identidade"))
import identidade as idt  # noqa: E402

AGILIZE = os.path.join(RAIZ, "marcas", "agilize")
MODELO = os.path.join(RAIZ, "marcas", "_modelo-de-marca")
LEGADO_JSX = os.path.join(os.path.expanduser("~"), "Documents", "Carrosséis", "AGILIZE", "marca.jsx")


class TestIdentidade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados, cls.bruto = idt.carregar(AGILIZE)

    def test_01_marca_real_valida(self):
        self.assertEqual(idt.validar_esquema(self.dados), [])
        erros, _ = idt.validar_semantica(self.dados, checar_fontes=False)
        self.assertEqual(erros, [])

    def test_02_geracao_reprodutivel(self):
        a, b = idt.gerar(self.dados, self.bruto), idt.gerar(copy.deepcopy(self.dados), self.bruto)
        self.assertEqual(a, b)
        self.assertEqual(sorted(a), sorted(idt.ARQUIVOS_GERADOS))

    def test_03_derivados_no_disco_em_dia(self):
        self.assertEqual(idt.comparar_gerados(AGILIZE, self.dados, self.bruto), [])

    def test_04_cabecalho_gerado_com_hash_da_fonte(self):
        h = idt.hash_fonte(self.bruto)
        for nome, b in idt.gerar(self.dados, self.bruto).items():
            if nome.endswith(".ase"): continue
            txt = b.decode("utf-8")
            self.assertIn("GERADO AUTOMATICAMENTE", txt, nome); self.assertIn(h, txt, nome)

    def test_05_edicao_manual_detectada(self):
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(AGILIZE, os.path.join(tmp, "m"))
            p = os.path.join(tmp, "m", "identidade", "gerados", "base.css")
            with open(p, "ab") as f: f.write(b"\n.hack{color:red}\n")
            os.remove(os.path.join(tmp, "m", "identidade", "gerados", "cores.ase"))
            dif = idt.comparar_gerados(os.path.join(tmp, "m"), self.dados, self.bruto)
            self.assertTrue(any("base.css" in d for d in dif)); self.assertTrue(any("cores.ase" in d and "ausente" in d for d in dif))
        finally:
            shutil.rmtree(tmp)

    def test_06_marca_json_alterado_desatualiza_derivados(self):
        d = copy.deepcopy(self.dados); d["oficial"]["cores"]["laranja"]["hex"] = "#FF6B01"
        bruto2 = json.dumps(d).encode("utf-8")
        self.assertNotEqual(idt.comparar_gerados(AGILIZE, d, bruto2), [])

    def test_07_campo_ausente_reprova(self):
        d = copy.deepcopy(self.dados); del d["padroes"]["margens"]
        self.assertTrue(any("margens" in e for e in idt.validar_esquema(d)))
        d = copy.deepcopy(self.dados); del d["oficial"]["cores"]["preto"]["origem"]
        self.assertTrue(any("origem" in e for e in idt.validar_esquema(d)))

    def test_08_hex_invalido_reprova(self):
        d = copy.deepcopy(self.dados); d["oficial"]["cores"]["laranja"]["hex"] = "#ff6b00"
        self.assertTrue(any("padrão" in e for e in idt.validar_esquema(d)))

    def test_09_referencia_de_cor_inexistente_reprova(self):
        d = copy.deepcopy(self.dados); d["campanhas"]["v3-campanha-cobre"]["efeitos"]["aneis"]["cor"] = "roxo"
        erros, _ = idt.validar_semantica(d, checar_fontes=False); self.assertTrue(any("roxo" in e for e in erros))
        d = copy.deepcopy(self.dados); d["oficial"]["gradientes"]["laranja"]["para"] = "verde"
        erros, _ = idt.validar_semantica(d, checar_fontes=False); self.assertTrue(any("verde" in e for e in erros))

    def test_10_faixas_e_hierarquia(self):
        d = copy.deepcopy(self.dados); d["padroes"]["tipografia_minimos_px"]["manchete"]["min"] = 200
        erros, _ = idt.validar_semantica(d, checar_fontes=False); self.assertTrue(any("min > max" in e for e in erros))
        d = copy.deepcopy(self.dados); d["padroes"]["tipografia_minimos_px"]["apoio"]["min"] = 10
        erros, _ = idt.validar_semantica(d, checar_fontes=False); self.assertTrue(any("hierarquia" in e for e in erros))

    def test_11_contraste(self):
        self.assertAlmostEqual(idt.contraste("#FFFFFF", "#000000"), 21.0, places=2)
        # limiar APROVADO (2026-11-25): contraste insuficiente reprova
        d = copy.deepcopy(self.dados); d["campanhas"]["v3-campanha-cobre"]["cores"]["creme"]["hex"] = "#3A1A08"
        erros, _ = idt.validar_semantica(d, checar_fontes=False); self.assertTrue(any("contraste creme/base" in e for e in erros))
        # se o limiar voltar a ser só proposto, vira aviso
        d["padroes"]["contraste"]["_status"] = "PROPOSTO"
        erros, av = idt.validar_semantica(d, checar_fontes=False)
        self.assertFalse(any("contraste" in e for e in erros)); self.assertTrue(any("contraste creme/base" in a for a in av))

    def test_16_anotacoes_nao_viram_cor(self):
        t = idt.tokens(self.dados)
        self.assertFalse(any("decisao" in k for k in t))
        nomes_ase = [n for _, n, _ in idt.ler_ase(idt.gerar(self.dados, self.bruto)["cores.ase"])]
        self.assertNotIn("_decisao", nomes_ase)

    def test_17_decisoes_do_dono_registradas(self):
        pa = {p["id"]: p for p in self.dados["pendente_aprovacao"]}
        for k in ("PA-03", "PA-04", "PA-05", "PA-08"):
            self.assertEqual(pa[k]["status"], "aprovado", k)
        self.assertTrue(self.dados["padroes"]["contraste"]["_status"].startswith("APROVADO"))
        self.assertIn("NÃO obrigatória", self.dados["marca"]["cta_regra"])

    def test_12_campanha_nao_vira_identidade(self):
        t = idt.tokens(self.dados)
        self.assertEqual(t["camp-v3-campanha-cobre-fonte-display"]["camada"], "campanha")
        self.assertNotIn("Barlow Condensed", [f["familia"] for f in self.dados["oficial"]["tipografia"].values()])
        self.assertTrue(all(v["camada"] != "oficial" for k, v in t.items() if k.startswith("camp-")))

    def test_13_ase_ida_e_volta(self):
        cores = idt.ler_ase(idt.gerar(self.dados, self.bruto)["cores.ase"])
        mapa = {(g.split(" · ")[1], n): h for g, n, h in cores}
        self.assertEqual(mapa[("oficial", "laranja")], "#FF6B00")
        self.assertEqual(mapa[("campanha v3-campanha-cobre", "base")], "#2A1205")

    def test_14_compat_com_marca_jsx_legado(self):
        if not os.path.exists(LEGADO_JSX): self.skipTest("legado ausente")
        with open(LEGADO_JSX, encoding="utf-8-sig") as f:
            txt = f.read()
        comp = idt.marca_compat(self.dados); dif = {}
        for k, v in comp.items():
            m = re.search(r"\b%s\s*:\s*(\[[^\]]*\]|\"[^\"]*\")" % k, txt)
            if not m: continue
            leg = json.loads(m.group(1))
            if leg != v: dif[k] = (leg, v)
        # diferenças esperadas e aprovadas: chrome (padrão visual proíbe rodapé pequeno), cta (copy aprovada na R4), fonteMedia (ordem de fallback)
        self.assertEqual(sorted(dif), ["chrome", "cta", "fonteMedia"], dif)

    def test_15_modelo_de_marca_estruturalmente_valido(self):
        d, _ = idt.carregar(MODELO)
        self.assertEqual(idt.validar_esquema(d), [])
        erros, av = idt.validar_semantica(d, checar_fontes=False)
        self.assertEqual(erros, []); self.assertTrue(any("PREENCHER" in a for a in av))


# ------------------------------------------------------------------ P1.3.2a
FICTICIA = os.path.join(RAIZ, "testes", "identidade", "fixtures", "marca-ficticia")
# SHA-256 dos derivados oficiais da AGILIZE no commit 60aad0a: a P1.3.2a não pode mudar nenhum byte
# P1.3.9 (dono, 2026-11-27, DECISOES D-082): a campanha 'editorial-papel' foi ACRESCENTADA na camada de campanha;
# os arquivos mudaram por isso. A parte PERMANENTE da identidade continua fixada em HASH_IDENTIDADE_PERMANENTE.
HASHES_AGILIZE = {
    "marca.json": "32b8fd79030481ff48a5a6d2bf6f81a5a1ed43dbeaf757f59265508684cd81ba",
    "gerados/base.css": "7f69134d4730b2645c0f4b5e1f31f10632017ff733deb0239889b3b5422b8aea",
    "gerados/cores.ase": "b976dbdb49280397b556a5881902a76c43c1e638858946321dc4bd6e013640f7",
    "gerados/marca.jsx": "58ee5a7a7fdc23341ac376a9950a8463486c2b87adfcbe36e1b11112254578d1",
    "gerados/tabela-de-tokens.md": "062ccd9c9464f99735747a673cecf014f6d7c01eac5887821016fe99c0816756",
    "gerados/tokens.json": "f0f26b087cf4654c2872e8c66b44a5d63fb5ba9623eec20f3331c6b9e81228d0",
}
# oficial + padrões + provisório + pendências + metadados da marca (JSON canônico): o MESMO desde a P1.2/encerramento
# 2026-11-25. Uma campanha nova não muda este valor; qualquer mudança na identidade permanente o muda.
HASH_IDENTIDADE_PERMANENTE = "5afe00ea509e795d19ef6d2d07f56201a67f70d0f4b93999b059504bfb28b65b"
SECOES_PERMANENTES = ("esquema", "marca", "oficial", "padroes", "provisorio", "pendente_aprovacao")


def problemas_identidade_permanente(d):
    """o que mudou na identidade PERMANENTE de um marca.json carregado (vazio = intacta). Campanhas podem crescer."""
    import hashlib
    out = []
    extras = sorted(set(d) - set(SECOES_PERMANENTES) - {"campanhas"})
    if extras:
        out.append("seção nova fora de 'campanhas': %s" % extras)
    faltam = [k for k in SECOES_PERMANENTES if k not in d]
    if faltam:
        out.append("seção permanente ausente: %s" % faltam)
        return out
    perm = {k: d[k] for k in SECOES_PERMANENTES}
    if hashlib.sha256(json.dumps(perm, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest() != HASH_IDENTIDADE_PERMANENTE:
        out.append("identidade permanente alterada")
    return out


def _checar(v, sch):
    e = []; idt._checar(v, sch, sch, "x", e); return e


class TestValidadorP132a(unittest.TestCase):
    """validador compartilhado (identidade._checar): limites, campos desconhecidos e lacunas corrigidas."""

    def test_18_maximos_e_limites_exclusivos_nos_valores_limitrofes(self):
        s = {"type": "integer", "minimum": 1, "maximum": 20}
        self.assertEqual(_checar(1, s), []); self.assertEqual(_checar(20, s), [])
        self.assertTrue(_checar(0, s)); self.assertTrue(_checar(21, s))
        s = {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 1}
        self.assertEqual(_checar(0.5, s), []); self.assertTrue(_checar(0, s)); self.assertTrue(_checar(1, s))
        self.assertTrue(_checar(1.0000000000000002, {"type": "number", "maximum": 1}))
        self.assertEqual(_checar("ab", {"type": "string", "minLength": 2, "maxLength": 2}), [])
        self.assertTrue(_checar("a", {"type": "string", "minLength": 2})); self.assertTrue(_checar("abc", {"type": "string", "maxLength": 2}))
        self.assertEqual(_checar([1, 2], {"type": "array", "minItems": 2, "maxItems": 2}), [])
        self.assertTrue(_checar([1], {"type": "array", "minItems": 2})); self.assertTrue(_checar([1, 2, 3], {"type": "array", "maxItems": 2}))
        self.assertTrue(_checar(True, {"type": "number", "maximum": 5}))           # booleano nunca é número

    def test_19_campos_desconhecidos_recusados_onde_o_esquema_exige(self):
        s = {"type": "object", "required": ["a"], "additionalProperties": False, "properties": {"a": {"type": "integer"}}}
        self.assertEqual(_checar({"a": 1}, s), [])
        self.assertEqual(_checar({"a": 1, "_nota": "anotação é livre"}, s), [])
        self.assertTrue(any("campo desconhecido 'b'" in e for e in _checar({"a": 1, "b": 2}, s)))
        self.assertEqual(_checar({"a": 1, "b": 2}, {"type": "object", "properties": {"a": {"type": "integer"}}}), [])   # padrão: aceita
        self.assertEqual(idt.validar_esquema(self.agilize()), [])                     # contratos existentes seguem válidos

    def test_20_lacunas_corrigidas_padrao_enum_ref_e_palavras_desconhecidas(self):
        hexs = {"type": "string", "pattern": "^#[0-9A-F]{6}$"}
        self.assertEqual(_checar("#FF6B00", hexs), [])
        self.assertTrue(_checar("#FF6B00\n", hexs))                                  # o '$' do Python aceitaria
        self.assertTrue(_checar(True, {"enum": [1]})); self.assertEqual(_checar(1.0, {"enum": [1]}), [])
        self.assertTrue(any("$ref inexistente" in e for e in _checar(1, {"$ref": "#/definitions/nada"})))   # erro, não exceção
        self.assertTrue(any("circular" in e for e in _checar(1, {"$ref": "#/a", "a": {"$ref": "#/a"}})))
        with open(idt.ESQUEMA, encoding="utf-8") as f:
            self.assertEqual(idt.palavras_nao_suportadas(json.load(f)), [])
        ruins = idt.palavras_nao_suportadas({"type": "object", "properties": {"a": {"oneOf": [], "type": "null"}}, "maximo": 3})
        self.assertEqual(len(ruins), 3, ruins)

    def agilize(self):
        return idt.carregar(AGILIZE)[0]


class TestIndependenciaDeMarcaP132a(unittest.TestCase):
    """P-024: o gerador não conhece nomes de cor de nenhuma marca."""

    @classmethod
    def setUpClass(cls):
        cls.ag, cls.ag_bruto = idt.carregar(AGILIZE)
        cls.fi, cls.fi_bruto = idt.carregar(FICTICIA)

    def test_21_identidade_da_agilize_inalterada_byte_a_byte(self):
        import hashlib
        for rel, h in HASHES_AGILIZE.items():
            with open(os.path.join(AGILIZE, "identidade", rel), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), h, rel)
        g = idt.gerar(self.ag, self.ag_bruto)
        for nome, b in g.items():
            self.assertEqual(hashlib.sha256(b).hexdigest(), HASHES_AGILIZE["gerados/" + nome], nome)
        self.assertEqual(idt.papeis(self.ag)["destaque"], "laranja")                  # vem da regra genérica (1º gradiente)
        self.assertEqual(problemas_identidade_permanente(self.ag), [])

    def test_22_gerador_sem_nomes_de_cor_da_agilize(self):
        """procura no código do gerador os nomes de cor e tokens da AGILIZE (o 'preto' que sobra é o NOME DO CAMPO
        que a skill carrossel-photoshop espera em MARCA, não uma busca de cor)."""
        import ast
        with open(os.path.join(RAIZ, "sistema", "identidade", "identidade.py"), encoding="utf-8") as f:
            arv = ast.parse(f.read())
        proibidos = {"laranja", "laranja_2", "branco", "cor-laranja", "cor-laranja-2", "cor-preto", "gradiente-laranja", "agilize"}
        achados = [n.value for n in ast.walk(arv) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.lower() in proibidos]
        self.assertEqual(achados, [])
        # prova funcional: renomear TODAS as cores da AGILIZE (mantendo os hex) dá exatamente o mesmo MARCA
        d = copy.deepcopy(self.ag); ren = {k: "c%d" % i for i, k in enumerate(d["oficial"]["cores"])}
        d["oficial"]["cores"] = {ren[k]: v for k, v in d["oficial"]["cores"].items()}
        for g in d["oficial"]["gradientes"].values():
            g["de"], g["para"] = ren[g["de"]], ren[g["para"]]
        wm = d["provisorio"]["wordmark"]; wm["cor"] = ren[wm["cor"]]; wm["ponto"]["cor"] = ren[wm["ponto"]["cor"]]
        for nome_c, camp in d["campanhas"].items():                                   # P1.3.9: TODAS as campanhas
            if nome_c.startswith("_"):
                continue
            for ef in camp.get("efeitos", {}).values():
                if "cor" in ef: ef["cor"] = ren.get(ef["cor"], ef["cor"])
            for par in camp.get("contraste_pares", []):
                par["texto"], par["fundo"] = ren.get(par["texto"], par["texto"]), ren.get(par["fundo"], par["fundo"])
        self.assertEqual(idt.validar_esquema(d) + idt.validar_semantica(d, checar_fontes=False)[0], [])
        self.assertEqual(idt.marca_compat(d), idt.marca_compat(self.ag))

    def test_27_identidade_permanente_detecta_mudanca_nao_autorizada(self):
        """P1.3.9: a proteção de test_21 continua pegando QUALQUER mudança na parte permanente; uma campanha nova não."""
        muta = {
            "cor oficial (hex)": lambda d: d["oficial"]["cores"][next(iter(d["oficial"]["cores"]))].update(hex="#123456"),
            "cor oficial nova": lambda d: d["oficial"]["cores"].__setitem__("extra", {"hex": "#000001", "uso": "x", "origem": "x"}),
            "fonte oficial (postscript)": lambda d: next(iter(d["oficial"]["tipografia"].values()))["postscript"].update({"700": "Outra-Bold"}),
            "margem segura": lambda d: d["padroes"]["margens"].update(segura_px=d["padroes"]["margens"]["segura_px"] - 1),
            "contraste mínimo": lambda d: d["padroes"]["contraste"].update(manchete_min=2.0),
            "tamanho mínimo": lambda d: next(iter(d["padroes"]["tipografia_minimos_px"].values())).update(min=1),
            "wordmark provisório": lambda d: d["provisorio"]["wordmark"].update(texto="OUTRA"),
            "pendência aprovada": lambda d: d["pendente_aprovacao"][0].update(status="aprovado"),
            "metadados da marca": lambda d: d["marca"].update(cta_padrao="Compre já"),
            "seção nova": lambda d: d.__setitem__("regras_extras", {}),
            "seção removida": lambda d: d.pop("padroes"),
        }
        for nome, f in muta.items():
            d = copy.deepcopy(self.ag); f(d)
            self.assertNotEqual(problemas_identidade_permanente(d), [], nome)
        d = copy.deepcopy(self.ag)
        d["campanhas"]["nova-campanha"] = copy.deepcopy(d["campanhas"]["editorial-papel"])
        self.assertEqual(problemas_identidade_permanente(d), [])                     # campanha nova não mexe na identidade

    def test_28_campanha_nao_contorna_a_marca(self):
        """P1.3.9: uma campanha não redefine cor oficial, não ocupa nome de tipografia oficial (tokens com prioridade),
        não declara regras e não passa contraste abaixo do aprovado. Vale para a AGILIZE e para a marca fictícia."""
        for base in (self.ag, self.fi):
            camp = {"status": "teste", "uso_futuro": "opcional", "cores": {"papel_teste": {"hex": "#F5F2EE", "uso": "x", "origem": "x"}}}
            ok = copy.deepcopy(base); ok["campanhas"]["campanha-ok"] = copy.deepcopy(camp)
            self.assertEqual(idt.validar_esquema(ok) + idt.validar_semantica(ok, checar_fontes=False)[0], [])
            cor_of = next(iter(base["oficial"]["cores"])); tip_of = next(iter(base["oficial"]["tipografia"]))
            tentativas = {
                "redefine cor oficial": lambda c: c["cores"].__setitem__(cor_of, {"hex": "#FF0000", "uso": "x", "origem": "x"}),
                "redefine cor oficial com outra grafia": lambda c: c["cores"].__setitem__(cor_of.replace("_", "-").upper(), {"hex": "#FF0000", "uso": "x", "origem": "x"}),
                "ocupa tipografia oficial": lambda c: c.__setitem__("tipografia", {tip_of: {"familia": "Outra", "pesos": [700], "postscript": {"700": "Outra-Bold"}}}),
                "declara padrões": lambda c: c.__setitem__("padroes", {"margens": {"segura_px": 10}}),
                "declara contraste": lambda c: c.__setitem__("contraste", {"manchete_min": 1.5}),
                "par abaixo do contraste aprovado": lambda c: c.__setitem__("contraste_pares", [{"texto": "papel_teste", "fundo": "papel_teste", "papel": "manchete"}]),
            }
            for nome, f in tentativas.items():
                d = copy.deepcopy(base); c = copy.deepcopy(camp); f(c); d["campanhas"]["campanha-x"] = c
                erros = idt.validar_esquema(d) + idt.validar_semantica(d, checar_fontes=False)[0]
                aprovado = base["padroes"]["contraste"]["_status"].upper().startswith("APROVADO")
                if nome == "par abaixo do contraste aprovado" and not aprovado:     # mínimo só PROPOSTO: aviso, não erro
                    self.assertTrue(any("contraste" in a for a in idt.validar_semantica(d, checar_fontes=False)[1]), base["marca"]["id"])
                    continue
                self.assertNotEqual(erros, [], (base["marca"]["id"], nome))
        self.assertTrue(set(idt.tokens(self.ag)) >= {"cor-laranja", "contraste-manchete-min"})
        for nome, t in idt.tokens(self.ag).items():                                  # campanha só gera cor e fonte
            if t["camada"] == "campanha":
                self.assertRegex(nome, r"^camp-[a-z0-9-]+-(cor|fonte)-", nome)

    def test_23_marca_ficticia_gera_e_valida_todos_os_derivados(self):
        self.assertEqual(idt.validar_esquema(self.fi), [])
        self.assertEqual(idt.validar_semantica(self.fi, checar_fontes=False)[0], [])
        g = idt.gerar(self.fi, self.fi_bruto)
        self.assertEqual(sorted(g), sorted(idt.ARQUIVOS_GERADOS))
        self.assertEqual(idt.comparar_gerados(FICTICIA, self.fi, self.fi_bruto), [])     # derivados versionados em dia
        self.assertEqual(g, idt.gerar(copy.deepcopy(self.fi), self.fi_bruto))           # determinístico
        comp = idt.marca_compat(self.fi)
        self.assertEqual((comp["destaque"], comp["textoNoDestaque"], comp["preto"]), ("#2FBF9F", "#1B1F24", "#1B1F24"))
        self.assertEqual(comp["fonteRegular"][0], "Verdana")
        css = g["base.css"].decode("utf-8")
        self.assertNotIn("laranja", css); self.assertNotIn("--agilize-", css)     # 'agilize-studio/marca@1' é o id do esquema do studio
        self.assertIn("--destaque: var(--ficticia-teste-cor-menta)", css)
        self.assertIn("--muted: #999999", css)                                          # sem neutro 'muted': valor padrão, sem var() quebrada
        ase = {(g_.split(" · ")[1], n): h for g_, n, h in idt.ler_ase(g["cores.ase"])}
        self.assertEqual(ase[("oficial", "menta")], "#2FBF9F")
        self.assertEqual(ase[("campanha v3-campanha-cobre", "base")], "#0F2A3A")     # mesmo id de campanha da AGILIZE, valor próprio
        js = g["marca.jsx"].decode("utf-8"); self.assertIn('"ficticia-teste"', js); self.assertNotIn("#FF6B00", js)

    def test_24_papeis_sem_gradiente_exigem_declaracao(self):
        d = copy.deepcopy(self.fi); d["oficial"]["gradientes"] = {}
        erros = idt.validar_semantica(d, checar_fontes=False)[0]
        self.assertTrue(any("papeis.destaque" in e for e in erros), erros)
        d["provisorio"]["compat_carrossel_photoshop"]["papeis"] = {"destaque": "osso"}
        self.assertEqual(idt.validar_semantica(d, checar_fontes=False)[0], [])
        g = idt.gerar(d, b"x")["base.css"].decode("utf-8")
        self.assertIn(".botao{background:var(--ficticia-teste-cor-osso)", g)           # sem gradiente: cor de destaque
        for papeis, trecho in [({"destaque": "roxo"}, "cor 'roxo'"), ({"cor_extra": "osso", "destaque": "osso"}, "papel desconhecido"),
                               ({"destaque": "osso", "fonte_titulo": "display"}, "fonte 'display'"), ({"destaque": "osso", "gradiente": "nada"}, "gradiente 'nada'")]:
            d["provisorio"]["compat_carrossel_photoshop"]["papeis"] = papeis
            erros = idt.validar_semantica(d, checar_fontes=False)[0]
            self.assertTrue(any(trecho in e for e in erros), (papeis, erros))
        d = copy.deepcopy(self.fi); d["provisorio"]["compat_carrossel_photoshop"]["papelQuente_campanha"] = "lancamento.nada"
        self.assertTrue(any("papelQuente_campanha" in e for e in idt.validar_semantica(d, checar_fontes=False)[0]))

    def test_25_campanhas_e_tokens_sem_ambiguidade(self):
        base = self.fi["campanhas"]["relancamento"]
        for ids, ok in [(["promo", "promo-natal"], False), (["Promo", "promo"], False), (["lancamento", "lancamento2", "relancamento"], True),
                        (["natal", "pre-natal"], True), (["a-b", "a-b-c"], False)]:
            d = copy.deepcopy(self.fi); d["campanhas"] = {"_status": "x"}
            for c in ids: d["campanhas"][c] = copy.deepcopy(base)
            erros = idt.validar_semantica(d, checar_fontes=False)[0]
            self.assertEqual(erros == [], ok, (ids, erros))
        d = copy.deepcopy(self.fi); d["oficial"]["cores"]["menta-escura"] = copy.deepcopy(d["oficial"]["cores"]["menta_escura"])
        self.assertTrue(any("gerado duas vezes" in e for e in idt.validar_semantica(d, checar_fontes=False)[0]))
        self.assertRaises(ValueError, idt.tokens, d)                                    # o gerador nunca sobrescreve em silêncio

    def test_26_modelo_de_marca_gera_todos_os_derivados(self):
        """antes da P1.3.2a o gerador quebrava aqui (KeyError 'laranja' — P-024)."""
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(MODELO, os.path.join(tmp, "m"))
            d, b = idt.carregar(os.path.join(tmp, "m"))
            pasta = os.path.join(tmp, "m", "identidade", "gerados"); os.makedirs(pasta, exist_ok=True)
            for nome, conteudo in idt.gerar(d, b).items():
                with open(os.path.join(pasta, nome), "wb") as f: f.write(conteudo)
            self.assertEqual(idt.comparar_gerados(os.path.join(tmp, "m"), d, b), [])
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main(verbosity=2)
