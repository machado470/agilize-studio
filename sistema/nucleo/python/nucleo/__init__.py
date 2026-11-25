"""Núcleo compartilhado do motor AGILIZE STUDIO (P1.3.2) — lado Python.

Funções puras, sem nenhuma API da Adobe. O espelho ES3 fica em sistema\\nucleo\\jsx\\
e as duas implementações são comparadas pelos mesmos vetores (testes\\nucleo\\vetores\\).

Uso:  sys.path.insert(0, r"<raiz>\\sistema\\nucleo\\python");  from nucleo import cores, grade, tokens
"""
VERSAO = "1.0.0"
MODULOS = ["erros", "validacao", "jsonc", "cores", "geometria", "grade", "alinhamento",
           "tipografia", "tokens", "elementos", "log", "config"]
