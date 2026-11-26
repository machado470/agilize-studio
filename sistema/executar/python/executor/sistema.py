"""Consultas ao sistema operacional (só biblioteca padrão; Windows por ctypes): processo vivo, memória livre, disco livre.
Nada aqui encerra programas da Adobe: o executor só pode encerrar o PRÓPRIO processo filho (a ponte COM)."""
import ctypes, os, shutil, socket, subprocess, sys

_WIN = sys.platform == "win32"
if _WIN:
    from ctypes import wintypes as W
    _K = ctypes.WinDLL("kernel32", use_last_error=True)
    _K.OpenProcess.restype = W.HANDLE
    _K.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    _K.GetExitCodeProcess.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
    _K.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
    _K.CloseHandle.argtypes = [W.HANDLE]

    class _MEM(ctypes.Structure):
        _fields_ = [("dwLength", W.DWORD), ("dwMemoryLoad", W.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

_STILL_ACTIVE = 259
_ACESSO_NEGADO = 5


def maquina():
    return socket.gethostname()


def processo(pid):
    """{'vivo': bool, 'criado': int|None}. 'criado' (instante de início do processo) distingue um pid reutilizado.
    Sem permissão para consultar, o processo é tratado como VIVO (conservador: nunca toma a trava de alguém ativo)."""
    if not pid:
        return {"vivo": False, "criado": None}
    if not _WIN:                                    # fora do Windows: só existência (o motor roda no Windows)
        try:
            os.kill(int(pid), 0)
            return {"vivo": True, "criado": None}
        except OSError:
            return {"vivo": False, "criado": None}
    h = _K.OpenProcess(0x1000, False, int(pid))     # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return {"vivo": ctypes.get_last_error() == _ACESSO_NEGADO, "criado": None}
    try:
        cod = W.DWORD()
        _K.GetExitCodeProcess(h, ctypes.byref(cod))
        c, e, k, u = W.FILETIME(), W.FILETIME(), W.FILETIME(), W.FILETIME()
        criado = None
        if _K.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            criado = (c.dwHighDateTime << 32) | c.dwLowDateTime
        return {"vivo": cod.value == _STILL_ACTIVE, "criado": criado}
    finally:
        _K.CloseHandle(h)


def mesmo_processo_vivo(pid, criado):
    """o processo 'pid' ainda é o MESMO que começou em 'criado' e está vivo?"""
    p = processo(pid)
    if not p["vivo"]:
        return False
    return criado is None or p["criado"] is None or p["criado"] == criado


def memoria_livre_mb():
    if not _WIN:
        return None
    m = _MEM(); m.dwLength = ctypes.sizeof(_MEM)
    if not _K.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None
    return {"livre_mb": round(m.ullAvailPhys / 1048576.0), "total_mb": round(m.ullTotalPhys / 1048576.0), "carga_pct": m.dwMemoryLoad}


def disco_livre_mb(caminho):
    p = os.path.abspath(caminho)
    while not os.path.exists(p):                    # a pasta de saída pode ainda não existir: mede o volume dela
        q = os.path.dirname(p)
        if q == p:
            break
        p = q
    u = shutil.disk_usage(p)
    return {"livre_mb": round(u.free / 1048576.0), "total_mb": round(u.total / 1048576.0)}


def processos_com_nome(imagem):
    """quantos processos com esse nome de imagem existem (ex.: 'Photoshop.exe'); None se não foi possível consultar."""
    if not _WIN:
        return None
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % imagem, "/FO", "CSV", "/NH"], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    linhas = [l for l in r.stdout.decode("mbcs", "replace").splitlines() if l.lower().startswith('"%s"' % imagem.lower())]
    return len(linhas)
