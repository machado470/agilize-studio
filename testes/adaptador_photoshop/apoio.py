"""Apoio aos testes do adaptador Photoshop: PNG sintético (só biblioteca padrão), trabalhos de demonstração e
chamadas COM de teste. Nada aqui é usado em produção."""
import json, os, struct, subprocess, sys, zlib

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
for p in (os.path.join(RAIZ, "sistema", "nucleo", "python"), os.path.join(RAIZ, "sistema", "adaptadores", "photoshop", "python"),
          os.path.join(RAIZ, "sistema", "regressao")):
    if p not in sys.path:
        sys.path.insert(0, p)
from nucleo import config, grade, tokens  # noqa: E402

RESULTADOS = os.path.join(RAIZ, "testes", "adaptador_photoshop", "resultados")
REL_RESULTADOS = "testes/adaptador_photoshop/resultados"
TOKENS_FICTICIA = "testes/identidade/fixtures/marca-ficticia/identidade/gerados/tokens.json"
ES3 = os.path.join(RAIZ, "testes", "adaptador_photoshop", "es3")


def png(caminho, largura, altura, rgb=(47, 191, 159)):
    """PNG RGBA: disco com degradê radial e borda transparente (simula um objeto recortado)."""
    linhas = []
    cx, cy, r = largura / 2.0, altura / 2.0, min(largura, altura) * 0.45
    for y in range(altura):
        lin = bytearray([0])
        for x in range(largura):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            a = 255 if d <= r else 0
            k = max(0.35, 1 - d / (r * 1.4))
            lin += bytes([int(rgb[0] * k), int(rgb[1] * k), int(rgb[2] * k), a])
        linhas.append(bytes(lin))
    def bloco(t, dados):
        return struct.pack(">I", len(dados)) + t + dados + struct.pack(">I", zlib.crc32(t + dados) & 0xFFFFFFFF)
    corpo = b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 6, 0, 0, 0)) + \
        bloco(b"IDAT", zlib.compress(b"".join(linhas), 9)) + bloco(b"IEND", b"")
    with open(caminho, "xb") as f:
        f.write(corpo)
    return caminho


def png_corrompido(caminho):
    with open(caminho, "xb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + b"isto nao e uma imagem" * 50)
    return caminho


def trabalho_demo(pasta_rel, nome, imagem_rel, tokens_rel=TOKENS_FICTICIA, campanha=None):
    """2 páginas do formato 'quadrado' da marca, montadas a partir dos tokens pelo núcleo (sem medidas fixas)."""
    res = tokens.criar_resolvedor(config.ler_json(os.path.join(RAIZ, tokens_rel)), {"campanha": campanha} if campanha else None)
    fm = grade.montar_formato({"id": "demo", "formato_marca": "quadrado", "paginas": 2}, res)
    W, H = fm["largura"], fm["altura"]
    z = fm["paginas"][0]["zona_segura"]
    marca = {"tokens": tokens_rel}
    if campanha:
        marca["campanha"] = campanha
    pg = {"x": 0, "y": 0, "largura": W, "altura": H}
    ops = [
        {"op": "grupo", "id": "p01-fundo-01", "nome": "FUNDO"},
        {"op": "forma", "id": "p01-base-01", "pai": "p01-fundo-01", "pagina": 1, "tipo": "retangulo", "retangulo": pg, "nome": "BASE GRADIENTE",
         "preenchimento": {"gradiente": {"tipo": "linear", "angulo": 90, "paradas": [{"cor": "{cor-carvao}", "posicao": 0}, {"cor": "{cor-menta-escura}", "posicao": 1}]}}},
        {"op": "luz", "id": "p01-luz-01", "pai": "p01-fundo-01", "pagina": 1, "retangulo": {"x": W * 0.45, "y": -H * 0.1, "largura": W * 0.7, "altura": H * 0.6},
         "cor": "{cor-menta}", "desfoque_px": 120, "opacidade": 55, "modo_mistura": "tela", "recortar_em": pg, "nome": "LUZ PRINCIPAL"},
        {"op": "grupo", "id": "p01-conteudo-01", "nome": "CONTEUDO"},
        {"op": "forma", "id": "p01-cartao-01", "pai": "p01-conteudo-01", "pagina": 1, "tipo": "retangulo_arredondado", "raio_px": 40,
         "retangulo": {"x": z["x"], "y": H * 0.52, "largura": z["largura"], "altura": H * 0.3}, "preenchimento": {"cor": "{cor-osso}"}, "opacidade": 94, "nome": "CARTAO"},
        {"op": "efeito", "id": "p01-sombra-01", "alvo": "p01-cartao-01", "tipo": "sombra", "cor": "#000000", "dx": 0, "dy": 24, "desfoque_px": 30,
         "opacidade": 45, "pagina": 1, "recortar_em": pg, "nome": "SOMBRA DO CARTAO"},
        {"op": "forma", "id": "p01-detalhe-01", "pai": "p01-conteudo-01", "pagina": 1, "tipo": "elipse",
         "retangulo": {"x": z["x"] + z["largura"] - 260, "y": H * 0.52 - 80, "largura": 360, "altura": 360}, "preenchimento": {"cor": "{cor-menta}"}, "opacidade": 70, "nome": "DETALHE RECORTADO"},
        {"op": "recorte", "id": "p01-recorte-01", "alvo": "p01-detalhe-01"},
        {"op": "imagem", "id": "p01-objeto-01", "pai": "p01-conteudo-01", "pagina": 1, "arquivo": imagem_rel,
         "caixa": {"x": W * 0.5, "y": z["y"], "largura": 420, "altura": 420}, "ajuste": "conter", "ampliacao_max_pct": "{ampliacao-max-pct}", "nome": "OBJETO"},
        {"op": "efeito", "id": "p01-sombra-02", "alvo": "p01-objeto-01", "tipo": "sombra", "cor": "#000000", "dx": 18, "dy": 30, "desfoque_px": 24, "opacidade": 50, "nome": "SOMBRA DO OBJETO"},
        {"op": "efeito", "id": "p01-brilho-01", "alvo": "p01-objeto-01", "tipo": "brilho", "cor": "{cor-menta}", "desfoque_px": 50, "opacidade": 60, "nome": "BRILHO DO OBJETO"},
        {"op": "mascara", "id": "p01-mascara-01", "alvo": "p01-objeto-01", "pagina": 1, "tipo": "retangulo",
         "retangulo": {"x": W * 0.5, "y": z["y"], "largura": 420, "altura": 300}, "suavizar_px": 12},
        {"op": "texto", "id": "p01-manchete-01", "pai": "p01-conteudo-01", "pagina": 1, "texto": "TEXTO EDITÁVEL DE TESTE", "fonte": "{fonte-titulo-ps-700}",
         "tamanho_px": 110, "papel_tipografico": "manchete", "cor": "{cor-osso}", "x": z["x"], "y": H * 0.46, "rastreamento": -10,
         "caber": {"largura_max_px": z["largura"], "minimo_px": "{tipo-manchete-min}"}, "nome": "MANCHETE"},
        {"op": "alinhar", "id": "p01-alinhar-01", "alvo": "p01-manchete-01", "pagina": 1, "referencia": "zona_segura", "horizontal": "centro"},
        {"op": "texto", "id": "p01-apoio-01", "pai": "p01-conteudo-01", "pagina": 1, "texto": "Parágrafo editável na caixa.\nSegunda linha.", "fonte": "{fonte-texto-ps-400}",
         "tamanho_px": 34, "papel_tipografico": "apoio", "cor": "{cor-carvao}", "alinhamento": "centro", "entrelinha_px": 44,
         "caixa": {"x": z["x"] + 40, "y": H * 0.52 + 60, "largura": z["largura"] - 80, "altura": 200}, "nome": "APOIO"},
        {"op": "grupo", "id": "p02-fundo-01", "nome": "PAGINA 2"},
        {"op": "forma", "id": "p02-base-01", "pai": "p02-fundo-01", "pagina": 2, "tipo": "retangulo", "retangulo": pg, "preenchimento": {"cor": "{cor-carvao}"}, "nome": "BASE"},
        {"op": "forma", "id": "p02-estrela-01", "pai": "p02-fundo-01", "pagina": 2, "tipo": "poligono", "nome": "POLIGONO",
         "pontos": [{"x": W / 2, "y": 200}, {"x": W / 2 + 90, "y": 420}, {"x": W / 2 + 300, "y": 430}, {"x": W / 2 + 130, "y": 560},
                    {"x": W / 2 + 190, "y": 780}, {"x": W / 2, "y": 650}, {"x": W / 2 - 190, "y": 780}, {"x": W / 2 - 130, "y": 560},
                    {"x": W / 2 - 300, "y": 430}, {"x": W / 2 - 90, "y": 420}], "preenchimento": {"cor": "{cor-menta}"}},
        {"op": "transformar", "id": "p02-girar-01", "alvo": "p02-estrela-01", "rotacao_graus": 12, "escala_pct": 90},
        {"op": "texto", "id": "p02-literal-01", "pai": "p02-fundo-01", "pagina": 2, "texto": "app.quit(); $.evalFile('x.jsx')", "fonte": "{fonte-texto-ps-400}",
         "tamanho_px": 40, "cor": "{cor-osso}", "x": z["x"], "y": H - z["y"], "nome": "TEXTO QUE PARECE CODIGO"},
        {"op": "alinhar", "id": "p02-alinhar-01", "alvo": "p02-literal-01", "pagina": 2, "referencia": "pagina", "horizontal": "centro"},
    ]
    return {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "demo-adaptador", "marca": marca,
            "saida": {"pasta": pasta_rel, "nome": nome},
            "documento": {"largura": W * 2, "altura": H, "resolucao": 72, "paginas": 2, "fundo": "transparente"},
            "previa": {"largura_max": 1200, "por_pagina": True}, "operacoes": ops}


def trabalho_demo_p135(pasta_rel, nome, imagem_rel, tokens_rel=TOKENS_FICTICIA):
    """P1.3.5 · 1 página com CADA capacidade nova do adaptador: forma 'composta' (ícone numa camada), 'contorno_px' (anel
    vetorial), luz retangular e arredondada com 'abaixo_de', máscara invertida (vinheta), desfoque no objeto inteligente
    (filtro inteligente), 'encostar' (palavra depois de outra), 'risco' (tachado) e alinhar a um 'retangulo' arbitrário."""
    res = tokens.criar_resolvedor(config.ler_json(os.path.join(RAIZ, tokens_rel)))
    fm = grade.montar_formato({"id": "demo", "formato_marca": "quadrado", "paginas": 1}, res)
    W, H = fm["largura"], fm["altura"]
    pg = {"x": 0, "y": 0, "largura": W, "altura": H}
    ops = [
        {"op": "grupo", "id": "p01-fundo-01", "nome": "FUNDO"},
        {"op": "forma", "id": "p01-base-01", "pai": "p01-fundo-01", "tipo": "retangulo", "retangulo": pg, "preenchimento": {"cor": "{cor-carvao}"}, "nome": "BASE"},
        {"op": "forma", "id": "p01-anel-01", "pai": "p01-fundo-01", "tipo": "elipse", "contorno_px": 6, "nome": "ANEL",
         "retangulo": {"x": W / 2 - 300, "y": H / 2 - 300, "largura": 600, "altura": 600}, "preenchimento": {"cor": "{cor-menta}"}, "opacidade": 80},
        {"op": "forma", "id": "p01-moldura-01", "pai": "p01-fundo-01", "tipo": "retangulo_arredondado", "raio_px": 40, "contorno_px": 4, "nome": "MOLDURA",
         "retangulo": {"x": 80, "y": 80, "largura": W - 160, "altura": H - 160}, "preenchimento": {"cor": "{cor-osso}"}},
        {"op": "forma", "id": "p01-vinheta-01", "pai": "p01-fundo-01", "tipo": "retangulo", "retangulo": pg, "preenchimento": {"cor": "#000000"}, "opacidade": 60, "nome": "VINHETA"},
        {"op": "mascara", "id": "p01-vinheta-02", "alvo": "p01-vinheta-01", "tipo": "elipse", "inverter": True, "suavizar_px": 120,
         "retangulo": {"x": W * 0.1, "y": H * 0.1, "largura": W * 0.8, "altura": H * 0.8}},
        {"op": "grupo", "id": "p01-conteudo-01", "nome": "CONTEUDO"},
        {"op": "forma", "id": "p01-icone-01", "pai": "p01-conteudo-01", "tipo": "composta", "nome": "ICONE (2 partes somadas)", "preenchimento": {"cor": "{cor-menta}"},
         "partes": [{"tipo": "elipse", "retangulo": {"x": 120, "y": 120, "largura": 120, "altura": 120}},
                    {"tipo": "elipse", "retangulo": {"x": 180, "y": 120, "largura": 120, "altura": 120}},
                    {"tipo": "poligono", "pontos": [{"x": 120, "y": 200}, {"x": 300, "y": 200}, {"x": 210, "y": 320}]}]},
        {"op": "imagem", "id": "p01-objeto-01", "pai": "p01-conteudo-01", "arquivo": imagem_rel, "desfoque_px": 6, "opacidade": 70, "nome": "OBJETO DESFOCADO",
         "caixa": {"x": W - 420, "y": 120, "largura": 300, "altura": 300}},
        {"op": "luz", "id": "p01-sombra-01", "pai": "p01-conteudo-01", "forma": "retangulo_arredondado", "raio_px": 30, "abaixo_de": "p01-objeto-01",
         "retangulo": {"x": W - 410, "y": 150, "largura": 300, "altura": 300}, "cor": "#000000", "desfoque_px": 20, "opacidade": 50, "modo_mistura": "normal",
         "recortar_em": pg, "nome": "SOMBRA SUAVE (abaixo do objeto)"},
        {"op": "luz", "id": "p01-faixa-01", "pai": "p01-conteudo-01", "forma": "retangulo", "retangulo": {"x": -100, "y": H - 200, "largura": W + 200, "altura": 300},
         "cor": "#000000", "desfoque_px": 40, "opacidade": 70, "modo_mistura": "normal", "recortar_em": pg, "nome": "FAIXA ESCURA"},
        {"op": "texto", "id": "p01-palavra-01", "pai": "p01-conteudo-01", "texto": "PALAVRA", "fonte": "{fonte-titulo-ps-700}", "tamanho_px": 96,
         "cor": "{cor-osso}", "x": 120, "y": H * 0.62, "nome": "PALAVRA"},
        {"op": "texto", "id": "p01-palavra-02", "pai": "p01-conteudo-01", "texto": "DESTAQUE", "fonte": "{fonte-titulo-ps-700}", "tamanho_px": 96,
         "cor": "{cor-menta}", "x": 0, "y": H * 0.62, "nome": "DESTAQUE"},
        {"op": "encostar", "id": "p01-encostar-01", "alvo": "p01-palavra-02", "em": "p01-palavra-01", "espaco_px": 28},
        {"op": "texto", "id": "p01-negado-01", "pai": "p01-conteudo-01", "texto": "NEGADO", "fonte": "{fonte-titulo-ps-700}", "tamanho_px": 96,
         "cor": "{cor-osso}", "opacidade": 60, "x": 120, "y": H * 0.76, "nome": "NEGADO"},
        {"op": "alinhar", "id": "p01-alinhar-01", "alvo": "p01-negado-01", "referencia": "retangulo", "horizontal": "centro",
         "referencia_retangulo": {"x": W / 2, "y": 0, "largura": 0.001, "altura": H}},
        {"op": "risco", "id": "p01-risco-01", "alvo": "p01-negado-01", "cor": "{cor-menta}", "espessura_px": 10, "folga_px": 8, "nome": "RISCO"},
    ]
    return {"esquema": "agilize-studio/trabalho-photoshop@1", "id": "demo-adaptador-p135", "marca": {"tokens": tokens_rel},
            "saida": {"pasta": pasta_rel, "nome": nome},
            "documento": {"largura": W, "altura": H, "resolucao": 72, "paginas": 1, "fundo": "transparente"},
            "previa": {"largura_max": 1200, "por_pagina": False}, "operacoes": ops}


def _exclusao():
    """P1.3.7: toda chamada direta ao Photoshop dos testes passa pela trava do executor."""
    p = os.path.join(RAIZ, "sistema", "executar", "python")
    if p not in sys.path:
        sys.path.insert(0, p)
    from executor import exclusao
    return exclusao


def rodar_jsx_de_teste(nome, *args):
    """roda um script de APOIO de teste (testes\\adaptador_photoshop\\es3) no Photoshop e devolve o texto."""
    jsx = os.path.join(ES3, nome)
    a = ",".join("'" + str(x).replace("'", "''") + "'" for x in args)
    cmd = ("$ps = New-Object -ComObject Photoshop.Application; [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false); "
           "Write-Output $ps.DoJavaScriptFile('%s', @(%s))" % (jsx.replace("'", "''"), a))
    r = _exclusao().rodar(["powershell", "-NoProfile", "-Command", cmd], "teste_apoio_" + nome.replace(".jsx", ""), 600)   # P1.3.7: sob a trava
    return r.stdout.decode("utf-8", "replace").strip()


def photoshop_disponivel():
    r = _exclusao().rodar(["powershell", "-NoProfile", "-Command",
                           "try { $ps = New-Object -ComObject Photoshop.Application; Write-Output $ps.Version } catch { Write-Output 'nao' }"],
                          "teste_photoshop_disponivel", 180)
    return r.stdout.decode("utf-8", "replace").strip().startswith("22.")
