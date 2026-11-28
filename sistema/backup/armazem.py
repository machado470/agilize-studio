r"""P-047 · PROTÓTIPO ISOLADO do armazém de backup deduplicado (somente biblioteca padrão).

NÃO é a ferramenta de backup em uso e NUNCA é apontado para Backups\AGILIZE: o dono autorizou só o protótipo.

Layout de um armazém (pasta própria):
  objetos\<sha[0:2]>\<sha256>      cada conteúdo UMA vez; nome = SHA-256; somente leitura
  backups\<nome>\arvore\...         a árvore completa do backup: links rígidos para os objetos (cópia se o link falhar)
  backups\<nome>\manifesto.json     arquivos (caminho, bytes, sha256, categoria, origem) — gravado por último, atômico
  backups\<nome>\manifesto.sha256   SHA-256 do manifesto
  indice.json                       backups concluídos (nome, sha do manifesto, contagem) — atualizado de forma atômica
  quarentena\                       objetos e backups que não conferem (nunca apagados)

Garantias testadas (testes\backup\test_armazem.py):
  · integridade: cada objeto é conferido pelo SHA-256 ao gravar e ao verificar; objetos somente leitura;
  · deduplicação: o mesmo conteúdo em qualquer caminho/backup é gravado uma vez;
  · restauração histórica: qualquer backup concluído é restaurado byte a byte numa pasta nova;
  · corrupção: objeto que não confere vai para a quarentena e é recuperado de fontes alternativas (pasta de trabalho,
    cópia externa) conferindo o SHA-256; o que não for recuperável é relatado com os backups afetados;
  · interrupção: um backup interrompido não tem manifesto e não entra no índice; arquivos '.parcial' nunca viram
    objetos; a próxima execução recolhe o incompleto para a quarentena e reaproveita os objetos já íntegros;
  · cópia externa independente: cópia autocontida (cópias normais, sem links) verificável e restaurável sozinha."""
import contextlib, datetime, hashlib, json, os, re, shutil, stat, sys, time

ESQUEMA = "agilize-studio/armazem-backup@0-prototipo"
BLOCO = 1 << 20


class ErroArmazem(Exception):
    pass


def _longo(p):
    """caminho estendido do Windows (passa do limite de 260 caracteres: as árvores repetem caminhos profundos dos
    projetos atrás de um prefixo). Em outros sistemas, o próprio caminho."""
    prefixo = "\\\\?\\"                                   # \\?\ (prefixo de caminho estendido)
    if p.startswith(prefixo):
        return p
    p = os.path.abspath(p)
    if os.name == "nt":
        return prefixo + p
    return p


_SEG = re.compile(r"^[^<>:\"|?*\x00-\x1f]+$")


def caminho_seguro(rel):
    """caminho RELATIVO de manifesto: sem '..', sem raiz, sem unidade, sem segmento vazio (protege contra manifesto
    adulterado que tentasse escrever fora do destino)."""
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")) or "\\" in rel:
        return False
    partes = rel.split("/")
    return all(p not in ("", ".", "..") and _SEG.match(p) and not p.endswith((" ", ".")) for p in partes)


def _dentro(a, b):
    """a == b ou a está dentro de b (sem diferenciar maiúsculas, como o Windows)."""
    a = os.path.normcase(os.path.abspath(a)).rstrip("\\/"); b = os.path.normcase(os.path.abspath(b)).rstrip("\\/")
    return a == b or a.startswith(b + os.sep)


def _processo_vivo(pid, criado):
    """usa o executor (P1.3.6) quando disponível; sem ele, trata como VIVO (conservador: nunca toma a trava)."""
    try:
        raiz = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "executar", "python"))
        if raiz not in sys.path:
            sys.path.insert(0, raiz)
        from executor import sistema as S
        return S.mesmo_processo_vivo(pid, criado)
    except Exception:  # noqa: BLE001
        return True


def _criado(pid):
    try:
        from executor import sistema as S
        return S.processo(pid)["criado"]
    except Exception:  # noqa: BLE001
        return None


def sha_arquivo(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(BLOCO), b""):
            h.update(b)
    return h.hexdigest()


def _somente_leitura(p):
    os.chmod(p, stat.S_IREAD)


def _gravar_json_atomico(p, dados):
    tmp = p + ".parcial"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)


class Armazem:
    def __init__(self, raiz):
        self.raiz = os.path.abspath(raiz)
        for d in ("objetos", "backups", "quarentena"):
            os.makedirs(os.path.join(self.raiz, d), exist_ok=True)
        self.p_indice = os.path.join(self.raiz, "indice.json")
        if not os.path.exists(self.p_indice):
            _gravar_json_atomico(self.p_indice, {"esquema": ESQUEMA, "backups": {}})

    # ------------------------------------------------------------ trava (uma operação de escrita por armazém)
    @contextlib.contextmanager
    def trava(self, operacao):
        """arquivo 'trava.lock' criado com O_EXCL. Dono vivo → recusa. Dono morto → a trava é MOVIDA para a quarentena
        (evidência) e tomada. Nunca há duas escritas simultâneas no mesmo armazém."""
        p = os.path.join(self.raiz, "trava.lock")
        dados = {"pid": os.getpid(), "criado": _criado(os.getpid()), "operacao": operacao, "inicio": time.time()}
        for _ in range(2):
            try:
                fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                try:
                    with open(p, encoding="utf-8") as f:
                        dono = json.load(f)
                except (OSError, ValueError):
                    dono = {}
                if dono.get("pid") and not _processo_vivo(dono["pid"], dono.get("criado")):
                    self._quarentena(p, "trava_abandonada")
                    continue
                raise ErroArmazem("o armazém está em uso por outra operação (%s, pid %s): execuções simultâneas são proibidas"
                                  % (dono.get("operacao"), dono.get("pid")))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps(dados))
            break
        else:
            raise ErroArmazem("não foi possível obter a trava do armazém")
        try:
            yield
        finally:
            try:
                os.remove(p)
            except OSError:
                pass

    # ------------------------------------------------------------ objetos
    def caminho_objeto(self, sha):
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ErroArmazem("sha inválido: %r" % sha)
        return os.path.join(self.raiz, "objetos", sha[:2], sha)

    def gravar_objeto(self, origem, sha=None, simular_falha=None):
        """grava o conteúdo de 'origem' como objeto (uma vez). Devolve (sha, novo?)."""
        sha = sha or sha_arquivo(origem)
        destino = self.caminho_objeto(sha)
        if os.path.exists(destino):
            if sha_arquivo(destino) != sha:
                self._quarentena(destino, "objeto_corrompido_ao_reutilizar")
            else:
                return sha, False
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        tmp = destino + ".parcial"
        if os.path.exists(tmp):
            os.chmod(tmp, stat.S_IWRITE); os.remove(tmp)            # resto de gravação interrompida: nunca é objeto
        with open(origem, "rb") as fo, open(tmp, "xb") as fd:
            n = 0
            for b in iter(lambda: fo.read(BLOCO), b""):
                fd.write(b); n += len(b)
                if simular_falha == "meio_do_objeto" and n >= 1:
                    raise KeyboardInterrupt("interrupção simulada no meio da gravação de um objeto")
            fd.flush(); os.fsync(fd.fileno())
        if sha_arquivo(tmp) != sha:
            os.remove(tmp)
            raise ErroArmazem("o arquivo mudou durante a gravação: %s" % origem)
        os.replace(tmp, destino)
        _somente_leitura(destino)
        return sha, True

    def _quarentena(self, p, motivo):
        d = os.path.join(self.raiz, "quarentena", datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"))
        os.makedirs(d)
        os.chmod(p, stat.S_IWRITE)
        shutil.move(p, os.path.join(d, os.path.basename(p)))
        with open(os.path.join(d, "motivo.txt"), "x", encoding="utf-8") as f:
            f.write(motivo + "\n" + p + "\n")
        return d

    # ------------------------------------------------------------ backup
    def _indice(self):
        with open(self.p_indice, encoding="utf-8") as f:
            return json.load(f)

    def recolher_incompletos(self):
        """backups sem manifesto (interrompidos) vão para a quarentena; nada é apagado."""
        movidos = []
        bdir = os.path.join(self.raiz, "backups")
        concluidos = self._indice()["backups"]
        for nome in sorted(os.listdir(bdir)):
            if nome not in concluidos or not os.path.isfile(os.path.join(bdir, nome, "manifesto.json")):
                for r, _, fs in os.walk(_longo(os.path.join(bdir, nome))):
                    for f in fs:
                        os.chmod(os.path.join(r, f), stat.S_IWRITE)
                d = os.path.join(self.raiz, "quarentena", "backup-incompleto-" + nome + "-" + datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"))
                shutil.move(_longo(os.path.join(bdir, nome)), _longo(d))
                movidos.append(d)
        return movidos

    def _validar_fontes(self, fontes):
        norm = {}
        for prefixo, f in fontes.items():
            pasta = f["pasta"] if isinstance(f, dict) else f
            if not caminho_seguro(prefixo):
                raise ErroArmazem("prefixo inválido: %r" % prefixo)
            if not os.path.isdir(pasta):
                raise ErroArmazem("origem inexistente: %s" % pasta)
            if os.path.islink(pasta) or (hasattr(os.path, "isjunction") and os.path.isjunction(pasta)):
                raise ErroArmazem("origem é link/junção (seguiria para fora): %s" % pasta)
            if _dentro(self.raiz, pasta) or _dentro(pasta, self.raiz):
                raise ErroArmazem("o armazém não pode ficar dentro de uma origem nem conter uma origem: %s" % pasta)
            norm[prefixo] = {"pasta": os.path.abspath(pasta), "filtro": f.get("filtro") if isinstance(f, dict) else None,
                             "so_topo": bool(f.get("so_topo")) if isinstance(f, dict) else False}
        ps = sorted(norm)
        for a in ps:
            for b in ps:
                if a != b and (b + "/").startswith(a + "/"):
                    raise ErroArmazem("prefixos sobrepostos: %s e %s" % (a, b))
        return norm

    def criar_backup(self, nome, fontes, categoria=None, excluir=None, fixados=None, simular_falha=None):
        """fontes: {prefixo_no_backup: pasta | {'pasta', 'filtro': f(nome_arquivo)->bool, 'so_topo': bool}}.
        'excluir' (regex no caminho do backup) tira a categoria H; 'fixados' (regex) NUNCA é excluído (evidências)."""
        with self.trava("criar_backup " + nome):
            return self._criar_backup(nome, self._validar_fontes(fontes), categoria, excluir, fixados, simular_falha)

    def _criar_backup(self, nome, fontes, categoria, excluir, fixados, simular_falha):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", nome):
            raise ErroArmazem("nome de backup inválido")
        if nome in self._indice()["backups"] or os.path.exists(os.path.join(self.raiz, "backups", nome)):
            raise ErroArmazem("o backup '%s' já existe (sobrescrita proibida)" % nome)
        self.recolher_incompletos()
        base = os.path.join(self.raiz, "backups", nome)
        arvore = os.path.join(base, "arvore")
        os.makedirs(arvore)
        rx_ex = re.compile(excluir) if excluir else None
        rx_fx = re.compile(fixados) if fixados else None
        itens, novos_bytes, total_bytes, n_links, n_copias, excluidos = [], 0, 0, 0, 0, []
        ignorados_links = []
        for prefixo, fo in sorted(fontes.items()):
            origem = _longo(fo["pasta"])
            for r, ds, fs in os.walk(origem):
                ds.sort()
                for d in list(ds):                                   # links/junções nunca são seguidos
                    pd = os.path.join(r, d)
                    if os.path.islink(pd) or (hasattr(os.path, "isjunction") and os.path.isjunction(pd)):
                        ds.remove(d); ignorados_links.append(pd)
                ds[:] = [d for d in ds if d != "__pycache__"]
                if fo["so_topo"]:
                    ds[:] = []
                for f in sorted(fs):
                    if fo["filtro"] and not fo["filtro"](f):
                        continue
                    src = os.path.join(r, f)
                    if os.path.islink(src):
                        ignorados_links.append(src); continue
                    rel = (prefixo + "/" + os.path.relpath(src, origem).replace("\\", "/")).strip("/")
                    if not caminho_seguro(rel):
                        raise ErroArmazem("caminho de origem inválido para o manifesto: %r" % rel)
                    if rx_ex and rx_ex.search(rel) and not (rx_fx and rx_fx.search(rel)):
                        excluidos.append(rel); continue
                    sha, novo = self.gravar_objeto(src, simular_falha=simular_falha if simular_falha == "meio_do_objeto" else None)
                    n = os.path.getsize(src); total_bytes += n
                    if novo:
                        novos_bytes += n
                    dst = _longo(os.path.join(arvore, *rel.split("/")))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    try:
                        os.link(_longo(self.caminho_objeto(sha)), dst); n_links += 1
                    except OSError:
                        shutil.copyfile(self.caminho_objeto(sha), dst); _somente_leitura(dst); n_copias += 1
                    itens.append({"caminho": rel, "bytes": n, "sha256": sha, "categoria": categoria(rel) if categoria else None,
                                  "fixado": bool(rx_fx and rx_fx.search(rel))})
                    if simular_falha == "antes_do_manifesto" and len(itens) == 2:
                        raise KeyboardInterrupt("interrupção simulada antes do manifesto")
        man = {"esquema": ESQUEMA, "nome": nome, "criado": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
               "arquivos": itens, "excluidos": len(excluidos)}
        p_man = os.path.join(base, "manifesto.json")
        _gravar_json_atomico(p_man, man)
        sha_man = sha_arquivo(p_man)
        with open(os.path.join(base, "manifesto.sha256"), "x", encoding="utf-8") as f:
            f.write(sha_man + "\n")
        _somente_leitura(p_man); _somente_leitura(os.path.join(base, "manifesto.sha256"))
        if simular_falha == "antes_do_indice":
            raise KeyboardInterrupt("interrupção simulada antes do índice")
        ind = self._indice()
        ind["backups"][nome] = {"manifesto_sha256": sha_man, "arquivos": len(itens), "bytes": total_bytes}
        _gravar_json_atomico(self.p_indice, ind)
        return {"nome": nome, "arquivos": len(itens), "bytes": total_bytes, "bytes_novos": novos_bytes, "links": n_links,
                "copias": n_copias, "excluidos": len(excluidos), "links_ignorados": len(ignorados_links)}

    # ------------------------------------------------------------ verificação, restauração, reparo
    def manifesto(self, nome):
        info = self._indice()["backups"].get(nome)
        if not info:
            raise ErroArmazem("backup '%s' não está concluído no índice" % nome)
        p = os.path.join(self.raiz, "backups", nome, "manifesto.json")
        if sha_arquivo(p) != info["manifesto_sha256"]:
            raise ErroArmazem("manifesto de '%s' não confere com o índice" % nome)
        with open(p, encoding="utf-8") as f:
            man = json.load(f)
        ruins = [it.get("caminho") for it in man.get("arquivos", []) if not caminho_seguro(it.get("caminho"))]
        if ruins:
            raise ErroArmazem("manifesto de '%s' com caminho inseguro: %r" % (nome, ruins[:3]))
        return man

    def verificar(self, nomes=None, arvore=True):
        """[] = tudo íntegro. Confere índice, manifestos, objetos (SHA-256) e (arvore=True) a árvore de cada backup.
        Numa cópia externa (sem árvores) use arvore=False."""
        problemas = []
        nomes = nomes or sorted(self._indice()["backups"])
        cache = {}
        for nome in nomes:
            try:
                man = self.manifesto(nome)
            except (ErroArmazem, OSError, ValueError) as e:
                problemas.append({"backup": nome, "problema": "manifesto", "detalhe": str(e)}); continue
            for it in man["arquivos"]:
                obj = self.caminho_objeto(it["sha256"])
                if it["sha256"] not in cache:
                    cache[it["sha256"]] = sha_arquivo(obj) if os.path.isfile(obj) else None
                if cache[it["sha256"]] != it["sha256"]:
                    problemas.append({"backup": nome, "problema": "objeto_ausente" if cache[it["sha256"]] is None else "objeto_corrompido",
                                      "caminho": it["caminho"], "sha256": it["sha256"]})
                arq = _longo(os.path.join(self.raiz, "backups", nome, "arvore", *it["caminho"].split("/")))
                if arvore and not os.path.isfile(arq):
                    problemas.append({"backup": nome, "problema": "arvore_sem_arquivo", "caminho": it["caminho"]})
                elif arvore and not (os.path.isfile(obj) and os.path.samefile(arq, obj)) and sha_arquivo(arq) != it["sha256"]:
                    problemas.append({"backup": nome, "problema": "arvore_corrompida", "caminho": it["caminho"], "sha256": it["sha256"]})
        return problemas

    def restaurar(self, nome, destino, proibidos=()):
        """restaura o backup COMPLETO numa pasta NOVA, a partir dos objetos (cópias normais, independentes).
        'proibidos': pastas onde a restauração nunca pode cair (ex.: as origens vivas)."""
        if os.path.exists(destino) or os.path.exists(destino + ".parcial"):
            raise ErroArmazem("o destino já existe (restauração nunca sobrescreve)")
        if _dentro(destino, self.raiz):
            raise ErroArmazem("o destino não pode ficar dentro do armazém")
        for p in proibidos:
            if _dentro(destino, p) or _dentro(p, destino):
                raise ErroArmazem("o destino não pode ficar dentro (nem conter) uma pasta protegida: %s" % p)
        man = self.manifesto(nome)
        tmp = destino + ".parcial"                        # só vira 'destino' quando TUDO conferiu
        for it in man["arquivos"]:
            obj = self.caminho_objeto(it["sha256"])
            if not os.path.isfile(obj) or sha_arquivo(obj) != it["sha256"]:
                raise ErroArmazem("objeto ausente ou corrompido: %s (rode reparar)" % it["caminho"])
            dst = _longo(os.path.join(tmp, *it["caminho"].split("/")))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(obj, dst)
            if sha_arquivo(dst) != it["sha256"]:
                raise ErroArmazem("a cópia restaurada não confere: %s" % it["caminho"])
        os.makedirs(tmp, exist_ok=True)
        os.replace(tmp, destino)
        return len(man["arquivos"])

    def reparar(self, fontes_alternativas):
        with self.trava("reparar"):
            return self._reparar(fontes_alternativas)

    def _reparar(self, fontes_alternativas):
        """objetos corrompidos/ausentes: quarentena + recuperação de fontes alternativas (pastas), conferindo o SHA-256.
        Devolve {'recuperados': [...], 'irrecuperaveis': [{'sha256', 'backups'}]}."""
        ruins = {}
        for p in self.verificar(arvore=False):
            if p["problema"] in ("objeto_corrompido", "objeto_ausente"):
                ruins.setdefault(p["sha256"], set()).add(p["backup"])
        if not ruins:
            return {"recuperados": [], "irrecuperaveis": []}
        tamanhos = {}
        for nome in self._indice()["backups"]:
            for it in self.manifesto(nome)["arquivos"]:
                tamanhos[it["sha256"]] = it["bytes"]
        candidatos = {}
        for pasta in fontes_alternativas:
            for r, _, fs in os.walk(pasta):
                for f in fs:
                    p = os.path.join(r, f)
                    candidatos.setdefault(os.path.getsize(p), []).append(p)
        rec, irr = [], []
        for sha, bks in sorted(ruins.items()):
            obj = self.caminho_objeto(sha)
            if os.path.isfile(obj):
                self._quarentena(obj, "sha256_nao_confere")
            achou = None
            for p in candidatos.get(tamanhos[sha], []):
                if sha_arquivo(p) == sha:
                    achou = p; break
            if achou:
                self.gravar_objeto(achou, sha)
                self._religar(sha, bks)
                rec.append({"sha256": sha, "de": achou, "backups": sorted(bks)})
            else:
                irr.append({"sha256": sha, "backups": sorted(bks)})
        return {"recuperados": rec, "irrecuperaveis": irr}

    def _religar(self, sha, backups):
        """a árvore apontava para o objeto corrompido (mesmo arquivo físico): o arquivo da árvore passa a ser um link
        para o objeto recuperado. O conteúdo corrompido já está guardado na quarentena."""
        for nome in backups:
            for it in self.manifesto(nome)["arquivos"]:
                if it["sha256"] != sha:
                    continue
                arq = _longo(os.path.join(self.raiz, "backups", nome, "arvore", *it["caminho"].split("/")))
                if os.path.isfile(arq):
                    os.chmod(arq, stat.S_IWRITE); os.remove(arq)
                try:
                    os.link(self.caminho_objeto(sha), arq)
                except OSError:
                    shutil.copyfile(self.caminho_objeto(sha), arq); _somente_leitura(arq)

    # ------------------------------------------------------------ cópia externa independente
    def exportar(self, destino, ferramenta=__file__):
        """cópia AUTOCONTIDA: objetos + manifestos + índice + esta ferramenta, só cópias normais (sem links)."""
        if os.path.exists(destino):
            raise ErroArmazem("destino já existe")
        os.makedirs(destino)
        n = 0
        for sub in ("objetos",):
            for r, _, fs in os.walk(os.path.join(self.raiz, sub)):
                for f in fs:
                    if f.endswith(".parcial"):
                        continue
                    src = os.path.join(r, f); dst = os.path.join(destino, os.path.relpath(src, self.raiz))
                    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); n += 1
        for nome in self._indice()["backups"]:
            for f in ("manifesto.json", "manifesto.sha256"):
                src = os.path.join(self.raiz, "backups", nome, f); dst = os.path.join(destino, "backups", nome, f)
                os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
        shutil.copyfile(self.p_indice, os.path.join(destino, "indice.json"))
        shutil.copyfile(ferramenta, os.path.join(destino, "armazem.py"))
        return n
