"""P1.3.7 · montagem por slide, dependências, cache e reconstrução incremental.

  Sintetico (sem Photoshop): equivalência das operações por slide × montagem completa; chave determinística; quais
             slides mudam com cada tipo de alteração; cache (selo, corrompido, incompleto, isolamento, nunca apaga);
             prévias reaproveitáveis; validação da recomposição; trava das chamadas diretas; ES3 compila no JScript.
  Real (Photoshop, em sequência, trabalhos pequenos da marca fictícia): slide único; incremental × completa (pixels
             exatos + regressão + inventário/editabilidade); sem alteração = tudo reutilizado; frase alterada = só o
             slide dela; interrupção no meio de uma reconstrução; documentos do usuário; slide aberto pelo usuário.
A R5 (cópia de teste) é demonstrada à parte (testes\\incremental\\demonstrar_r5.py), por ser longa."""
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoio_incremental as A  # noqa: E402
from compositor import compilar as K, incremental as INC, dependencias as DEP, cache as CA  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402
from nucleo import jsonc  # noqa: E402

ASSINATURAS_ANTES = {   # compilar() ANTES da refatoração da P1.3.7 (preparar/compilar_slide): tem de dar o mesmo
    "r5/feed-retrato": "9c88824db4227746633ea3cd3beff464aa1b2278a898694c01a96a448c77b945",
    "a/quadrado": "c2b7f565d7dd22163ff5add10965e52512a3cc7c5d0269088203f8648b97a07c",
    "b/quadrado": "dce8a1d94e9a05b1c1328cc5133df73e253a85f9dcd8c21b25257a72d612259f",
    "b/paisagem": "faceaab58639fef06ff8847f2be55059915a0e597e7ec5ea9c7f0ed8bc0783a8",
}
CARIMBO = "20261126-150000"


def chaves(b, formato, estilos=None, projeto="teste", reordenar=None):
    prep = K.preparar(b, formato, estilos)
    out = []
    for i in range(len(prep["paginas"])):
        t, rel = K.compilar_slide(prep, i)
        INC._garantir_texturas(rel)
        out.append(DEP.manifesto(prep, i, t, rel, INC.isolamento(prep, formato, projeto)))
    return out


class Sintetico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r5 = A.briefing_r5()
        cls.a = A.briefing_a(("capa", "problema", "conteudo", "metodo", "cta"))
        cls.est = [A.ESTILOS_FIXTURE]

    # ---------------------------------------------------------------- refatoração e equivalência
    def test_01_compilar_igual_ao_de_antes(self):
        os.chdir(A.RAIZ)                                  # as assinaturas foram tiradas com a pasta de estilos RELATIVA
        rel_est = ["testes/composicao/fixtures/estilos"]
        # os briefings a/b usam o PNG que a suíte de composição gera; sem ele a assinatura seria outra (protagonista omitido)
        self.assertTrue(os.path.isfile(os.path.join(A.RAIZ, "testes", "composicao", "resultados", "ativos", "protagonista.png")),
                        "rode testes\\composicao\\test_composicao.py antes (ele gera o protagonista dos briefings de teste)")
        b = A.ler(os.path.join(A.FIXTURES, "briefings", "briefing-b.json"))
        for nome, br, est in (("r5", self.r5, None), ("a", A.ler(os.path.join(A.FIXTURES, "briefings", "briefing-a.json")), rel_est), ("b", b, rel_est)):
            for f in br["formatos"]:
                t, r = K.compilar(br, f, est)
                self.assertEqual(DEP.sha_json([t, r]), ASSINATURAS_ANTES[nome + "/" + f], nome + "/" + f)

    def test_02_slide_sozinho_tem_as_operacoes_da_montagem_completa(self):
        """o slide montado sozinho (posição canônica, com folga) = a página da montagem completa deslocada e renomeada."""
        for br, f, est in ((self.r5, "feed-retrato", None), (self.a, "quadrado", self.est)):
            t, _ = K.compilar(br, f, est)
            prep = K.preparar(br, f, est)
            W = prep["fmt"]["largura"]
            for i in range(len(br["paginas"])):
                ts, rel = K.compilar_slide(prep, i)
                dx = i * W - rel["origem_x"]
                self.assertEqual(jsonc.serializar(A.canonico_para_posicao(ts["operacoes"], i + 1, dx)), jsonc.serializar(A.paginas_ops(t, i + 1)),
                                 "%s página %d" % (br["id"], i + 1))
                self.assertEqual(rel["contexto"], [1 if i > 0 else 0, 1 if i < len(br["paginas"]) - 1 else 0])
                self.assertEqual(ts["documento"]["largura"], W * (1 + sum(rel["contexto"])))

    def test_03_chave_deterministica_e_independente_da_ordem_das_chaves(self):
        m1 = chaves(self.r5, "feed-retrato")
        b2 = json.loads(json.dumps(self.r5, sort_keys=True))
        b2 = {k: b2[k] for k in reversed(list(b2))}
        m2 = chaves(b2, "feed-retrato")
        self.assertEqual([m["chave"] for m in m1], [m["chave"] for m in m2])
        self.assertEqual(len({m["chave"] for m in m1}), 5)
        for m in m1:
            self.assertTrue(re.match(r"^[0-9a-f]{64}$", m["chave"]))
            self.assertEqual(sorted(m["dependencias"]), ["componentes", "conteudo", "contratos", "estilo", "fontes", "formato", "identidade", "imagens",
                                                         "motor", "operacoes", "receita", "texturas"])
            for f, info in m["dependencias"]["fontes"].items():
                self.assertIsNotNone(info["sha256"], f)                   # as fontes da R5 estão instaladas: o arquivo entra na chave

    def _mudou(self, antes, depois):
        return [i + 1 for i, (x, y) in enumerate(zip(antes, depois)) if x["chave"] != y["chave"]]

    def test_04_frase_muda_so_o_slide_dela(self):
        base = chaves(self.r5, "feed-retrato")
        b = copy.deepcopy(self.r5)
        b["paginas"][2]["subtitulo"] = b["paginas"][2]["subtitulo"] + "!" if "subtitulo" in b["paginas"][2] else "x"
        m = chaves(b, "feed-retrato")
        self.assertEqual(self._mudou(base, m), [3])
        self.assertEqual(DEP.diferencas(base[2], m[2]), ["conteudo", "operacoes"])

    def test_05_imagem_substituida_muda_so_quem_usa(self):
        d, rel = A.pasta_teste("img")
        shutil.copytree(os.path.join(A.R5, "ativos"), os.path.join(d, "ativos"))
        b = copy.deepcopy(self.r5)
        for pg in b["paginas"]:
            if pg.get("imagem"):
                pg["imagem"] = rel + "/ativos/" + os.path.basename(pg["imagem"])
        base = chaves(b, "feed-retrato")
        alvo = os.path.join(d, "ativos", os.path.basename(self.r5["paginas"][1]["imagem"]))
        from PIL import Image
        im = Image.open(alvo); im.load(); px = im.getpixel((0, 0))
        im.putpixel((0, 0), tuple((v + 1) % 256 for v in px[:3]) + tuple(px[3:]))
        os.replace(alvo, alvo + ".antes")                                # a imagem anterior fica guardada, não apagada
        im.save(alvo)
        m = chaves(b, "feed-retrato")
        usam = [i + 1 for i, pg in enumerate(b["paginas"]) if pg.get("imagem") == b["paginas"][1]["imagem"]]
        self.assertEqual(self._mudou(base, m), usam)
        self.assertEqual(DEP.diferencas(base[1], m[1]), ["imagens"])     # mesmas operações, outro arquivo

    def test_06_componente_compartilhado_muda_so_quem_usa(self):
        d, rel = A.pasta_teste("comp")
        shutil.copytree(os.path.join(A.RAIZ, "sistema", "estilos", "agilize-campanha-cobre"), os.path.join(d, "agilize-campanha-cobre"))
        base = chaves(self.r5, "feed-retrato", [d])
        usos = {}
        for i, m in enumerate(base):
            for c in m["dependencias"]["componentes"]:
                usos.setdefault(c, set()).add(i + 1)
        parcial = sorted(c for c, s in usos.items() if 0 < len(s) < 5)
        self.assertTrue(parcial)
        nome = parcial[0]
        p = os.path.join(d, "agilize-campanha-cobre", "estilo.json")
        e = A.ler(p)
        camada = next(c for c in e["componentes"][nome]["camadas"] if "opacidade" in c or c.get("camada") in ("forma", "luz"))
        camada["opacidade"] = 37 if camada.get("opacidade") != 37 else 38
        os.replace(p, p + ".antes")
        A.gravar(p, e)
        m = chaves(self.r5, "feed-retrato", [d])
        mud = self._mudou(base, m)
        self.assertTrue(mud and set(mud) <= usos[nome], (nome, mud, usos[nome]))
        for i in mud:
            self.assertIn("componentes", DEP.diferencas(base[i - 1], m[i - 1]))

    def test_07_regra_global_da_marca_refaz_todos(self):
        d, rel = A.pasta_teste("marca")
        tok = A.ler(os.path.join(A.RAIZ, self.a["marca"]["tokens"]))
        tok["tokens"]["contraste-apoio-min"]["valor"] = tok["tokens"]["contraste-apoio-min"]["valor"]   # mesmo valor…
        tok["_teste"] = "cópia de teste da identidade (regra global alterada)"                         # …mas o arquivo muda
        A.gravar(os.path.join(d, "tokens.json"), tok)
        b = copy.deepcopy(self.a); b["marca"]["tokens"] = rel + "/tokens.json"
        base = chaves(self.a, "quadrado", self.est); m = chaves(b, "quadrado", self.est)
        self.assertEqual(self._mudou(base, m), [1, 2, 3, 4, 5])          # conservador: identidade inteira na chave
        self.assertIn("identidade", DEP.diferencas(base[0], m[0]))

    def test_08_estilo_por_tipo_muda_so_aquele_tipo(self):
        d, _ = A.pasta_teste("estilo")
        shutil.copytree(os.path.join(A.ESTILOS_FIXTURE, "noturno-teste"), os.path.join(d, "noturno-teste"))
        p = os.path.join(d, "noturno-teste", "estilo.json"); e = A.ler(p)
        e.setdefault("por_tipo", {}).setdefault("cta", {})["cta"] = dict(e["cta"], altura_px=e["cta"]["altura_px"] + 4)
        os.replace(p, p + ".antes"); A.gravar(p, e)
        base = chaves(self.a, "quadrado", self.est); m = chaves(self.a, "quadrado", [d] + self.est)
        self.assertEqual(self._mudou(base, m), [5])
        self.assertIn("estilo", DEP.diferencas(base[4], m[4]))

    def test_09_reordenacao_inclusao_e_remocao(self):
        base = chaves(self.a, "quadrado", self.est)
        b = copy.deepcopy(self.a); b["paginas"][1], b["paginas"][2] = b["paginas"][2], b["paginas"][1]   # troca dois slides do meio
        m = chaves(b, "quadrado", self.est)
        self.assertEqual([x["chave"] for x in m], [base[0]["chave"], base[2]["chave"], base[1]["chave"], base[3]["chave"], base[4]["chave"]])
        b = copy.deepcopy(self.a); del b["paginas"][2]                    # remove um do meio: os outros continuam iguais
        m = chaves(b, "quadrado", self.est)
        self.assertEqual([x["chave"] for x in m], [base[0]["chave"], base[1]["chave"], base[3]["chave"], base[4]["chave"]])
        b = copy.deepcopy(self.a); b["paginas"].insert(5, copy.deepcopy(b["paginas"][2]))   # inclui no fim: o antigo último ganha vizinha
        m = chaves(b, "quadrado", self.est)
        self.assertEqual([x["chave"] for x in m[:4]], [base[i]["chave"] for i in range(4)])
        self.assertNotEqual(m[4]["chave"], base[4]["chave"])
        self.assertEqual(DEP.diferencas(base[4], m[4]), ["formato"])   # só o contexto da tela (folga à direita): operações iguais

    def test_10_isolamento_entre_marcas_projetos_e_formatos(self):
        ma = chaves(self.a, "quadrado", self.est, projeto="p1")
        mb = chaves(self.a, "quadrado", self.est, projeto="p2")
        self.assertTrue(all(x["chave"] != y["chave"] for x, y in zip(ma, mb)))
        self.assertEqual(ma[0]["isolamento"]["marca"], "ficticia-teste")
        mr = chaves(self.r5, "feed-retrato")
        self.assertEqual(mr[0]["isolamento"]["marca"], "agilize")
        # entrada de outra marca colocada no lugar de uma desta: o selo não confere
        d, _ = A.pasta_teste("isol")
        fake = A.executor_falso()
        r = INC.montar_slides(self.a, "quadrado", d, [1], "p1", self.est, carimbo=CARIMBO, executar=fake)
        ent = os.path.join(A.RAIZ, r[0]["pasta"])
        outra = dict(ma[0], isolamento=dict(ma[0]["isolamento"], marca="agilize"))
        ok, motivo, _ = CA.conferir(ent, outra, r[0]["largura"], r[0]["altura"])
        self.assertEqual((ok, motivo), (False, "isolamento_violado"))

    # ---------------------------------------------------------------- cache
    def test_11_sem_alteracao_tudo_reutilizado(self):
        d, _ = A.pasta_teste("cache")
        cont = []
        r1 = INC.montar_slides(self.a, "quadrado", d, None, "p", self.est, carimbo=CARIMBO, executar=A.executor_falso(contador=cont))
        self.assertEqual([x["decisao"] for x in r1], ["reconstruido"] * 5)
        r2 = INC.montar_slides(self.a, "quadrado", d, None, "p", self.est, carimbo=CARIMBO, executar=A.executor_falso(contador=cont))
        self.assertEqual([x["decisao"] for x in r2], ["reutilizado"] * 5)
        self.assertEqual(len(cont), 5)                                    # nenhuma montagem na segunda vez
        r3 = INC.montar_slides(self.a, "quadrado", d, [2, 4], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso(contador=cont))
        self.assertEqual([(x["pagina"], x["decisao"]) for x in r3], [(2, "reutilizado"), (4, "reutilizado")])

    def test_12_cache_corrompido_e_invalidado_sem_apagar(self):
        d, _ = A.pasta_teste("corromp")
        fake = A.executor_falso()
        r1 = INC.montar_slides(self.a, "quadrado", d, [1, 2], "p", self.est, carimbo=CARIMBO, executar=fake)
        psd = os.path.join(A.RAIZ, r1[0]["pasta"], "slide.psd")
        with open(psd, "r+b") as f:
            f.seek(30); f.write(b"\xff")
        os.remove(os.path.join(A.RAIZ, r1[1]["pasta"], "selo.json"))     # slide 2: como uma montagem interrompida antes do selo
        r2 = INC.montar_slides(self.a, "quadrado", d, [1, 2], "p", self.est, carimbo=CARIMBO, executar=fake)
        self.assertEqual([(x["decisao"], x["invalidada"]["motivo"]) for x in r2],
                         [("reconstruido", "arquivo_alterado:slide.psd"), ("reconstruido", "incompleta_sem_selo")])
        guardadas = glob.glob(os.path.join(d, "_invalidas", "*", "slide.psd"))
        self.assertEqual(len(guardadas), 2)                               # movidas, não apagadas
        for g in guardadas:
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(g), "invalidada.json")))

    def test_13_nunca_reutiliza_resultado_incompleto(self):
        d, _ = A.pasta_teste("falha")
        r = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso("falha"))
        self.assertEqual(r[0]["decisao"], "falhou")
        self.assertFalse(os.path.exists(os.path.join(A.RAIZ, r[0]["pasta"], "selo.json")))
        r2 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso())
        self.assertEqual((r2[0]["decisao"], r2[0]["invalidada"]["motivo"]), ("reconstruido", "incompleta_sem_selo"))

    def test_14_dependencia_ausente(self):
        b = copy.deepcopy(self.a)
        self.assertTrue(os.path.isfile(os.path.join(A.RAIZ, self.a["paginas"][0]["imagem"])))
        b["paginas"][0]["imagem"] = "testes/composicao/fixtures/nao-existe.png"
        m0 = chaves(self.a, "quadrado", self.est)
        m = chaves(b, "quadrado", self.est)                               # o estilo diz 'omitir': o protagonista sai, a chave muda
        self.assertNotEqual(m0[0]["chave"], m[0]["chave"]); self.assertEqual(m[0]["dependencias"]["imagens"], {})
        d, _ = A.pasta_teste("depaus")
        r = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso())
        os.remove(os.path.join(A.RAIZ, r[0]["pasta"], "dependencias.json"))
        r2 = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso())
        self.assertEqual(r2[0]["invalidada"]["motivo"], "dependencias_ausentes")
        r5 = copy.deepcopy(self.r5); r5["paginas"][1]["imagem"] = "projetos/agilize/carrosseis/2026-11-20-seguidores-x-clientes/ativos/nao-existe.png"
        prep = K.preparar(r5, "feed-retrato")
        with self.assertRaises(NucleoErro) as cm:                         # o estilo da R5 exige o protagonista: o slide nem é gerado
            K.compilar_slide(prep, 1)
        self.assertIn("ausente", json.dumps(cm.exception.como_dict(), ensure_ascii=False))
        with self.assertRaises(NucleoErro):
            K.compilar(r5, "feed-retrato")

    def test_15_reconstrucao_completa_forcada_guarda_as_antigas(self):
        d, _ = A.pasta_teste("forcada")
        fake = A.executor_falso()
        INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, carimbo=CARIMBO, executar=fake)
        r = INC.montar_slides(self.a, "quadrado", d, [1], "p", self.est, reutilizar=False, carimbo=CARIMBO, executar=fake)
        self.assertEqual((r[0]["decisao"], r[0]["invalidada"]["motivo"]), ("reconstruido", "reconstrucao_forcada"))
        self.assertEqual(len(glob.glob(os.path.join(d, "_invalidas", "*", "selo.json"))), 1)

    def test_16_entrega_incremental_e_previas_reaproveitadas(self):
        d, rel = A.pasta_teste("entrega")
        cache = os.path.join(d, "c")
        b1 = A.com_saida(self.a, rel + "/e1")
        e1 = INC.produzir_incremental(b1, cache, "p", self.est, CARIMBO, executar=A.executor_falso())
        self.assertEqual(e1["classificacao"], "saida_tecnica_concluida"); self.assertFalse(e1["aprovada_para_publicacao"])
        inc1 = A.ler(os.path.join(A.RAIZ, e1["pecas"][0]["incremental"]))
        self.assertEqual(inc1["recomposicao"]["previas_geradas"], [1, 2, 3, 4, 5])
        b2 = A.com_saida(self.a, rel + "/e2"); b2["paginas"][4]["titulo"] = b2["paginas"][4]["titulo"] + "!"
        e2 = INC.produzir_incremental(b2, cache, "p", self.est, CARIMBO, anterior=e1["pecas"][0]["incremental"], executar=A.executor_falso())
        inc2 = A.ler(os.path.join(A.RAIZ, e2["pecas"][0]["incremental"]))
        self.assertEqual((inc2["reutilizados"], inc2["reconstruidos"]), ([1, 2, 3, 4], [5]))
        self.assertEqual(inc2["recomposicao"]["previas_geradas"], [4, 5])     # a vizinha do slide alterado também
        self.assertEqual(sorted(inc2["recomposicao"]["previas_copiadas"]), ["briefing-a-quadrado.pagina-%02d.jpg" % p for p in (1, 2, 3)])
        self.assertEqual(inc2["aprovacao_visual"], "pendente"); self.assertEqual(inc2["publicacao"], "bloqueada")
        with self.assertRaises(NucleoErro):                               # registro anterior de outro projeto: recusado
            INC._anterior(e1["pecas"][0]["incremental"], "quadrado", {"marca": "ficticia", "projeto": "outro", "formato": "quadrado"})

    def test_17_recomposicao_validada_antes_do_photoshop(self):
        sys.path.insert(0, os.path.join(A.ADP, "python"))
        from adaptador_photoshop import recompor as RC
        d, rel = A.pasta_teste("recval")
        r = INC.montar_slides(self.a, "quadrado", os.path.join(d, "c"), [1, 2], "p", self.est, carimbo=CARIMBO, executar=A.executor_falso())
        def rec(**k):
            s = [{"pagina": x["pagina"], "arquivo": x["pasta"] + "/slide.psd", "sha256": x["psd_sha256"], "largura": x["largura"], "altura": x["altura"],
                  "origem_x": x["origem_x"], "deslocamento_x": (x["pagina"] - 1) * 1200 - x["origem_x"], "id_de": "p01", "id_para": "p%02d" % x["pagina"],
                  "nome_de": "Slide 01", "nome_para": "Slide %02d" % x["pagina"]} for x in r]
            t = {"esquema": RC.ESQUEMA, "id": "rec", "saida": {"pasta": rel, "nome": "rec"}, "documento": {"largura": 2400, "altura": 1200, "resolucao": 72, "paginas": 2}, "slides": s}
            for kk, v in k.items():
                v(t)
            return t
        res, _ = RC.validar(rec(), CARIMBO)
        self.assertEqual(res["esquema"], RC.ESQUEMA_RESOLVIDO)
        casos = {"sha": lambda t: t["slides"][0].update(sha256="0" * 64), "desloc": lambda t: t["slides"][1].update(deslocamento_x=5),
                 "ordem": lambda t: t["slides"].reverse(), "fora": lambda t: t["slides"][0].update(arquivo="../x.psd"),
                 "campo": lambda t: t.update(codigo="app.quit()"), "abs": lambda t: t["saida"].update(pasta="C:/Windows")}
        for nome, f in casos.items():
            with self.assertRaises(NucleoErro, msg=nome):
                RC.validar(rec(x=f), CARIMBO)
        open(os.path.join(d, "rec.psd"), "x").close()
        with self.assertRaises(NucleoErro) as cm:
            RC.validar(rec(), CARIMBO)
        self.assertEqual(cm.exception.contexto.get("motivo"), "sobrescrita")

    def test_18_trava_das_chamadas_diretas(self):
        from executor import exclusao, executor as EX, trava as TR
        with exclusao.exclusiva("teste_p137") as s:
            info = json.load(open(TR.caminho_trava(EX.dir_travas(), "photoshop"), encoding="utf-8"))
            self.assertEqual(info["execucao"], s.id)
            with exclusao.exclusiva("reentrante") as s2:                 # reentrante no mesmo processo
                self.assertIs(s, s2)
            # outro processo tenta a trava sem esperar: recusado como ocupado
            cod = ("import sys; sys.path.insert(0, r'%s'); from executor import exclusao\n"
                   "try:\n    cm = exclusao.exclusiva('outro', espera_s=0); cm.__enter__(); print('obteve')\nexcept Exception as e:\n    print('recusado', getattr(e, 'codigo', e))") % os.path.join(A.RAIZ, "sistema", "executar", "python")
            r = subprocess.run([sys.executable, "-c", cod], capture_output=True, text=True, timeout=120)
            self.assertIn("recusado", r.stdout, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(TR.caminho_trava(EX.dir_travas(), "photoshop")))
        reg = A.ler(os.path.join(EX.pasta_execucoes(), s.id, "registro.json"))
        self.assertEqual((reg["tipo"], reg["estado"], reg["aprovacao_visual"], reg["publicacao"]), ("sessao_exclusiva", "concluido_tecnicamente", "pendente", "bloqueada"))

    def test_19_sessao_morta_e_recuperada(self):
        from executor import executor as EX, trava as TR, exclusao
        cod = ("import sys, os; sys.path.insert(0, r'%s'); from executor import exclusao\n"
               "cm = exclusao.exclusiva('morre'); s = cm.__enter__(); print(s.id, flush=True); os._exit(0)") % os.path.join(A.RAIZ, "sistema", "executar", "python")
        r = subprocess.run([sys.executable, "-c", cod], capture_output=True, text=True, timeout=120)
        morta = r.stdout.strip().split()[-1]
        self.assertTrue(os.path.exists(TR.caminho_trava(EX.dir_travas(), "photoshop")))
        with exclusao.exclusiva("recupera", espera_s=30) as s:
            self.assertIn(morta, [x["execucao"] for x in s.recuperadas])
        self.assertEqual(A.ler(os.path.join(EX.pasta_execucoes(), morta, "registro.json"))["estado"], "interrompido")

    def test_21_caminho_longo_recusado_antes_de_gravar(self):
        """REGRAS-OPERACIONAIS 8: o comprimento é conferido ANTES de qualquer escrita (o Windows limita a 260)."""
        iso = {"marca": "agilize", "projeto": "p", "formato": "feed-retrato"}
        longa = os.path.join(A.RESULTADOS, "x" * 200)
        with self.assertRaises(NucleoErro) as cm:
            CA.pasta_entrada(longa, iso, "a" * 64)
        self.assertEqual(cm.exception.contexto.get("motivo"), "caminho_longo")
        self.assertFalse(os.path.exists(longa))                          # nada foi criado
        self.assertTrue(CA.pasta_entrada(os.path.join(A.RESULTADOS, "c"), iso, "a" * 64).endswith("a" * 16))

    def test_22_trava_nao_ressuscita_depois_de_liberada(self):
        """achado da P1.3.7: o pulso (outra linha de execução) regravava a trava logo depois da liberação."""
        from executor import trava as TR, configuracao as CF
        cfg = CF.carregar()
        d = tempfile.mkdtemp(prefix="tr_", dir=A.RESULTADOS)
        for i in range(300):
            t = TR.obter(d, "teste", "20261126-150000-%08x" % i, cfg, lambda x: None, lambda x, y: None)
            parar = threading.Event()

            def pulsar_sem_parar():
                while not parar.is_set():
                    t.pulsar()
            th = threading.Thread(target=pulsar_sem_parar, daemon=True)
            th.start()
            time.sleep(0.001 * (i % 5))
            self.assertTrue(t.liberar())
            parar.set(); th.join(5)
            self.assertFalse(os.path.exists(TR.caminho_trava(d, "teste")), "trava regravada depois de liberada (volta %d)" % i)
            self.assertFalse(t.pulsar())                                  # liberada: nunca mais grava

    def test_20_es3_novo_compila_no_jscript(self):
        exe = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "cscript.exe")
        jsx = os.path.join(A.ADP, "jsx")
        d = tempfile.mkdtemp(prefix="es3_", dir=A.RESULTADOS)
        for n in ("ps-recompor.jsx", "ps-executar.jsx", "ps-saida.jsx", "ps-validar.jsx"):
            txt = open(os.path.join(jsx, n), encoding="ascii").read()     # ES3 só ASCII
            with open(os.path.join(d, "t.js"), "w", encoding="ascii") as f:
                f.write("function __so_compila() {\n" + txt + "\n}\nWScript.Echo('ok');\n")
            r = subprocess.run([exe, "//nologo", os.path.join(d, "t.js")], capture_output=True, timeout=60)
            self.assertEqual(r.stdout.decode("cp850", "replace").strip(), "ok", n + ": " + r.stdout.decode("cp850", "replace") + r.stderr.decode("cp850", "replace"))
        self.assertIn("ps-recompor.jsx", open(os.path.join(jsx, "ordem.txt"), encoding="utf-8").read())


@unittest.skipUnless(os.environ.get("AGILIZE_PHOTOSHOP", "1") == "1" and os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1", "Photoshop desligado")
class Real(unittest.TestCase):
    """trabalhos pequenos da marca fictícia (3 slides 1200×1200), em sequência, todos pelo executor."""
    @classmethod
    def setUpClass(cls):
        import apoio
        from executor import exclusao
        with exclusao.exclusiva("teste_incremental_disponivel"):
            pass
        if not apoio.photoshop_disponivel():
            raise unittest.SkipTest("Photoshop indisponível")
        cls.est = [A.ESTILOS_FIXTURE]
        cls.d, cls.rel = A.pasta_teste("real")
        cls.cache = os.path.join(cls.d, "cache")
        cls.b = A.briefing_a(("capa", "problema", "cta"))
        cls.t = {}
        t = time.perf_counter()
        from compositor import produzir as PR
        cls.e_completa = PR.produzir(A.com_saida(cls.b, cls.rel + "/completa"), cls.est, CARIMBO)
        cls.t["completa"] = time.perf_counter() - t
        t = time.perf_counter()
        cls.e1 = INC.produzir_incremental(A.com_saida(cls.b, cls.rel + "/inc1"), cls.cache, "teste-real", cls.est, CARIMBO)
        cls.t["inc1"] = time.perf_counter() - t
        t = time.perf_counter()
        cls.e2 = INC.produzir_incremental(A.com_saida(cls.b, cls.rel + "/inc2"), cls.cache, "teste-real", cls.est, CARIMBO, anterior=cls.e1["pecas"][0]["incremental"])
        cls.t["inc2"] = time.perf_counter() - t
        cls.b3 = copy.deepcopy(cls.b); cls.b3["paginas"][1]["titulo"] = cls.b3["paginas"][1]["titulo"] + "?"
        t = time.perf_counter()
        cls.e3 = INC.produzir_incremental(A.com_saida(cls.b3, cls.rel + "/inc3"), cls.cache, "teste-real", cls.est, CARIMBO, anterior=cls.e2["pecas"][0]["incremental"])
        cls.t["inc3"] = time.perf_counter() - t
        t = time.perf_counter()
        cls.e_completa3 = PR.produzir(A.com_saida(cls.b3, cls.rel + "/completa3"), cls.est, CARIMBO)
        cls.t["completa3"] = time.perf_counter() - t
        with open(os.path.join(cls.d, "tempos.json"), "x", encoding="utf-8") as f:
            json.dump(cls.t, f, indent=1)

    def _psd(self, e):
        return os.path.join(A.RAIZ, e["pecas"][0]["incremental"]).replace(".incremental.json", ".psd") if "incremental" in e["pecas"][0] else \
            os.path.join(A.RAIZ, self.rel, "completa", next(k for k in e["pecas"][0]["arquivos_finais"] if k.endswith(".psd")))

    def _inc(self, e):
        return A.ler(os.path.join(A.RAIZ, e["pecas"][0]["incremental"]))

    def test_30_entregas_concluidas_e_nao_aprovadas(self):
        for e in (self.e_completa, self.e1, self.e2, self.e3, self.e_completa3):
            self.assertEqual(e["classificacao"], "saida_tecnica_concluida", json.dumps(e["pecas"], ensure_ascii=False)[:1500])
            self.assertFalse(e["aprovada_para_publicacao"])

    def test_31_decisoes(self):
        self.assertEqual((self._inc(self.e1)["reconstruidos"], self._inc(self.e1)["reutilizados"]), ([1, 2, 3], []))
        self.assertEqual((self._inc(self.e2)["reconstruidos"], self._inc(self.e2)["reutilizados"]), ([], [1, 2, 3]))
        self.assertEqual(self._inc(self.e2)["recomposicao"]["previas_geradas"], [])
        self.assertEqual((self._inc(self.e3)["reconstruidos"], self._inc(self.e3)["reutilizados"]), ([2], [1, 3]))
        self.assertEqual(self._inc(self.e3)["recomposicao"]["previas_geradas"], [1, 2, 3])

    def _comparar(self, e_ref, e_cand, nome):
        ref = os.path.join(self.d, "ref-" + nome); cand = os.path.join(self.d, "cand-" + nome)
        A.extrair(self._psd(e_ref) if "incremental" in e_ref["pecas"][0] else os.path.join(A.RAIZ, e_ref["_pasta"], next(k for k in e_ref["pecas"][0]["arquivos_finais"] if k.endswith(".psd"))), ref, 1200)
        A.extrair(self._psd(e_cand), cand, 1200)
        px = A.comparar_pixels(ref, cand)
        rg = A.regressao(os.path.relpath(ref, A.RAIZ), os.path.relpath(cand, A.RAIZ), "p137_" + nome, os.path.join(self.d, "regressao-" + nome))
        return px, rg

    def test_32_incremental_igual_a_completa(self):
        for e_ref, pasta, e_cand, nome in ((self.e_completa, "completa", self.e1, "frio"), (self.e_completa, "completa", self.e2, "reutilizado"),
                                           (self.e_completa3, "completa3", self.e3, "frase")):
            e_ref = dict(e_ref, _pasta=self.rel + "/" + pasta)
            px, rg = self._comparar(e_ref, e_cand, nome)
            self.assertTrue(all(v["igual"] for v in px.values()), (nome, px))
            self.assertEqual((rg["veredito"], rg["total_regressoes"]), ("APROVADO", 0), nome)

    def test_33_editabilidade_igual_a_completa(self):
        ref = A.inventario_resumo(A.ler(os.path.join(A.RAIZ, self.rel, "completa", "briefing-a-quadrado.inventario.json")))
        cand = A.inventario_resumo(A.ler(os.path.join(A.RAIZ, self.rel, "inc1", "briefing-a-quadrado.inventario.json")))
        self.assertEqual(sorted(ref), sorted(cand))
        self.assertEqual(A.ordem_camadas(A.ler(os.path.join(A.RAIZ, self.rel, "completa", "briefing-a-quadrado.inventario.json"))),
                         A.ordem_camadas(A.ler(os.path.join(A.RAIZ, self.rel, "inc1", "briefing-a-quadrado.inventario.json"))))   # mesma organização do painel
        for k in ref:
            self.assertEqual(ref[k], cand[k], k)
        tipos = {v["tipo"] for v in cand.values()}
        self.assertIn("texto", tipos); self.assertIn("objeto_inteligente", tipos); self.assertIn("grupo", tipos)
        self.assertNotEqual(set(tipos), {"pixels"})

    def test_34_interrupcao_durante_reconstrucao(self):
        from executor import executor as EX
        b = copy.deepcopy(self.b); b["paginas"][0]["subtitulo"] = b["paginas"][0]["subtitulo"] + "."   # alteração pequena, que cabe
        antes = set(os.listdir(EX.pasta_execucoes()))
        parar = threading.Event()

        def cancelar():
            while not parar.is_set():
                for n in set(os.listdir(EX.pasta_execucoes())) - antes:
                    p = os.path.join(EX.pasta_execucoes(), n, "pulso.txt")
                    if os.path.exists(p) and "operacao" in open(p, encoding="utf-8").read():
                        EX.pedir_cancelamento(n); return
                time.sleep(0.2)
        th = threading.Thread(target=cancelar, daemon=True); th.start()
        e = INC.produzir_incremental(A.com_saida(b, self.rel + "/int1"), self.cache, "teste-real", self.est, CARIMBO)
        parar.set()
        self.assertEqual(e["classificacao"], "incompleta")
        self.assertEqual(e["pecas"][0]["erro"], "ERRO_EXTERNO")
        e2 = INC.produzir_incremental(A.com_saida(b, self.rel + "/int2"), self.cache, "teste-real", self.est, CARIMBO)
        self.assertEqual(e2["classificacao"], "saida_tecnica_concluida")
        inc = self._inc(e2)
        s1 = next(s for s in inc["slides"] if s["pagina"] == 1)
        self.assertEqual((s1["decisao"], s1["invalidada"]["motivo"]), ("reconstruido", "incompleta_sem_selo"))
        self.assertEqual(inc["reutilizados"], [2, 3])

    def test_35_documentos_do_usuario_e_slide_aberto(self):
        import apoio
        from executor import exclusao
        usuario = "AGILIZE_TESTE_USUARIO_P137"
        slide = os.path.join(A.RAIZ, self._inc(self.e1)["slides"][0]["pasta"], "slide.psd").replace("\\", "/")
        with exclusao.exclusiva("teste_abrir_documentos"):
            apoio.rodar_jsx_de_teste("documento_usuario.jsx", "criar", usuario)
            A.abrir_no_photoshop(slide)                                    # o usuário abriu o PSD do slide 1
        try:
            e = INC.produzir_incremental(A.com_saida(self.b, self.rel + "/aberto"), self.cache, "teste-real", self.est, CARIMBO)
            self.assertEqual(e["classificacao"], "incompleta")
            reg = A.ler(os.path.join(A.RAIZ, ".execucoes", e["pecas"][0]["detalhe"]["contexto"]["execucao"], "registro.json"))
            self.assertEqual((reg["estado"], reg["motivo_falha"]), ("falhou", "slide_aberto"))
            with exclusao.exclusiva("teste_conferir_documentos"):
                docs = A.documentos_abertos()
            self.assertIn(usuario, docs); self.assertIn("slide.psd", docs)   # nada do usuário foi fechado
        finally:
            with exclusao.exclusiva("teste_fechar_documentos"):
                A.fechar_no_photoshop(slide)
                apoio.rodar_jsx_de_teste("documento_usuario.jsx", "fechar", usuario)
        e = INC.produzir_incremental(A.com_saida(self.b, self.rel + "/fechado"), self.cache, "teste-real", self.est, CARIMBO)
        self.assertEqual(e["classificacao"], "saida_tecnica_concluida")
        self.assertEqual(self._inc(e)["reutilizados"], [1, 2, 3])


if __name__ == "__main__":
    unittest.main(verbosity=1)
