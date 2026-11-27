# Testes

regressao\ (ex.: R4 refeita deve igualar a R4) e fixtures\ (casos de controle: ativo com franja, duplicata, texto abaixo do mínimo).

## Bateria por nível (P1.3.8)
`py -X utf8 testes\bateria.py <nível>` — as suítes rodam uma por vez; a tela mostra uma linha por suíte e o detalhe fica em `.execucoes\baterias\<carimbo>\` (fora do Git).

| Nível | Quando | O que roda |
|---|---|---|
| `rapida [arquivos]` | alteração pontual | só as suítes afetadas, SEM Photoshop |
| `afetadas [arquivos]` | integração | as suítes afetadas, COM Photoshop |
| `suite <nome> [-k padrão]` | um teste | uma suíte ou parte dela |
| `completa` | **marco de aprovação / commit** | todas, com o repositório congelado (assinatura antes e depois), travas, execuções órfãs, PSDs protegidos (`psd-protegidos.json`), credenciais, arquivos grandes, remotos e `diff --check` |

- Sem arquivos, `rapida`/`afetadas` usam o que mudou desde o HEAD. Um arquivo fora do mapa seleciona TODAS as suítes (conservador); `.md` não seleciona nenhuma.
- `rapida`/`afetadas` reaproveitam uma suíte que já passou com a MESMA assinatura de entrada (SHA-256 de tudo de que ela depende); `--sem-reaproveitar` desliga. Só `completa` vale para commit, e ela nunca reaproveita.
