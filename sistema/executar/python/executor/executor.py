r"""Executor central (P1.3.6): controla o ciclo completo de UMA execução gráfica com segurança e rastreabilidade.

  aguardando_execucao → validando → em_execucao → verificando_resultados → concluido_tecnicamente
                                   ↘ falhou | cancelado | interrompido (de qualquer estado não final)

validando     configuração fixa · trava exclusiva do programa (recupera trava abandonada com segurança e isola o que
              a órfã deixou) · validação obrigatória do adaptador · ativos (existência, estrutura, SHA-256) ·
              disco e memória livres · sonda do programa (somente leitura, sem abrir o programa)
em_execucao   ponte COM como processo FILHO; limite de tempo total; pulso do ES3 (sem pulso = sem resposta);
              cancelamento cooperativo pelo arquivo 'cancelar' (o ES3 para entre operações e fecha só o documento dele)
verificando   manifesto do adaptador + conferência própria: arquivos esperados, SHA-256, PSD e JPEG íntegros,
              ativos inalterados, documentos do usuário intactos, preferências restauradas, nenhum parcial
Qualquer final que não seja 'concluido_tecnicamente' isola (move, nunca apaga) o que a execução criou na pasta de saída
para '<execucao>\incompletos'. O executor NUNCA encerra o Photoshop: se o programa não atender ao cancelamento, a ponte
(processo do próprio executor) é encerrada, a execução fica 'interrompido', a trava fica presa em 'intervencao_humana'
e uma pessoa decide (executar.py liberar). Aprovação visual e publicação ficam FORA do executor."""
import datetime, os, platform, re, subprocess, sys, threading, time
from nucleo import jsonc, log
from nucleo.erros import erro, normalizar
from . import configuracao as CF, estados as E, integridade as IG, programas as PG, registro as RG, sistema as S, trava as TR

VERSAO = "1.0.0"
ESQUEMA_REGISTRO = "agilize-studio/execucao@1"
_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{8}$")


def pasta_execucoes():
    return os.path.join(CF.RAIZ, ".execucoes")


def dir_travas():
    return os.path.join(pasta_execucoes(), "_travas")


def _rel(p):
    try:
        r = os.path.relpath(p, CF.RAIZ)
        return r.replace("\\", "/") if not r.startswith("..") else p
    except ValueError:
        return p


def pedir_cancelamento(id_execucao, motivo="pedido_externo"):
    """pede o cancelamento cooperativo de uma execução (o ES3 para antes da próxima operação). Devolve o caminho do pedido."""
    if not isinstance(id_execucao, str) or not _ID.match(id_execucao):
        raise erro("ID_INVALIDO", "id de execução fora do padrão", {"execucao": str(id_execucao)})
    d = os.path.join(pasta_execucoes(), id_execucao)
    if not os.path.isdir(d):
        raise erro("ELEMENTO_INEXISTENTE", "execução não encontrada", {"execucao": id_execucao})
    p = os.path.join(d, "cancelar")
    try:
        with open(p, "x", encoding="utf-8", newline="\n") as f:
            f.write(motivo + "\n")
    except FileExistsError:
        pass
    return p


def _isolar(dir_execucao, saida, id_execucao):
    """move para '<execucao>\\incompletos' só os arquivos '<nome>.*' que NÃO existiam na pasta antes desta execução."""
    if not saida:
        return []
    pasta = os.path.join(CF.RAIZ, saida["pasta_rel"])
    if not os.path.isdir(pasta):
        return []
    pre = set(saida["preexistentes"])
    criados = sorted(f for f in os.listdir(pasta) if f not in pre and f.startswith(saida["nome"] + ".") and os.path.isfile(os.path.join(pasta, f)))
    if not criados:
        return []
    destino = os.path.join(dir_execucao, "incompletos")
    os.makedirs(destino, exist_ok=True)
    out = []
    for f in criados:
        src = os.path.join(pasta, f)
        try:
            sha = IG.sha256(src)
        except OSError:
            sha = None
        try:
            os.replace(src, os.path.join(destino, f))
            out.append({"arquivo": f, "sha256": sha, "isolado_em": "incompletos"})
        except OSError:                              # outro volume/arquivo preso: marca no lugar, sem apagar
            alvo = src + ".incompleto-" + id_execucao
            try:
                os.replace(src, alvo)
                out.append({"arquivo": f, "sha256": sha, "isolado_em": os.path.basename(alvo)})
            except OSError as e:
                out.append({"arquivo": f, "sha256": sha, "isolado_em": None, "erro": str(e)})
    return out


def recuperar_execucao(id_antigo, autor, motivo="controlador_encerrado_inesperadamente"):
    """marca como 'interrompido' uma execução órfã (controlador e ponte mortos) e isola o que ela deixou."""
    d = os.path.join(pasta_execucoes(), id_antigo)
    est = RG.ler(os.path.join(d, "estado.json"))
    if not est or est.get("estado") in E.FINAIS:
        return None
    limpar = RG.Limpador(CF.RAIZ)
    diario = RG.Diario(d, id_antigo, limpar, autor)
    isolados = _isolar(d, RG.ler(os.path.join(d, "saida.json")), id_antigo)
    antes = est.get("estado")
    diario.evento("transicao", E.INTERROMPIDO, {"de": antes, "para": E.INTERROMPIDO, "motivo": motivo, "isolados": isolados})
    est.update(estado=E.INTERROMPIDO, motivo=motivo, recuperado_por=autor, instante=RG.agora_iso())
    diario.estado(est)
    reg = os.path.join(d, "registro.json")
    if not os.path.exists(reg):
        RG.gravar_novo(reg, limpar({"esquema": ESQUEMA_REGISTRO, "execucao": id_antigo, "estado": E.INTERROMPIDO, "estado_antes": antes,
                                    "motivo_interrupcao": motivo, "recuperado_por": autor, "fim": RG.agora_iso(), "isolados": isolados,
                                    "valida_como_saida_tecnica": False, "aprovacao_visual": E.APROVACAO_VISUAL, "publicacao": E.PUBLICACAO}))
    return {"execucao": id_antigo, "estado_antes": antes, "isolados": isolados}


def recuperar_orfas(autor):
    """execuções sem registro final cujo controlador e ponte já morreram (ex.: encerradas no meio da validação)."""
    base = pasta_execucoes()
    if not os.path.isdir(base):
        return []
    out = []
    for nome in sorted(os.listdir(base)):
        d = os.path.join(base, nome)
        if not _ID.match(nome) or nome == autor or os.path.exists(os.path.join(d, "registro.json")):
            continue
        est = RG.ler(os.path.join(d, "estado.json"))
        if not est or est.get("estado") in E.FINAIS or est.get("maquina") != S.maquina():
            continue
        if S.mesmo_processo_vivo(est.get("pid"), est.get("pid_criado")):
            continue
        if est.get("pid_ponte") and S.mesmo_processo_vivo(est["pid_ponte"], est.get("pid_ponte_criado")):
            continue                                  # a ponte ainda roda: quem decide é a trava (cancelamento da órfã)
        r = recuperar_execucao(nome, autor)
        if r:
            out.append(r)
    return out


class _Parada(Exception):
    def __init__(self, estado, motivo, dados=None):
        Exception.__init__(self, motivo)
        self.estado, self.motivo, self.dados = estado, motivo, dados or {}


class _Execucao:
    def __init__(self, programa, trabalho, contexto, carimbo, ajustes, simular, config_arquivo):
        self.P, self.trabalho, self.carimbo = programa, trabalho, carimbo
        self.ajustes, self.simular, self.config_arquivo = ajustes, simular, config_arquivo
        self.contexto = dict(contexto or {})
        self.cfg = self.trava = self.resolvido = self.rel = self.res = self.manifesto = self.saida = None
        self.pedido = None
        self.intervencao = False
        self.erros, self.avisos, self.isolados, self.verificacoes = [], [], [], []
        self.ativos, self.recursos, self.sonda, self.recuperadas = {}, {}, None, []
        self.marcas = {}                                # instante (time.time) de entrada em cada estado
        self._pulso_stop = threading.Event()
        self.ponte = None

    # ------------------------------------------------------------------ registro
    def _estado_arquivo(self, motivo=None):
        self.diario.estado({"execucao": self.id, "estado": self.ciclo.estado, "programa": self.P.nome, "maquina": S.maquina(),
                            "pid": os.getpid(), "pid_criado": S.processo(os.getpid())["criado"],
                            "pid_ponte": self.ponte.pid if self.ponte else None,
                            "pid_ponte_criado": self._ponte_criado if self.ponte else None,
                            "instante": RG.agora_iso(), "motivo": motivo})

    def _ao_transitar(self, t):
        self.marcas[t["para"]] = time.time()
        self.diario.evento("transicao", t["para"], {k: v for k, v in t.items() if k != "instante"})
        if hasattr(self, "ciclo"):
            self._estado_arquivo(t["motivo"])

    def _ir(self, para, motivo, dados=None):
        self.ciclo.ir(para, motivo, dados)

    def _aviso(self, codigo, dados=None):
        self.avisos.append(dict({"codigo": codigo}, **(dados or {})))
        self.diario.evento("aviso", self.ciclo.estado, dict({"codigo": codigo}, **(dados or {})), "aviso")

    def _cancelado(self):
        return os.path.exists(os.path.join(self.dir, "cancelar"))

    def _checar_cancelamento(self):
        if self._cancelado():
            raise _Parada(E.CANCELADO, "pedido_externo")

    # ------------------------------------------------------------------ trava
    def _cancelar_orfa(self, id_orfa):
        self.diario.evento("cancelamento_de_orfa_pedido", self.ciclo.estado, {"orfa": id_orfa})
        try:
            pedir_cancelamento(id_orfa, "orfa_cancelada_por_" + self.id)
        except Exception as e:  # noqa: BLE001 — sem a pasta da órfã não há como pedir; a espera decide
            self.diario.evento("cancelamento_de_orfa_falhou", self.ciclo.estado, normalizar(e), "aviso")

    def _recuperar_orfa(self, info, destino):
        old = (info or {}).get("execucao")
        dados = {"orfa": old, "trava_movida_para": _rel(destino)}
        r = recuperar_execucao(old, self.id) if isinstance(old, str) and _ID.match(old) else None
        if r:
            dados["recuperada"] = r
            self.recuperadas.append(r)
        self.diario.evento("trava_abandonada_recuperada", self.ciclo.estado, dados, "aviso")

    def _pulsar(self):
        while not self._pulso_stop.wait(self.cfg["pulso_trava_s"]):
            try:
                self.trava.pulsar()
            except OSError:
                pass

    # ------------------------------------------------------------------ fases
    def _validar(self):
        self._ir(E.VALIDANDO, "inicio_validacao")
        self.cfg = CF.carregar(self.config_arquivo, self.ajustes)
        self._checar_cancelamento()
        self.versoes = {"executor": VERSAO, "configuracao_executor": {"versao": self.cfg["versao"], "sha256": self.cfg["_sha256"]},
                        "python": platform.python_version()}
        self.versoes.update(self.P.versoes())
        # 1º a trava (e a recuperação de órfãs): o que uma execução órfã deixou na pasta de saída é isolado ANTES da
        # validação, que recusa qualquer '<nome>.*' existente (sobrescrita proibida)
        self.recuperadas += recuperar_orfas(self.id)
        self.trava = TR.obter(dir_travas(), self.P.nome, self.id, self.cfg, self._cancelar_orfa, self._recuperar_orfa)
        self.diario.evento("trava_obtida", self.ciclo.estado, {"programa": self.P.nome})
        threading.Thread(target=self._pulsar, daemon=True).start()
        self.resolvido, self.rel = self.P.validar(self.trabalho, self.carimbo, self)
        for a in self.rel.get("avisos", []):
            self._aviso("adaptador", {"aviso": a})
        for a in self.P.ativos(self.resolvido):        # existência + estrutura + SHA-256 de cada ativo de entrada
            self.ativos[_rel(a)] = IG.conferir_entrada(a)
        self.diario.evento("ativos_conferidos", self.ciclo.estado, {"ativos": {k: v["sha256"] for k, v in self.ativos.items()}})
        pasta, nome = self.P.saida(self.resolvido)
        disco = S.disco_livre_mb(pasta)
        exigido = self.cfg["disco_livre_min_mb"] + int(round(self.rel.get("memoria_estimada_mb", 0)))
        mem = S.memoria_livre_mb()
        self.recursos = {"memoria_estimada_mb": self.rel.get("memoria_estimada_mb"), "disco_livre_mb": disco["livre_mb"], "disco_exigido_mb": exigido,
                         "memoria_livre_mb": mem["livre_mb"] if mem else None, "memoria_livre_min_mb": self.cfg["memoria_livre_min_mb"]}
        if disco["livre_mb"] < exigido:
            raise erro("FORA_DO_LIMITE", "espaço em disco insuficiente para a saída", dict(self.recursos, motivo="disco_insuficiente"))
        if mem and mem["livre_mb"] < self.cfg["memoria_livre_min_mb"]:
            raise erro("FORA_DO_LIMITE", "memória livre insuficiente", dict(self.recursos, motivo="memoria_insuficiente"))
        self._checar_cancelamento()
        self.sonda = self.P.sondar(self.cfg)
        self.diario.evento("sonda", self.ciclo.estado, self.sonda)
        if not self.sonda.get("disponivel"):
            raise erro("ERRO_EXTERNO", "%s indisponível (%s)" % (self.P.nome, self.sonda.get("motivo")),
                       {"motivo": "programa_indisponivel", "situacao": self.sonda.get("motivo"), "hresult": self.sonda.get("hresult")})
        testadas = (self.cfg["programas"].get(self.P.nome) or {}).get("versoes_testadas", [])
        if testadas and self.sonda.get("versao") not in testadas:
            self._aviso("versao_nao_testada", {"versao": self.sonda.get("versao"), "testadas": testadas})
        self._checar_cancelamento()

    def _executar(self):
        pasta, nome = self.P.saida(self.resolvido)
        self.saida = {"pasta_rel": _rel(pasta), "nome": nome, "preexistentes": sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []}
        RG.gravar_novo(os.path.join(self.dir, "saida.json"), self.saida)
        if self.simular:                                # só testes: falha forçada numa etapa do ES3 (prefixo)
            with open(os.path.join(self.dir, "simular_falha.txt"), "x", encoding="utf-8", newline="\n") as f:
                f.write(self.simular)
        self._ir(E.EXECUTANDO, "inicio_execucao")
        self.caminho, h = self.P.gravar_trabalho(self.resolvido)
        self.ponte = subprocess.Popen(self.P.comando(self.caminho, h, self.dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        self._ponte_criado = S.processo(self.ponte.pid)["criado"]
        self.trava.definir_ponte(self.ponte.pid)
        self._estado_arquivo("ponte_iniciada")
        self.diario.evento("ponte_iniciada", self.ciclo.estado, {"pid_ponte": self.ponte.pid})
        out = {}
        th = threading.Thread(target=lambda: out.update(zip(("stdout", "stderr"), self.ponte.communicate())), daemon=True)
        th.start()
        t_ini, prazo = time.time(), None
        pulso = os.path.join(self.dir, "pulso.txt")
        while th.is_alive():
            try:
                th.join(0.25)
                if not th.is_alive():
                    break
                agora = time.time()
                if self.pedido is None:
                    try:
                        ultimo = max(t_ini, os.path.getmtime(pulso))
                    except OSError:
                        ultimo = t_ini
                    if self._cancelado():
                        self._pedir(E.CANCELADO, "pedido_externo")
                    elif agora - t_ini > self.cfg["tempo_max_s"]:
                        self._pedir(E.INTERROMPIDO, "tempo_esgotado", {"tempo_max_s": self.cfg["tempo_max_s"]})
                    elif agora - ultimo > self.cfg["sem_resposta_s"]:
                        self._pedir(E.INTERROMPIDO, "sem_resposta", {"sem_resposta_s": self.cfg["sem_resposta_s"], "ultimo_pulso_ha_s": round(agora - ultimo, 1)})
                    if self.pedido:
                        prazo = agora + self.cfg["cancelamento_espera_s"]
                elif agora > prazo:
                    # o programa não atendeu ao cancelamento: encerra só a PONTE (processo do executor), nunca o Photoshop
                    self.ponte.kill()
                    th.join(15)
                    self.intervencao = True
                    self.trava.marcar_intervencao("programa_nao_atendeu_cancelamento:" + self.pedido[1])
                    self.diario.evento("intervencao_humana_necessaria", self.ciclo.estado,
                                       {"motivo": self.pedido[1], "documentos_abertos_antes": (self.sonda or {}).get("documentos_abertos"),
                                        "acao": "confira o programa; depois: executar.py liberar %s" % self.P.nome}, "erro")
                    raise _Parada(E.INTERROMPIDO, "programa_nao_atendeu_cancelamento", {"pedido": self.pedido[1]})
            except KeyboardInterrupt:
                if self.pedido is None:
                    self._pedir(E.CANCELADO, "interrupcao_pelo_usuario")
                    prazo = time.time() + self.cfg["cancelamento_espera_s"]
        if self.pedido is None and self._cancelado():
            # o programa atendeu ao pedido antes de a vigilância (a cada 0,25 s) perceber: vale o motivo gravado no pedido
            try:
                with open(os.path.join(self.dir, "cancelar"), encoding="utf-8") as f:
                    motivo = f.read().strip() or "pedido_externo"
            except OSError:
                motivo = "pedido_externo"
            self.pedido = (E.CANCELADO if motivo in ("pedido_externo", "interrupcao_pelo_usuario") else E.INTERROMPIDO, motivo)
        self.res = self.P.interpretar(out.get("stdout"), out.get("stderr"))
        self.diario.evento("ponte_terminou", self.ciclo.estado, {"codigo_saida": self.ponte.returncode, "ok": bool(self.res.get("ok")),
                                                                 "etapa": self.res.get("etapa"), "erro": self.res.get("erro")})

    def _pedir(self, estado, motivo, dados=None):
        self.pedido = (estado, motivo)
        pedir_cancelamento(self.id, motivo)
        self.diario.evento("cancelamento_pedido", self.ciclo.estado, dict({"motivo": motivo, "estado_destino": estado}, **(dados or {})), "aviso")

    def _verificar(self):
        self._ir(E.VERIFICANDO, "inicio_verificacao")
        self.manifesto = self.P.classificar(self.caminho, self.resolvido, self.rel, self.res)
        if self.pedido:
            raise _Parada(self.pedido[0], self.pedido[1], {"etapa_programa": self.res.get("etapa")})
        if self.manifesto.get("status") != "ok" and not self.res.get("ok"):
            e = self.res.get("erro") or {"codigo": "ERRO_EXTERNO", "mensagem": "o programa não concluiu", "contexto": {}}
            raise erro(e.get("codigo", "ERRO_EXTERNO") if e.get("codigo") in _codigos() else "ERRO_EXTERNO", e.get("mensagem", ""),
                       dict(e.get("contexto") or {}, etapa_programa=self.res.get("etapa"), parciais=self.manifesto.get("parciais")))
        pasta, nome = self.P.saida(self.resolvido)
        V = self.verificacoes

        def chk(nome_, ok, detalhe=None):
            V.append({"verificacao": nome_, "ok": bool(ok), "detalhe": detalhe})

        finais = self.manifesto.get("arquivos_finais") or {}
        chk("manifesto_do_adaptador_ok", self.manifesto.get("status") == "ok")
        if not finais:                                   # o programa disse ok, mas o adaptador recusou: confere o que veio
            for a in self.res.get("arquivos") or []:
                if os.path.isfile(a):
                    finais[os.path.basename(a)] = IG.sha256(a)
        esperados = self.P.esperados(self.resolvido)
        chk("arquivos_esperados", sorted(finais) == esperados, {"esperados": esperados, "produzidos": sorted(finais)})
        doc = self.resolvido["documento"]
        for n_, sha in sorted(finais.items()):
            p = os.path.join(pasta, n_)
            try:
                if n_.endswith(".psd"):
                    info = IG.conferir_psd(p, doc["largura"], doc["altura"])
                else:
                    info = IG.conferir_jpeg(p)
                chk("integridade:" + n_, info["sha256"] == sha, {"bytes": info["bytes"], "sha256_confere": info["sha256"] == sha})
            except Exception as e:  # noqa: BLE001
                chk("integridade:" + n_, False, normalizar(e))
        for a, info in sorted(self.ativos.items()):
            try:
                atual = IG.sha256(os.path.join(CF.RAIZ, a) if not os.path.isabs(a) else a)
            except OSError:
                atual = None
            chk("ativo_inalterado:" + a, atual == info["sha256"])
        chk("documentos_do_usuario_intactos", self.res.get("documentos_preexistentes_intactos") is True)
        chk("documentos_abertos_iguais", self.res.get("documentos_abertos_depois") == self.res.get("documentos_abertos_antes"),
            {"antes": self.res.get("documentos_abertos_antes"), "depois": self.res.get("documentos_abertos_depois")})
        chk("preferencias_restauradas", self.res.get("preferencias_restauradas") is True)
        chk("sem_parciais", not self.manifesto.get("parciais"))
        chk("inventario_gravado", os.path.isfile(os.path.join(pasta, nome + ".inventario.json")))
        falhas = [v["verificacao"] for v in V if not v["ok"]]
        self.diario.evento("validacao_tecnica", self.ciclo.estado, {"ok": not falhas, "falhas": falhas, "verificacoes": len(V)})
        if falhas:
            raise erro("VALOR_INVALIDO", "a validação técnica dos resultados falhou", {"motivo": "validacao_tecnica", "falhas": falhas})
        self._ir(E.CONCLUIDO, "validacao_tecnica_ok")

    # ------------------------------------------------------------------ principal
    def rodar(self):
        self.t0 = time.time()
        self.inicio = RG.agora_iso()
        try:
            entrada = jsonc.serializar(self.trabalho)
        except Exception:  # noqa: BLE001 — trabalho inválido ainda ganha registro (a validação recusa)
            entrada = repr(self.trabalho)
        self.id = log.id_execucao(self.carimbo, "%s|%d|%d|%s" % (entrada, os.getpid(), time.time_ns(), os.urandom(8).hex()))
        self.dir = os.path.join(pasta_execucoes(), self.id)
        os.makedirs(self.dir)                           # nunca reaproveita a pasta de outra execução
        self.limpar = RG.Limpador(CF.RAIZ)
        self.diario = RG.Diario(self.dir, self.id, self.limpar)
        self.ciclo = E.Ciclo(self.id, self._ao_transitar, RG.agora_iso)
        self._estado_arquivo("criada")
        motivo_final, erro_final = None, None
        try:
            try:
                self._validar()
                self._executar()
                self._verificar()
            except KeyboardInterrupt:
                raise _Parada(E.CANCELADO, "interrupcao_pelo_usuario")
        except _Parada as p:
            motivo_final = p.motivo
            if not self.ciclo.final:
                self._ir(p.estado, p.motivo, p.dados)
        except Exception as e:  # noqa: BLE001 — qualquer falha termina em 'falhou', com o erro estruturado
            erro_final = normalizar(e)
            self.erros.append(erro_final)
            motivo_final = (erro_final.get("contexto") or {}).get("motivo") or erro_final["codigo"]
            self.diario.evento("erro", self.ciclo.estado, erro_final, "erro")
            if not self.ciclo.final:
                self._ir(E.FALHOU, motivo_final)
        finally:
            self._pulso_stop.set()
            if self.ciclo.estado != E.CONCLUIDO:
                self.isolados = _isolar(self.dir, self.saida, self.id)
                if self.isolados:
                    self.diario.evento("resultados_isolados", self.ciclo.estado, {"arquivos": self.isolados})
            if self.trava is not None and not self.intervencao:
                self.trava.liberar()
                self.diario.evento("trava_liberada", self.ciclo.estado, {"programa": self.P.nome})
        reg = self._registro(motivo_final, erro_final)
        RG.gravar_novo(os.path.join(self.dir, "registro.json"), reg)
        return reg

    def _registro(self, motivo_final, erro_final):
        fim = time.time()
        ordem = [E.VALIDANDO, E.EXECUTANDO, E.VERIFICANDO]
        dur = {}
        for i, s in enumerate(ordem):
            if s in self.marcas:
                seguinte = [self.marcas[t] for t in ordem[i + 1:] if t in self.marcas]
                fim_s = seguinte[0] if seguinte else max(v for v in self.marcas.values())
                dur[s] = round(max(0.0, fim_s - self.marcas[s]), 3)
        tempos = (self.res or {}).get("tempos_ms") or []
        concluido = self.ciclo.estado == E.CONCLUIDO
        pasta = self.P.saida(self.resolvido)[0] if self.resolvido else None
        res = {k: v for k, v in (self.res or {}).items() if k not in ("inventario", "tempos_ms")}
        r = {
            "esquema": ESQUEMA_REGISTRO, "execucao": self.id, "programa": self.P.nome, "estado": self.ciclo.estado,
            "valida_como_saida_tecnica": concluido,
            "aprovacao_visual": E.APROVACAO_VISUAL, "publicacao": E.PUBLICACAO,
            "trabalho": {"id": self.trabalho.get("id") if isinstance(self.trabalho, dict) else None,
                         "execucao_adaptador": (self.rel or {}).get("execucao"), "operacoes": (self.rel or {}).get("operacoes"),
                         "saida": {"pasta": _rel(pasta), "nome": self.resolvido["saida"]["nome"]} if self.resolvido else None},
            "contexto": {k: self.contexto.get(k) for k in ("marca", "projeto", "estilo", "briefing", "formato") if k in self.contexto},
            "versoes": getattr(self, "versoes", {"executor": VERSAO}),
            "ativos": {k: v["sha256"] for k, v in self.ativos.items()},
            "inicio": self.inicio, "fim": RG.agora_iso(), "duracao_s": round(fim - self.t0, 3), "duracoes_s": dur,
            "operacoes": {"quantidade": len(tempos), "total_ms": sum(t[1] for t in tempos),
                          "mais_lentas_ms": sorted(([t[0], t[1]] for t in tempos), key=lambda t: -t[1])[:10]},
            "recursos": self.recursos, "sonda": self.sonda,
            "historico": self.ciclo.historico,
            "erros": self.erros, "avisos": self.avisos,
            "arquivos_produzidos": dict((self.manifesto or {}).get("arquivos_finais") or {}) if concluido else {},
            "validacao_tecnica": {"ok": concluido, "verificacoes": self.verificacoes},
            "motivo_interrupcao": motivo_final if self.ciclo.estado in (E.INTERROMPIDO, E.CANCELADO) else None,
            "motivo_falha": motivo_final if self.ciclo.estado == E.FALHOU else None,
            "intervencao_humana": self.intervencao,
            "isolados": self.isolados, "execucoes_recuperadas": self.recuperadas,
            "resultado_programa": res,
        }
        return self.limpar(r)


def _codigos():
    from nucleo import erros
    return erros.CODIGOS


def executar(trabalho, programa="photoshop", contexto=None, carimbo=None, ajustes=None, _programa=None, _simular_falha=None, _config=None):
    """executa UM trabalho pelo ciclo completo e devolve o registro (dict). Nunca lança por falha da execução: o
    estado final diz o que houve. '_programa', '_simular_falha' e '_config' existem só para os testes."""
    prog = _programa or PG.obter(programa)
    carimbo = carimbo or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    return _Execucao(prog, trabalho, contexto, carimbo, ajustes, _simular_falha, _config).rodar()


def como_manifesto(registro):
    """registro do executor → (manifesto, resultado) no formato que o compositor (produzir) já usa."""
    ok = registro["estado"] == E.CONCLUIDO
    man = {"status": "ok" if ok else "falha", "execucao": registro["trabalho"].get("execucao_adaptador"), "execucao_executor": registro["execucao"],
           "estado_executor": registro["estado"], "arquivos_finais": registro["arquivos_produzidos"] if ok else {}}
    err = registro["erros"][-1] if registro["erros"] else ({"codigo": "ERRO_EXTERNO", "mensagem": registro.get("motivo_interrupcao") or "", "contexto": {}} if not ok else None)
    return man, {"erro": err}
