"""Apoio aos testes do executor (P1.3.6): trabalhos PEQUENOS (não é preciso montar a R5 para testar o executor),
programa falso (processo filho sem Photoshop) e utilidades. Nada aqui é usado em produção."""
import json, os, subprocess, sys, tempfile, time

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
AQUI = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(RAIZ, "sistema", "executar", "python"), os.path.join(RAIZ, "testes", "adaptador_photoshop")):
    if p not in sys.path:
        sys.path.insert(0, p)
from executor import executor as EX, programas as PG  # noqa: E402
import apoio  # noqa: E402  (PNG sintético, documento do usuário e scripts de apoio do adaptador)

RESULTADOS = os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados", "executor")   # raiz de saída já permitida
REL = "testes/adaptador_photoshop/resultados/executor"
TOKENS = apoio.TOKENS_FICTICIA
FALSO = os.path.join(AQUI, "programa_falso.py")
CARIMBO = "20261126-120000"


def pasta_teste(prefixo):
    os.makedirs(RESULTADOS, exist_ok=True)
    d = tempfile.mkdtemp(prefix=prefixo + "_", dir=RESULTADOS)
    return d, REL + "/" + os.path.basename(d)


def trabalho_pequeno(pasta_rel, nome, imagem_rel=None, blocos=4, paginas=1, luzes=0):
    """documento pequeno (400×500 por página) com formas, luzes desfocadas (deixam a execução mais lenta) e uma imagem."""
    W, H = 400, 500
    ops = [{"op": "grupo", "id": "p01-fundo-01", "nome": "FUNDO"},
           {"op": "forma", "id": "p01-base-01", "pai": "p01-fundo-01", "tipo": "retangulo", "retangulo": {"x": 0, "y": 0, "largura": W, "altura": H},
            "preenchimento": {"cor": "#1E2A2A"}, "nome": "BASE"}]
    for i in range(blocos):
        ops.append({"op": "forma", "id": "p01-bloco-%02d" % (i + 1), "pai": "p01-fundo-01", "tipo": "elipse", "nome": "BLOCO %d" % (i + 1),
                    "retangulo": {"x": 20 + (i * 37) % 300, "y": 30 + (i * 53) % 400, "largura": 60, "altura": 60}, "preenchimento": {"cor": "#2FBF9F"}})
    for i in range(luzes):
        ops.append({"op": "luz", "id": "p01-luz-%02d" % (i + 1), "pai": "p01-fundo-01", "nome": "LUZ %d" % (i + 1), "cor": "#FFFFFF",
                    "retangulo": {"x": 50 + i % 200, "y": 60, "largura": 200, "altura": 200}, "desfoque_px": 40, "opacidade": 30, "modo_mistura": "tela"})
    if imagem_rel:
        ops.append({"op": "imagem", "id": "p01-objeto-01", "pai": "p01-fundo-01", "arquivo": imagem_rel, "nome": "OBJETO",
                    "caixa": {"x": 100, "y": 150, "largura": 200, "altura": 200}})
    for p in range(2, paginas + 1):
        ops.append({"op": "forma", "id": "p%02d-base-01" % p, "pagina": p, "tipo": "retangulo", "retangulo": {"x": 0, "y": 0, "largura": W, "altura": H},
                    "preenchimento": {"cor": "#333333"}, "nome": "BASE %d" % p})
    return {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "teste-executor", "marca": {"tokens": TOKENS},
            "saida": {"pasta": pasta_rel, "nome": nome},
            "documento": {"largura": W * paginas, "altura": H, "resolucao": 72, "paginas": paginas, "fundo": "branco"},
            "previa": {"largura_max": 800, "por_pagina": True}, "operacoes": ops}


class Falso(PG.Photoshop):
    """o adaptador Photoshop de verdade (validação, gravação, classificação), mas a ponte é o programa falso."""
    nome = "falso"
    imagem_processo = "python.exe"

    def __init__(self, cenario="ok", sonda=None):
        PG.Photoshop.__init__(self)
        self.cenario = cenario
        self._sonda = sonda or {"disponivel": True, "versao": "22.5.1", "documentos_abertos": 1, "documentos_nao_salvos": 1}
        self.sondas = 0

    def sondar(self, cfg, progid=None):
        self.sondas += 1
        return dict(self._sonda)

    def comando(self, caminho, hash_, controle):
        return [sys.executable, FALSO, self.cenario, caminho, hash_, controle]


class ProgIdFalso(PG.Photoshop):
    """Photoshop de verdade, mas a sonda procura outro ProgID (falha de COM sem fechar o Photoshop)."""

    def __init__(self, progid):
        PG.Photoshop.__init__(self)
        self.PROGID = progid


def esperar_pulso(dir_exec, prefixo, limite_s=120):
    p = os.path.join(dir_exec, "pulso.txt")
    fim = time.time() + limite_s
    while time.time() < fim:
        try:
            with open(p, encoding="utf-8") as f:
                t = f.read()
            if t.split("|", 2)[-1].startswith(prefixo):
                return t
        except OSError:
            pass
        time.sleep(0.05)
    return None


def execucao_mais_nova(antes):
    base = EX.pasta_execucoes()
    fim = time.time() + 60
    while time.time() < fim:
        novas = sorted(set(x for x in os.listdir(base) if EX._ID.match(x)) - antes) if os.path.isdir(base) else []
        if novas:
            return novas[-1]
        time.sleep(0.05)
    return None


def ids_existentes():
    base = EX.pasta_execucoes()
    return set(x for x in os.listdir(base) if EX._ID.match(x)) if os.path.isdir(base) else set()


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def segurar_trava(programa, segundos):
    """outro processo segura a trava do programa (para provar a exclusão mútua). Devolve o Popen."""
    cod = ("import sys, time; sys.path.insert(0, %r)\n"
           "from executor import trava as TR, configuracao as CF, executor as EX\n"
           "c = CF.carregar(); t = TR.obter(EX.dir_travas(), %r, '20261126-000000-0000abcd', c, lambda i: None, lambda i, d: None)\n"
           "print('segurando', flush=True)\n"
           "fim = time.time() + %d\n"
           "while time.time() < fim:\n    t.pulsar(); time.sleep(1)\n"
           "t.liberar()\n") % (os.path.join(RAIZ, "sistema", "executar", "python"), programa, segundos)
    p = subprocess.Popen([sys.executable, "-c", cod], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert p.stdout.readline().decode().strip() == "segurando"
    return p
