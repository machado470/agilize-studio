r"""Exclusão mútua para chamadas DIRETAS ao Photoshop (P1.3.7): testes antigos do adaptador, scripts de apoio,
extrator da regressão e a chamada direta do adaptador (sem o executor).

Elas usam a MESMA trava do executor ('.execucoes\_travas\<programa>.trava'), com a mesma recuperação de trava
abandonada e de execução órfã. Cada sessão ganha uma pasta '.execucoes\<id>\' (estado.json, eventos.jsonl,
registro.json, tipo 'sessao_exclusiva'), então uma sessão cujo processo morreu é recuperada como qualquer execução.

  with exclusiva("motivo"):            ... chamadas ao programa ...
  rodar(argv, "motivo", tempo_max_s)   roda a ponte (powershell) sob a trava e registra o pid dela na trava

Reentrante no mesmo processo: uma sessão aberta dentro de outra (mesmo programa) não pede a trava de novo.
NÃO use dentro de uma execução do executor (ele já tem a trava: a sessão seria recusada como 'ocupada')."""
import contextlib, os, subprocess, threading, time
from nucleo import log
from . import configuracao as CF
from . import estados as E
from . import registro as RG
from . import sistema as S
from . import trava as TR
from . import executor as EX

ESQUEMA = "agilize-studio/sessao-exclusiva@1"
_local = {}          # programa → [sessao, profundidade]
_lock = threading.Lock()


class _Sessao:
    def __init__(self, programa, motivo, espera_s):
        self.programa, self.motivo, self.espera_s = programa, motivo, espera_s
        self.id = log.id_execucao(time.strftime("%Y%m%d-%H%M%S"), "%s|%d|%d|%s" % (motivo, os.getpid(), time.time_ns(), os.urandom(8).hex()))
        self.dir = os.path.join(EX.pasta_execucoes(), self.id)
        self.trava = None
        self._parar = threading.Event()
        self.chamadas = []

    def _estado(self, estado, motivo, ponte=None):
        self.diario.estado({"execucao": self.id, "estado": estado, "programa": self.programa, "tipo": "sessao_exclusiva",
                            "maquina": S.maquina(), "pid": os.getpid(), "pid_criado": S.processo(os.getpid())["criado"],
                            "pid_ponte": ponte[0] if ponte else None, "pid_ponte_criado": ponte[1] if ponte else None,
                            "instante": RG.agora_iso(), "motivo": motivo})

    def abrir(self):
        self.t0 = time.time()
        os.makedirs(self.dir)
        self.limpar = RG.Limpador(CF.RAIZ)
        self.diario = RG.Diario(self.dir, self.id, self.limpar)
        self._estado(E.EXECUTANDO, self.motivo)
        cfg = CF.carregar()
        self.cfg = cfg
        recuperadas = EX.recuperar_orfas(self.id)

        def recuperar(info, destino):
            old = (info or {}).get("execucao")
            if isinstance(old, str) and EX._ID.match(old):
                r = EX.recuperar_execucao(old, self.id)
                if r:
                    recuperadas.append(r)
            self.diario.evento("trava_abandonada_recuperada", E.EXECUTANDO, {"orfa": old, "trava_movida_para": EX._rel(destino)}, "aviso")

        def cancelar(id_orfa):
            try:
                EX.pedir_cancelamento(id_orfa, "orfa_cancelada_por_" + self.id)
            except Exception:  # noqa: BLE001
                pass
        try:
            self.trava = TR.obter(EX.dir_travas(), self.programa, self.id, cfg, cancelar, recuperar, self.espera_s)
        except Exception as e:  # noqa: BLE001 — a sessão termina com registro, e o erro volta para quem chamou
            self.fechar(e)
            raise
        self.recuperadas = recuperadas
        self.diario.evento("trava_obtida", E.EXECUTANDO, {"programa": self.programa, "motivo": self.motivo, "recuperadas": recuperadas})
        threading.Thread(target=self._pulsar, daemon=True).start()
        return self

    def _pulsar(self):
        while not self._parar.wait(self.cfg["pulso_trava_s"]):
            try:
                self.trava.pulsar()
            except OSError:
                pass

    def definir_ponte(self, pid):
        if self.trava:
            self.trava.definir_ponte(pid)
            self._estado(E.EXECUTANDO, "ponte_iniciada", (pid, S.processo(pid)["criado"]))

    def fechar(self, excecao=None):
        self._parar.set()
        if self.trava is not None:
            self.trava.liberar()
            self.diario.evento("trava_liberada", E.EXECUTANDO, {"programa": self.programa})
        final = E.FALHOU if excecao is not None else E.CONCLUIDO
        self._estado(final, "fim_da_sessao")
        RG.gravar_novo(os.path.join(self.dir, "registro.json"), self.limpar({
            "esquema": ESQUEMA, "execucao": self.id, "tipo": "sessao_exclusiva", "programa": self.programa, "motivo": self.motivo,
            "estado": final, "trava_obtida": self.trava is not None, "chamadas": self.chamadas,
            "erro": repr(excecao) if excecao is not None else None, "duracao_s": round(time.time() - self.t0, 3), "fim": RG.agora_iso(),
            "aprovacao_visual": E.APROVACAO_VISUAL, "publicacao": E.PUBLICACAO}))


@contextlib.contextmanager
def exclusiva(motivo, programa="photoshop", espera_s=None):
    """trava do programa pelo tempo do bloco (espera até 'espera_s' — padrão 600 s — se outra execução estiver ativa)."""
    with _lock:
        atual = _local.get(programa)
        if atual:
            atual[1] += 1
    if atual:
        try:
            yield atual[0]
        finally:
            with _lock:
                atual[1] -= 1
        return
    s = _Sessao(programa, motivo, 600 if espera_s is None else espera_s).abrir()
    with _lock:
        _local[programa] = [s, 1]
    erro_ = None
    try:
        yield s
    except BaseException as e:
        erro_ = e
        raise
    finally:
        with _lock:
            _local.pop(programa, None)
        s.fechar(erro_)


def rodar(argv, motivo, tempo_max_s=600, programa="photoshop"):
    """subprocess.run sob a trava, com o pid da ponte registrado (uma ponte órfã é cancelada/esperada como no executor)."""
    with exclusiva(motivo, programa) as s:
        t = time.time()
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        s.definir_ponte(p.pid)
        try:
            out, err = p.communicate(timeout=tempo_max_s)
        except subprocess.TimeoutExpired:
            p.kill()                                     # só a ponte (processo nosso), nunca o Photoshop
            out, err = p.communicate()
            s.chamadas.append({"argv0": os.path.basename(argv[0]), "codigo": None, "duracao_s": round(time.time() - t, 3), "tempo_esgotado": True})
            raise
        s.chamadas.append({"argv0": os.path.basename(argv[0]), "codigo": p.returncode, "duracao_s": round(time.time() - t, 3)})
        return subprocess.CompletedProcess(argv, p.returncode, out, err)
