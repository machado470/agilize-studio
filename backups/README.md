# Backups

Os backups ficam FORA desta raiz e do Git: `C:\Users\william machado\Backups\AGILIZE\AGILIZE_<data_hora>\` (manifesto SHA-256 + RESTAURAR.md). Nenhum backup é sobrescrito: cada execução cria uma pasta nova.

| Backup | Script | Conteúdo |
|---|---|---|
| AGILIZE_2026-11-24_222752 | v1 | legado AGILIZE + skills + fontes + memória (96 arquivos, 205,6 MB) |
| AGILIZE_2026-11-24_232508 | **v2** | tudo do v1 **+ esta raiz AGILIZE STUDIO** (`studio/AGILIZE`, inclusive `.git`) — 182 arquivos, 386,9 MB, verificado 182/182 |

Novo backup (use o v2):
```
py "C:\Users\william machado\Backups\AGILIZE\_ferramentas\backup_agilize_v2.py"
```
Verificar um backup:
```
py "C:\Users\william machado\Backups\AGILIZE\_ferramentas\backup_agilize_v2.py" --verificar "C:\Users\william machado\Backups\AGILIZE\AGILIZE_<data_hora>"
```
Restauração: `RESTAURAR.md` dentro de cada pasta de backup. Pendente: cópia externa (PENDENCIAS P-003).
