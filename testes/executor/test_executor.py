r"""Testes do executor (P1.3.6). Na raiz AGILIZE:  py testes\executor\test_executor.py
A — sintéticos (programa falso = processo filho sem Photoshop): ciclo, trava, recuperação, limites, integridade, registro.
B — reais no Photoshop 22 (trabalhos pequenos de 400×500): execução normal, documentos do usuário, cancelamento,
    tempo esgotado, falhas no meio/no salvamento/nas prévias, nova tentativa, COM, ativo corrompido, simultaneidade e
    controlador encerrado no meio. Pule B com AGILIZE_SEM_PHOTOSHOP=1. Os testes que usam o Photoshop rodam em sequência."""
import json, os, re, shutil, subprocess, sys, threading, time, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoio_executor as AE  # noqa: E402
from apoio_executor import apoio  # noqa: E402
from executor import configuracao as CF, estados as E, executor as EX, integridade as IG, registro as RG, sistema as S, trava as TR  # noqa: E402
from nucleo.erros import NucleoErro  # noqa: E402

CAMPOS_REGISTRO = {"esquema", "execucao", "programa", "estado", "valida_como_saida_tecnica", "aprovacao_visual", "publicacao", "trabalho",
                   "contexto", "versoes", "ativos", "inicio", "fim", "duracao_s", "duracoes_s", "operacoes", "recursos", "sonda", "historico",
                   "erros", "avisos", "arquivos_produzidos", "validacao_tecnica", "motivo_interrupcao", "motivo_falha", "intervencao_humana",
                   "isolados", "execucoes_recuperadas", "resultado_programa"}
CTX = {"marca": "marca-ficticia", "projeto": "teste-executor", "estilo": "nenhum", "briefing": "teste"}


def _dir(reg):
    return os.path.join(EX.pasta_execucoes(), reg["execucao"])


def _trava(nome):
    return TR.caminho_trava(EX.dir_travas(), nome)


def _morto():
    p = subprocess.Popen([sys.executable, "-c", "pass"]); p.wait()
    return p.pid


class _Base(unittest.TestCase):
    def setUp(self):
        self.d, self.rel = AE.pasta_teste("s")
        apoio.png(os.path.join(self.d, "objeto.png"), 120, 120)
        self.img = self.rel + "/objeto.png"

    def run_falso(self, cenario="ok", nome="peca", trabalho=None, **k):
        t = trabalho or AE.trabalho_pequeno(self.rel, nome, self.img, paginas=2)
        prog = k.pop("programa", None) or AE.Falso(cenario)
        return EX.executar(t, "falso", dict(CTX), AE.CARIMBO, _programa=prog, **k), prog

    def saida(self):
        return sorted(f for f in os.listdir(self.d) if f.startswith("peca."))      # só o que uma execução 'peca' grava


# ====================================================================================================================
class A_Sinteticos(_Base):
    def test_01_estados_e_transicoes(self):
        ev = []
        c = E.Ciclo("20261126-120000-00000001", ev.append, lambda: "t")
        for s in (E.VALIDANDO, E.EXECUTANDO, E.VERIFICANDO, E.CONCLUIDO):
            c.ir(s, "ok")
        self.assertEqual([e["para"] for e in ev], [E.AGUARDANDO, E.VALIDANDO, E.EXECUTANDO, E.VERIFICANDO, E.CONCLUIDO])
        with self.assertRaises(NucleoErro) as cm:
            c.ir(E.VALIDANDO, "depois do fim")                                   # estado final não tem saída
        self.assertEqual(cm.exception.contexto["motivo"], "transicao_invalida")
        c2 = E.Ciclo("20261126-120000-00000002", lambda e: None, lambda: "t")
        for errado in (E.EXECUTANDO, E.VERIFICANDO, E.CONCLUIDO):                # não se pula a validação nem a verificação
            with self.assertRaises(NucleoErro):
                c2.ir(errado, "pulo")
        c2.ir(E.VALIDANDO, "ok")
        with self.assertRaises(NucleoErro):
            c2.ir(E.CONCLUIDO, "sem executar")
        with self.assertRaises(NucleoErro):
            c2.ir("aprovado", "x")                                                # aprovação não é estado do executor
        self.assertEqual(len(E.ESTADOS), 8)
        self.assertFalse([s for s in E.ESTADOS if re.search("aprov|public", s)])
        for f in E.FINAIS:
            self.assertEqual(E.TRANSICOES[f], frozenset())

    def test_02_configuracao_invalida(self):
        base = CF.carregar()
        tmp = os.path.join(self.d, "cfg.json")

        def cfg(**mud):
            c = {k: v for k, v in base.items() if k != "_sha256"}
            c.update(mud)
            p = tmp + str(len(os.listdir(self.d)))
            with open(p, "w", encoding="utf-8") as f:
                json.dump(c, f)
            return p
        for mud in ({"esquema": "outro@1"}, {"tempo_max_s": 0}, {"tempo_max_s": 999999}, {"sem_resposta_s": "300"},
                    {"campo_estranho": 1}, {"pasta_execucoes": "../fora"}):
            with self.assertRaises(NucleoErro) as cm:
                CF.carregar(cfg(**mud))
            self.assertEqual(cm.exception.codigo, "CONFIG_INVALIDA", mud)
        with self.assertRaises(NucleoErro):
            CF.carregar(ajustes={"programas": {}})                              # ajuste fora da lista
        with self.assertRaises(NucleoErro):
            CF.carregar(ajustes={"tempo_max_s": 100000})                        # ajuste fora da faixa
        quebrado = os.path.join(self.d, "quebrado.json")
        with open(quebrado, "w") as f:
            f.write("{ nao e json")
        r, prog = self.run_falso(_config=quebrado)
        self.assertEqual((r["estado"], r["erros"][0]["codigo"]), (E.FALHOU, "CONFIG_INVALIDA"))
        self.assertEqual(prog.sondas, 0)
        self.assertEqual(self.saida(), [])
        self.assertTrue(os.path.isfile(os.path.join(_dir(r), "registro.json")))

    def test_03_integridade_de_arquivos(self):
        ok = IG.conferir_entrada(os.path.join(self.d, "objeto.png"))
        self.assertEqual((ok["formato"], ok["largura"], ok["altura"], len(ok["sha256"])), ("png", 120, 120, 64))
        b = open(os.path.join(self.d, "objeto.png"), "rb").read()
        casos = {"truncado.png": b[: len(b) - 20], "crc.png": b[:40] + bytes([b[40] ^ 0xFF]) + b[41:], "vazio.png": b"",
                 "cabecalho.png": b"\x89PNG\r\n\x1a\n" + b"lixo" * 20, "truncado.jpg": b"\xff\xd8\xff\xe0" + b"\x00" * 50}
        for n, conteudo in casos.items():
            p = os.path.join(self.d, n)
            with open(p, "wb") as f:
                f.write(conteudo)
            with self.assertRaises(NucleoErro, msg=n) as cm:
                IG.conferir_entrada(p)
            self.assertEqual(cm.exception.contexto["motivo"], "arquivo_corrompido", n)
        with self.assertRaises(NucleoErro) as cm:
            IG.conferir_entrada(os.path.join(self.d, "nao-existe.png"))
        self.assertEqual(cm.exception.codigo, "ARQUIVO_AUSENTE")
        sys.path.insert(0, AE.AQUI)
        import programa_falso as PF
        PF.psd_minimo(os.path.join(self.d, "a.psd"), 30, 20)
        self.assertEqual(IG.conferir_psd(os.path.join(self.d, "a.psd"), 30, 20)["modo"], 3)
        with self.assertRaises(NucleoErro):
            IG.conferir_psd(os.path.join(self.d, "a.psd"), 31, 20)               # dimensões erradas
        PF.psd_minimo(os.path.join(self.d, "b.psd"), 30, 20, truncar=True)
        with self.assertRaises(NucleoErro):
            IG.conferir_psd(os.path.join(self.d, "b.psd"), 30, 20)
        PF.jpeg_minimo(os.path.join(self.d, "c.jpg"), 40, 30)
        self.assertEqual(IG.conferir_jpeg(os.path.join(self.d, "c.jpg"))["largura"], 40)

    def test_04_execucao_normal_e_rastreabilidade(self):
        r, prog = self.run_falso()
        self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
        self.assertTrue(r["valida_como_saida_tecnica"])
        self.assertEqual((r["aprovacao_visual"], r["publicacao"]), ("pendente", "bloqueada"))   # concluído ≠ aprovado
        self.assertEqual(set(r), CAMPOS_REGISTRO)
        self.assertEqual(sorted(r["arquivos_produzidos"]), ["peca.pagina-01.jpg", "peca.pagina-02.jpg", "peca.previa.jpg", "peca.psd"])
        for n, sha in r["arquivos_produzidos"].items():
            self.assertEqual(IG.sha256(os.path.join(self.d, n)), sha)
        self.assertEqual([h["para"] for h in r["historico"]], [E.AGUARDANDO, E.VALIDANDO, E.EXECUTANDO, E.VERIFICANDO, E.CONCLUIDO])
        self.assertTrue(all(v["ok"] for v in r["validacao_tecnica"]["verificacoes"]))
        self.assertEqual(r["ativos"], {self.img: IG.sha256(os.path.join(self.d, "objeto.png"))})
        self.assertEqual(r["contexto"], CTX)
        for k in ("executor", "configuracao_executor", "limites_versao", "limites_sha256", "contrato_trabalho_sha256", "es3_sha256"):
            self.assertIn(k, r["versoes"])
        self.assertEqual(r["operacoes"]["quantidade"], len(AE.trabalho_pequeno(self.rel, "x", self.img, paginas=2)["operacoes"]))
        self.assertTrue(set(r["duracoes_s"]) == {E.VALIDANDO, E.EXECUTANDO, E.VERIFICANDO})
        self.assertIsNotNone(r["recursos"]["disco_livre_mb"]); self.assertIsNotNone(r["recursos"]["memoria_estimada_mb"])
        self.assertEqual(prog.sondas, 1)
        self.assertFalse(os.path.exists(_trava("falso")))                       # trava liberada
        ev = RG.eventos(_dir(r))
        self.assertEqual([e["seq"] for e in ev], list(range(1, len(ev) + 1)))
        self.assertTrue(all(e["execucao"] == r["execucao"] and e["instante"] for e in ev))
        self.assertEqual([e["estado"] for e in ev if e["tipo"] == "transicao"], [h["para"] for h in r["historico"]])
        for t in ("ativos_conferidos", "trava_obtida", "sonda", "ponte_iniciada", "ponte_terminou", "validacao_tecnica", "trava_liberada"):
            self.assertIn(t, [e["tipo"] for e in ev])
        self.assertEqual(AE.ler(os.path.join(_dir(r), "estado.json"))["estado"], E.CONCLUIDO)
        texto = open(os.path.join(_dir(r), "registro.json"), encoding="utf-8").read() + open(os.path.join(_dir(r), "eventos.jsonl"), encoding="utf-8").read()
        self.assertNotIn(os.path.expanduser("~"), texto.replace("/", "\\"))      # nada da pasta do usuário
        self.assertNotIn(os.path.expanduser("~").replace("\\", "/"), texto)
        self.assertIsNone(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", texto))

    def test_05_rejeita_trabalho_invalido_sem_tocar_no_programa(self):
        t = AE.trabalho_pequeno(self.rel, "peca", self.img)
        del t["documento"]
        r, prog = self.run_falso(trabalho=t)
        self.assertEqual((r["estado"], r["erros"][0]["codigo"]), (E.FALHOU, "CONFIG_INVALIDA"))
        self.assertEqual(prog.sondas, 0); self.assertEqual(self.saida(), [])
        self.assertEqual([h["para"] for h in r["historico"]], [E.AGUARDANDO, E.VALIDANDO, E.FALHOU])
        self.assertFalse(r["valida_como_saida_tecnica"]); self.assertEqual(r["arquivos_produzidos"], {})

    def test_06_imagem_ausente_ou_corrompida(self):
        r, prog = self.run_falso(trabalho=AE.trabalho_pequeno(self.rel, "peca", self.rel + "/nao-existe.png"))
        self.assertEqual(r["estado"], E.FALHOU); self.assertEqual(prog.sondas, 0)
        b = open(os.path.join(self.d, "objeto.png"), "rb").read()
        with open(os.path.join(self.d, "crc.png"), "wb") as f:                    # cabeçalho válido, CRC de um bloco errado
            f.write(b[:-30] + bytes([b[-30] ^ 0x55]) + b[-29:])
        r, prog = self.run_falso(trabalho=AE.trabalho_pequeno(self.rel, "peca", self.rel + "/crc.png"))
        self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "arquivo_corrompido"))
        self.assertEqual(prog.sondas, 0)
        self.assertEqual(self.saida(), [])

    def test_07_sobrescrita_e_caminho_protegido(self):
        with open(os.path.join(self.d, "peca.psd"), "w") as f:
            f.write("do usuario")
        r, _ = self.run_falso()
        self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "sobrescrita"))
        self.assertEqual(open(os.path.join(self.d, "peca.psd")).read(), "do usuario")
        for pasta in ("sistema/executar", "marcas", ".git", "../fora"):
            r, prog = self.run_falso(trabalho=AE.trabalho_pequeno(pasta, "peca", self.img))
            self.assertEqual(r["estado"], E.FALHOU, pasta); self.assertEqual(prog.sondas, 0)

    def test_08_disco_memoria_e_programa_indisponivel(self):
        r, prog = self.run_falso(ajustes={"disco_livre_min_mb": 1048576})
        self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "disco_insuficiente"))
        self.assertEqual(prog.sondas, 0); self.assertFalse(os.path.exists(_trava("falso")))
        r, prog = self.run_falso(ajustes={"memoria_livre_min_mb": 1048576})
        self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "memoria_insuficiente"))
        for sonda in ({"disponivel": False, "motivo": "nao_aberto"}, {"disponivel": False, "motivo": "sem_resposta"}):
            r, _ = self.run_falso(programa=AE.Falso("ok", sonda))
            self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "programa_indisponivel"))
            self.assertEqual(self.saida(), []); self.assertFalse(os.path.exists(_trava("falso")))
        c = {k: v for k, v in CF.carregar().items() if k != "_sha256"}
        c["programas"] = {"falso": {"versoes_testadas": ["22.5.1"]}}
        cfg = os.path.join(self.d, "cfg-versao.json")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump(c, f)
        r, _ = self.run_falso(programa=AE.Falso("ok", {"disponivel": True, "versao": "23.0", "documentos_abertos": 0}), _config=cfg)
        self.assertEqual(r["estado"], E.CONCLUIDO)
        self.assertIn("versao_nao_testada", [a["codigo"] for a in r["avisos"]])

    def test_09_falhas_no_meio_isolam_resultados(self):
        for cenario, motivo in (("quebra", None), ("psd_corrompido", "validacao_tecnica"), ("falha_previas", None),
                                ("altera_ativo", "validacao_tecnica"), ("doc_usuario", "validacao_tecnica")):
            d, rel = AE.pasta_teste("f")
            apoio.png(os.path.join(d, "objeto.png"), 120, 120)
            r, _ = self.run_falso(cenario, trabalho=AE.trabalho_pequeno(rel, "peca", rel + "/objeto.png", paginas=2))
            self.assertEqual(r["estado"], E.FALHOU, cenario)
            if motivo:
                self.assertEqual(r["motivo_falha"], motivo, cenario)
            self.assertFalse(r["valida_como_saida_tecnica"]); self.assertEqual(r["arquivos_produzidos"], {})
            self.assertEqual(sorted(os.listdir(d)), ["objeto.png"], cenario)        # nada da execução ficou na saída
            isol = os.listdir(os.path.join(_dir(r), "incompletos"))
            self.assertIn("peca.trabalho.json", isol, cenario)
            self.assertEqual(sorted(isol), sorted(i["arquivo"] for i in r["isolados"]))
            self.assertFalse(os.path.exists(_trava("falso")))
            falhas = [v["verificacao"] for v in r["validacao_tecnica"]["verificacoes"] if not v["ok"]]
            if cenario == "altera_ativo":
                self.assertEqual(falhas, ["ativo_inalterado:" + rel + "/objeto.png"])
            if cenario == "doc_usuario":
                self.assertEqual(falhas, ["manifesto_do_adaptador_ok", "documentos_do_usuario_intactos"])
            if cenario == "psd_corrompido":
                self.assertEqual(falhas, ["integridade:peca.psd"])

    def test_10_nova_tentativa_tem_id_proprio_e_preserva_evidencias(self):
        r1, _ = self.run_falso("quebra")
        self.assertEqual(r1["estado"], E.FALHOU)
        ev1 = {i["arquivo"]: i["sha256"] for i in r1["isolados"]}
        r2, _ = self.run_falso("ok")
        self.assertEqual(r2["estado"], E.CONCLUIDO)
        self.assertNotEqual(r1["execucao"], r2["execucao"])
        for n, sha in ev1.items():                                               # evidência da 1ª tentativa intacta
            self.assertEqual(IG.sha256(os.path.join(_dir(r1), "incompletos", n)), sha)
        self.assertEqual(AE.ler(os.path.join(_dir(r1), "registro.json"))["estado"], E.FALHOU)

    def test_11_tempo_esgotado(self):
        t = AE.trabalho_pequeno(self.rel, "peca", self.img, blocos=60)
        r, _ = self.run_falso("lento", trabalho=t, ajustes={"tempo_max_s": 1})
        self.assertEqual((r["estado"], r["motivo_interrupcao"], r["intervencao_humana"]), (E.INTERROMPIDO, "tempo_esgotado", False))
        self.assertLess(r["duracoes_s"][E.EXECUTANDO], 10)
        self.assertEqual(self.saida(), []); self.assertFalse(os.path.exists(_trava("falso")))

    def test_12_sem_resposta_cooperativo(self):
        t = AE.trabalho_pequeno(self.rel, "peca", self.img, blocos=60)
        r, _ = self.run_falso("mudo", trabalho=t, ajustes={"sem_resposta_s": 1})
        self.assertEqual((r["estado"], r["motivo_interrupcao"], r["intervencao_humana"]), (E.INTERROMPIDO, "sem_resposta", False))
        self.assertFalse(os.path.exists(_trava("falso")))

    def test_13_programa_travado_pede_intervencao_humana(self):
        r, _ = self.run_falso("travado", ajustes={"sem_resposta_s": 1, "cancelamento_espera_s": 1})
        self.assertEqual((r["estado"], r["motivo_interrupcao"], r["intervencao_humana"]), (E.INTERROMPIDO, "programa_nao_atendeu_cancelamento", True))
        self.assertIn("intervencao_humana_necessaria", [e["tipo"] for e in RG.eventos(_dir(r))])
        info = AE.ler(_trava("falso"))
        self.assertEqual((info["estado"], info["execucao"]), ("intervencao_humana", r["execucao"]))   # trava presa, de propósito
        d2, rel2 = AE.pasta_teste("i")
        apoio.png(os.path.join(d2, "objeto.png"), 120, 120)
        r2, prog = self.run_falso(trabalho=AE.trabalho_pequeno(rel2, "peca", rel2 + "/objeto.png"))
        self.assertEqual((r2["estado"], r2["motivo_falha"]), (E.FALHOU, "intervencao_humana"))   # ninguém passa por cima
        self.assertEqual(prog.sondas, 0)
        destino = TR.liberar_manual(EX.dir_travas(), "falso", "teste: programa falso conferido")
        self.assertTrue(os.path.isfile(destino) and os.path.isfile(destino + ".motivo.txt"))
        r3, _ = self.run_falso(trabalho=AE.trabalho_pequeno(rel2, "peca", rel2 + "/objeto.png"))
        self.assertEqual(r3["estado"], E.CONCLUIDO)

    def test_14_cancelamento_durante_e_antes(self):
        t = AE.trabalho_pequeno(self.rel, "peca", self.img, blocos=60)
        antes = AE.ids_existentes()
        res = {}
        th = threading.Thread(target=lambda: res.update(r=self.run_falso("lento", trabalho=t)[0])); th.start()
        novo = AE.execucao_mais_nova(antes)
        self.assertIsNotNone(AE.esperar_pulso(os.path.join(EX.pasta_execucoes(), novo), "operacao 3"))
        EX.pedir_cancelamento(novo)
        th.join(60)
        r = res["r"]
        self.assertEqual((r["estado"], r["motivo_interrupcao"]), (E.CANCELADO, "pedido_externo"))
        self.assertEqual(self.saida(), []); self.assertFalse(os.path.exists(_trava("falso")))

        class Cancela(AE.Falso):                                                 # pedido chega ainda na validação
            def validar(self, trabalho, carimbo, ctx=None):
                EX.pedir_cancelamento(ctx.id)
                return AE.Falso.validar(self, trabalho, carimbo, ctx)
        r, prog = self.run_falso(programa=Cancela())
        self.assertEqual((r["estado"], r["motivo_interrupcao"]), (E.CANCELADO, "pedido_externo"))
        self.assertEqual(prog.sondas, 0); self.assertEqual(self.saida(), [])
        with self.assertRaises(NucleoErro):
            EX.pedir_cancelamento("../../fora")

    def test_15_exclusao_mutua(self):
        h = AE.segurar_trava("falso", 8)
        try:
            r, prog = self.run_falso()
            self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "programa_ocupado"))
            self.assertEqual(prog.sondas, 0); self.assertEqual(self.saida(), [])
        finally:
            h.wait(30)
        out = []
        ts = [threading.Thread(target=lambda n=n: out.append(self.run_falso("lento", nome=n, trabalho=AE.trabalho_pequeno(self.rel, n, self.img, blocos=15))[0]))
              for n in ("x1", "x2")]
        [t.start() for t in ts]; [t.join(120) for t in ts]
        self.assertEqual(sorted(r["estado"] for r in out), [E.CONCLUIDO, E.FALHOU])
        self.assertEqual([r["motivo_falha"] for r in out if r["estado"] == E.FALHOU], ["programa_ocupado"])

    def _orfa_falsa(self, estado, pid, criado, ponte=None):
        """uma execução 'órfã' fabricada: pasta, estado, saida.json e um parcial deixado na pasta de saída."""
        oid = "20261126-110000-%08x" % (int(time.time() * 1000) & 0xFFFFFFFF)
        d = os.path.join(EX.pasta_execucoes(), oid); os.makedirs(d)
        RG.gravar_atomico(os.path.join(d, "estado.json"), {"execucao": oid, "estado": estado, "maquina": S.maquina(), "pid": pid, "pid_criado": criado,
                                                           "pid_ponte": ponte, "pid_ponte_criado": None})
        RG.gravar_novo(os.path.join(d, "saida.json"), {"pasta_rel": self.rel, "nome": "peca", "preexistentes": sorted(os.listdir(self.d))})
        with open(os.path.join(self.d, "peca.parcial.psd"), "w") as f:
            f.write("parcial da orfa")
        return oid, d

    def _trava_falsa(self, nome, oid, pid, criado, pulso=None, estado="ativa"):
        os.makedirs(EX.dir_travas(), exist_ok=True)
        RG.gravar_atomico(_trava(nome), {"esquema": TR.ESQUEMA, "programa": nome, "execucao": oid, "estado": estado, "maquina": S.maquina(),
                                         "pid": pid, "pid_criado": criado, "pid_ponte": None, "pid_ponte_criado": None,
                                         "inicio": time.time(), "pulso": pulso if pulso is not None else time.time()})

    def test_16_trava_abandonada_e_recuperacao(self):
        morto = _morto()
        oid, d = self._orfa_falsa(E.EXECUTANDO, morto, None)
        self._trava_falsa("falso", oid, morto, None)
        r, _ = self.run_falso()
        self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
        self.assertEqual([x["execucao"] for x in r["execucoes_recuperadas"]], [oid])
        velho = AE.ler(os.path.join(d, "registro.json"))
        self.assertEqual((velho["estado"], velho["estado_antes"], velho["recuperado_por"]), (E.INTERROMPIDO, E.EXECUTANDO, r["execucao"]))
        self.assertFalse(velho["valida_como_saida_tecnica"])
        self.assertEqual(os.listdir(os.path.join(d, "incompletos")), ["peca.parcial.psd"])     # isolado, não apagado
        abandonadas = os.listdir(os.path.join(EX.dir_travas(), "abandonadas"))
        self.assertTrue([a for a in abandonadas if oid in a])                     # a trava antiga foi guardada
        ev = RG.eventos(d)
        self.assertEqual((ev[-1]["estado"], ev[-1]["registrado_por"]), (E.INTERROMPIDO, r["execucao"]))

    def test_17_pid_reutilizado_e_dono_vivo_sem_pulso(self):
        vivo = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        try:
            criado = S.processo(vivo.pid)["criado"]
            oid, _ = self._orfa_falsa(E.EXECUTANDO, vivo.pid, criado - 1)          # mesmo pid, outro processo (reutilizado)
            self._trava_falsa("falso", oid, vivo.pid, criado - 1)
            r, _ = self.run_falso()
            self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
            d2, rel2 = AE.pasta_teste("v")
            apoio.png(os.path.join(d2, "objeto.png"), 120, 120)
            self._trava_falsa("falso", "20261126-100000-0000beef", vivo.pid, criado, pulso=time.time() - 3600)   # dono vivo, mudo
            r, prog = self.run_falso(trabalho=AE.trabalho_pequeno(rel2, "peca", rel2 + "/objeto.png"))
            self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "trava_sem_resposta"))
            self.assertEqual(prog.sondas, 0)
            self.assertEqual(AE.ler(_trava("falso"))["execucao"], "20261126-100000-0000beef")   # não foi tomada
        finally:
            vivo.kill(); vivo.wait()
        TR.liberar_manual(EX.dir_travas(), "falso", "teste: dono encerrado")
        self.assertFalse(os.path.exists(_trava("falso")))

    def test_18_controlador_encerrado_no_meio(self):
        t = AE.trabalho_pequeno(self.rel, "peca", self.img, blocos=80)
        arq = os.path.join(self.d, "trabalho-entrada.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(t, f)
        cod = ("import sys, json; sys.path.insert(0, %r); import apoio_executor as AE\n"
               "from executor import executor as EX\n"
               "EX.executar(json.load(open(%r, encoding='utf-8')), 'falso', None, AE.CARIMBO, _programa=AE.Falso('lento'))\n") % (AE.AQUI, arq)
        antes = AE.ids_existentes()
        ctl = subprocess.Popen([sys.executable, "-c", cod])
        oid = AE.execucao_mais_nova(antes)
        self.assertIsNotNone(AE.esperar_pulso(os.path.join(EX.pasta_execucoes(), oid), "operacao 5"))
        subprocess.run(["taskkill", "/F", "/PID", str(ctl.pid)], capture_output=True)   # só o controlador; a ponte segue viva
        ctl.wait(30)
        est = AE.ler(os.path.join(EX.pasta_execucoes(), oid, "estado.json"))
        self.assertEqual(est["estado"], E.EXECUTANDO)
        self.assertTrue(S.mesmo_processo_vivo(est["pid_ponte"], est["pid_ponte_criado"]))
        r, _ = self.run_falso("ok")                                                # mesma pasta e mesmo nome
        self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
        self.assertEqual([x["execucao"] for x in r["execucoes_recuperadas"]], [oid])
        velho = AE.ler(os.path.join(EX.pasta_execucoes(), oid, "registro.json"))
        self.assertEqual((velho["estado"], velho["recuperado_por"]), (E.INTERROMPIDO, r["execucao"]))
        self.assertIn("peca.trabalho.json", os.listdir(os.path.join(EX.pasta_execucoes(), oid, "incompletos")))
        self.assertFalse(S.mesmo_processo_vivo(est["pid_ponte"], est["pid_ponte_criado"]))   # a órfã atendeu ao cancelamento
        tipos = [e["tipo"] for e in RG.eventos(_dir(r))]
        self.assertIn("cancelamento_de_orfa_pedido", tipos); self.assertIn("trava_abandonada_recuperada", tipos)

    def test_19_orfa_sem_trava_e_recuperada(self):
        oid, d = self._orfa_falsa(E.VALIDANDO, _morto(), None)
        r, _ = self.run_falso()
        self.assertEqual(r["estado"], E.CONCLUIDO)
        self.assertIn(oid, [x["execucao"] for x in r["execucoes_recuperadas"]])
        self.assertEqual(AE.ler(os.path.join(d, "estado.json"))["estado"], E.INTERROMPIDO)

    def test_20_illustrator_so_na_interface(self):
        antes = S.processos_com_nome("Illustrator.exe")
        r = EX.executar(AE.trabalho_pequeno(self.rel, "peca", self.img), "illustrator", None, AE.CARIMBO)
        self.assertEqual((r["estado"], r["motivo_falha"]), (E.FALHOU, "programa_nao_implementado"))
        self.assertEqual(S.processos_com_nome("Illustrator.exe"), antes)
        with self.assertRaises(NucleoErro):
            EX.executar({}, "indesign")

    def test_21_compositor_usa_o_executor(self):
        r, _ = self.run_falso()
        man, res = EX.como_manifesto(r)
        self.assertEqual((man["status"], man["execucao_executor"], man["arquivos_finais"]), ("ok", r["execucao"], r["arquivos_produzidos"]))
        r2, _ = self.run_falso("quebra", nome="q", trabalho=AE.trabalho_pequeno(self.rel, "q", self.img))
        man, res = EX.como_manifesto(r2)
        self.assertEqual((man["status"], man["arquivos_finais"]), ("falha", {}))
        self.assertTrue(res["erro"]["codigo"])
        src = open(os.path.join(AE.RAIZ, "sistema", "composicoes", "python", "compositor", "produzir.py"), encoding="utf-8").read()
        self.assertIn("from executor import executor", src)                     # a produção passa pelo executor

    def test_22_es3_e_ponte_tem_controle(self):
        jsx = open(os.path.join(AE.RAIZ, "sistema", "adaptadores", "photoshop", "jsx", "ps-executar.jsx"), "rb").read()
        jsx.decode("ascii")
        for trecho in (b"controle_abrir", b"/cancelar", b"pulso.txt", b"controle_invalido", b"simular_falha.txt", b"tempos_ms"):
            self.assertIn(trecho, jsx)
        # compilação real (JScript, motor ES3): o código fica numa função nunca chamada, então só a SINTAXE é conferida
        for rel in (("jsx", "ps-executar.jsx"), ("jsx", "ps-saida.jsx"), ("executar_trabalho.jsx",)):
            src = open(os.path.join(AE.RAIZ, "sistema", "adaptadores", "photoshop", *rel), encoding="ascii").read()
            tmp = os.path.join(self.d, "sintaxe_" + rel[-1] + ".js")
            with open(tmp, "w", encoding="ascii") as f:
                f.write("function __so_sintaxe__() {\n" + src.replace("$.fileName", "x").replace("$.evalFile", "x") + "\n}\nWScript.Echo('ok');\n")
            out = subprocess.run(["cscript", "//nologo", "//E:JScript", tmp], capture_output=True).stdout.decode("mbcs", "replace").strip()
            self.assertEqual(out, "ok", (rel, out))
        ps1 = open(os.path.join(AE.RAIZ, "sistema", "adaptadores", "photoshop", "executar_trabalho.ps1"), encoding="utf-8-sig").read()
        self.assertIn("$Controle", ps1)
        sonda = open(os.path.join(AE.RAIZ, "sistema", "executar", "sondar_photoshop.ps1"), "rb").read()
        sonda.decode("ascii")
        self.assertIn(b"GetActiveObject", sonda)                                 # nunca abre o programa
        self.assertNotIn(b"New-Object -ComObject", sonda)
        for p in ("estados.py", "trava.py", "sistema.py", "executor.py"):          # o executor nunca encerra o Photoshop
            s = open(os.path.join(AE.RAIZ, "sistema", "executar", "python", "executor", p), encoding="utf-8").read()
            self.assertNotRegex(s, r"(?i)taskkill|Stop-Process|TerminateProcess")
            self.assertNotRegex(s, r"(?i)kill\([^)]*photoshop")


# ====================================================================================================================
def _ps_ok():
    return os.environ.get("AGILIZE_SEM_PHOTOSHOP") != "1" and apoio.photoshop_disponivel()


@unittest.skipUnless(_ps_ok(), "Photoshop 22 indisponível por COM")
class B_PhotoshopReal(unittest.TestCase):
    """tudo roda em sequência no setUpClass (um trabalho por vez no Photoshop); os testes só conferem."""
    USUARIO = "DOCUMENTO-DO-USUARIO-EXECUTOR"

    @classmethod
    def setUpClass(cls):
        cls.d, cls.rel = AE.pasta_teste("real")
        apoio.png(os.path.join(cls.d, "objeto.png"), 300, 300)
        cls.img = cls.rel + "/objeto.png"
        b = open(os.path.join(cls.d, "objeto.png"), "rb").read()
        with open(os.path.join(cls.d, "crc.png"), "wb") as f:
            f.write(b[:-30] + bytes([b[-30] ^ 0x55]) + b[-29:])
        cls.inicial = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        assert apoio.rodar_jsx_de_teste("documento_usuario.jsx", "criar", cls.USUARIO) == "criado"
        cls.usuario = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        R, t0 = {}, time.time()

        def tp(nome, **k):
            return AE.trabalho_pequeno(cls.rel, nome, cls.img, **k)

        def run(chave, t, **k):
            s = time.time()
            R[chave] = EX.executar(t, k.pop("programa", "photoshop"), dict(CTX), AE.CARIMBO, **k)
            R[chave]["_s"] = round(time.time() - s, 1)
        run("normal", tp("normal", paginas=2, luzes=2))
        # cancelamento no meio (pedido externo, como o 'executar.py cancelar')
        antes = AE.ids_existentes()
        th = threading.Thread(target=run, args=("cancelado", tp("cancelado", luzes=60))); th.start()
        cls.pulso_cancel = AE.esperar_pulso(os.path.join(EX.pasta_execucoes(), AE.execucao_mais_nova(antes)), "operacao 4")
        EX.pedir_cancelamento(AE.execucao_mais_nova(antes))
        th.join(300)
        run("tempo", tp("tempo", luzes=60), ajustes={"tempo_max_s": 6})
        run("meio", tp("meio", luzes=2), _simular_falha="operacao 3")
        run("salvar", tp("salvar", luzes=2), _simular_falha="psd")
        run("previas", tp("previas", paginas=2), _simular_falha="previas")
        run("retentativa", tp("previas", paginas=2))                               # mesma pasta e nome da falha anterior
        run("progid", tp("progid"), _programa=AE.ProgIdFalso("AGILIZE.ProgIdQueNaoExiste"))
        run("fechado", tp("fechado"), _programa=AE.ProgIdFalso("Scripting.FileSystemObject"))   # registrado, mas não aberto
        run("corrompido", AE.trabalho_pequeno(cls.rel, "corrompido", cls.rel + "/crc.png"))
        cls.docs_sem_ps = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        h = AE.segurar_trava("photoshop", 6)
        run("ocupado", tp("ocupado"))
        h.wait(30)
        # controlador encerrado no meio: outra execução recupera com segurança
        arq = os.path.join(cls.d, "entrada-da-orfa.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(tp("orfa", luzes=80), f)
        cod = ("import sys, json; sys.path.insert(0, %r); import apoio_executor as AE\nfrom executor import executor as EX\n"
               "EX.executar(json.load(open(%r, encoding='utf-8')), 'photoshop', None, AE.CARIMBO)\n") % (AE.AQUI, arq)
        antes = AE.ids_existentes()
        ctl = subprocess.Popen([sys.executable, "-c", cod])
        cls.orfa = AE.execucao_mais_nova(antes)
        cls.pulso_orfa = AE.esperar_pulso(os.path.join(EX.pasta_execucoes(), cls.orfa), "operacao 5")
        subprocess.run(["taskkill", "/F", "/PID", str(ctl.pid)], capture_output=True)   # o CONTROLADOR (python), nunca o Photoshop
        ctl.wait(30)
        run("recuperacao", tp("orfa", luzes=2))
        cls.final = json.loads(apoio.rodar_jsx_de_teste("documento_usuario.jsx", "estado", cls.USUARIO))
        cls.R, cls.total_s = R, round(time.time() - t0, 1)

    @classmethod
    def tearDownClass(cls):
        apoio.rodar_jsx_de_teste("documento_usuario.jsx", "fechar", cls.USUARIO)   # só o documento criado pelo teste

    def saida(self, nome):
        return sorted(f for f in os.listdir(self.d) if f.startswith(nome + "."))

    def test_30_execucao_normal(self):
        r = self.R["normal"]
        self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
        self.assertEqual(sorted(r["arquivos_produzidos"]), ["normal.pagina-01.jpg", "normal.pagina-02.jpg", "normal.previa.jpg", "normal.psd"])
        self.assertTrue(all(v["ok"] for v in r["validacao_tecnica"]["verificacoes"]))
        self.assertTrue(r["resultado_programa"]["controlado"])
        self.assertEqual(r["sonda"]["versao"], "22.5.1")
        self.assertEqual(r["operacoes"]["quantidade"], len(AE.trabalho_pequeno(self.rel, "x", self.img, paginas=2, luzes=2)["operacoes"]))
        self.assertEqual(r["ativos"], {self.img: IG.sha256(os.path.join(self.d, "objeto.png"))})
        self.assertEqual((r["aprovacao_visual"], r["publicacao"]), ("pendente", "bloqueada"))
        self.assertFalse(os.path.exists(_trava("photoshop")))

    def test_31_documentos_do_usuario_preservados(self):
        u0 = [x for x in self.usuario if x["nome"] == self.USUARIO][0]
        for estado in (self.docs_sem_ps, self.final):
            u = [x for x in estado if x["nome"] == self.USUARIO]
            self.assertEqual(len(u), 1)
            self.assertEqual((u[0]["camadas"], u[0]["salvo"]), (u0["camadas"], u0["salvo"]))
            self.assertEqual(len(estado), len(self.usuario))                     # nenhum documento das execuções ficou aberto
        for k, r in self.R.items():
            rp = r["resultado_programa"]
            if rp.get("documentos_abertos_antes") is not None:
                self.assertTrue(rp.get("documentos_preexistentes_intactos"), k)
                self.assertEqual(rp["documentos_abertos_depois"], rp["documentos_abertos_antes"], k)
            self.assertTrue(r["sonda"] is None or r["sonda"].get("documentos_abertos", 1) >= 1 or not r["sonda"].get("disponivel"), k)

    def test_32_cancelamento_e_tempo(self):
        self.assertIsNotNone(self.pulso_cancel)
        r = self.R["cancelado"]
        self.assertEqual((r["estado"], r["motivo_interrupcao"], r["intervencao_humana"]), (E.CANCELADO, "pedido_externo", False))
        self.assertEqual(r["resultado_programa"]["erro"]["contexto"]["motivo"], "cancelado")   # o ES3 parou sozinho
        r = self.R["tempo"]
        self.assertEqual((r["estado"], r["motivo_interrupcao"], r["intervencao_humana"]), (E.INTERROMPIDO, "tempo_esgotado", False))
        for k in ("cancelado", "tempo"):
            rp = self.R[k]["resultado_programa"]
            self.assertEqual(self.saida(k), [], k)
            self.assertTrue(rp["etapa"].startswith("operacao"), (k, rp["etapa"]))         # parou entre operações
            self.assertIn("documento_id", rp, k)
            self.assertTrue(rp.get("fechado_apos_falha"), k)                         # o documento da execução foi fechado

    def test_33_falhas_no_meio_no_salvamento_e_nas_previas(self):
        for k, etapa in (("meio", "operacao 3"), ("salvar", "psd"), ("previas", "previas")):
            r = self.R[k]
            self.assertEqual(r["estado"], E.FALHOU, k)
            self.assertEqual(r["resultado_programa"]["erro"]["contexto"]["motivo"], "falha_simulada", k)
            self.assertTrue(r["resultado_programa"]["etapa"].startswith(etapa), k)
            self.assertEqual(r["arquivos_produzidos"], {}, k)
        self.assertNotIn("salvar.parcial.psd", [i["arquivo"] for i in self.R["salvar"]["isolados"]])
        self.assertIn("previas.parcial.psd", [i["arquivo"] for i in self.R["previas"]["isolados"]])   # o PSD parcial foi isolado

    def test_34_nova_tentativa_com_evidencias_preservadas(self):
        r1, r2 = self.R["previas"], self.R["retentativa"]
        self.assertEqual(r2["estado"], E.CONCLUIDO, r2["erros"])
        self.assertNotEqual(r1["execucao"], r2["execucao"])
        for i in r1["isolados"]:
            self.assertEqual(IG.sha256(os.path.join(_dir(r1), "incompletos", i["arquivo"])), i["sha256"])
        self.assertEqual(sorted(r2["arquivos_produzidos"]), ["previas.pagina-01.jpg", "previas.pagina-02.jpg", "previas.previa.jpg", "previas.psd"])

    def test_35_com_indisponivel_e_ativo_corrompido(self):
        self.assertEqual((self.R["progid"]["estado"], self.R["progid"]["sonda"]["motivo"]), (E.FALHOU, "nao_registrado"))
        self.assertEqual((self.R["fechado"]["estado"], self.R["fechado"]["sonda"]["motivo"]), (E.FALHOU, "nao_aberto"))
        r = self.R["corrompido"]
        self.assertEqual((r["estado"], r["motivo_falha"], r["sonda"]), (E.FALHOU, "arquivo_corrompido", None))   # nem chegou ao Photoshop
        for k in ("progid", "fechado", "corrompido"):
            self.assertEqual(self.saida(k), [], k)

    def test_36_simultaneidade_recusada(self):
        r = self.R["ocupado"]
        self.assertEqual((r["estado"], r["motivo_falha"], r["sonda"]), (E.FALHOU, "programa_ocupado", None))

    def test_37_controlador_encerrado_e_recuperado(self):
        self.assertIsNotNone(self.pulso_orfa)
        r = self.R["recuperacao"]
        self.assertEqual(r["estado"], E.CONCLUIDO, r["erros"])
        self.assertEqual([x["execucao"] for x in r["execucoes_recuperadas"]], [self.orfa])
        velho = AE.ler(os.path.join(EX.pasta_execucoes(), self.orfa, "registro.json"))
        self.assertEqual((velho["estado"], velho["recuperado_por"], velho["valida_como_saida_tecnica"]), (E.INTERROMPIDO, r["execucao"], False))
        self.assertTrue(os.path.isfile(os.path.join(EX.pasta_execucoes(), self.orfa, "incompletos", "orfa.trabalho.json")))
        self.assertEqual(sorted(r["arquivos_produzidos"]), ["orfa.previa.jpg", "orfa.psd"])

    def test_38_tempos(self):
        print("\n[executor real] total %.1f s · %s" % (self.total_s, {k: v["_s"] for k, v in self.R.items()}))
        self.assertLess(self.R["normal"]["_s"], 120)


if __name__ == "__main__":
    unittest.main(verbosity=1)
