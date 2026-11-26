r"""Programa FALSO para os testes sintéticos do executor (P1.3.6): faz o papel da ponte COM + ES3, sem Photoshop.
Uso (pelo executor, como processo filho): python programa_falso.py <cenario> <trabalho.json> <hash> <pasta_controle>

Obedece ao mesmo protocolo do ES3: grava 'pulso.txt' a cada etapa, para se existir 'cancelar', grava '.parcial' e só
renomeia para o nome final no fim, e imprime UMA linha JSON. Cenários:
  ok · lento (0,2 s por operação) · travado (1 pulso e depois ignora tudo) · mudo (sem pulso, mas atende ao cancelamento)
  quebra (grava um parcial e morre sem JSON) · psd_corrompido (PSD final truncado, diz 'ok') · falha_previas
  altera_ativo (mexe no 1º ativo durante a execução) · doc_usuario (diz que um documento do usuário mudou)"""
import json, os, struct, sys, time


def psd_minimo(caminho, largura, altura, truncar=False):
    corpo = b"8BPS" + struct.pack(">H", 1) + b"\x00" * 6 + struct.pack(">HIIHH", 3, altura, largura, 8, 3)
    corpo += struct.pack(">I", 0) * 3 + struct.pack(">H", 0) + bytes(3 * largura * altura)
    with open(caminho, "xb") as f:
        f.write(corpo[: len(corpo) // 2] if truncar else corpo)


def jpeg_minimo(caminho, largura, altura):
    from PIL import Image
    with open(caminho, "xb") as f:
        Image.new("RGB", (max(1, largura), max(1, altura)), (40, 40, 40)).save(f, "JPEG", quality=80)


def main(cenario, trabalho, hash_, controle):
    T = json.load(open(trabalho, encoding="utf-8"))
    base = T["saida"]["pasta"] + "/" + T["saida"]["nome"]
    doc = T["documento"]
    seq = [0]

    def pulso(txt):
        if cenario == "mudo":
            return
        seq[0] += 1
        with open(os.path.join(controle, "pulso.txt"), "w", encoding="utf-8") as f:
            f.write("%d|%d|%s" % (seq[0], int(time.time() * 1000), txt))

    def cancelado():
        return os.path.exists(os.path.join(controle, "cancelar"))

    r = {"ok": False, "programa": "Falso 1.0", "etapa": "inicio", "documentos_abertos_antes": 1, "documentos_abertos_depois": 1,
         "documentos_preexistentes_intactos": True, "preferencias_restauradas": True, "controlado": True, "tempos_ms": []}

    def sair(etapa, motivo, codigo="ERRO_EXTERNO"):
        r.update(etapa=etapa, erro={"codigo": codigo, "mensagem": motivo, "contexto": {"motivo": motivo}},
                 parciais_deixados=[p for p in (base + ".parcial.psd", base + ".previa.parcial.jpg") if os.path.exists(p)])
        print(json.dumps(r)); sys.exit(0)

    if cenario == "travado":
        pulso("operacao 1")
        time.sleep(3600)
    atraso = 0.2 if cenario in ("lento", "mudo") else 0.01
    for i, o in enumerate(T["operacoes"]):
        etapa = "operacao %d (%s %s)" % (i + 1, o["op"], o["id"])
        pulso(etapa)
        if cancelado():
            sair(etapa, "cancelado")
        t1 = time.time(); time.sleep(atraso)
        r["tempos_ms"].append([o["id"], int((time.time() - t1) * 1000)])
        if cenario == "altera_ativo" and i == 0:
            ativo = next((x["arquivo"] for x in T["operacoes"] if x.get("op") == "imagem"), None)
            if ativo:
                with open(ativo, "ab") as f:
                    f.write(b"\x00")
    pulso("psd")
    if cancelado():
        sair("psd", "cancelado")
    psd_minimo(base + ".parcial.psd", doc["largura"], doc["altura"], truncar=cenario == "psd_corrompido")
    if cenario == "quebra":
        sys.stdout.write("isto nao e JSON\n"); sys.stdout.flush(); os._exit(3)
    pulso("previas")
    if cenario == "falha_previas":
        sair("previas", "falha simulada nas previas")
    largura_max = (T.get("previa") or {}).get("largura_max", 1600)
    k = min(1.0, float(largura_max) / doc["largura"])
    finais = [(base + ".parcial.psd", base + ".psd")]
    if (T.get("previa") or {}).get("por_pagina", True) and doc["paginas"] > 1:
        for p in range(doc["paginas"]):
            n = base + ".pagina-%02d" % (p + 1)
            jpeg_minimo(n + ".parcial.jpg", int(doc["largura_pagina"] * k), int(doc["altura"] * k))
            finais.append((n + ".parcial.jpg", n + ".jpg"))
    jpeg_minimo(base + ".previa.parcial.jpg", int(doc["largura"] * k), int(doc["altura"] * k))
    finais.append((base + ".previa.parcial.jpg", base + ".previa.jpg"))
    pulso("finalizar")
    for a, b in finais:
        os.replace(a, b)
    r.update(ok=True, etapa="concluido", arquivos=[b for _, b in finais],
             inventario={"esquema": "agilize-studio/inventario-adaptador@1", "documento": {"largura": doc["largura"], "altura": doc["altura"]}, "camadas": []})
    if cenario == "doc_usuario":
        r["documentos_preexistentes_intactos"] = False
    pulso("fim ok")
    print(json.dumps(r))


if __name__ == "__main__":
    main(*sys.argv[1:5])
