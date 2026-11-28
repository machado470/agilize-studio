# P-047 · Política de backup com deduplicação (detalhamento)

**Status (dono, 2026-11-27):** o PRINCÍPIO da deduplicação está aprovado; a implementação definitiva NÃO. Este documento detalha o desenho para a decisão. Nada foi implementado; nenhum backup existente foi excluído, convertido ou sobrescrito. A única ferramenta nova é uma simulação somente leitura (`sistema\backup\simular_deduplicacao.py`).

## 1. Diagnóstico (medido nos manifestos dos 11 backups)
- Tamanho atual de todos os backups: **22,9 GB**. O último (2026-11-27 18:54) tem 8,6 GB, dos quais **82,6 % são resultados de teste reproduzíveis**; o código com todo o histórico Git ocupa ~1 MB.
- Cada backup copia de novo os mesmos PSDs grandes (a R5 tem 100 MB e está em todos desde 26/11).

## 2. Categorias
| | Categoria | Conteúdo | No backup |
|---|---|---|---|
| A | Código e histórico Git | `.git`, `sistema\`, `testes\` (código) | sempre |
| B | Identidades visuais | `marcas\*\identidade\`, `Documents\...\marca.*`, `padrao-visual.md`, fontes | sempre |
| C | Projetos editáveis | PSDs (R1–R5, candidatas, campanhas), briefings, receitas, prévias finais | sempre, deduplicado |
| D | Ativos originais | `ativos\`, `referencias\ia`, `stock`, `ORIGEM.md`, biblioteca | sempre, deduplicado |
| E | Referências de regressão | `testes\regressao\referencias\` (PNG + manifestos) | sempre |
| F | Documentação e memória | documentos permanentes, `docs\`, memória, skills | sempre |
| G | Evidências essenciais | `registro.json` de execuções, `resumo.json` de baterias, travas recuperadas, `incompletos\`, evidências FIXADAS de incidentes | sempre |
| H | Reproduzíveis | `testes\*\resultados\`, `cache-slides\`, texturas por semente, logs comuns do executor, `__pycache__` | **fora** (regenerados) |

## 3. Desenho detalhado
### 3.1 Manifestos e identificação por SHA-256
- **Armazém por conteúdo:** `Backups\AGILIZE\_armazem\objetos\<sha[0:2]>\<sha256>`. Cada conteúdo é gravado UMA vez; o nome do objeto É o seu SHA-256.
- **Manifesto por backup:** o `manifesto.csv` atual ganha `categoria` e `objeto` (= sha256); continua com arquivo, origem, bytes, data. Um `manifesto.sha256` guarda o hash do próprio manifesto, e o `indice-de-backups.json` do armazém lista cada backup com esse hash.
- **Gravação atômica:** objeto novo é gravado como `.parcial`, conferido pelo SHA-256 e só então renomeado. Um objeto existente nunca é regravado.

### 3.2 Integridade dos arquivos compartilhados
- Objetos ficam **somente leitura**. Cada backup é uma pasta completa e navegável cujos arquivos C/D são **links rígidos** (NTFS) para os objetos; como o conteúdo é o mesmo arquivo físico, nada é duplicado.
- **Contagem de referências** no índice: um objeto só pode sair do armazém quando nenhum manifesto o cita (e só por decisão do dono).
- `--verificar` recalcula o SHA-256 de cada objeto citado pelo manifesto; `--verificar-armazem` confere TODOS os objetos e o índice. A simulação mostra 525 conteúdos citados por mais de 5 backups: são os que mais importam conferir.

### 3.3 Restauração de qualquer versão histórica
- Cada backup continua restaurável sozinho, com o mesmo procedimento atual: renomear a pasta atual e copiar a pasta do backup. A cópia por cima de links rígidos gera arquivos normais e independentes.
- Restaurar só um arquivo: localizar no manifesto e copiar o objeto pelo SHA-256.
- O histórico Git de cada etapa já permite voltar a qualquer commit; os PSDs e ativos daquela data vêm do manifesto do backup correspondente.

### 3.4 Preservação de ativos e PSDs originais
- C e D NUNCA são excluídos pela política. Um original alterado gera um objeto novo; o antigo continua no armazém e no manifesto antigo.
- Uma lista `protegidos` (os 7 PSDs de `testes\psd-protegidos.json` + ativos de IA) é conferida a cada backup: se o SHA-256 mudar, o backup avisa e preserva as duas versões.

### 3.5 Evidências de incidentes
- `evidencias-fixadas.json` (versionado) lista caminhos de incidentes (ex.: `.execucoes\_travas\abandonadas\`, evidência da trava ressuscitada, cópias de recuperação). Itens fixados são categoria G mesmo dentro de pastas que seriam H. A ferramenta recusa um backup que deixaria de fora uma evidência fixada.

### 3.6 Verificação das referências de regressão
- E é copiada sempre; o backup confere cada PNG contra o `manifesto.json` da referência (SHA-256) e roda o teste de regressão em modo leitura no teste de restauração.

### 3.7 Recuperação em caso de corrupção
- **Objeto corrompido** (SHA-256 não confere): o armazém procura o mesmo conteúdo em outra fonte, nesta ordem: a pasta de trabalho atual, a cópia externa (3.8) e backups antigos ainda no formato completo. Se achar, regrava o objeto com conferência; se não, o relatório lista os backups e arquivos afetados.
- **Manifesto corrompido:** o hash dele está no índice; o manifesto pode ser reconstruído a partir da pasta do backup (os links rígidos apontam para os objetos).
- **Índice corrompido:** reconstruído varrendo os manifestos.
- Nenhuma dessas rotinas apaga nada: o que não confere vai para `_armazem\quarentena\`.

### 3.8 Backup externo independente
- Como o armazém fica pequeno (≈1,4 GB hoje), a cópia externa (P-003) passa a ser viável: uma cópia autocontida (objetos + manifestos + índice + ferramenta + RESTAURAR), sem depender de links rígidos no destino (exFAT e nuvem não têm links: o destino recebe cópias normais).
- Verificação independente no destino com a mesma ferramenta (`--verificar`).

## 4. Simulação de economia REAL (com os SHA-256 dos manifestos existentes)
`py -X utf8 sistema\backup\simular_deduplicacao.py "C:\Users\william machado\Backups\AGILIZE"` (somente leitura):

| Cenário | Espaço |
|---|---|
| Hoje (11 backups completos) | **22,9 GB** |
| Só deduplicação (mantendo os reproduzíveis) | 5,74 GB (−75 %) |
| **Política proposta** (deduplicação + sem categoria H) | **1,42 GB (−93,8 %)** |

Armazém da política por categoria: C projetos 1.255,5 MB · G evidências 118,0 MB · E referências 30,8 MB · D ativos 11,8 MB · B identidade 3,9 MB · A código e Git 3,2 MB · F documentação 1,2 MB.

Custo de cada backup NOVO (só o conteúdo inédito):
| Backup | Atual | Com a política |
|---|---|---|
| 2026-11-26 18:53 | 3.132,6 MB | 114,4 MB |
| 2026-11-27 07:55 | 5.748,3 MB | 2,8 MB |
| 2026-11-27 18:54 | 8.626,1 MB | 233,0 MB (candidata da R5 e campanha nova) |

## 5. Plano de adoção (só depois da aprovação definitiva)
1. Implementar a ferramenta v3 com testes próprios (armazém, links, verificação, corrupção simulada, restauração).
2. Rodar em PARALELO à v2 por um marco (os dois backups), comparando restaurações.
3. Só então decidir se os 11 backups antigos são convertidos (sem perda, conferindo SHA-256 antes e depois) ou mantidos.
