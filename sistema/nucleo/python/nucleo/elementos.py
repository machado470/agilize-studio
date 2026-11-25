"""Identificação e organização de elementos. Id estável 'pNN-<papel>-NN' (vira o nome da camada):
a regressão pareia camadas por caminho, então nomes estáveis e únicos evitam pareamento errado
(limitação registrada na P1.3.1). O registro recusa duplicatas e lista em ordem determinística."""
import copy, re
from .erros import erro
from . import validacao as v

# dobra de acentos explícita (não usa unicodedata: precisa dar o mesmo resultado no ES3)
_DE = u"ÁÀÂÃÄÅáàâãäåÇçÉÈÊËéèêëÍÌÎÏíìîïÑñÓÒÔÕÖØóòôõöøÚÙÛÜúùûüÝýÿ"
_PARA = u"AAAAAAaaaaaaCcEEEEeeeeIIIIiiiiNnOOOOOOooooooUUUUuuuuYyy"
_DOBRA = dict(zip(_DE, _PARA))
_ID = re.compile(r"p(\d{2,})-([a-z0-9]+(?:-[a-z0-9]+)*)-(\d{2,})")


def slug(texto):
    v.texto(texto, "texto")
    s = "".join(_DOBRA.get(c, c) for c in texto)
    s = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if not s:
        raise erro("VALOR_INVALIDO", "texto sem letras ou números utilizáveis", {"texto": texto})
    return s


def _dois(n):
    return ("0" + str(int(n))) if n < 10 else str(int(n))


def id_elemento(pagina, papel, indice):
    v.inteiro(pagina, "pagina", 1); v.inteiro(indice, "indice", 1)
    return "p%s-%s-%s" % (_dois(pagina), slug(papel), _dois(indice))


def ler_id(i):
    v.texto(i, "id")
    m = _ID.fullmatch(i)
    if not m:
        raise erro("ID_INVALIDO", "id fora do padrão pNN-papel-NN: %s" % i, {"id": i})
    return {"pagina": int(m.group(1)), "papel": m.group(2), "indice": int(m.group(3))}


class Registro:
    def __init__(self):
        self._e = {}

    def registrar(self, elemento):
        v.objeto(elemento, "elemento", ["id"])
        info = ler_id(elemento["id"])
        if elemento["id"] in self._e:
            raise erro("ELEMENTO_DUPLICADO", "id já registrado: %s" % elemento["id"], {"id": elemento["id"]})
        z = elemento.get("z", 0)
        v.inteiro(z, "elemento.z")
        e = copy.deepcopy(elemento); e["z"] = z; e["pagina"] = info["pagina"]; e["papel"] = info["papel"]
        self._e[e["id"]] = e
        return copy.deepcopy(e)

    def obter(self, i):
        v.texto(i, "id")
        if i not in self._e:
            raise erro("ELEMENTO_INEXISTENTE", "id não registrado: %s" % i, {"id": i})
        return copy.deepcopy(self._e[i])

    def listar(self):
        """ordem determinística: página, depois z (de baixo para cima), depois id."""
        return [copy.deepcopy(e) for e in sorted(self._e.values(), key=lambda e: (e["pagina"], e["z"], e["id"]))]

    def por_pagina(self):
        out = {}
        for e in self.listar():
            out.setdefault("p" + _dois(e["pagina"]), []).append(e["id"])
        return out

    def quantidade(self):
        return len(self._e)


def criar_registro():
    return Registro()
