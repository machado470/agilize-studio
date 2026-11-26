r"""Rastreabilidade (P1.3.6): pasta própria por execução em '<raiz>\.execucoes\<id>\':
  eventos.jsonl   — um evento por linha (seq, instante, id, tipo, estado, dados), só acrescentado;
  estado.json     — estado atual (substituído de forma atômica a cada transição);
  saida.json      — pasta/nome de saída e os arquivos que JÁ existiam lá antes (para isolar só o que a execução criou);
  registro.json   — resumo final, gravado uma única vez ('x');
  incompletos\    — resultados de uma execução que não terminou bem (movidos, nunca apagados);
  pulso.txt / cancelar / simular_falha.txt — canal de controle com o programa (ES3).
Nada sensível é gravado: chaves com nome de credencial e valores com cara de chave são trocados por '[removido]';
caminhos dentro da raiz ficam relativos ('<raiz>/...') e a pasta do usuário vira '~'."""
import datetime, json, os, re

_CHAVE_SENSIVEL = re.compile(r"(?i)^(senha|password|passwd|api[_-]?key|apikey|secret|segredo|authorization|cookie|credencia\w*|access[_-]?token)$")
_VALOR_SENSIVEL = [re.compile(p) for p in (r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}", r"AKIA[0-9A-Z]{16}", r"gh[pousr]_[A-Za-z0-9]{30,}",
                                            r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")]


def agora_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


class Limpador:
    def __init__(self, raiz):
        def rx(caminho):
            partes = [x for x in re.split(r"[\\/]+", os.path.normpath(caminho)) if x]
            return re.compile(r"[\\/]+".join(re.escape(x) for x in partes), re.I)
        self._trocas = [(rx(raiz), "<raiz>"), (rx(os.path.expanduser("~")), "~")]

    def texto(self, s):
        for r in _VALOR_SENSIVEL:
            s = r.sub("[removido]", s)
        for r, troca in self._trocas:
            s = r.sub(lambda m: troca, s)
        return s

    def __call__(self, x):
        if isinstance(x, dict):
            return {k: ("[removido]" if _CHAVE_SENSIVEL.match(str(k)) else self(v)) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [self(v) for v in x]
        if isinstance(x, str):
            return self.texto(x)
        return x


def gravar_atomico(caminho, dados):
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, caminho)


def gravar_novo(caminho, dados):
    with open(caminho, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def ler(caminho, padrao=None):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


class Diario:
    """eventos de UMA execução (append-only) + estado atual."""

    def __init__(self, pasta, id_execucao, limpar, autor=None):
        self.pasta, self.id, self.limpar = pasta, id_execucao, limpar
        self.autor = autor or id_execucao               # quem escreve (outra execução pode registrar a recuperação desta)
        self.arquivo = os.path.join(pasta, "eventos.jsonl")
        self._seq = sum(1 for _ in open(self.arquivo, encoding="utf-8")) if os.path.exists(self.arquivo) else 0

    def evento(self, tipo, estado, dados=None, nivel="info"):
        self._seq += 1
        e = {"seq": self._seq, "instante": agora_iso(), "execucao": self.id, "tipo": tipo, "estado": estado, "nivel": nivel,
             "dados": self.limpar(dados or {})}
        if self.autor != self.id:
            e["registrado_por"] = self.autor
        with open(self.arquivo, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
        return e

    def estado(self, dados):
        gravar_atomico(os.path.join(self.pasta, "estado.json"), self.limpar(dados))


def eventos(pasta):
    p = os.path.join(pasta, "eventos.jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
