"""P1.3.10 · recursos genéricos de composição: numeração automática, fundo por página, corte tipográfico autorizado,
presença da marca e margens verificadas no DOCUMENTO FINAL. Testes positivos e negativos de cada um.

  Sintetico (sem Photoshop): compilação, contratos, hierarquia de estilo, contraste, cache (chaves), compatibilidade.
  Real (Photoshop, em sequência): a demonstração descartável em revisão e em final; o verificador do documento contra
  inventários ADULTERADOS (marca oculta, coberta, pequena, sem contraste, fora da margem, nome sem conteúdo) e
  contra outra identidade (limiares próprios)."""
import copy, json, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "incremental")))
import apoio_incremental as A  # noqa: E402
from compositor import compilar as K, incremental as INC, dependencias as DEP, modos as MO, qualidade as Q  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402
from nucleo import jsonc  # noqa: E402

DEMO_REL = "projetos/_demonstracoes/2026-11-28-p1310-recursos"
DEMO = os.path.join(A.RAIZ, DEMO_REL)
ESTILOS = [os.path.join(DEMO, "estilos")]
CARIMBO = "20261128-120000"
IMPROVISO_SHA = "14677baf7430b8fffd2a6865d059ff789b4aa16cf0dbee2f1154f63a7167719f"   # compilar() no commit 970f47e


def briefing():
    return A.ler(os.path.join(DEMO, "briefing.json"))


def textos(t):
    return [o["texto"] for o in t["operacoes"] if o["op"] == "texto"]


def com_estilo(alteracao):
    """cópia temporária da pasta de estilos da demo com uma alteração no estilo (nunca mexe no original)."""
    d = tempfile.mkdtemp(prefix="est_", dir=A.RESULTADOS)
    shutil.copytree(os.path.join(DEMO, "estilos"), os.path.join(d, "estilos"))
    p = os.path.join(d, "estilos", "agilize-demo-p1310", "estilo.json")
    e = A.ler(p); alteracao(e)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False)
    return [os.path.join(d, "estilos")]


def erro_de(f):
    try:
        f()
    except NucleoErro as e:
        return json.dumps(e.como_dict(), ensure_ascii=False)
    return None


class Sintetico(unittest.TestCase):
    # ---------------------------------------------------------------- numeração
    def test_01_numeracao_pagina_e_total(self):
        t, _ = K.compilar(briefing(), "feed-retrato", ESTILOS)
        num = [x for x in textos(t) if "/" in x]
        self.assertEqual(num, ["02 / 03", "03 / 03"])                               # capa com numeracao=false

    def test_02_numeracao_formato_configuravel(self):
        est = com_estilo(lambda e: e["numeracao"].update(formato="{pagina} de {total}"))
        t, _ = K.compilar(briefing(), "feed-retrato", est)
        self.assertIn("2 de 3", textos(t)); self.assertIn("3 de 3", textos(t))
        self.assertEqual(K.formatar_numeracao("{pagina:03d}|{total}", 7, 12), "007|12")

    def test_03_numeracao_desativavel(self):
        b = briefing(); b["numeracao"] = False
        t, _ = K.compilar(b, "feed-retrato", ESTILOS)
        self.assertFalse([x for x in textos(t) if "/" in x])                         # briefing desliga
        est = com_estilo(lambda e: e["numeracao"].update(ativa=False))
        t, _ = K.compilar(briefing(), "feed-retrato", est)
        self.assertFalse([x for x in textos(t) if "/" in x])                         # estilo desliga

    def test_04_numeracao_negativos(self):
        for ruim in ("{pagina.__class__}", "{x}", "{pagina:>5}", "{{pagina}}", "{0}"):
            est = com_estilo(lambda e, r=ruim: e["numeracao"].update(formato=r))
            self.assertIn("numeracao.formato", erro_de(lambda: K.compilar(briefing(), "feed-retrato", est)) or "", ruim)
        est = com_estilo(lambda e: e.pop("numeracao"))                                # receita pede, estilo não tem
        self.assertIn("não define 'numeracao'", erro_de(lambda: K.compilar(briefing(), "feed-retrato", est)) or "")

    def test_05_numeracao_invalida_o_cache_certo(self):
        def chaves(b):
            prep = K.preparar(b, "feed-retrato", ESTILOS)
            out = []
            for i in range(len(prep["paginas"])):
                t, rel = K.compilar_slide(prep, i); INC._garantir_texturas(rel)
                out.append(DEP.manifesto(prep, i, t, rel, INC.isolamento(prep, "feed-retrato", "p"))["chave"])
            return out
        base = chaves(briefing())
        b = briefing(); b["paginas"].append(copy.deepcopy(b["paginas"][2]))           # página ADICIONADA: total 3 → 4
        k = chaves(b)
        self.assertEqual(k[0], base[0])                                               # capa sem numeração: reaproveita
        self.assertNotEqual(k[1], base[1]); self.assertNotEqual(k[2], base[2])        # "02 / 04", "03 / 04"
        b = briefing(); b["paginas"] = [b["paginas"][0], b["paginas"][2], b["paginas"][1]]   # REORGANIZADA
        k = chaves(b)
        self.assertEqual(k[0], base[0]); self.assertNotEqual(k[1], base[2]); self.assertNotEqual(k[2], base[1])
        b = briefing(); b["paginas"] = b["paginas"][:2]                                # REMOVIDA
        self.assertNotEqual(chaves(b)[1], base[1])

    def test_05b_total_muda_e_o_slide_de_mesmo_numero_e_refeito(self):
        """decisão REAL do cache (montar_slides, executor falso): ao mudar o TOTAL, o slide 2 continua sendo '02', mas o
        texto vira '02 / 04' — ele é refeito; a capa (sem numeração) é reaproveitada; nada antigo é apagado."""
        d, _ = A.pasta_teste("tot")
        cont = []
        r1 = INC.montar_slides(briefing(), "feed-retrato", d, None, "p", ESTILOS, carimbo=CARIMBO, executar=A.executor_falso(contador=cont))
        self.assertEqual([x["decisao"] for x in r1], ["reconstruido"] * 3)
        b = briefing(); b["paginas"].append(copy.deepcopy(b["paginas"][2]))
        r2 = INC.montar_slides(b, "feed-retrato", d, None, "p", ESTILOS, carimbo=CARIMBO, executar=A.executor_falso(contador=cont))
        self.assertEqual([(x["pagina"], x["decisao"]) for x in r2], [(1, "reutilizado"), (2, "reconstruido"), (3, "reconstruido"), (4, "reconstruido")])
        self.assertNotEqual(r2[1]["chave"], r1[1]["chave"])                             # mesma posição, outra chave
        prep = K.preparar(b, "feed-retrato", ESTILOS)
        self.assertIn("02 / 04", textos(K.compilar_slide(prep, 1)[0]))
        b2 = briefing(); b2["numeracao"] = False                                        # numeração desligada: total não importa
        b3 = copy.deepcopy(b2); b3["paginas"].append(copy.deepcopy(b3["paginas"][2]))
        r3 = INC.montar_slides(b2, "feed-retrato", d, None, "p", ESTILOS, carimbo=CARIMBO, executar=A.executor_falso())
        r4 = INC.montar_slides(b3, "feed-retrato", d, [1, 2, 3], "p", ESTILOS, carimbo=CARIMBO, executar=A.executor_falso())
        self.assertEqual([x["chave"] for x in r4][:2], [x["chave"] for x in r3][:2])
        self.assertEqual([x["decisao"] for x in r4], ["reutilizado", "reutilizado", "reconstruido"])   # o 3 ganhou vizinha
        self.assertEqual(r4[2]["contexto"], [1, 1]); self.assertEqual(r3[2]["contexto"], [1, 0])            # (P1.3.7), não numeração

    def test_06_slide_montado_sozinho_tem_o_numero_real(self):
        prep = K.preparar(briefing(), "feed-retrato", ESTILOS)
        t, _ = K.compilar_slide(prep, 2)
        self.assertIn("03 / 03", textos(t))                                           # na posição canônica 1, o número é 3

    # ---------------------------------------------------------------- fundo por página
    def test_07_fundo_por_pagina(self):
        t, _ = K.compilar(briefing(), "feed-retrato", ESTILOS)
        bases = [o["preenchimento"]["cor"] for o in t["operacoes"] if o.get("nome") == "BASE"]
        self.assertEqual(bases, ["#F5F2EE", "#0B0B0B", "#FF6B00"])                   # mesmo tipo (conteudo), fundos diferentes
        cor_titulo = {o["id"][:3]: o["cor"] for o in t["operacoes"] if o["op"] == "texto" and o["papel_tipografico"] == "manchete"}
        self.assertEqual(cor_titulo, {"p02": "#F5F2EE", "p03": "#0B0B0B"})           # o texto segue o fundo

    def test_08_fundo_nao_contorna_o_contraste(self):
        est = com_estilo(lambda e: e["fundos"].update(ruim={"paleta": {"fundo": "{cor-laranja}"}}))   # papel sobre laranja: 2,6:1
        b = briefing(); b["paginas"][1]["fundo"] = "ruim"
        msg = erro_de(lambda: K.compilar(b, "feed-retrato", est)) or ""
        self.assertIn("REGRA_DA_MARCA_PROTEGIDA", msg); self.assertIn("contraste", msg)
        b = briefing(); b["paginas"][1]["fundo"] = "inexistente"
        self.assertIn("não existe no estilo", erro_de(lambda: K.compilar(b, "feed-retrato", ESTILOS)) or "")

    def test_09_hierarquia_briefing_so_escolhe_nome(self):
        b = briefing(); b["paginas"][1]["fundo"] = "#FF0000"                        # briefing nunca traz cor
        self.assertIsNotNone(erro_de(lambda: K.compilar(b, "feed-retrato", ESTILOS)))
        est = com_estilo(lambda e: e["fundos"].update(x={"tipografia": {}}))         # fundo só troca paleta/fundo
        self.assertIsNotNone(erro_de(lambda: K.compilar(briefing(), "feed-retrato", est)))
        est = com_estilo(lambda e: e["fundos"].update(x={"paleta": {"fundo": "#123456"}}))   # cor fora da marca? só se o estilo
        b = briefing(); b["paginas"][1]["fundo"] = "x"                                 # declarar (como já pode); contraste vale
        msg = erro_de(lambda: K.compilar(b, "feed-retrato", est))
        self.assertTrue(msg is None or "contraste" in msg)

    def test_10_compatibilidade_projetos_anteriores(self):
        b = A.ler(os.path.join(A.RAIZ, "projetos", "agilize", "carrosseis", "2026-11-27-improviso-custa-caro", "briefing.json"))
        t, r = K.compilar(b, "feed-retrato")
        import hashlib
        self.assertEqual(hashlib.sha256(jsonc.serializar([t, r]).encode()).hexdigest(), IMPROVISO_SHA)
        self.assertNotIn("cortes_autorizados", r)                                     # relatório idêntico sem corte

    # ---------------------------------------------------------------- corte tipográfico
    def test_11_corte_autorizado(self):
        t, r = K.compilar(briefing(), "feed-retrato", ESTILOS)
        op = next(o for o in t["operacoes"] if o["op"] == "texto" and o["texto"] == "INTENCIONAL")
        self.assertNotIn("caber", op)                                                 # não é reduzido para caber
        m = next(o for o in t["operacoes"] if o["op"] == "mascara" and o["alvo"] == op["id"])
        self.assertEqual(m["retangulo"], {"x": 0, "y": 0, "largura": 1080, "altura": 1350})   # a PRÓPRIA página
        self.assertEqual([c["id"] for c in r["cortes_autorizados"]], [op["id"]])
        prep = K.preparar(briefing(), "feed-retrato", ESTILOS)
        _, rel = K.compilar_slide(prep, 0)
        self.assertEqual(rel["cortes_autorizados"][0]["id"], op["id"])               # mesmo id na montagem por slide

    def test_12_corte_negativos(self):
        p = os.path.join(DEMO, "receitas", "capa.json")
        d = tempfile.mkdtemp(prefix="rec_", dir=A.RESULTADOS)
        shutil.copytree(os.path.join(DEMO, "receitas"), os.path.join(d, "receitas"))
        q = os.path.join(d, "receitas", "capa.json")
        rec = A.ler(p)
        el = next(e for e in rec["variantes"]["demo-corte"]["cena"]["elementos"] if e.get("corte"))
        el["corte"]["permitido"] = False                                              # sem autorização: vira texto normal
        with open(q, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        b = briefing(); b["receitas"] = [os.path.relpath(os.path.join(d, "receitas"), A.RAIZ).replace("\\", "/")]
        msg = erro_de(lambda: K.compilar(b, "feed-retrato", ESTILOS))
        if msg is None:
            t, r = K.compilar(b, "feed-retrato", ESTILOS)
            op = next(o for o in t["operacoes"] if o["op"] == "texto" and o["texto"] == "INTENCIONAL")
            self.assertIn("caber", op); self.assertNotIn("cortes_autorizados", r)
        else:
            self.assertIn("TEXTO_NAO_CABE", msg)                                      # acidental: recusado
        del el["corte"]["motivo"]; el["corte"]["permitido"] = True                    # sem motivo: contrato recusa
        with open(q, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        self.assertIsNotNone(erro_de(lambda: K.compilar(b, "feed-retrato", ESTILOS)))
        el["corte"]["motivo"] = "teste"; el["tipo"] = "componente"; el["componente"] = "fio"; el["caixa"] = [96, 96, 10, 10]
        for k in ("campo", "papel", "x", "alinhamento", "slots", "grupo"):
            el.pop(k, None)
        with open(q, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False)
        self.assertIn("só vale para elemento 'linhas'", erro_de(lambda: K.compilar(b, "feed-retrato", ESTILOS)) or "")


@unittest.skipUnless(os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and os.environ.get("AGILIZE_PHOTOSHOP", "1") == "1", "Photoshop desligado")
class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import apoio
        if not apoio.photoshop_disponivel():
            raise unittest.SkipTest("Photoshop indisponível")
        cls.d, cls.rel = A.pasta_teste("rec")
        b = briefing()
        cls.rev = MO.produzir_revisao(A.com_saida(b, cls.rel + "/r"), os.path.join(cls.d, "c"), "teste-p1310", ESTILOS, CARIMBO)
        cls.fin = MO.produzir_final(A.com_saida(b, cls.rel + "/f"), ESTILOS, CARIMBO)
        cls.psd = os.path.join(A.RAIZ, cls.rel, "f", "demo-p1310-feed-retrato.psd")
        cls.inv = os.path.join(A.RAIZ, cls.rel, "f", "demo-p1310-feed-retrato.inventario.json")
        cls.prep = K.preparar(b, "feed-retrato", ESTILOS)
        cls.cortes = K.compilar(b, "feed-retrato", ESTILOS)[1]["cortes_autorizados"]

    def verificar(self, alterar=None, briefing_=None, cortes=None):
        inv = A.ler(self.inv)
        if alterar:
            alterar(inv)
        p = tempfile.mktemp(suffix=".json", dir=self.d)
        with open(p, "x", encoding="utf-8") as f:
            json.dump(inv, f, ensure_ascii=False)
        b = briefing_ or briefing()
        res = K.preparar(b, "feed-retrato", ESTILOS)["res"] if briefing_ else self.prep["res"]
        return Q.verificar(self.psd, p, b, res, 1080, 1350, 96, self.cortes if cortes is None else cortes, A.RAIZ)

    def camada(self, inv, pg, conteudo):
        return next(c for c in inv["camadas"] if c["id"].startswith("p%02d-" % pg) and (c.get("texto") or {}).get("conteudo") == conteudo)

    def test_30_revisao_e_final_com_os_recursos(self):
        self.assertEqual(self.rev["pecas"][0]["qualidade_documento"]["ok"], True)
        self.assertEqual(self.fin["classificacao"], "producao_final_tecnica_concluida"); self.assertEqual(self.fin["alertas_de_qualidade"], [])
        for sub, nome in (("r", "demo-p1310-revisao-feed-retrato"), ("f", "demo-p1310-feed-retrato")):
            inv = A.ler(os.path.join(A.RAIZ, self.rel, sub, nome + ".inventario.json"))
            t = {c["id"]: c for c in inv["camadas"]}
            corte = next(c for c in inv["camadas"] if (c.get("texto") or {}).get("conteudo") == "INTENCIONAL")
            self.assertEqual((corte["tipo"], corte["mascara_de_camada"], corte["texto"]["tamanho_px"]), ("texto", True, 226), sub)   # editável, sem redução
            self.assertEqual(sorted(c["texto"]["conteudo"] for c in inv["camadas"] if "/" in (c.get("texto") or {}).get("conteudo", "")), ["02 / 03", "03 / 03"], sub)
            del t
        import psd as PSD
        r = PSD.comparar(self.psd, os.path.join(A.RAIZ, self.rel, "r", "demo-p1310-revisao-feed-retrato.psd"), 1080)
        self.assertTrue(r["pixels"]["pixels_iguais"], r["pixels"])

    def test_31_corte_nao_invade_a_vizinha(self):
        from PIL import Image
        import psd as PSD
        im = PSD.composta(self.psd).convert("RGB")
        faixa = im.crop((1080, 470, 1170, 650))                                       # página 2 ANTES da margem, na altura da palavra
        cores_ = [c for _, c in faixa.getcolors(1 << 20)]
        self.assertNotIn((245, 242, 238), cores_)                                     # nada do papel da página 1 passou
        self.assertFalse([c for c in cores_ if sum(c) > 120])                         # nem a palavra (só o preto da página 2 + grão)
        q = self.verificar(cortes=[])                                                 # o MESMO texto sem a autorização da receita
        self.assertIn(("p01-texto-03 | INTENCIONAL", "fora_da_margem_segura"), [(v["camada"], v["violacao"]) for v in q["margens"]["violacoes"]])

    def test_32_marca_positivo_e_por_identidade(self):
        q = self.verificar()
        self.assertTrue(q["ok"], q)
        self.assertEqual([p["nivel"] for p in q["presenca_marca"]["paginas"]], ["medio", "medio", "medio"])
        b = briefing(); b["marca"] = {"tokens": "testes/identidade/fixtures/marca-ficticia/identidade/gerados/tokens.json"}
        R = Q.regras_da_marca(b, K.preparar(A.briefing_a(("capa",)), "quadrado", [A.ESTILOS_FIXTURE])["res"], A.RAIZ)
        self.assertEqual((R["selo"], R["medio"], R["alto"], R["min_pct"], R["todos_os_slides"]), (40, 50, 90, 40, False))   # outra empresa, outros limites

    def test_33_marca_negativos(self):
        casos = {
            "oculta": lambda inv: self.camada(inv, 2, "AGILIZE").update(visivel=False),
            "transparente": lambda inv: self.camada(inv, 2, "AGILIZE").update(opacidade=20),
            "pequena": lambda inv: self.camada(inv, 2, "AGILIZE")["texto"].update(tamanho_px=30),
            "fora_da_area_util": lambda inv: self.camada(inv, 2, "AGILIZE")["caixa"].update(y=1300),
            "sem_contraste": lambda inv: self.camada(inv, 2, "AGILIZE")["texto"].update(cor="#0B0B0B"),   # da cor do fundo preto
            "coberta": lambda inv: self.camada(inv, 2, "AGILIZE")["caixa"].update(y=760),   # declarada onde nada aparece
            "nome_sem_conteudo": lambda inv: self.camada(inv, 2, "AGILIZE")["texto"].update(conteudo="OUTRA COISA"),
        }
        for nome, f in casos.items():
            q = self.verificar(f)
            self.assertFalse(q["presenca_marca"]["ok"], nome)
            self.assertIsNone(q["presenca_marca"]["paginas"][1]["nivel"], nome)
        # uma camada CHAMADA 'AGILIZE' que não é o texto da marca não conta
        def renomeia(inv):
            c = self.camada(inv, 2, "AGILIZE"); c["texto"]["conteudo"] = "x"
            next(x for x in inv["camadas"] if x["id"].startswith("p02-") and x["tipo"] == "forma")["nome"] = "p02-forma | AGILIZE"
        self.assertIsNone(self.verificar(renomeia)["presenca_marca"]["paginas"][1]["nivel"])

    def test_34_margens_negativos_e_classes(self):
        q = self.verificar(lambda inv: self.camada(inv, 2, "Mesmo tipo de página, fundo preto.")["caixa"].update(x=1080 + 20))
        self.assertIn("fora_da_margem_segura", [v["violacao"] for v in q["margens"]["violacoes"]])
        q = self.verificar(lambda inv: self.camada(inv, 3, "AGILIZE")["caixa"].update(x=2160 + 1000))
        self.assertIn(("logotipo", "fora_da_margem_segura"), [(v["classe"], v["violacao"]) for v in q["margens"]["violacoes"]])
        q = self.verificar()
        classes = {e["classe"] for e in q["margens"]["excecoes_autorizadas"]} | {"ok"}
        self.assertIn("texto", classes)                                               # o corte é exceção de TEXTO, registrada


if __name__ == "__main__":
    unittest.main(verbosity=1)
