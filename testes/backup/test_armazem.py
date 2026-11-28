"""P-047 · testes do PROTÓTIPO isolado do armazém deduplicado. Tudo acontece em pastas temporárias; os backups reais
(Backups\\AGILIZE) nunca são lidos nem escritos aqui."""
import hashlib, json, os, shutil, stat, sys, tempfile, unittest

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sistema", "backup")))
import armazem as AR  # noqa: E402


def _rm(p):
    def libera(f, caminho, _):
        os.chmod(caminho, stat.S_IWRITE); f(caminho)
    shutil.rmtree(p, onerror=libera)


def escrever(p, dados):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        os.chmod(p, stat.S_IWRITE)
    with open(p, "wb") as f:
        f.write(dados)


def arvore_sha(pasta):
    out = {}
    for r, _, fs in os.walk(pasta):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, pasta).replace("\\", "/")] = AR.sha_arquivo(p)
    return out


class Prototipo(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="arm_")
        self.trab = os.path.join(self.t, "trabalho")            # "pasta de trabalho" simulada (nunca os dados reais)
        self.psd = os.urandom(3 * 1024 * 1024)                  # PSD grande que se repete entre backups
        escrever(os.path.join(self.trab, "projetos", "r5", "r5.psd"), self.psd)
        escrever(os.path.join(self.trab, "projetos", "r5", "copia-identica.psd"), self.psd)
        escrever(os.path.join(self.trab, "marcas", "marca.json"), b'{"v": 1}')
        escrever(os.path.join(self.trab, "testes", "suite", "resultados", "lixo.psd"), os.urandom(2 * 1024 * 1024))
        escrever(os.path.join(self.trab, "execucoes", "incidente-trava", "evidencia.json"), b'{"incidente": true}')
        escrever(os.path.join(self.trab, "execucoes", "comum", "log.txt"), b"log reproduzivel")
        self.a = AR.Armazem(os.path.join(self.t, "armazem"))
        self.fontes = {"studio": self.trab}
        self.ex = r"^studio/testes/[^/]+/resultados/|^studio/execucoes/"
        self.fx = r"^studio/execucoes/incidente-"

    def tearDown(self):
        _rm(self.t)

    def backup(self, nome, **k):
        return self.a.criar_backup(nome, self.fontes, excluir=self.ex, fixados=self.fx, **k)

    def test_01_integridade_e_somente_leitura(self):
        r = self.backup("b1")
        self.assertEqual(self.a.verificar(), [])
        for it in self.a.manifesto("b1")["arquivos"]:
            obj = self.a.caminho_objeto(it["sha256"])
            self.assertEqual(os.path.basename(obj), AR.sha_arquivo(obj))       # nome do objeto = SHA-256 do conteúdo
            self.assertFalse(os.stat(obj).st_mode & stat.S_IWRITE)             # somente leitura
        self.assertGreater(r["links"], 0)
        caminhos = {i["caminho"] for i in self.a.manifesto("b1")["arquivos"]}
        self.assertIn("studio/execucoes/incidente-trava/evidencia.json", caminhos)   # evidência FIXADA entra
        self.assertNotIn("studio/execucoes/comum/log.txt", caminhos)                  # reproduzível sai
        self.assertNotIn("studio/testes/suite/resultados/lixo.psd", caminhos)
        with self.assertRaises(AR.ErroArmazem):
            self.backup("b1")                                                         # nunca sobrescreve

    def test_02_deduplicacao(self):
        r1 = self.backup("b1")
        self.assertEqual(r1["bytes_novos"], len(self.psd) + 8 + len(b'{"incidente": true}'))   # o PSD repetido conta 1 vez
        r2 = self.backup("b2")
        self.assertEqual(r2["bytes_novos"], 0)                                          # nada mudou: 0 byte novo
        escrever(os.path.join(self.trab, "marcas", "marca.json"), b'{"v": 2}')
        r3 = self.backup("b3")
        self.assertEqual(r3["bytes_novos"], 8)                                          # só o que mudou
        n_obj = sum(len(fs) for _, _, fs in os.walk(os.path.join(self.a.raiz, "objetos")))
        self.assertEqual(n_obj, 4)                                                      # psd, marca v1, marca v2, evidência
        self.assertEqual(self.a.verificar(), [])

    def test_03_restauracao_historica(self):
        self.backup("v1")
        antes = arvore_sha(self.trab)
        escrever(os.path.join(self.trab, "marcas", "marca.json"), b'{"v": 2}')
        escrever(os.path.join(self.trab, "projetos", "r5", "r5.psd"), os.urandom(1024))
        self.backup("v2")
        d1 = os.path.join(self.t, "rest-v1"); d2 = os.path.join(self.t, "rest-v2")
        self.a.restaurar("v1", d1); self.a.restaurar("v2", d2)
        esperado_v1 = {k: v for k, v in antes.items() if not k.startswith(("testes/", "execucoes/comum"))}
        self.assertEqual(arvore_sha(os.path.join(d1, "studio")), esperado_v1)           # a versão ANTIGA, byte a byte
        self.assertNotEqual(arvore_sha(os.path.join(d2, "studio"))["marcas/marca.json"], esperado_v1["marcas/marca.json"])
        self.assertFalse(os.path.samefile(os.path.join(d1, "studio", "marcas", "marca.json"),
                                          self.a.caminho_objeto(AR.sha_arquivo(os.path.join(d1, "studio", "marcas", "marca.json")))))  # cópia independente
        with self.assertRaises(AR.ErroArmazem):
            self.a.restaurar("v1", d1)                                                  # nunca sobrescreve

    def test_04_corrupcao_detectada_isolada_e_recuperada(self):
        self.backup("b1"); self.backup("b2")
        sha = AR.sha_arquivo(os.path.join(self.trab, "projetos", "r5", "r5.psd"))
        obj = self.a.caminho_objeto(sha)
        os.chmod(obj, stat.S_IWRITE)
        with open(obj, "r+b") as f:
            f.seek(1000); f.write(b"\x00\xff")                                          # corrupção silenciosa (bit rot)
        probs = self.a.verificar()
        self.assertTrue(any(p["problema"] == "objeto_corrompido" and p["sha256"] == sha for p in probs))
        self.assertEqual({p["backup"] for p in probs if p.get("sha256") == sha}, {"b1", "b2"})   # todos os afetados
        with self.assertRaises(AR.ErroArmazem):
            self.a.restaurar("b1", os.path.join(self.t, "r"))                         # não restaura dado corrompido
        r = self.a.reparar([self.trab])                                                 # fonte alternativa: pasta de trabalho
        self.assertEqual([x["sha256"] for x in r["recuperados"]], [sha]); self.assertEqual(r["irrecuperaveis"], [])
        self.assertEqual(self.a.verificar(), [])
        q = os.listdir(os.path.join(self.a.raiz, "quarentena"))
        self.assertTrue(q)                                                              # o corrompido foi guardado, não apagado
        self.assertFalse(os.path.exists(os.path.join(self.t, "r")))                    # a restauração recusada não deixou "r"
        self.a.restaurar("b1", os.path.join(self.t, "r-ok"))
        self.assertEqual(AR.sha_arquivo(os.path.join(self.t, "r-ok", "studio", "projetos", "r5", "r5.psd")), sha)

    def test_05_corrupcao_sem_fonte_e_relatada(self):
        self.backup("b1")
        sha = AR.sha_arquivo(os.path.join(self.trab, "marcas", "marca.json"))
        obj = self.a.caminho_objeto(sha); os.chmod(obj, stat.S_IWRITE)
        with open(obj, "wb") as f:
            f.write(b"xxxxxxx!")
        r = self.a.reparar([os.path.join(self.t, "nao-existe")])
        self.assertEqual(r["irrecuperaveis"], [{"sha256": sha, "backups": ["b1"]}])
        self.assertTrue(any(p["problema"] == "objeto_ausente" for p in self.a.verificar()))   # continua visível

    def test_06_manifesto_adulterado(self):
        self.backup("b1")
        p = os.path.join(self.a.raiz, "backups", "b1", "manifesto.json"); os.chmod(p, stat.S_IWRITE)
        with open(p, "a", encoding="utf-8") as f:
            f.write(" ")
        self.assertEqual(self.a.verificar()[0]["problema"], "manifesto")
        with self.assertRaises(AR.ErroArmazem):
            self.a.restaurar("b1", os.path.join(self.t, "r"))

    def test_07_interrupcao_durante_a_gravacao(self):
        for i, modo in enumerate(("meio_do_objeto", "antes_do_manifesto", "antes_do_indice")):
            a = AR.Armazem(os.path.join(self.t, "arm-%d" % i))
            with self.assertRaises(KeyboardInterrupt):
                a.criar_backup("b1", self.fontes, excluir=self.ex, fixados=self.fx, simular_falha=modo)
            self.assertEqual(a._indice()["backups"], {}, modo)                         # nada concluído
            for r, _, fs in os.walk(os.path.join(a.raiz, "objetos")):
                for f in fs:
                    if not f.endswith(".parcial"):
                        self.assertEqual(AR.sha_arquivo(os.path.join(r, f)), f, modo)  # nenhum objeto parcial vira objeto
            res = a.criar_backup("b2", self.fontes, excluir=self.ex, fixados=self.fx)   # retomada
            self.assertEqual(a.verificar(), [], modo)
            self.assertTrue(os.listdir(os.path.join(a.raiz, "quarentena")), modo)       # o incompleto foi preservado
            self.assertFalse(any(f.endswith(".parcial") for _, _, fs in os.walk(os.path.join(a.raiz, "objetos")) for f in fs), modo)
            self.assertGreater(res["arquivos"], 0)

    def test_08_copia_externa_independente(self):
        self.backup("b1")
        escrever(os.path.join(self.trab, "marcas", "marca.json"), b'{"v": 2}')
        self.backup("b2")
        ext = os.path.join(self.t, "externo")
        self.a.exportar(ext)
        for r, _, fs in os.walk(ext):                                                    # nenhum arquivo é link para o original
            for f in fs:
                p = os.path.join(r, f)
                self.assertEqual(os.stat(p).st_nlink, 1, p)
        _rm(self.a.raiz)                                                                 # o armazém original SOME
        b = AR.Armazem(ext)
        self.assertEqual(b.verificar(arvore=False), [])
        b.restaurar("b1", os.path.join(self.t, "r1")); b.restaurar("b2", os.path.join(self.t, "r2"))
        for pasta, esperado in (("r1", b'{"v": 1}'), ("r2", b'{"v": 2}')):
            with open(os.path.join(self.t, pasta, "studio", "marcas", "marca.json"), "rb") as f:
                self.assertEqual(f.read(), esperado)
        self.assertTrue(os.path.isfile(os.path.join(ext, "armazem.py")))                # a ferramenta vai junto

    def test_09_arquivo_alterado_durante_a_leitura_e_recusado(self):
        p = os.path.join(self.t, "x.bin"); escrever(p, b"abc")
        with self.assertRaises(AR.ErroArmazem):
            self.a.gravar_objeto(p, sha=hashlib.sha256(b"outro").hexdigest())          # conteúdo ≠ hash declarado
        self.assertFalse(any(f.endswith(".parcial") for _, _, fs in os.walk(os.path.join(self.a.raiz, "objetos")) for f in fs))


class CaminhoLongo(unittest.TestCase):
    def test_10_caminho_acima_do_limite_do_windows(self):
        """achado da validação real: a árvore repete caminhos profundos dos projetos e passava de 260 caracteres."""
        t = tempfile.mkdtemp(prefix="armlong_")
        try:
            fonte = os.path.join(t, "fonte")
            fundo = AR._longo(os.path.join(fonte, *["pasta-com-nome-comprido-%02d" % i for i in range(10)]))
            os.makedirs(fundo)
            arq = os.path.join(fundo, "arquivo-de-projeto-com-nome-longo.psd")
            with open(arq, "wb") as f:
                f.write(b"conteudo profundo")
            self.assertGreater(len(arq), 300)
            a = AR.Armazem(os.path.join(t, "armazem"))
            a.criar_backup("b1", {"studio/projetos": fonte})
            self.assertEqual(a.verificar(), [])
            a.restaurar("b1", os.path.join(t, "rest"))
            ext = os.path.join(t, "ext"); a.exportar(ext)
            self.assertEqual(AR.Armazem(ext).verificar(arvore=False), [])
        finally:
            _rm(AR._longo(t))


class Piloto(unittest.TestCase):
    """proteções exigidas para a validação piloto (2026-11-28)."""
    setUp = Prototipo.setUp
    tearDown = Prototipo.tearDown
    backup = Prototipo.backup

    def test_11_execucoes_simultaneas_recusadas(self):
        import json as _j, subprocess
        with self.a.trava("teste"):
            with self.assertRaises(AR.ErroArmazem) as cm:
                self.backup("b1")
            self.assertIn("simultâneas", str(cm.exception))
            with self.assertRaises(AR.ErroArmazem):
                self.a.reparar([self.trab])
        self.backup("b1")                                                               # trava liberada: funciona
        # trava de um processo que MORREU: movida para a quarentena (evidência) e tomada
        p = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
        with open(os.path.join(self.a.raiz, "trava.lock"), "w", encoding="utf-8") as f:
            f.write(_j.dumps({"pid": int(p.stdout), "criado": 1, "operacao": "morta"}))
        self.backup("b2")
        motivos = []
        for r, _, fs in os.walk(os.path.join(self.a.raiz, "quarentena")):
            if "motivo.txt" in fs:
                with open(os.path.join(r, "motivo.txt"), encoding="utf-8") as f:
                    motivos.append(f.read())
        self.assertTrue(any("trava_abandonada" in m for m in motivos))
        self.assertFalse(os.path.exists(os.path.join(self.a.raiz, "trava.lock")))

    def test_12_caminhos_de_origem_e_destino_seguros(self):
        dentro = AR.Armazem(os.path.join(self.trab, "armazem-dentro-da-origem"))
        with self.assertRaises(AR.ErroArmazem):
            dentro.criar_backup("x", self.fontes)                                       # armazém dentro da origem
        with self.assertRaises(AR.ErroArmazem):
            self.a.criar_backup("x", {"studio": os.path.join(self.t, "nao-existe")})    # origem inexistente
        with self.assertRaises(AR.ErroArmazem):
            self.a.criar_backup("x", {"studio": self.trab, "studio/marcas": self.trab}) # prefixos sobrepostos
        with self.assertRaises(AR.ErroArmazem):
            self.a.criar_backup("x", {"../fora": self.trab})                           # prefixo que sai do backup
        self.backup("b1")
        for destino in (os.path.join(self.a.raiz, "rest"), os.path.join(self.trab, "rest")):
            with self.assertRaises(AR.ErroArmazem):
                self.a.restaurar("b1", destino, proibidos=[self.trab])                 # dentro do armazém / da origem viva
        escrever(os.path.join(self.t, "ocupado", "x.txt"), b"existente")
        with self.assertRaises(AR.ErroArmazem):
            self.a.restaurar("b1", os.path.join(self.t, "ocupado"))                    # destino existente: recusa
        with open(os.path.join(self.t, "ocupado", "x.txt"), "rb") as f:
            self.assertEqual(f.read(), b"existente")                                    # nada sobrescrito
        for ruim in ("a/../b", "/abs", "C:/x", "a//b", "a/b.", "a\\b", ".."):
            self.assertFalse(AR.caminho_seguro(ruim), ruim)

    def test_13_manifesto_com_caminho_para_fora_e_recusado(self):
        self.backup("b1")
        p = os.path.join(self.a.raiz, "backups", "b1", "manifesto.json"); os.chmod(p, stat.S_IWRITE)
        with open(p, encoding="utf-8") as f:
            man = json.load(f)
        man["arquivos"][0]["caminho"] = "../../fora-do-destino.txt"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(man, f)
        ind = self.a._indice(); ind["backups"]["b1"]["manifesto_sha256"] = AR.sha_arquivo(p)   # até com o índice "acertado"
        AR._gravar_json_atomico(self.a.p_indice, ind)
        with self.assertRaises(AR.ErroArmazem):
            self.a.restaurar("b1", os.path.join(self.t, "r"))
        self.assertFalse(os.path.exists(os.path.join(self.t, "fora-do-destino.txt")))

    def test_14_objeto_ausente_detectado(self):
        self.backup("b1")
        sha = AR.sha_arquivo(os.path.join(self.trab, "marcas", "marca.json"))
        arv = AR._longo(os.path.join(self.a.raiz, "backups", "b1", "arvore", "studio", "marcas", "marca.json"))
        os.chmod(arv, stat.S_IWRITE); os.remove(arv)
        obj = self.a.caminho_objeto(sha); os.chmod(obj, stat.S_IWRITE); os.remove(obj)
        probs = self.a.verificar()
        self.assertIn("objeto_ausente", {p["problema"] for p in probs})
        self.assertIn("arvore_sem_arquivo", {p["problema"] for p in probs})
        r = self.a.reparar([self.trab])
        self.assertEqual([x["sha256"] for x in r["recuperados"]], [sha])
        self.assertEqual(self.a.verificar(), [])                                        # árvore religada também

    def test_15_filtros_por_origem(self):
        fontes = {"fontes": {"pasta": os.path.join(self.trab, "projetos", "r5"), "filtro": lambda n: n.startswith("r5"), "so_topo": True}}
        self.a.criar_backup("b1", fontes)
        self.assertEqual([i["caminho"] for i in self.a.manifesto("b1")["arquivos"]], ["fontes/r5.psd"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
