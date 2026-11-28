"""P1.3.8 · modos de produção (revisão × final), reprodutibilidade, fontes e igualdade em três níveis.

  Sintetico (sem Photoshop): revisão marcada e incremental; final sem cache, com manifesto de produção, verificações e
             recusa de dependência não identificável; fontes pelo nome PostScript interno (arquivo com outro nome,
             ambígua, cópia idêntica, ausente); cache invalidado quando a fonte não é identificável; chave muda quando o
             ARQUIVO da fonte muda; texturas determinísticas; três níveis de igualdade em PSDs sintéticos; seleção de
             suítes por dependência.
  Real (Photoshop, em sequência, marca fictícia): duas produções finais reproduzem estrutura e pixels (o binário só
             difere em metadados voláteis); revisão × final no caso pequeno; endurecimento (perfil sRGB explícito,
             suavização de texto explícita, ambiente registrado)."""
import copy, glob, hashlib, json, os, shutil, struct, sys, tempfile, unittest
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "incremental")))
import apoio_incremental as A  # noqa: E402
from compositor import modos as MO, fontes as FT, dependencias as DEP, cache as CA, incremental as INC, compilar as K, texturas as TX  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402
sys.path.insert(0, os.path.join(A.RAIZ, "sistema", "regressao"))
import psd as PSD  # noqa: E402
sys.path.insert(0, os.path.join(A.RAIZ, "testes"))
import bateria as BT  # noqa: E402

CARIMBO = "20261127-120000"


def fonte_sintetica(caminho, nome_ps, extra=b""):
    """arquivo sfnt mínimo só com a tabela 'name' (registro 6 = nome PostScript)."""
    s = nome_ps.encode("utf-16-be")
    name = struct.pack(">HHH", 0, 1, 18) + struct.pack(">HHHHHH", 3, 1, 0x409, 6, len(s), 0) + s + extra
    corpo = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0) + struct.pack(">4sIII", b"name", 0, 28, len(name)) + name
    with open(caminho, "xb") as f:
        f.write(corpo)


def final_falso(contador=None):
    from executor import executor as EX
    fake = A.executor_falso(contador=contador)
    return lambda t, c: EX.como_manifesto(fake(t, c))


class Sintetico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = A.briefing_a(("capa", "problema", "cta"))
        cls.est = [A.ESTILOS_FIXTURE]

    # ---------------------------------------------------------------- modos
    def test_01_revisao_marcada_e_incremental(self):
        d, rel = A.pasta_teste("revi")
        cache = os.path.join(d, "c")
        e1 = MO.produzir_revisao(A.com_saida(self.a, rel + "/r1"), cache, "p", self.est, CARIMBO, executar=A.executor_falso())
        self.assertEqual((e1["modo_producao"], e1["natureza"], e1["apta_para_publicacao"], e1["aprovada_para_publicacao"]),
                         ("revisao", "previa_de_revisao_nao_aprovada", False, False))
        self.assertIn("NÃO aprovada", e1["aviso"])
        arqs = e1["pecas"][0]["arquivos_finais"]
        self.assertTrue(arqs and all("-revisao-" in n for n in arqs), arqs)                 # o NOME diz que é revisão
        inc = A.ler(os.path.join(A.RAIZ, e1["pecas"][0]["incremental"]))
        self.assertEqual((inc["modo_producao"], inc["aprovacao_visual"], inc["publicacao"]), ("revisao", "pendente", "bloqueada"))
        cont = []
        e2 = MO.produzir_revisao(A.com_saida(self.a, rel + "/r2"), cache, "p", self.est, CARIMBO, anterior=e1["pecas"][0]["incremental"],
                                 executar=A.executor_falso(contador=cont))
        self.assertEqual(A.ler(os.path.join(A.RAIZ, e2["pecas"][0]["incremental"]))["reutilizados"], [1, 2, 3])
        self.assertEqual(len(cont), 1)                                                     # só a recomposição

    def test_02_final_nao_le_nem_reutiliza_o_cache(self):
        d, rel = A.pasta_teste("fnca")
        cache = os.path.join(d, "c")
        INC.montar_slides(self.a, "quadrado", cache, None, "p", self.est, carimbo=CARIMBO, executar=A.executor_falso())
        antes = sorted((p, os.path.getmtime(p)) for p in glob.glob(os.path.join(cache, "**", "*"), recursive=True))
        cont = []
        prod = MO.produzir_final(A.com_saida(self.a, rel + "/f"), self.est, CARIMBO, executar=final_falso(cont))
        self.assertEqual(len(cont), 1)                                                     # UM trabalho: a montagem completa
        self.assertEqual(cont[0], "briefing-a-quadrado")                                   # não é recomposição de slides
        self.assertEqual(sorted((p, os.path.getmtime(p)) for p in glob.glob(os.path.join(cache, "**", "*"), recursive=True)), antes)
        self.assertFalse(prod["modo"]["reutiliza_cache"])

    def test_03_manifesto_de_producao_e_verificacoes(self):
        d, rel = A.pasta_teste("fman")
        b = A.com_saida(self.a, rel + "/f")
        prod = MO.produzir_final(b, self.est, CARIMBO, executar=final_falso())
        self.assertEqual(prod["esquema"], "agilize-studio/producao-final@1")
        self.assertEqual(prod["aprovacao_visual"]["estado"], "pendente"); self.assertEqual(prod["publicacao"], "bloqueada")
        self.assertIn("NÃO autoriza publicação", prod["aprovacao_visual"]["regra"])
        ent = prod["entradas"]["quadrado"]
        self.assertEqual(ent["fontes"]["Georgia-Bold"]["arquivo"].lower(), "georgiab.ttf")   # nome interno ≠ nome do arquivo
        self.assertTrue(all(v["sha256"] for v in ent["fontes"].values()))
        self.assertTrue(all(ent["imagens_e_texturas"].values()))
        self.assertEqual(len(prod["motor"]["adaptador_e_nucleo_es3"]), 64)
        p = prod["pecas"][0]
        self.assertTrue(p["verificacoes"]["hashes_conferidos"])
        # o PSD do executor FALSO não tem perfil nem camadas: as verificações reais o reprovam
        self.assertFalse(p["verificacoes"]["perfil_de_cor_srgb"]); self.assertFalse(p["verificacoes"]["sem_achatamento"])
        self.assertEqual(prod["classificacao"], "producao_final_incompleta")
        entrega = A.ler(os.path.join(A.RAIZ, prod["entrega"]))
        self.assertEqual((entrega["modo_producao"], entrega["apta_para_publicacao"]), ("final", False))
        with self.assertRaises(NucleoErro):                                                # nunca sobrescreve
            MO.produzir_final(b, self.est, CARIMBO, executar=final_falso())

    def test_04_final_recusa_dependencia_nao_identificavel_antes_do_photoshop(self):
        d, rel = A.pasta_teste("fnid")
        original = FT.resolver
        for estado in ("ambigua", "nao_localizada"):
            FT.resolver = lambda n, *a, _e=estado, **k: {"estado": _e, "nome_ps": n, "arquivo": None, "sha256": None, "candidatos": ["x:1", "y:2"]}
            try:
                cont = []
                with self.assertRaises(NucleoErro) as cm:
                    MO.produzir_final(A.com_saida(self.a, rel + "/" + estado), self.est, CARIMBO, executar=final_falso(cont))
                self.assertEqual(cm.exception.como_dict()["contexto"]["motivo"], "dependencia_nao_identificada")
                self.assertEqual(cont, [])                                                 # o Photoshop nem foi chamado
            finally:
                FT.resolver = original

    # ---------------------------------------------------------------- fontes
    def test_05_fontes_pelo_nome_interno(self):
        d = tempfile.mkdtemp(prefix="fon_", dir=A.RESULTADOS)
        p1, p2 = os.path.join(d, "a"), os.path.join(d, "b")
        os.makedirs(p1); os.makedirs(p2)
        fonte_sintetica(os.path.join(p1, "arquivo-qualquer.ttf"), "Teste-Negrito")            # nome do arquivo ≠ nome PS
        fonte_sintetica(os.path.join(p1, "copia1.otf"), "Teste-Copia"); fonte_sintetica(os.path.join(p2, "copia2.otf"), "Teste-Copia")
        fonte_sintetica(os.path.join(p1, "v1.ttf"), "Teste-Dupla", b"1"); fonte_sintetica(os.path.join(p2, "v2.ttf"), "Teste-Dupla", b"2")
        with open(os.path.join(p1, "nao-e-fonte.ttf"), "xb") as f:
            f.write(b"lixo")
        r = lambda n: FT.resolver(n, [p1, p2], registradas=False)  # noqa: E731
        self.assertEqual((r("Teste-Negrito")["estado"], r("Teste-Negrito")["arquivo"]), ("identificada", "arquivo-qualquer.ttf"))
        self.assertEqual((r("Teste-Copia")["estado"], r("Teste-Copia")["copias_identicas"]), ("identificada", 2))
        self.assertEqual(r("Teste-Dupla")["estado"], "ambigua"); self.assertEqual(len(r("Teste-Dupla")["candidatos"]), 2)
        self.assertEqual(r("Teste-Ausente")["estado"], "nao_localizada")
        self.assertEqual(r("teste-negrito")["estado"], "nao_localizada")                     # o nome PS é exato
        # fontes reais do sistema: o caso que a P1.3.7 não resolvia
        self.assertEqual(FT.resolver("Georgia-Bold")["arquivo"].lower(), "georgiab.ttf")

    def test_06_cache_invalida_quando_a_fonte_nao_e_identificavel(self):
        d, _ = A.pasta_teste("fcac")
        fake = A.executor_falso()
        r1 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=fake)
        self.assertEqual(r1[0]["decisao"], "reconstruido")
        original = FT.resolver
        FT.resolver = lambda n, *a, **k: {"estado": "ambigua", "nome_ps": n, "arquivo": None, "sha256": None, "candidatos": ["x", "y"]}
        try:
            r2 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=fake)
            r3 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=fake)
        finally:
            FT.resolver = original
        self.assertNotEqual(r1[0]["chave"], r2[0]["chave"])                                   # a fonte saiu da chave pelo SHA
        self.assertEqual(r2[0]["decisao"], "reconstruido")
        self.assertEqual((r3[0]["decisao"], r3[0]["invalidada"]["motivo"]), ("reconstruido", "dependencia_nao_identificada"))
        self.assertTrue(r3[0]["manifesto"]["nao_identificaveis"])
        self.assertTrue(glob.glob(os.path.join(d, "_invalidas", "*", "selo.json")))           # guardada, não apagada
        r4 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=fake)
        self.assertEqual(r4[0]["decisao"], "reutilizado")                                    # identificável de novo: o cache volta a valer

    def test_07_arquivo_da_fonte_alterado_muda_a_chave(self):
        prep = K.preparar(self.a, "quadrado", self.est)
        t, rel = K.compilar_slide(prep, 0)
        iso = INC.isolamento(prep, "quadrado", "p")
        m1 = DEP.manifesto(prep, 0, t, rel, iso)
        original = FT.resolver
        FT.resolver = lambda n, *a, **k: dict(original(n), sha256="0" * 64)
        try:
            m2 = DEP.manifesto(prep, 0, t, rel, iso)
        finally:
            FT.resolver = original
        self.assertNotEqual(m1["chave"], m2["chave"])
        self.assertEqual(DEP.diferencas(m1, m2), ["fontes"])

    def test_08_texturas_deterministicas(self):
        d = tempfile.mkdtemp(prefix="tex_", dir=A.RESULTADOS)
        a, sa = TX.garantir_grao(os.path.join(d, "1"), 300, 200, 7, 12)
        b, sb = TX.garantir_grao(os.path.join(d, "2"), 300, 200, 7, 12)
        c, sc = TX.garantir_grao(os.path.join(d, "3"), 300, 200, 8, 12)
        self.assertEqual(sa, sb); self.assertNotEqual(sa, sc)
        self.assertEqual(DEP.sha_arquivo(a), DEP.sha_arquivo(b))

    # ---------------------------------------------------------------- igualdade em três níveis
    def test_09_tres_niveis_em_psds_sinteticos(self):
        import programa_falso as PF
        d = tempfile.mkdtemp(prefix="niv_", dir=A.RESULTADOS)
        a, b = os.path.join(d, "a.psd"), os.path.join(d, "b.psd")
        PF.psd_minimo(a, 40, 20); PF.psd_minimo(b, 40, 20)
        r = PSD.comparar(a, b, 20)
        self.assertEqual((r["nivel"], r["binario_igual"], r["estrutural_igual"], r["pixels"]["pixels_iguais"]), ("binario", True, True, True))
        with open(b, "r+b") as f:                                                          # um byte de pixel (canal G, página 2)
            f.seek(os.path.getsize(b) - 40 * 20 - 5); f.write(b"\x07")
        r = PSD.comparar(a, b, 20)
        self.assertEqual((r["binario_igual"], r["estrutural_igual"], r["pixels"]["pixels_iguais"]), (False, True, False))
        self.assertEqual([(p["pagina"], p["pixels_diferentes"], p["max_diferenca"]) for p in r["pixels"]["paginas"]], [(1, 0, 0), (2, 1, 7)])
        self.assertEqual(r["nivel"], "estrutural")
        s1, s2 = PSD.assinaturas(a, 20), PSD.assinaturas(b, 20)
        self.assertEqual(s1["estrutural"], s2["estrutural"]); self.assertNotEqual(s1["pixels"], s2["pixels"])
        self.assertEqual(s1["pixels_paginas"][0], s2["pixels_paginas"][0]); self.assertNotEqual(s1["pixels_paginas"][1], s2["pixels_paginas"][1])

    def test_10_metadados_volateis_neutralizados_e_nada_mais(self):
        u1, u2 = b"3de5b4d7-0727-994c-8809-78eb936ec4de", b"58acff8e-ab9a-6943-813d-74a52e447747"
        self.assertEqual(PSD._bloco_igual("SoLd", b"soLD" + u1 + b"resto", b"soLD" + u2 + b"resto")[0], True)
        self.assertEqual(PSD._bloco_igual("SoLd", b"soLD" + u1 + b"resto", b"soLD" + u2 + b"RESTO")[0], False)   # o resto conta
        self.assertTrue(PSD._bloco_igual("shmd", b"a", b"b")[0])
        self.assertTrue(PSD._bloco_igual("fxrp", struct.pack(">dd", 443.174340931615, -12.067289395441037),
                                         struct.pack(">dd", 443.174340931615, -12.067289395440923))[0])
        self.assertFalse(PSD._bloco_igual("fxrp", struct.pack(">dd", 443.17, 0), struct.pack(">dd", 443.18, 0))[0])
        t1 = b"desc TextIndexlong\x00\x00\x00\x04 EngineData texto A"
        self.assertTrue(PSD._bloco_igual("TySh", t1, t1.replace(b"\x00\x00\x00\x04", b"\x00\x00\x00\x00"))[0])   # só o índice
        self.assertFalse(PSD._bloco_igual("TySh", t1, t1.replace(b"texto A", b"texto B"))[0])                        # conteúdo conta
        for k in ("TySh", "vmsk", "vogk", "lsct", "luni"):
            self.assertFalse(PSD._bloco_igual(k, b"a", b"b")[0], k)                          # texto, vetores, grupos: estruturais

    # ---------------------------------------------------------------- eficiência
    def test_11_bateria_seleciona_por_dependencia(self):
        s, porque = BT.selecionar(["PROGRESSO.md"]); self.assertEqual(s, [])
        s, _ = BT.selecionar(["sistema/composicoes/python/compositor/modos.py"])
        self.assertEqual(s, ["composicao", "cena", "incremental", "producao", "recursos"])   # P1.3.10: + recursos
        s, _ = BT.selecionar(["sistema/nucleo/python/nucleo/erros.py"]); self.assertEqual(s, BT.TODAS)
        s, porque = BT.selecionar(["algum/lugar/novo.py"]); self.assertEqual(s, BT.TODAS)
        self.assertIn("conservador", porque["algum/lugar/novo.py"])
        s, _ = BT.selecionar(["testes/regressao/test_regressao.py"]); self.assertEqual(s, ["regressao"])
        self.assertEqual(len(BT.assinatura_entrada("regressao")), 64)


@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and os.environ.get("AGILIZE_PHOTOSHOP", "1") == "1", "Photoshop desligado")
class Real(unittest.TestCase):
    """marca fictícia, 3 slides 1200×1200, em sequência, pelo executor."""
    @classmethod
    def setUpClass(cls):
        import apoio
        if not apoio.photoshop_disponivel():
            raise unittest.SkipTest("Photoshop indisponível")
        cls.est = [A.ESTILOS_FIXTURE]
        cls.d, cls.rel = A.pasta_teste("prod")
        cls.b = A.briefing_a(("capa", "problema", "cta"))
        cls.f1 = MO.produzir_final(A.com_saida(cls.b, cls.rel + "/f1"), cls.est, CARIMBO)
        cls.f2 = MO.produzir_final(A.com_saida(cls.b, cls.rel + "/f2"), cls.est, CARIMBO)
        cls.r1 = MO.produzir_revisao(A.com_saida(cls.b, cls.rel + "/r1"), os.path.join(cls.d, "c"), "teste-prod", cls.est, CARIMBO)

    def _psd(self, sub, nome="briefing-a-quadrado"):
        return os.path.join(A.RAIZ, self.rel, sub, nome + ".psd")

    def test_30_duas_finais_reproduzem_estrutura_e_pixels(self):
        for f in (self.f1, self.f2):
            self.assertEqual(f["classificacao"], "producao_final_tecnica_concluida", json.dumps(f["pecas"], ensure_ascii=False)[:1500])
            self.assertTrue(f["pecas"][0]["verificacoes_ok"])
        s1, s2 = self.f1["pecas"][0]["assinaturas_psd"], self.f2["pecas"][0]["assinaturas_psd"]
        self.assertEqual(s1["estrutural"], s2["estrutural"]); self.assertEqual(s1["pixels"], s2["pixels"])
        self.assertEqual(s1["pixels_camadas"], s2["pixels_camadas"])
        r = PSD.comparar(self._psd("f1"), self._psd("f2"), 1200)
        self.assertTrue(r["estrutural_igual"], r["diferencas_estruturais"][:5]); self.assertTrue(r["pixels"]["pixels_iguais"])
        self.assertIn(r["nivel"], ("binario", "estrutural_e_pixels"))
        if not r["binario_igual"]:                                                          # só metadados voláteis
            self.assertTrue(r["metadados_volateis_diferentes"])

    def test_31_revisao_marcada_e_igual_a_final_no_caso_pequeno(self):
        self.assertEqual((self.r1["modo_producao"], self.r1["classificacao"]), ("revisao", "saida_tecnica_concluida"))
        r = PSD.comparar(self._psd("f1"), self._psd("r1", "briefing-a-revisao-quadrado"), 1200)
        self.assertTrue(r["pixels"]["pixels_iguais"], r["pixels"])

    def test_32_endurecimento_do_ambiente(self):
        p = self.f1["pecas"][0]
        self.assertTrue(p["assinaturas_psd"]["perfil_icc"].startswith("sRGB"))
        amb = p["ambiente_photoshop"]
        for k in ("programa", "configuracao_de_cor", "interpolacao", "perfil_documento"):
            self.assertIn(k, amb)
        self.assertTrue(amb["perfil_documento"].startswith("sRGB"))
        d = PSD.ler(self._psd("f1"))
        textos = [dict(c["blocos"])["TySh"] for c in d["camadas"] if "TySh" in dict(c["blocos"])]
        self.assertTrue(textos)
        for t in textos:
            self.assertIn(b"AntAenum\x00\x00\x00\x00Annt\x00\x00\x00\x00AnCr", t)                 # suavização 'nítida', explícita


if __name__ == "__main__":
    unittest.main(verbosity=1)
