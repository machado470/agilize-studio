"""Resolução de tokens de identidade. Lê o tokens.json GERADO por sistema\\identidade (não relê marca.json,
não duplica o gerador). Cada resolvedor serve UMA marca e, no máximo, UMA campanha.

Ordem: token da campanha escolhida ('camp-<id>-<nome>') → token da marca ('<nome>') → provisório
('prov-<nome>', só com permitir_provisorio). Regras da marca (camada 'padrao...') nunca são substituídas
pela campanha: a tentativa vira REGRA_DA_MARCA_PROTEGIDA ao criar o resolvedor."""
import copy, re
from .erros import erro
from . import validacao as v
from .jsonc import numero_texto

CAMADAS = ["oficial", "padrao", "padrao (proposto)", "campanha", "provisorio"]
CATEGORIAS_DE_CAMPANHA = ("cor-", "fonte-")   # únicas famílias que o gerador (sistema\identidade) cria por campanha
_NOME = re.compile(r"[a-z0-9][a-z0-9-]*")
_REF_INTEIRA = re.compile(r"\{([a-z0-9][a-z0-9-]*)\}")
_REF = re.compile(r"\{([a-z0-9][a-z0-9-]*)\}")


class Resolvedor:
    def __init__(self, dados, opcoes=None):
        v.objeto(dados, "tokens_json", ["marca", "tokens"])
        self._marca = v.texto(dados["marca"], "tokens_json.marca", True)
        v.objeto(dados["tokens"], "tokens_json.tokens")
        self._t = copy.deepcopy(dados["tokens"])          # cópia: ninguém altera a marca por fora
        for k, t in self._t.items():
            v.objeto(t, "token '%s'" % k, ["valor", "camada"])
            v.um_de(t["camada"], "token '%s'.camada" % k, CAMADAS)
        op = opcoes or {}
        v.objeto(op, "opcoes")
        self._prov = bool(op.get("permitir_provisorio", False))
        self._camp = op.get("campanha")
        self._pref = None
        if self._camp is not None:
            v.texto(self._camp, "opcoes.campanha", True)
            self._pref = "camp-" + self._camp + "-"
            mine = [k for k in self._t if k.startswith(self._pref)]
            if not mine:
                raise erro("CAMPANHA_INEXISTENTE", "a marca '%s' não tem a campanha '%s'" % (self._marca, self._camp),
                           {"marca": self._marca, "campanha": self._camp})
            for k in mine:
                base = k[len(self._pref):]
                if base in self._t and self._t[base]["camada"].startswith("padrao"):
                    raise erro("REGRA_DA_MARCA_PROTEGIDA", "a campanha '%s' tenta substituir '%s'" % (self._camp, base),
                               {"campanha": self._camp, "token": base})
            # P1.3.2a: o gerador só cria 'camp-<id>-cor-*' e 'camp-<id>-fonte-*'. Outro resto (ex.: 'camp-v3-x-cor-a'
            # pedido como campanha 'v3') indica outra campanha cujo id começa por este: ambíguo → recusa, não adivinha.
            for k in mine:
                if not k[len(self._pref):].startswith(CATEGORIAS_DE_CAMPANHA):
                    raise erro("CONFIG_INVALIDA", "token '%s' torna a campanha '%s' ambígua (outra campanha com id que começa por '%s-'?)"
                               % (k, self._camp, self._camp), {"campanha": self._camp, "token": k, "motivo": "campanha_ambigua"})

    def marca(self):
        return self._marca

    def campanha(self):
        return self._camp

    def detalhe(self, nome):
        v.texto(nome, "nome", True)
        if not _NOME.fullmatch(nome):
            raise erro("VALOR_INVALIDO", "nome de token inválido: %s" % nome, {"nome": nome})
        if nome.startswith("camp-") or nome.startswith("prov-"):
            raise erro("VALOR_INVALIDO", "peça pelo nome base; campanha e provisório são escolhidos nas opções",
                       {"nome": nome})
        chave = None
        if self._pref and (self._pref + nome) in self._t:
            chave = self._pref + nome
        elif nome in self._t and self._t[nome]["camada"] not in ("campanha", "provisorio"):
            chave = nome
        elif ("prov-" + nome) in self._t:
            if not self._prov:
                raise erro("TOKEN_PROVISORIO", "'%s' só existe como provisório" % nome, {"nome": nome, "marca": self._marca})
            chave = "prov-" + nome
        if chave is None:
            raise erro("TOKEN_INEXISTENTE", "'%s' não existe na marca '%s'" % (nome, self._marca), {"nome": nome, "marca": self._marca})
        t = self._t[chave]
        return {"nome": nome, "chave": chave, "valor": copy.deepcopy(t["valor"]), "tipo": t.get("tipo"),
                "camada": t["camada"], "origem": t.get("origem", "")}

    def valor(self, nome):
        return self.detalhe(nome)["valor"]

    def existe(self, nome):
        try:
            self.detalhe(nome); return True
        except Exception:  # noqa: BLE001
            return False

    def nomes(self):
        out = set()
        for k, t in self._t.items():
            if self._pref and k.startswith(self._pref):
                out.add(k[len(self._pref):])
            elif t["camada"] not in ("campanha", "provisorio"):
                out.add(k)
            elif self._prov and k.startswith("prov-"):
                out.add(k[len("prov-"):])
        return sorted(out)

    def resolver_referencias(self, obj):
        """'{nome}' sozinho → valor com o tipo original; '{nome}' dentro de um texto → valor como texto."""
        if isinstance(obj, dict):
            return {k: self.resolver_referencias(x) for k, x in obj.items()}
        if isinstance(obj, list):
            return [self.resolver_referencias(x) for x in obj]
        if isinstance(obj, str):
            m = _REF_INTEIRA.fullmatch(obj)
            if m:
                return self.valor(m.group(1))
            return _REF.sub(lambda mm: _como_texto(self.valor(mm.group(1))), obj)
        return copy.deepcopy(obj)


def _como_texto(x):
    if isinstance(x, str):
        return x
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return numero_texto(x)
    raise erro("TIPO_INVALIDO", "token não textual dentro de um texto", {"valor": repr(x)})


def criar_resolvedor(dados, opcoes=None):
    return Resolvedor(dados, opcoes)
