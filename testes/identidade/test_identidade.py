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


if __name__ == "__main__":
    unittest.main(verbosity=2)
