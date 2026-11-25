"""Testes da regressão (P1.3.1). Rodar na raiz AGILIZE:  py -m unittest testes\\regressao\\test_regressao.py -v
Parte 1 (sempre): imagens e inventários SINTÉTICOS com alterações propositais — prova que o detector acha cada tipo.
Parte 2 (se as referências existirem): casos reais R4 × R4, R4 × prévia JPEG, R4-pre-qa × R4, R3 × R4.
Nada fora de pastas temporárias é escrito; os PSD originais não são lidos aqui.
"""
import copy, json, os, random, shutil, sys, tempfile, unittest
from PIL import Image, ImageDraw, ImageFilter

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "sistema", "regressao"))
import imagens, inventario, regressao  # noqa: E402

REFS = os.path.join(RAIZ, "testes", "regressao", "referencias", "agilize-seguidores-x-clientes")


def _ler_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _gravar_json(obj, p):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


TOL = _ler_json(os.path.join(RAIZ, "sistema", "regressao", "tolerancias.json"))


def slide_sintetico(seed=1, grao=0.0):
    """Slide 1080×1350 parecido com a V3: fundo cobre com luz, bloco de 'manchete', objeto, faixa clara."""
    im = Image.new("RGB", (1080, 1350), (42, 18, 5)); d = ImageDraw.Draw(im)
    d.ellipse((200, 150, 900, 900), fill=(103, 39, 6))
    d.rectangle((96, 760, 760, 860), fill=(255, 255, 255))       # "manchete"
    d.rectangle((96, 900, 860, 1080), fill=(255, 140, 0))        # "destaque"
    d.ellipse((620, 120, 960, 460), fill=(190, 190, 195))         # "objeto"
    d.rectangle((96, 1180, 500, 1230), fill=(243, 227, 211))      # "apoio"
    im = im.filter(ImageFilter.GaussianBlur(1))
    if grao:
        rnd = random.Random(seed); px = im.load()
        for _ in range(int(1080 * 1350 * 0.25)):
            x, y = rnd.randrange(1080), rnd.randrange(1350); r, g, b = px[x, y]; n = int(rnd.gauss(0, grao))
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    return im


def cats(res):
    return sorted({a["categoria"] for a in res["alteracoes"]})


class TestImagensSinteticas(unittest.TestCase):
    T = TOL["imagem"]

    def test_01_identico(self):
        a = slide_sintetico(); r = imagens.comparar(a, a.copy(), self.T)
        self.assertEqual(r["status"], "igual"); self.assertEqual(r["media_diferenca"], 0)

    def test_02_grao_aleatorio_diferente_nao_alarma(self):
        r = imagens.comparar(slide_sintetico(1, grao=14), slide_sintetico(2, grao=14), self.T)
        self.assertEqual(r["status"], "igual", r["alteracoes"])

    def test_03_jpeg_nao_alarma(self):
        a = slide_sintetico(); tmp = tempfile.mktemp(suffix=".jpg"); a.save(tmp, quality=85)
        try:
            self.assertEqual(imagens.comparar(a, Image.open(tmp), self.T)["status"], "igual")
        finally:
            os.remove(tmp)

    def test_04_dimensao(self):
        a = slide_sintetico(); r = imagens.comparar(a, a.resize((1080, 1349)), self.T)
        self.assertEqual(cats(r), ["dimensao"])

    def test_05_posicao_deslocamento_de_12px(self):
        a = slide_sintetico(); b = a.copy(); bloco = a.crop((96, 760, 760, 860))
        ImageDraw.Draw(b).rectangle((96, 760, 760, 860), fill=a.getpixel((80, 700))); b.paste(bloco, (96, 748))
        r = imagens.comparar(a, b, self.T); self.assertEqual(r["status"], "alterado")
        self.assertIn("posicao", cats(r), r["alteracoes"])
        self.assertEqual([a_ for a_ in r["alteracoes"] if a_["categoria"] == "posicao"][0]["deslocamento_px"], [0, -12])

    def test_06_cor_mudou_no_destaque(self):
        a = slide_sintetico(); b = a.copy(); ImageDraw.Draw(b).rectangle((96, 900, 860, 1080), fill=(255, 107, 0))
        b = b.filter(ImageFilter.GaussianBlur(1)); r = imagens.comparar(a, b, self.T)
        self.assertIn("cor", cats(r))
        reg = [a_["regiao"] for a_ in r["alteracoes"] if a_["categoria"] == "cor"][0]
        self.assertTrue(reg[1] >= 810 and reg[3] <= 1215, reg)   # localizado na faixa do destaque

    def test_07_elemento_removido(self):
        a = slide_sintetico(); b = a.copy(); ImageDraw.Draw(b).ellipse((620, 120, 960, 460), fill=a.getpixel((1000, 600)))
        r = imagens.comparar(a, b, self.T); self.assertIn("composicao", cats(r))

    def test_08_transparencia(self):
        a = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); ImageDraw.Draw(a).ellipse((50, 50, 350, 350), fill=(200, 200, 200, 255))
        b = a.copy(); ImageDraw.Draw(b).rectangle((200, 0, 400, 400), fill=(0, 0, 0, 0))
        r = imagens.comparar(a, b, self.T, grade=(4, 4)); self.assertIn("transparencia", cats(r))

    def test_09_mapa_gerado(self):
        a = slide_sintetico(); b = a.copy(); ImageDraw.Draw(b).rectangle((96, 900, 860, 1080), fill=(0, 120, 255))
        r = imagens.comparar(a, b, self.T); tmp = tempfile.mktemp(suffix=".png")
        try:
            imagens.mapa(a, b, r, tmp, "teste")
            with Image.open(tmp) as m:
                self.assertEqual(m.size, (1660, 745))
        finally:
            os.remove(tmp)


def inv_sintetico():
    t = lambda cam, c, f, s, cx: {"caminho": cam, "conteudo": c, "fonte": f, "tamanho": s, "cor": "#FFFFFF", "rastreamento": -10, "alinhamento": "LEFT", "opacidade": 100, "visivel": True, "caixa": cx}
    return {"esquema": inventario.ESQUEMA, "programa": "teste", "documento": {"largura": 1080, "altura": 1350}, "paginas": [
        {"id": "Slide 01", "indice": 0, "largura": 1080, "altura": 1350, "camadas_total": 3,
         "textos": [t("Slide 01/MANCHETE/A", "PARE DE APENAS APARECER.", "BarlowCondensed-ExtraBold", 90, [97, 150, 983, 215]),
                    t("Slide 01/MANCHETE/B", "CLIENTES.", "BarlowCondensed-Black", 214, [94, 1098, 886, 1252])],
         "objetos": [{"caminho": "Slide 01/PROTAGONISTA/ÍMÃ", "nome": "ÍMÃ", "tipo": "objeto-inteligente", "visivel": True, "caixa": [443, 0, 1093, 645]}]}]}


class TestInventarioSintetico(unittest.TestCase):
    T = TOL["inventario"]

    def tipos(self, mut):
        a = inv_sintetico(); b = copy.deepcopy(a); mut(b["paginas"][0]); return sorted({d["tipo"] for d in inventario.comparar(a, b, self.T)["Slide 01"]})

    def test_10_igual(self):
        self.assertEqual(self.tipos(lambda p: None), [])

    def test_11_tamanho_89_vs_90(self):
        self.assertEqual(self.tipos(lambda p: p["textos"][0].update(tamanho=89)), ["tipografia_tamanho"])

    def test_12_fonte_trocada(self):
        self.assertEqual(self.tipos(lambda p: p["textos"][1].update(fonte="ArialMT")), ["tipografia_fonte"])

    def test_13_conteudo_e_cor(self):
        self.assertEqual(self.tipos(lambda p: p["textos"][1].update(conteudo="CLIENTE.", cor="#FF6B00")), ["texto_conteudo", "tipografia_cor"])

    def test_14_deslocamento(self):
        self.assertEqual(self.tipos(lambda p: p["textos"][1].update(caixa=[94, 1110, 886, 1264])), ["texto_posicao"])
        self.assertEqual(self.tipos(lambda p: p["textos"][1].update(caixa=[95, 1099, 887, 1253])), [])   # 1 px: tolerado

    def test_15_texto_e_objeto_removidos(self):
        def m(p): p["textos"].pop(0); p["objetos"].pop(0)
        self.assertEqual(self.tipos(m), ["objeto_removido", "texto_removido"])

    def test_16_renomeado_com_mesmo_conteudo_pareia(self):
        self.assertEqual(self.tipos(lambda p: p["textos"][0].update(caminho="Slide 01/TITULO/A")), [])


class TestClassificacao(unittest.TestCase):
    """Intencional × regressão, ponta a ponta com o executor de casos (em pasta temporária)."""

    def caso(self, esperadas):
        tmp = tempfile.mkdtemp(); ref, cand = os.path.join(tmp, "ref"), os.path.join(tmp, "cand"); os.makedirs(ref); os.makedirs(cand)
        a = slide_sintetico(); b = a.copy(); ImageDraw.Draw(b).rectangle((96, 900, 860, 1080), fill=(0, 120, 255))
        a.save(os.path.join(ref, "slide-01.png")); b.save(os.path.join(cand, "slide-01.png"))
        ia = inv_sintetico(); ib = copy.deepcopy(ia); ib["paginas"][0]["textos"][0]["tamanho"] = 89
        for p, inv in ((ref, ia), (cand, ib)): _gravar_json(inv, os.path.join(p, "inventario.json"))
        rel, _ = regressao.executar({"id": "t", "referencia": ref, "candidato": cand, "esperadas": esperadas}, os.path.join(tmp, "saida"))
        shutil.rmtree(tmp); return rel

    def test_17_sem_esperadas_tudo_e_regressao(self):
        rel = self.caso([]); self.assertEqual(rel["veredito"], "REPROVADO"); self.assertGreaterEqual(rel["total_regressoes"], 2)

    def test_18_alteracoes_declaradas_viram_intencionais(self):
        rel = self.caso([{"pagina": "Slide 01", "origem": "imagem", "categorias": ["cor", "composicao"], "regiao": [0, 810, 1080, 1215], "motivo": "teste: destaque azul"},
                         {"pagina": "Slide 01", "origem": "inventario", "tipo": "tipografia_tamanho", "alvo": "PARE DE", "motivo": "teste: 89 px"}])
        self.assertEqual(rel["veredito"], "APROVADO", rel["paginas"][0]["itens"])

    def test_19_esperada_que_nao_aconteceu_e_avisada(self):
        rel = self.caso([{"pagina": "Slide 01", "origem": "inventario", "tipo": "tipografia_fonte", "alvo": "CLIENTES", "motivo": "nunca acontece"}])
        self.assertEqual(len(rel["esperadas_nao_observadas"]), 1)

    def test_20_saida_existente_nao_e_sobrescrita(self):
        tmp = tempfile.mkdtemp()
        try:
            with self.assertRaises(SystemExit):
                regressao.executar({"id": "t", "referencia": "x", "candidato": "y"}, tmp) if False else self._existente(tmp)
        finally:
            shutil.rmtree(tmp)

    def _existente(self, pasta):
        ref = os.path.join(pasta, "r"); os.makedirs(ref); _gravar_json(inv_sintetico(), os.path.join(ref, "inventario.json"))
        regressao.executar({"id": "t", "referencia": ref, "candidato": ref}, pasta)


@unittest.skipUnless(os.path.isdir(os.path.join(REFS, "r4")), "referências reais ainda não extraídas")
class TestCasosReais(unittest.TestCase):
    def rodar(self, ref, cand, esperadas=()):
        tmp = tempfile.mkdtemp()
        try:
            rel, _ = regressao.executar({"id": "t", "referencia": os.path.join(REFS, ref), "candidato": os.path.join(REFS, cand), "esperadas": list(esperadas)}, os.path.join(tmp, "s"))
        finally:
            shutil.rmtree(tmp)
        return rel

    def test_21_r4_contra_si_mesma(self):
        rel = self.rodar("r4", "r4"); self.assertEqual(rel["veredito"], "APROVADO")
        self.assertTrue(all(p["veredito"] == "IGUAL" for p in rel["paginas"]))

    def test_22_pre_qa_contra_r4_acusa_so_slides_1_e_5(self):
        if not os.path.isdir(os.path.join(REFS, "r4-pre-qa")): self.skipTest("sem r4-pre-qa")
        rel = self.rodar("r4-pre-qa", "r4"); alterados = [p["pagina"] for p in rel["paginas"] if p["itens"] and any(x["classe"] != "informativo" for x in p["itens"])]
        self.assertEqual(sorted(alterados), ["Slide 01", "Slide 05"], alterados)

    def test_23_pre_qa_contra_r4_com_correcoes_declaradas_aprova(self):
        if not os.path.isdir(os.path.join(REFS, "r4-pre-qa")): self.skipTest("sem r4-pre-qa")
        esp = _ler_json(os.path.join(RAIZ, "testes", "regressao", "casos", "r4-pre-qa_x_r4.json"))["esperadas"]
        rel = self.rodar("r4-pre-qa", "r4", esp); self.assertEqual(rel["veredito"], "APROVADO", [(p["pagina"], [i for i in p["itens"] if i["classe"] == "regressao"]) for p in rel["paginas"]])
        self.assertEqual(rel["esperadas_nao_observadas"], [])

    def test_24_r3_contra_r4_reprova(self):
        if not os.path.isdir(os.path.join(REFS, "r3")): self.skipTest("sem r3")
        rel = self.rodar("r3", "r4"); self.assertEqual(rel["veredito"], "REPROVADO")
        # os marcadores da R3 (slides 4 e 5) viraram alvo/cursor reais: tem que aparecer como alteração nesses slides
        for s in ("Slide 04", "Slide 05"):
            p = [x for x in rel["paginas"] if x["pagina"] == s][0]; self.assertGreater(p["regressoes"], 0, s)

    def test_25_correcao_nao_declarada_vira_regressao(self):
        """Declara só 2 das 3 correções do QA: a não declarada (cursor/clique no slide 5) TEM que virar regressão."""
        if not os.path.isdir(os.path.join(REFS, "r4-pre-qa")): self.skipTest("sem r4-pre-qa")
        esp = _ler_json(os.path.join(RAIZ, "testes", "regressao", "casos", "r4-pre-qa_x_r4.json"))["esperadas"]
        sem_cursor = [e for e in esp if "QA R4 #2" not in e["motivo"]]
        rel = self.rodar("r4-pre-qa", "r4", sem_cursor); self.assertEqual(rel["veredito"], "REPROVADO")
        regs = [(p["pagina"], x.get("tipo") or x.get("categoria"), str(x.get("alvo") or x.get("regiao"))) for p in rel["paginas"] for x in p["itens"] if x["classe"] == "regressao"]
        self.assertTrue(regs and all(pg == "Slide 05" for pg, _, _ in regs), regs)
        self.assertTrue(any("CURSOR" in a or "CLIQUE" in a for _, _, a in regs), regs)
        self.assertFalse(any("PARE DE" in a for _, _, a in regs), regs)   # a correção declarada continua intencional

    def test_26_render_do_psd_contra_previa_jpeg_da_r4(self):
        """Mesma montagem, dois caminhos de saída (PNG sem perdas × JPEG q10 da prévia): não pode alarmar."""
        prev = os.path.join(os.path.expanduser("~"), "Documents", "Carrosséis", "AGILIZE", "2026-11-20 Seguidores x Clientes V3")
        if not os.path.exists(os.path.join(prev, "previa_r4_slide-1.jpg")): self.skipTest("prévias ausentes")
        tol = TOL["imagem"]
        for s in range(1, 6):
            r = imagens.comparar(os.path.join(REFS, "r4", "slide-%02d.png" % s), os.path.join(prev, "previa_r4_slide-%d.jpg" % s), tol)
            self.assertEqual(r["status"], "igual", (s, r["alteracoes"], r.get("media_diferenca")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
