r"""Exclusão mútua por programa Adobe (P1.3.6): no máximo UMA execução por programa ao mesmo tempo.

Trava = arquivo '<execucoes>\_travas\<programa>.trava', criado com O_EXCL (atômico no NTFS). Ela guarda o pid (e o
instante de início) do controlador e da ponte COM, mais um pulso renovado durante a execução.

Avaliação de uma trava existente (nunca se toma a trava de quem está vivo):
  · em 'intervencao_humana'                     → recusa: só uma pessoa libera (executar.py liberar);
  · controlador vivo e pulsando                 → ocupada (espera 'espera_trava_s' ou recusa);
  · controlador vivo e SEM pulso há muito tempo → sem resposta: recusa e pede intervenção humana;
  · controlador morto, ponte COM ainda viva     → a execução órfã ainda roda no programa: pede o cancelamento
                                                   cooperativo dela e espera; se não parar, intervenção humana;
  · controlador e ponte mortos                  → ABANDONADA: a trava é movida (não apagada) para _travas\abandonadas
                                                   e devolvida ao executor, que marca a execução órfã como interrompida.
Uma trava ilegível (corrompida) só é considerada abandonada depois de 'trava_sem_pulso_s' sem modificação."""
import json, os, threading, time
from nucleo.erros import erro
from . import sistema as S

ESQUEMA = "agilize-studio/trava-executor@1"


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) and d.get("esquema") == ESQUEMA else None
    except (OSError, ValueError):
        return None


def _gravar_atomico(caminho, dados):
    tmp = caminho + ".%d.tmp" % os.getpid()
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, caminho)


class Trava:
    """P1.3.7: pulsar, marcar e liberar são mutuamente exclusivos (mutex) e, depois de liberada, a trava NUNCA mais é
    gravada. Antes, o pulso (outra linha de execução) podia conferir 'é minha', a liberação apagar o arquivo e o
    pulso regravá-lo logo em seguida — a trava 'ressuscitava' com o dono vivo e sem pulso (achado da P1.3.7)."""
    def __init__(self, caminho, dados):
        self.caminho, self.dados = caminho, dados
        self._mutex = threading.Lock()
        self._liberada = False

    def _minha(self):
        d = _ler(self.caminho)
        return d is not None and d.get("execucao") == self.dados["execucao"]

    def pulsar(self, agora=None):
        with self._mutex:
            if self._liberada or not self._minha():
                return False
            self.dados["pulso"] = agora if agora is not None else time.time()
            _gravar_atomico(self.caminho, self.dados)
            return True

    def definir_ponte(self, pid):
        p = S.processo(pid)
        with self._mutex:
            self.dados["pid_ponte"], self.dados["pid_ponte_criado"] = pid, p["criado"]
        return self.pulsar()

    def marcar_intervencao(self, motivo):
        """a trava fica PRESA até uma pessoa conferir o programa e liberar (nunca é recuperada sozinha)."""
        with self._mutex:
            if self._liberada or not self._minha():
                return False
            self.dados.update(estado="intervencao_humana", motivo=motivo, pulso=time.time())
            _gravar_atomico(self.caminho, self.dados)
            return True

    def liberar(self):
        with self._mutex:
            if self._liberada:
                return False
            if self._minha() and self.dados.get("estado") == "ativa":
                self._liberada = True                     # antes de apagar: nenhum pulso grava depois daqui
                os.remove(self.caminho)
                return True
            return False


def caminho_trava(dir_travas, programa):
    return os.path.join(dir_travas, programa + ".trava")


def avaliar(info, cfg, agora=None, mtime=None):
    """classifica uma trava existente: 'ocupada' | 'sem_resposta' | 'intervencao_humana' | 'orfa_ativa' | 'abandonada'."""
    agora = agora if agora is not None else time.time()
    if info is None:                                   # ilegível: só abandonada depois de um bom tempo parada
        return "abandonada" if mtime is not None and agora - mtime > cfg["trava_sem_pulso_s"] else "ocupada"
    if info.get("estado") == "intervencao_humana":
        return "intervencao_humana"
    if info.get("maquina") != S.maquina():
        return "ocupada"                                # outra máquina: não dá para conferir processos — nunca tomar
    if S.mesmo_processo_vivo(info.get("pid"), info.get("pid_criado")):
        return "sem_resposta" if agora - float(info.get("pulso", 0)) > cfg["trava_sem_pulso_s"] else "ocupada"
    if info.get("pid_ponte") and S.mesmo_processo_vivo(info["pid_ponte"], info.get("pid_ponte_criado")):
        return "orfa_ativa"
    return "abandonada"


def obter(dir_travas, programa, execucao, cfg, pedir_cancelamento, ao_recuperar, espera_s=None, relogio=time.time):
    """obtém a trava do programa ou lança erro estruturado. 'pedir_cancelamento(execucao_orfa)' pede o cancelamento
    cooperativo de uma execução órfã; 'ao_recuperar(info, destino)' é chamado quando uma trava abandonada é recuperada."""
    os.makedirs(dir_travas, exist_ok=True)
    caminho = caminho_trava(dir_travas, programa)
    espera_s = cfg["espera_trava_s"] if espera_s is None else espera_s
    limite = relogio() + espera_s
    while True:
        dados = {"esquema": ESQUEMA, "programa": programa, "execucao": execucao, "estado": "ativa", "maquina": S.maquina(),
                 "pid": os.getpid(), "pid_criado": S.processo(os.getpid())["criado"], "pid_ponte": None, "pid_ponte_criado": None,
                 "inicio": relogio(), "pulso": relogio()}
        try:
            fd = os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            fd = None
        if fd is not None:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
            return Trava(caminho, dados)
        info = _ler(caminho)
        try:
            mtime = os.path.getmtime(caminho)
        except OSError:
            continue                                     # sumiu entre o O_EXCL e a leitura: tenta de novo
        situacao = avaliar(info, cfg, relogio(), mtime)
        ctx = {"programa": programa, "execucao_dona": (info or {}).get("execucao"), "situacao": situacao}
        if situacao == "intervencao_humana":
            raise erro("ERRO_EXTERNO", "o %s está travado aguardando intervenção humana (confira o programa e libere a trava)" % programa,
                       dict(ctx, motivo="intervencao_humana", motivo_original=info.get("motivo")))
        if situacao == "sem_resposta":
            raise erro("ERRO_EXTERNO", "outra execução segura a trava do %s sem dar sinal de vida: intervenção humana necessária" % programa,
                       dict(ctx, motivo="trava_sem_resposta"))
        if situacao == "orfa_ativa":
            pedir_cancelamento(info["execucao"])
            fim = relogio() + cfg["cancelamento_espera_s"]
            while relogio() < fim and S.mesmo_processo_vivo(info["pid_ponte"], info.get("pid_ponte_criado")):
                time.sleep(0.5)
            if S.mesmo_processo_vivo(info["pid_ponte"], info.get("pid_ponte_criado")):
                info.update(estado="intervencao_humana", motivo="execucao_orfa_nao_parou")
                try:
                    _gravar_atomico(caminho, info)
                except OSError:
                    pass
                raise erro("ERRO_EXTERNO", "uma execução órfã ainda ocupa o %s e não atendeu ao cancelamento: intervenção humana" % programa,
                           dict(ctx, motivo="execucao_orfa_nao_parou"))
            continue                                     # a órfã parou: na próxima volta a trava é avaliada como abandonada
        if situacao == "abandonada":
            destino_dir = os.path.join(dir_travas, "abandonadas")
            os.makedirs(destino_dir, exist_ok=True)
            destino = os.path.join(destino_dir, "%s.%s.%d.trava" % (programa, (info or {}).get("execucao", "ilegivel"), int(relogio() * 1000)))
            try:
                os.replace(caminho, destino)             # atômico: se outro executor recuperou antes, falha e tenta de novo
            except FileNotFoundError:
                continue
            ao_recuperar(info, destino)
            continue
        # ocupada
        if relogio() >= limite:
            raise erro("VALOR_INVALIDO", "o %s já está em uso por outra execução (execuções simultâneas são proibidas)" % programa,
                       dict(ctx, motivo="programa_ocupado"))
        time.sleep(min(1.0, max(0.05, limite - relogio())))


def liberar_manual(dir_travas, programa, motivo):
    """uma PESSOA conferiu o programa e libera a trava: ela é movida (nunca apagada) para _travas\\abandonadas.
    Recusa se o controlador dono ainda estiver vivo e pulsando (uma execução ativa)."""
    caminho = caminho_trava(dir_travas, programa)
    info = _ler(caminho)
    if not os.path.exists(caminho):
        return None
    if info and info.get("estado") == "ativa" and info.get("maquina") == S.maquina() and S.mesmo_processo_vivo(info.get("pid"), info.get("pid_criado")) \
            and time.time() - float(info.get("pulso", 0)) < 60:
        raise erro("VALOR_INVALIDO", "a trava pertence a uma execução ativa: cancele-a em vez de liberar", {"motivo": "execucao_ativa", "execucao": info.get("execucao")})
    destino_dir = os.path.join(dir_travas, "abandonadas")
    os.makedirs(destino_dir, exist_ok=True)
    destino = os.path.join(destino_dir, "%s.%s.%d.liberada.trava" % (programa, (info or {}).get("execucao", "ilegivel"), int(time.time() * 1000)))
    os.replace(caminho, destino)
    with open(destino + ".motivo.txt", "x", encoding="utf-8", newline="\n") as f:
        f.write(motivo.strip() + "\n")
    return destino
