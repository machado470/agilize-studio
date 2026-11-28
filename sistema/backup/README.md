# sistema\backup · P-047 (PROTÓTIPO — não está em uso)

O backup oficial continua sendo `Backups\AGILIZE\_ferramentas\backup_agilize_v2.py` (cópia completa + manifesto). O dono aprovou só o **princípio** da deduplicação e o **desenvolvimento de um protótipo isolado**; nada aqui é apontado para `Backups\AGILIZE`.

| Arquivo | O que faz |
|---|---|
| `simular_deduplicacao.py` | lê os `manifesto.csv` dos backups existentes (somente leitura) e calcula a economia real da política |
| `armazem.py` | protótipo do armazém por conteúdo: objetos por SHA-256 (somente leitura), árvores por links rígidos, manifesto + índice atômicos, verificação, restauração atômica, reparo de corrupção com quarentena, cópia externa autocontida, caminhos longos do Windows |

Testes: `py -X utf8 testes\backup\test_armazem.py` (15 testes, dados sintéticos em pasta temporária) e `py -X utf8 testes\backup\validar_real.py` (lê projetos, marcas, referências e travas do repositório e grava só num armazém temporário, apagado no fim). Desenho completo: `docs\P-047-POLITICA-DE-BACKUP.md`.

## Validação piloto (2026-11-28) — a v2 continua sendo a ferramenta oficial
`backup_v3_piloto.py` usa o armazém com as MESMAS origens e filtros da v2, num armazém separado (`%USERPROFILE%\Backups\AGILIZE_piloto_v3`). Proteções acrescentadas ao `armazem.py` para o piloto: trava por armazém (dono vivo → recusa; morto → trava para a quarentena), origens validadas (existentes, sem link/junção, sem sobreposição, armazém fora delas), caminhos de manifesto seguros (sem `..`, raiz, unidade), restauração recusada dentro do armazém, das origens vivas ou da v2, filtros por origem.
Testes: `testes\backup\test_armazem.py` (15) · `testes\backup\validar_piloto.py` (restauração integral contra as origens, Git, PSDs protegidos, referências, ativos).
