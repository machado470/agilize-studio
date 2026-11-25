# sistema\git-hooks · proteções do repositório (versionadas)

| Hook | Efeito |
|---|---|
| `pre-commit` | recusa commit cujo conteúdo novo pareça chave/credencial (`sk-…`, AWS `AKIA…`, `ghp_…`, chaves privadas PEM) |
| `pre-push` | recusa **qualquer** envio: o repositório é exclusivamente local (DECISOES D-018) |

Ativação: o repositório usa `core.hooksPath = sistema/git-hooks`, então os hooks valem direto da pasta versionada.

## Reinstalar (após restaurar backup, clonar localmente ou se `core.hooksPath` sumir)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\william machado\AGILIZE\sistema\git-hooks\instalar-hooks.ps1"
```
Conferir: `git -C "C:\Users\william machado\AGILIZE" config core.hooksPath` → `sistema/git-hooks`.

## Remover a proteção (só com decisão do dono)
`git config --unset core.hooksPath` desativa os hooks versionados. Não faça isso sem registrar em DECISOES.md.