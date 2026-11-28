r"""Três níveis de igualdade entre dois PSDs (P1.3.8) — somente leitura, sem Photoshop (biblioteca padrão + Pillow).

  1. BINÁRIA     — SHA-256 do arquivo inteiro. Raramente vale entre duas execuções: o Photoshop grava metadados
                   legítimos que mudam a cada salvamento.
  2. ESTRUTURAL  — o DOCUMENTO: cabeçalho (tamanho, canais, profundidade, modo de cor), perfil ICC, resolução e, por
                   camada, nome, ordem, caixa, registro (modo de mesclagem, opacidade, recorte, visibilidade), máscaras,
                   texto (TySh), vetores (vmsk/vogk), efeitos e objetos inteligentes — com os METADADOS VOLÁTEIS
                   neutralizados (lista abaixo). Também o inventário semântico do adaptador, quando informado.
  3. PIXELS      — a imagem composta que o Photoshop salva no PSD (lida pelo Pillow; confere byte a byte com a página
                   renderizada pelo próprio Photoshop) comparada byte a byte, por página, SEM tolerância; e os pixels
                   de cada camada (SHA-256 dos canais).

Metadados voláteis (evidência da P1.3.8: duas montagens completas da R5 com pixels idênticos diferem SÓ nisto):
  · recursos XMP (datas, DocumentID, InstanceID, histórico), IPTC, EXIF e o resumo de legenda (MD5 do IPTC);
  · recurso de fatias (identificadores do documento);
  · por camada: 'shmd' (layerTime: instante de criação), identificadores de instância dos objetos inteligentes
    ('SoLd'/'PlLd': UUID aleatório por colocação; o resto do bloco é comparado);
  · 'fxrp' (ponto de referência dos efeitos, double): diferenças < 1e-6 px são ruído de ponto flutuante.
  · 'lyid', 1044 (ids de camada) e 1069 (seleção de camadas): números internos atribuídos na ordem de criação; a
    identidade das camadas é o NOME (contrato do adaptador). Uma montagem em outra ordem muda os ids, não o documento.
  · 'TextIndex' dentro do 'TySh' (posição do texto na lista global do documento) e o bloco global 'Txt2' (o armazém de
    texto do documento, derivado dos 'TySh' das camadas): o 'Txt2' só é tratado como volátil quando TODOS os 'TySh'
    são iguais fora do índice — qualquer mudança de conteúdo, fonte, tamanho ou posição de texto continua estrutural.
Nada mais é ignorado; uma diferença fora desta lista é ESTRUTURAL ou de PIXELS e aparece no relatório."""
import functools, hashlib, re, struct

RECURSOS = {1005: "resolucao", 1010: "cor_de_fundo", 1024: "camada_alvo", 1026: "grupos_de_camadas", 1028: "iptc",
            1032: "guias", 1036: "miniatura", 1037: "angulo_global", 1039: "perfil_icc", 1044: "ids_de_camadas",
            1049: "altitude_global", 1050: "fatias", 1054: "urls", 1057: "versao", 1058: "exif", 1060: "xmp",
            1061: "resumo_de_legenda", 1062: "escala_de_impressao", 1064: "proporcao_de_pixel", 1069: "selecao_de_camadas",
            1072: "grupos_ativos", 1077: "canais_de_exibicao", 1080: "contagem", 1082: "info_de_impressao",
            1083: "estilo_de_impressao", 1088: "descritor_de_caminho", 2999: "caminho_de_recorte", 4000: "plugin",
            7000: "imageready_vars", 7001: "imageready_dados", 8000: "lightroom", 10000: "flags_de_impressao"}
RECURSOS_VOLATEIS = {1028, 1050, 1058, 1060, 1061, 1044, 1069, 1024}
BLOCOS_VOLATEIS = {"shmd", "lyid"}
_UUID_A = re.compile(rb"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_UUID_U = re.compile(rb"(?:\x00[0-9a-f]){8}\x00-(?:\x00[0-9a-f]){4}\x00-(?:\x00[0-9a-f]){4}\x00-(?:\x00[0-9a-f]){4}\x00-(?:\x00[0-9a-f]){12}")
_XMP = re.compile(rb"<([A-Za-z]+:[A-Za-z]+)>([^<]{0,200})</\1>|([A-Za-z]+:[A-Za-z]+)=\"([^\"]{0,200})\"")


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _ler(caminho):
    with open(caminho, "rb") as f:
        d = f.read()
    if d[:4] != b"8BPS":
        raise ValueError("não é PSD: %s" % caminho)
    return d


def _pascal(b, o, alinhamento):
    n = b[o]; t = 1 + n
    while t % alinhamento:
        t += 1
    return b[o + 1:o + 1 + n], o + t


_GRANDES = {"LMsk", "Lr16", "Lr32", "Layr", "Mt16", "Mt32", "Mtrn", "Alph", "FMsk", "lnk2", "FEid", "FXid", "PxSD"}


def _blocos(b, o, fim, v2):
    out = []
    while o + 12 <= fim and b[o:o + 4] in (b"8BIM", b"8B64"):
        k = b[o + 4:o + 8].decode("latin-1")
        if v2 and k in _GRANDES:
            n = int.from_bytes(b[o + 8:o + 16], "big"); ini = o + 16
        else:
            n, = struct.unpack_from(">I", b, o + 8); ini = o + 12
        out.append((k, b[ini:ini + n]))
        o = ini + n
    return out


def ler(caminho):
    """estrutura completa do PSD (cabeçalho, recursos, camadas com blocos e pixels, blocos globais, imagem composta)."""
    d = _ler(caminho)
    versao, = struct.unpack_from(">H", d, 4)
    canais, altura, largura, prof, modo = struct.unpack_from(">HIIHH", d, 12)
    o = 26
    n, = struct.unpack_from(">I", d, o); cor = d[o + 4:o + 4 + n]; o += 4 + n
    n, = struct.unpack_from(">I", d, o); rec = d[o + 4:o + 4 + n]; o += 4 + n
    lm = 8 if versao == 2 else 4
    tam = int.from_bytes(d[o:o + lm], "big"); ini_lm = o + lm; fim_lm = ini_lm + tam
    imagem = d[fim_lm:]
    recursos, i = [], 0
    while i + 12 <= len(rec) and rec[i:i + 4] == b"8BIM":
        rid, = struct.unpack_from(">H", rec, i + 4)
        _nome, j = _pascal(rec, i + 6, 2)
        ln, = struct.unpack_from(">I", rec, j)
        recursos.append((rid, rec[j + 4:j + 4 + ln]))
        i = j + 4 + ln + (ln % 2)
    camadas, globais = [], []
    if tam:
        li_tam = int.from_bytes(d[ini_lm:ini_lm + lm], "big"); p = ini_lm + lm; fim_li = p + li_tam
        cont = abs(struct.unpack_from(">h", d, p)[0]) if li_tam else 0
        p += 2
        for _ in range(cont):
            topo, esq, base, dir_ = struct.unpack_from(">iiii", d, p); p += 16
            nc, = struct.unpack_from(">H", d, p); p += 2
            chs = []
            for _c in range(nc):
                cid, = struct.unpack_from(">h", d, p)
                chs.append((cid, int.from_bytes(d[p + 2:p + 2 + lm], "big"))); p += 2 + lm
            fixo = d[p:p + 12]; p += 12
            ext, = struct.unpack_from(">I", d, p); p += 4; fim_ext = p + ext
            m, = struct.unpack_from(">I", d, p); mascara = d[p + 4:p + 4 + m]; p += 4 + m
            r, = struct.unpack_from(">I", d, p); faixas = d[p + 4:p + 4 + r]; p += 4 + r
            nome, p = _pascal(d, p, 4)
            blocos = _blocos(d, p, fim_ext, versao == 2)
            p = fim_ext
            nome_u = dict(blocos).get("luni")
            if nome_u and len(nome_u) >= 4:
                k, = struct.unpack_from(">I", nome_u, 0)
                nome_txt = nome_u[4:4 + 2 * k].decode("utf-16-be", "replace")
            else:
                nome_txt = nome.decode("latin-1")
            mret = None
            if len(mascara) >= 18:                              # P1.3.10: retângulo da máscara de camada (topo, esq, base, dir)
                mt, ml, mb, mr = struct.unpack_from(">iiii", mascara, 0)
                mret = {"caixa": [ml, mt, mr, mb], "cor_padrao": mascara[16]}
            camadas.append({"nome": nome_txt, "caixa": [esq, topo, dir_, base], "canais": [c for c, _ in chs], "_tam": [t for _, t in chs],
                            "mascara_ret": mret,
                            "assinatura_modo": fixo[:8].decode("latin-1"), "opacidade": fixo[8], "recorte": fixo[9], "flags": fixo[10],
                            "mascara": _sha(mascara), "faixas": _sha(faixas), "blocos": blocos})
        for c in camadas:
            h = hashlib.sha256()
            for t in c["_tam"]:
                h.update(d[p:p + t]); p += t
            c["pixels"] = h.hexdigest()
        g, = struct.unpack_from(">I", d, fim_li); o2 = fim_li + 4 + g
        globais = _blocos(d, o2, fim_lm, versao == 2)
    return {"sha256": _sha(d), "tamanho": len(d), "cabecalho": {"versao": versao, "canais": canais, "largura": largura, "altura": altura,
            "profundidade": prof, "modo": modo}, "modo_de_cor": _sha(cor), "recursos": recursos, "camadas": camadas, "globais": globais,
            "imagem_composta": _sha(imagem)}


def _campos_xmp(b):
    out = {}
    for m in _XMP.finditer(b):
        k = (m.group(1) or m.group(3)).decode("ascii", "replace")
        out.setdefault(k, []).append((m.group(2) if m.group(1) else m.group(4)))
    return out


_TEXTINDEX = re.compile(rb"TextIndexlong[\x00-\xff]{4}")


def _sem_indice_texto(b):
    return _TEXTINDEX.sub(b"TextIndexlong\x00\x00\x00\x00", b)


def _sem_uuid(b):
    return _UUID_U.sub(b"\x00#" * 36, _UUID_A.sub(b"#" * 36, b))


def _bloco_igual(k, a, b):
    """(igual_estruturalmente, classe) para um bloco adicional de camada."""
    if a == b:
        return True, None
    if k in BLOCOS_VOLATEIS:
        return True, "volatil:" + k
    if k in ("SoLd", "PlLd", "SoLE") and _sem_uuid(a) == _sem_uuid(b):
        return True, "volatil:%s(uuid_de_instancia)" % k
    if k == "TySh" and _sem_indice_texto(a) == _sem_indice_texto(b):
        return True, "volatil:TySh(indice_interno_de_texto)"
    if k == "fxrp" and len(a) == 16 and len(b) == 16:
        x, y = struct.unpack(">dd", a), struct.unpack(">dd", b)
        if all(abs(u - v) < 1e-6 for u, v in zip(x, y)):
            return True, "volatil:fxrp(ruido_ponto_flutuante<1e-6)"
    return False, "estrutural:" + k


def comparar_binario_estrutural(pa, pb):
    A, B = ler(pa), ler(pb)
    est, vol = [], {}

    def nota_vol(c):
        vol[c] = vol.get(c, 0) + 1
    if A["cabecalho"] != B["cabecalho"]:
        est.append({"onde": "cabecalho", "a": A["cabecalho"], "b": B["cabecalho"]})
    if A["modo_de_cor"] != B["modo_de_cor"]:
        est.append({"onde": "modo_de_cor"})
    ra, rb = {}, {}
    for rid, dados in A["recursos"]:
        ra.setdefault(rid, []).append(dados)
    for rid, dados in B["recursos"]:
        rb.setdefault(rid, []).append(dados)
    for rid in sorted(set(ra) | set(rb)):
        if ra.get(rid) == rb.get(rid):
            continue
        nome = RECURSOS.get(rid, "recurso_%d" % rid)
        if rid in RECURSOS_VOLATEIS:
            nota_vol("recurso:" + nome)
            if rid == 1060 and ra.get(rid) and rb.get(rid):
                fa, fb = _campos_xmp(ra[rid][0]), _campos_xmp(rb[rid][0])
                vol.setdefault("_xmp_campos", sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)))
        elif rid == 1036:
            nota_vol("recurso:miniatura(derivada_da_imagem)")
        else:
            est.append({"onde": "recurso:" + nome})
    la, lb = A["camadas"], B["camadas"]
    if [c["nome"] for c in la] != [c["nome"] for c in lb]:
        est.append({"onde": "ordem_ou_nomes_das_camadas", "a": len(la), "b": len(lb)})
    pix_dif = []
    por_nome_b = {}
    for c in lb:
        por_nome_b.setdefault(c["nome"], []).append(c)
    usados = {}
    for c in la:
        k = usados.get(c["nome"], 0); usados[c["nome"]] = k + 1
        cands = por_nome_b.get(c["nome"], [])
        if k >= len(cands):
            est.append({"onde": "camada_ausente", "camada": c["nome"]}); continue
        d = cands[k]
        difs = []
        for campo in ("caixa", "canais", "assinatura_modo", "opacidade", "recorte", "flags", "mascara", "faixas"):
            if c[campo] != d[campo]:
                difs.append(campo)
        ba, bb = dict(c["blocos"]), dict(d["blocos"])
        for kb in sorted(set(ba) | set(bb)):
            if kb not in ba or kb not in bb:
                difs.append("bloco_ausente:" + kb); continue
            ig, classe = _bloco_igual(kb, ba[kb], bb[kb])
            if classe and ig:
                nota_vol(classe)
            elif not ig:
                difs.append(classe)
        if difs:
            est.append({"onde": "camada", "camada": c["nome"], "diferencas": difs})
        if c["pixels"] != d["pixels"]:
            pix_dif.append(c["nome"])
    ga, gb = dict(A["globais"]), dict(B["globais"])
    texto_estrutural = any("estrutural:TySh" in e.get("diferencas", []) or e["onde"] in ("camada_ausente", "ordem_ou_nomes_das_camadas") for e in est)
    for kb in sorted(set(ga) | set(gb)):
        if kb == "Txt2" and kb in ga and kb in gb and ga[kb] != gb[kb] and not texto_estrutural:
            nota_vol("volatil:Txt2(armazem_de_texto_derivado)")
            continue
        if ga.get(kb) != gb.get(kb):
            ig, classe = (False, "estrutural:global:" + kb) if kb not in ga or kb not in gb else _bloco_igual(kb, ga[kb], gb[kb])
            (nota_vol(classe) if ig and classe else est.append({"onde": "global", "bloco": kb}))
    resumo = {}
    for e in est:
        for x in e.get("diferencas", [e["onde"]]):
            resumo[x] = resumo.get(x, 0) + 1
    return {"binario_igual": A["sha256"] == B["sha256"], "sha256": [A["sha256"], B["sha256"]],
            "estrutural_igual": not est, "diferencas_estruturais": est[:200], "resumo_estrutural": resumo,
            "metadados_volateis_diferentes": vol,
            "camadas": [len(la), len(lb)], "camadas_com_pixels_diferentes": pix_dif,
            "imagem_composta_binaria_igual": A["imagem_composta"] == B["imagem_composta"]}


def composta(caminho):
    """imagem composta salva no PSD (o que o Photoshop mostra), pelo Pillow."""
    from PIL import Image
    with Image.open(caminho) as im:
        im.load()
        return im.copy()


def comparar_pixels(pa, pb, largura_pagina=None):
    """comparação EXATA (byte a byte, sem tolerância) da imagem composta, inteira e por página."""
    from PIL import ImageChops
    a, b = composta(pa), composta(pb)
    if a.size != b.size or a.mode != b.mode:
        return {"pixels_iguais": False, "motivo": "tamanho_ou_modo", "a": [a.size, a.mode], "b": [b.size, b.mode]}
    igual = a.tobytes() == b.tobytes()
    out = {"pixels_iguais": igual, "modo": a.mode, "tamanho": list(a.size), "paginas": []}
    if igual:
        return out
    d = ImageChops.difference(a, b)
    marca = functools.reduce(ImageChops.lighter, d.split())
    W = largura_pagina or a.size[0]
    for i in range(a.size[0] // W):
        m = marca.crop((i * W, 0, (i + 1) * W, a.size[1]))
        px = m.histogram()
        n = sum(px[1:])
        out["paginas"].append({"pagina": i + 1, "pixels_diferentes": n, "max_diferenca": max(v for v in range(256) if px[v]) if n else 0,
                               "caixa": list(m.getbbox()) if n else None, "total_pixels": W * a.size[1]})
    return out


def comparar(pa, pb, largura_pagina=None, inv_a=None, inv_b=None):
    """os três níveis + (opcional) o inventário semântico do adaptador."""
    r = comparar_binario_estrutural(pa, pb)
    r["pixels"] = comparar_pixels(pa, pb, largura_pagina)
    if inv_a and inv_b:
        import json
        ia, ib = (json.load(open(x, encoding="utf-8")) for x in (inv_a, inv_b))
        r["inventario_igual"] = ia.get("camadas") == ib.get("camadas")
    r["nivel"] = ("binario" if r["binario_igual"] else "estrutural_e_pixels" if r["estrutural_igual"] and r["pixels"]["pixels_iguais"]
                  else "pixels" if r["pixels"]["pixels_iguais"] else "estrutural" if r["estrutural_igual"] else "diferente")
    return r


if __name__ == "__main__":
    import json, sys
    print(json.dumps(comparar(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None), ensure_ascii=False, indent=1))


def _normalizar_bloco(k, b):
    if k in BLOCOS_VOLATEIS:
        return None
    if k in ("SoLd", "PlLd", "SoLE"):
        return _sha(_sem_uuid(b))
    if k == "TySh":
        return _sha(_sem_indice_texto(b))
    if k == "fxrp" and len(b) == 16:
        return ["%.6f" % v for v in struct.unpack(">dd", b)]
    return _sha(b)


def _perfil_icc(recursos):
    for rid, b in recursos:
        if rid == 1039:
            m = re.search(rb"desc\x00\x00\x00\x00\x00\x00\x00.([ -~]{3,80})\x00", b, re.S)
            if m:
                return m.group(1).decode("ascii", "replace")
            m = re.search(rb"(sRGB[ -~]{0,40}|Adobe RGB[ -~]{0,40}|Display P3[ -~]{0,20})", b)
            return m.group(1).decode("ascii", "replace") if m else "icc_sem_descricao"
    return "sem_perfil"


def assinaturas(caminho, largura_pagina=None):
    """assinaturas REPRODUTÍVEIS de um PSD, para comparar execuções sem guardar o PSD anterior:
    binaria (arquivo), estrutural (documento sem metadados voláteis, sem pixels), pixels (composta e por página, bytes
    crus RGB(A)) e pixels_camadas (SHA-256 dos canais de cada camada, na ordem)."""
    import json
    d = ler(caminho)
    estrutura = {"cabecalho": d["cabecalho"], "modo_de_cor": d["modo_de_cor"],
                 "recursos": [[rid, _sha(b)] for rid, b in d["recursos"] if rid not in RECURSOS_VOLATEIS and rid != 1036],
                 "camadas": [{"nome": c["nome"], "caixa": c["caixa"], "canais": c["canais"], "modo": c["assinatura_modo"], "opacidade": c["opacidade"],
                              "recorte": c["recorte"], "flags": c["flags"], "mascara": c["mascara"], "faixas": c["faixas"],
                              "blocos": [[k, _normalizar_bloco(k, b)] for k, b in c["blocos"] if k not in BLOCOS_VOLATEIS]} for c in d["camadas"]],
                 "globais": [[k, _normalizar_bloco(k, b)] for k, b in d["globais"] if k != "Txt2"]}   # Txt2: derivado dos TySh
    im = composta(caminho)
    W = largura_pagina or im.size[0]
    paginas = [_sha(im.crop((i * W, 0, (i + 1) * W, im.size[1])).tobytes()) for i in range(im.size[0] // W)]
    return {"binaria": d["sha256"], "estrutural": _sha(json.dumps(estrutura, sort_keys=True).encode("utf-8")),
            "pixels": _sha(im.tobytes()), "pixels_paginas": paginas, "modo_pixels": im.mode,
            "pixels_camadas": _sha("".join(c["pixels"] for c in d["camadas"]).encode("ascii")),
            "camadas": len(d["camadas"]), "perfil_icc": _perfil_icc(d["recursos"]),
            "documento": {"largura": d["cabecalho"]["largura"], "altura": d["cabecalho"]["altura"], "profundidade": d["cabecalho"]["profundidade"],
                          "modo_de_cor": {3: "RGB", 4: "CMYK", 1: "cinza"}.get(d["cabecalho"]["modo"], d["cabecalho"]["modo"])}}

def _packbits(b, n):
    out = bytearray(); i = 0
    while len(out) < n and i < len(b):
        h = b[i]; i += 1
        if h < 128:
            out += b[i:i + h + 1]; i += h + 1
        elif h > 128:
            out += bytes([b[i]]) * (257 - h); i += 1
    return bytes(out[:n])


def alfa_visivel_fora(caminho, id_camada, ret_permitido, largura_doc, altura_doc):
    """P1.3.10: maior alfa da camada (canal -1, RLE ou cru) FORA de 'ret_permitido' e DENTRO do documento — o que
    de fato aparece. A caixa de uma camada inclui pixels fora da tela, que o Photoshop guarda mas nunca mostra."""
    d = _ler(caminho)
    versao, = struct.unpack_from(">H", d, 4)
    if versao != 1:
        return None
    o = 26
    for _ in range(2):
        n, = struct.unpack_from(">I", d, o); o += 4 + n
    o += 4
    p = o + 4
    cont = abs(struct.unpack_from(">h", d, p)[0]); p += 2
    regs = []
    for _ in range(cont):
        t, l, b, r = struct.unpack_from(">iiii", d, p); p += 16
        nc, = struct.unpack_from(">H", d, p); p += 2
        chs = []
        for _c in range(nc):
            cid, ln = struct.unpack_from(">hI", d, p); chs.append((cid, ln)); p += 6
        p += 12
        ext, = struct.unpack_from(">I", d, p); p += 4; fim = p + ext
        m, = struct.unpack_from(">I", d, p); q = p + 4 + m
        rr, = struct.unpack_from(">I", d, q); q += 4 + rr
        nl = d[q]; nome = d[q + 1:q + 1 + nl].decode("latin-1")
        regs.append((nome, (l, t, r, b), chs)); p = fim
    for nome, (l, t, r, b), chs in regs:
        for cid, ln in chs:
            dados = d[p:p + ln]; p += ln
            if cid != -1 or not nome.startswith(id_camada + " "):
                continue
            w, h = r - l, b - t
            if w <= 0 or h <= 0:
                return 0
            comp, = struct.unpack_from(">H", dados, 0)
            if comp == 0:
                pix = dados[2:2 + w * h]
            elif comp == 1:
                conts = struct.unpack_from(">%dH" % h, dados, 2); q = 2 + 2 * h; linhas = []
                for c in conts:
                    linhas.append(_packbits(dados[q:q + c], w)); q += c
                pix = b"".join(linhas)
            else:
                return None                                   # compressão ZIP: não decodificada aqui
            x0, y0, x1, y1 = ret_permitido
            mx = 0
            for y in range(max(0, -t), min(h, altura_doc - t)):
                yy = t + y
                linha = pix[y * w:(y + 1) * w]
                for x in range(max(0, -l), min(w, largura_doc - l)):
                    xx = l + x
                    if (xx < x0 or xx >= x1 or yy < y0 or yy >= y1) and linha[x] > mx:
                        mx = linha[x]
            return mx
    return None
