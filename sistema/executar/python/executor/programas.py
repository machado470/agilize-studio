r"""Programas que o executor sabe controlar (P1.3.6). O executor só conversa com esta interface; ele não sabe nada de
estilo, marca ou composição (isso chega pronto no trabalho).

Interface de um programa (o futuro Illustrator implementa a mesma):
  nome, imagem_processo
  validar(trabalho, carimbo, ctx)  → (resolvido, relatorio)      validação obrigatória do adaptador (sem tocar no programa)
  ativos(resolvido)                → [caminhos absolutos]        arquivos de entrada (hash + estrutura conferidos)
  saida(resolvido)                 → (pasta, nome)
  sondar(cfg)                      → {disponivel, versao, documentos_abertos, documentos_nao_salvos, motivo?}
  gravar_trabalho(resolvido)       → (caminho, hash)
  comando(caminho, hash, controle) → argv da ponte (processo filho do executor)
  interpretar(stdout, stderr)      → resultado do programa (dict)
  classificar(caminho, resolvido, relatorio, resultado) → manifesto do adaptador
  esperados(resolvido)             → nomes finais que uma execução completa TEM de produzir
  versoes()                        → versões e hashes das configurações do adaptador"""
import hashlib, json, os, subprocess, sys
from nucleo.erros import erro

AQUI = os.path.dirname(os.path.abspath(__file__))
EXECUTAR = os.path.normpath(os.path.join(AQUI, "..", ".."))
RAIZ = os.path.normpath(os.path.join(EXECUTAR, "..", ".."))
_PS_PY = os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "python")
if _PS_PY not in sys.path:
    sys.path.insert(0, _PS_PY)


def _sha_arquivo(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Programa:
    nome = None
    imagem_processo = None

    def _nao(self, *a, **k):
        raise erro("VALOR_INVALIDO", "o programa '%s' ainda não tem adaptador" % self.nome, {"motivo": "programa_nao_implementado", "programa": self.nome})

    validar = ativos = saida = sondar = gravar_trabalho = comando = interpretar = classificar = esperados = versoes = _nao


class Photoshop(Programa):
    nome = "photoshop"
    imagem_processo = "Photoshop.exe"
    PROGID = "Photoshop.Application"
    SONDA = os.path.join(EXECUTAR, "sondar_photoshop.ps1")

    def __init__(self):
        from adaptador_photoshop import executar as EXE, validar as VAL, limites as LIM, recompor as RC
        self.EXE, self.VAL, self.LIM, self.RC = EXE, VAL, LIM, RC

    def validar(self, trabalho, carimbo, ctx=None):
        if self.RC.eh_recomposicao(trabalho):              # P1.3.7: PSDs de slide → PSD panorâmico editável
            return self.RC.validar(trabalho, carimbo)
        return self.VAL.validar(trabalho, carimbo)

    def ativos(self, resolvido):
        if self.RC.eh_recomposicao(resolvido):             # os PSDs de slide são as entradas (hash + estrutura conferidos)
            return sorted({s["arquivo"] for s in resolvido["slides"]})
        return sorted({o["arquivo"] for o in resolvido["operacoes"] if o.get("op") == "imagem" and isinstance(o.get("arquivo"), str)})

    def saida(self, resolvido):
        return os.path.normpath(resolvido["saida"]["pasta"]), resolvido["saida"]["nome"]

    def sondar(self, cfg, progid=None):
        """somente leitura e SEM abrir o programa. Um Photoshop ocupado não responde: o limite de tempo vira 'sem_resposta'."""
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", self.SONDA, "-ProgId", progid or self.PROGID],
                               capture_output=True, timeout=cfg["sonda_tempo_max_s"])
        except subprocess.TimeoutExpired:
            return {"disponivel": False, "motivo": "sem_resposta"}
        try:
            return json.loads(r.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {"disponivel": False, "motivo": "sonda_ilegivel"}

    def gravar_trabalho(self, resolvido):
        return self.EXE.gravar_trabalho(resolvido)

    def comando(self, caminho, hash_, controle):
        return self.EXE.comando(caminho, hash_, controle)

    def interpretar(self, stdout, stderr):
        return self.EXE.interpretar(stdout, stderr)

    def classificar(self, caminho, resolvido, rel, res):
        return self.EXE.classificar(caminho, resolvido, rel, res)

    def esperados(self, resolvido):
        n, pv = resolvido["saida"]["nome"], resolvido.get("previa") or {}
        nomes = [n + ".psd", n + ".previa.jpg"]
        if pv.get("por_pagina", True) and resolvido["documento"]["paginas"] > 1:
            lista = pv["paginas"] if "paginas" in pv else range(1, resolvido["documento"]["paginas"] + 1)   # P1.3.7: só as pedidas
            nomes += ["%s.pagina-%02d.jpg" % (n, i) for i in lista]
        return sorted(nomes)

    def versoes(self):
        lim = self.LIM.carregar()
        contrato = os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "contratos", "trabalho-photoshop.v1.json")
        return {"adaptador": "photoshop", "limites_versao": lim.get("versao"), "limites_sha256": _sha_arquivo(self.LIM.ARQUIVO)[:16],
                "contrato_trabalho_sha256": _sha_arquivo(contrato)[:16],
                "es3_sha256": _sha_arquivo(os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "jsx", "ps-executar.jsx"))[:16],
                "es3_recompor_sha256": _sha_arquivo(os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "jsx", "ps-recompor.jsx"))[:16],
                "contrato_recomposicao_sha256": _sha_arquivo(self.RC.CONTRATO)[:16]}


class Illustrator(Programa):
    """P1.3.6: só a vaga na interface. Nenhuma integração com o Illustrator nesta etapa (o programa não é aberto)."""
    nome = "illustrator"
    imagem_processo = "Illustrator.exe"


PROGRAMAS = {"photoshop": Photoshop, "illustrator": Illustrator}


def obter(nome):
    if nome not in PROGRAMAS:
        raise erro("VALOR_INVALIDO", "programa desconhecido: %s" % nome, {"motivo": "programa_desconhecido", "programas": sorted(PROGRAMAS)})
    return PROGRAMAS[nome]()
