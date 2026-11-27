r"""Identificação SEGURA dos arquivos de fonte (P1.3.8).

O Photoshop escolhe a fonte pelo NOME POSTSCRIPT interno (tabela 'name', registro 6), não pelo nome do arquivo.
Na P1.3.7 o arquivo era procurado pelo nome ('Familia-Peso' → Familia-Peso.otf); isso falha para fontes instaladas
com outro nome de arquivo (fontes do sistema costumam usar nomes curtos, como 'famb.ttf') e não detecta duas instalações diferentes da
mesma fonte. Aqui o índice é montado lendo a tabela 'name' de cada arquivo instalado:

  · pastas de fontes do Windows (sistema e do usuário) e os caminhos registrados em
    HKLM/HKCU\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts (fontes instaladas fora das pastas);
  · .ttf, .otf, .ttc e .otc (coleções: cada face é lida);
  · resolver(nome_ps) → {'estado': 'identificada' | 'nao_localizada' | 'ambigua', ...}:
      identificada   — exatamente UM conteúdo (SHA-256) tem esse nome PostScript;
      nao_localizada — nenhum arquivo instalado tem esse nome (o Photoshop usaria uma substituta ou o nome falha);
      ambigua        — dois ou mais arquivos DIFERENTES têm o mesmo nome PostScript: não dá para saber qual o
                       Photoshop carregou. Cópias idênticas (mesmo SHA-256) não são ambíguas.
Uma fonte que não é 'identificada' é uma dependência NÃO IDENTIFICÁVEL: o cache do slide é invalidado e o slide
é sempre remontado (cache.conferir → 'dependencia_nao_identificada').
Só a biblioteca padrão do Python (struct, winreg); nada é instalado nem modificado."""
import os, struct

_cache = {}


def pastas_padrao():
    return [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts")]


def _registradas():
    """caminhos absolutos registrados no Windows (podem estar fora das pastas de fontes)."""
    out = []
    try:
        import winreg
    except ImportError:
        return out
    chave = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(raiz, chave) as k:
                i = 0
                while True:
                    try:
                        _nome, valor, _t = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    i += 1
                    if isinstance(valor, str) and os.path.isabs(valor):
                        out.append(valor)
        except OSError:
            continue
    return out


def _nomes_ps(dados, inicio):
    """nomes PostScript (registro 6) de UMA face cujo diretório de tabelas começa em 'inicio'."""
    num = struct.unpack_from(">H", dados, inicio + 4)[0]
    for i in range(num):
        tag, _chk, off, _ln = struct.unpack_from(">4sIII", dados, inicio + 12 + 16 * i)
        if tag != b"name":
            continue
        _fmt, cont, base = struct.unpack_from(">HHH", dados, off)
        nomes = set()
        for j in range(cont):
            plat, enc, _lang, nid, ln, o = struct.unpack_from(">HHHHHH", dados, off + 6 + 12 * j)
            if nid != 6:
                continue
            b = dados[off + base + o: off + base + o + ln]
            try:
                if plat == 3 or plat == 0:
                    nomes.add(b.decode("utf-16-be").strip("\x00").strip())
                elif plat == 1 and enc == 0:
                    nomes.add(b.decode("mac_roman").strip("\x00").strip())
            except UnicodeDecodeError:
                continue
        return sorted(n for n in nomes if n)
    return []


def ler_nomes(caminho):
    """[(indice_face, nome_ps), ...] de um arquivo de fonte; [] se não for uma fonte legível."""
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except OSError:
        return []
    try:
        if dados[:4] in (b"ttcf",):
            n = struct.unpack_from(">I", dados, 8)[0]
            faces = [struct.unpack_from(">I", dados, 12 + 4 * i)[0] for i in range(n)]
        elif dados[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
            faces = [0]
        else:
            return []
        return [(i, nome) for i, ini in enumerate(faces) for nome in _nomes_ps(dados, ini)]
    except struct.error:
        return []


def _sha(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def indice(pastas=None, registradas=True):
    """{nome_ps: [{'arquivo','caminho','face','sha256'}]} — memorizado pela lista de arquivos (caminho, tamanho, mtime);
    o SHA-256 é calculado só para os candidatos de um nome pedido (resolver)."""
    pastas = list(pastas) if pastas is not None else pastas_padrao()
    arquivos = {}                                   # normcase → caminho original
    for d in pastas:
        if os.path.isdir(d):
            for n in os.listdir(d):
                if n.lower().endswith((".ttf", ".otf", ".ttc", ".otc")):
                    p = os.path.join(d, n)
                    arquivos.setdefault(os.path.normcase(p), p)
    if registradas:
        for p in _registradas():
            if p.lower().endswith((".ttf", ".otf", ".ttc", ".otc")) and os.path.isfile(p):
                arquivos.setdefault(os.path.normcase(p), p)
    assinatura = tuple(sorted((a, os.stat(a).st_size, os.stat(a).st_mtime_ns) for a in arquivos.values() if os.path.isfile(a)))
    if _cache.get("assinatura") == assinatura:
        return _cache["indice"]
    idx = {}
    for a, _tam, _mt in assinatura:
        for face, nome in ler_nomes(a):
            idx.setdefault(nome, []).append({"arquivo": os.path.basename(a), "caminho": a, "face": face, "sha256": None})
    _cache.update(assinatura=assinatura, indice=idx)
    return idx


def resolver(nome_ps, pastas=None, registradas=True):
    """estado da fonte pelo nome PostScript EXATO (o Photoshop diferencia maiúsculas)."""
    cands = indice(pastas, registradas).get(nome_ps, [])
    for c in cands:
        if c["sha256"] is None:
            c["sha256"] = _sha(c["caminho"])
    shas = sorted({(c["sha256"], c["face"]) for c in cands})
    if not cands:
        return {"estado": "nao_localizada", "nome_ps": nome_ps, "arquivo": None, "sha256": None, "candidatos": []}
    if len(shas) > 1:
        return {"estado": "ambigua", "nome_ps": nome_ps, "arquivo": None, "sha256": None,
                "candidatos": sorted({c["arquivo"] + ("#%d" % c["face"] if c["face"] else "") + ":" + c["sha256"][:12] for c in cands})}
    c = sorted(cands, key=lambda r: r["caminho"])[0]
    return {"estado": "identificada", "nome_ps": nome_ps, "arquivo": c["arquivo"], "face": c["face"], "sha256": c["sha256"],
            "copias_identicas": len(cands)}
