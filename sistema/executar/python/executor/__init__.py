"""Executor central do AGILIZE STUDIO (P1.3.6): ciclo de execução, trava por programa, recuperação e registro.
Independente de decisões criativas: recebe um trabalho pronto e um programa (hoje só o Photoshop)."""
import os as _os, sys as _sys

_RAIZ = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", ".."))
for _p in (_os.path.join(_RAIZ, "sistema", "nucleo", "python"), _os.path.join(_RAIZ, "sistema", "adaptadores", "photoshop", "python")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
