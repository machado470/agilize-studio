# Registro de decisões

Formato: **D-NNN · data · decisão** — motivo · consequência. Decisões só são reabertas com motivo novo e aprovação do dono.

| # | Data | Decisão | Motivo / consequência |
|---|---|---|---|
| D-001 | 2026-11-13 | Usar a skill `carrossel-photoshop` (Photoshop via COM + ExtendScript) como motor de montagem | Já pronta e testada; fica **sem modificações**, usada por referência |
| D-002 | 2026-11-20 | Pasta de trabalho `Documents\Carrosséis`, uma pasta por marca | Convenção da skill; legado preservado |
| D-003 | 2026-11-20 | AGILIZE é **marca própria** | Confirmado pelo dono |
| D-004 | 2026-11-20 | Paleta oficial: preto #0B0B0B, laranja #FF6B00 → #FF8C00; fontes do site: Space Grotesk (títulos) e Inter (texto) | Medido no Instagram e lido no código do site |
| D-005 | 2026-11-20 | Linguagem visual **V3 "campanha publicitária"**: fundo cobre #2A1205/#672706/#853509, luz radial, grão, anéis, vinheta, protagonista real em objeto inteligente | Aproxima das publicações reais; V2 (preta minimalista) fica obsoleta |
| D-006 | 2026-11-20 | **Barlow Condensed** (OFL) como display das manchetes — **não é fonte oficial da AGILIZE** | Fontes dos posts não identificadas; não inventar oficialidade |
| D-007 | 2026-11-20 | Padrão visual obrigatório (`padrao-visual.md`): marca forte (≥ 3/5 slides), celular primeiro, mínimos (manchete 90–170, destaque 140–240, apoio ≥ 34, rótulo ≥ 18, assinatura ≥ 40) | Aprendizado do feed real |
| D-008 | 2026-11-20 | Imagens de IA geradas **pelo dono** fora daqui; API pausada | Controle de custo; decisão do dono |
| D-009 | 2026-11-24 | `agilize-producao` com **trava de custo** em 3 camadas (acionamento, código, gerador) e reversão documentada | Impedir gasto acidental; validado offline 14/14 |
| D-010 | 2026-11-24 | Backups locais datados com manifesto SHA-256 em `C:\Users\william machado\Backups\AGILIZE\`, fora do Git | Recuperação verificável; PSDs grandes não vão ao Git |
| D-011 | 2026-11-24 | Luz principal do alto à esquerda → **sombras para baixo-direita** em todos os elementos | Inconsistência encontrada na R3, corrigida na R4 |
| D-012 | 2026-11-24 | Efeitos (sombra, halo, brilho, reflexo) **sempre em camadas separadas**; elementos limpos | Regra do dono; reuso e edição |
| D-013 | 2026-11-24 | Arquitetura **AGILIZE STUDIO** aprovada (com ajustes): raiz central, núcleo comum, adaptadores Photoshop e Illustrator, biblioteca raster+vetor, QA como dados, fonte única de identidade, multi-marca, skills especializadas sob `agilize-studio` | Evitar duplicação de código/regras; escalar para outras marcas |
| D-014 | 2026-11-24 | Raiz em `C:\Users\william machado\AGILIZE\` (sem acentos) | Caminhos com acento são frágeis no ExtendScript |
| D-015 | 2026-11-24 | Versionar no Git **apenas código, configuração e documentação**; PSD, imagens pesadas, exportações, backups, logs e credenciais ficam fora (`.gitignore`) | Repositório leve; binários no backup |
| D-016 | 2026-11-24 | Audiovisual fica para fase futura (P5); só pontos de extensão (`_video-futuro`) | Escopo do dono |
| D-017 | 2026-11-24 | Cachurrasco **não migra** nesta fase; a estrutura já prevê `marcas\<nova-marca>\` | Escopo do dono |

| D-018 | 2026-11-24 | Git for Windows (oficial, winget) com repositório **exclusivamente local** na raiz AGILIZE; hook `pre-push` bloqueia publicação; hook `pre-commit` bloqueia conteúdo com formato de chave | Autorização do dono; nada vai ao GitHub |
| D-019 | 2026-11-24 | `marca.json` com 5 camadas: **oficial** (permanente) · **padroes** (regras aprovadas p/ todas as campanhas) · **campanhas.<id>** (escolha criativa, não obrigatória) · **provisorio** · **pendente_aprovacao** | Separar identidade de estilo de campanha; V3 não vira identidade sem decisão (PA-03) |
| D-020 | 2026-11-24 | Derivados (`marca.jsx`, `base.css`, `tokens.json`, `cores.ase`, `tabela-de-tokens.md`) **sempre gerados**, determinísticos, com sha256 da fonte no cabeçalho; nunca editados à mão | Fonte única verificável (`gerar.py --conferir`) |
| D-021 | 2026-11-24 | Esquema `agilize-studio/marca@1` vale para qualquer marca; nova marca = copiar `marcas\_modelo-de-marca` | Multi-marca sem mexer no núcleo |
| D-022 | 2026-11-24 | Limiares de contraste **propostos** (apoio 4.5:1, manchete 3:1) — geram aviso, não reprovação, até aprovação (PA-04) | Evitar regra não aprovada |

| D-023 | 2026-11-25 | **Space Grotesk e Inter** são as fontes oficiais | Decisão do dono |
| D-024 | 2026-11-25 | Estilo cobre da V3/R4 **permanece escolha criativa de campanha** (não é padrão da marca) | Decisão do dono (PA-03) |
| D-025 | 2026-11-25 | Contraste mínimo de referência **4,5:1 (apoio)** e **3:1 (manchetes grandes)**, agora **bloqueante** na validação | Decisão do dono (PA-04); substitui D-022 |
| D-026 | 2026-11-25 | Preservar metadados de origem das imagens (ex.: C2PA) quando disponíveis | Decisão do dono |
| D-027 | 2026-11-25 | Cores neutras permanecem **provisórias** | Decisão do dono (PA-05) |
| D-028 | 2026-11-25 | "Fale com a AGILIZE" é CTA **preferencial, não obrigatória** | Decisão do dono (PA-08 / P-017) |
| D-029 | 2026-11-25 | Hooks de proteção **versionados** em `sistema\git-hooks`, ativos via `core.hooksPath`; reinstalação por `instalar-hooks.ps1` | Proteções sobrevivem a restauração e não dependem de `.git\hooks` |
| D-030 | 2026-11-25 | Sem reconstrução artificial do histórico da P1.1: um único commit inicial com o estado verificado | Não há cópia comprovável do estado exato da P1.1 |

| D-031 | 2026-11-25 | Regressão em duas frentes complementares: **imagem** (Pillow, genérica) + **inventário** de camadas (`agilize-studio/inventario@1`, produzido por adaptador de programa) | Uma cobre o que a outra não vê (ex.: sombras suaves → inventário; camadas raster soltas → imagem); reutilizável no Illustrator |
| D-032 | 2026-11-25 | Toda diferença acima da tolerância é **regressão**, a menos que declarada (página + origem + região/alvo + motivo) no caso; esperadas não observadas geram aviso | Separar intencional de acidental sem coringas |
| D-033 | 2026-11-25 | Tolerâncias calibradas por medição real (ruído de grão e JPEG × sinais do QA e R3→R4); nenhuma afrouxada para teste passar | `docs\P1.3.1-CALIBRACAO.md` |
| D-034 | 2026-11-25 | `.gitattributes` com `eol=lf` para todo texto (hooks e derivados inclusive) e binários marcados | Provado: sem ele, um clone quebra hooks e derivados |
| D-035 | 2026-11-25 | Referências de regressão: PNG fora do Git; `inventario.json`/`manifesto.json` versionados; resultados não versionados | Repositório leve; resultados são regeneráveis |
| D-036 | 2026-11-25 | A R4 é **referência técnica provisória** da regressão — não implica aprovação visual (P-001 continua aberta) | Instrução do dono |
| D-037 | 2026-11-25 | Núcleo em **duas implementações espelhadas** (Python e ES3) com os mesmos nomes, provadas iguais por **vetores compartilhados**; sem APIs da Adobe | O ES3 não roda Python e vice-versa; os vetores impedem divergência |
| D-038 | 2026-11-25 | Validação completa de configuração **só no Python**, antes de chamar o programa; o ES3 confere JSON e esquema/versão | Evita um segundo validador de esquema no ES3 sem necessidade comprovada |
| D-039 | 2026-11-25 | Tokens: um resolvedor por marca e no máximo uma campanha; campanha nunca substitui regra da marca (`REGRA_DA_MARCA_PROTEGIDA`); provisório só com permissão | Separar regras da marca de escolhas criativas |
| D-040 | 2026-11-25 | JSON canônico idêntico byte a byte nas duas linguagens (números no formato do JavaScript, mais curtos e exatos); faixa numérica 0 ou 1e-300..1e300 | Medido: o ExtendScript do PS 22.5 formata com 15 dígitos e lê 16–17 dígitos de forma inexata |
| D-041 | 2026-11-25 | Arquivos ES3 do núcleo em ASCII puro (`\uXXXX`) e checados por `verificar_es3.py`; único global `NUCLEO` | A leitura de codificação difere entre JScript e ExtendScript |
| D-042 | 2026-11-25 | Compatibilidade declarada só quando executada: JScript e Photoshop **comprovadas**; Illustrator **presumida** até ser testado | Instrução do dono (comprovada × presumida) |
| D-043 | 2026-11-25 | Validador compartilhado (`identidade._checar`) ampliado em vez de criar outro; palavra de esquema fora do subconjunto = contrato **recusado**; chaves `_...` são anotações livres | Reuso (sem duplicar) e nenhuma regra ignorada em silêncio |
| D-044 | 2026-11-25 | Campanhas: ids em que um é prefixo do outro (com `-`) proibidos no gerador; o resolvedor recusa a ambiguidade (`CONFIG_INVALIDA`) e não adivinha. O `tokens.json` não ganhou lista de campanhas | Uma lista de campanhas mudaria os bytes dos derivados da AGILIZE |
| D-045 | 2026-11-25 | P-024: o gerador usa **papéis** (`destaque`, `escuro`...). Se não forem declarados, saem de uma regra genérica: 1º gradiente, menor luminância, maior contraste. Uma marca sem gradiente declara `papeis.destaque`. `VERSAO_GERADOR` fica em 1.1.0 porque a saída da AGILIZE não mudou | Independência entre marcas sem alterar a identidade oficial |
| D-046 | 2026-11-25 | A marca fictícia de testes fica em `testes\identidade\fixtures\`, não em `marcas\`, e os derivados dela são versionados | Não confundir com marca real; dar ao ES3 um `tokens.json` gerado de verdade |
| D-047 | 2026-11-25 | JSON: chave repetida e `__proto__` são recusadas nos dois leitores. No Python, inteiros acima de 2^53 são escritos como o double, igual ao ES3 | Ambiguidade e divergência entre motores encontradas na revisão |
| D-048 | 2026-11-25 | Adaptador Photoshop recebe um **trabalho declarativo** (10 operações, lista fechada, neutras de programa), validado obrigatoriamente no Python e de novo no ES3; nenhum campo aceita código | Segurança e reaproveitamento pelo futuro adaptador Illustrator |
| D-049 | 2026-11-25 | O ES3 só executa o trabalho **resolvido** cujo hash FNV-1a confere com o do Python; limites vêm de `limites.json` fixo + tetos absolutos no código (iguais nos dois lados) | A proteção não depende de instruções nem do conteúdo do trabalho |
| D-050 | 2026-11-25 | Limites operacionais conservadores: lado 20000 px (PSD salva até 30000, medido), área 60 Mpx, 20 páginas, 72–600 ppi, memória estimada 1536 MB | Medição no PS 22.5.1 + máquina de 16 GB |
| D-051 | 2026-11-25 | Gravação em `.parcial` e renomeação só no fim; documento da execução marcado (`info.instructions`) e fechado pelo `documentID`; preferências restauradas | Falha nunca gera arquivo final; documentos do usuário intocados |
| D-052 | 2026-11-25 | Formas vetoriais (camadas de forma), imagens como objetos inteligentes e efeitos em camadas de pixels separadas; fonte ausente é erro, nunca substituição silenciosa | Editabilidade profissional; padrão visual ("efeitos em camadas separadas") |
| D-053 | 2026-11-25 | Estilo = **configuração JSON** compilada em Python para o contrato do adaptador (P1.3.3); nenhum estilo tem código nem renderizador próprio | Estilo novo sem mudar adaptador nem núcleo |
| D-054 | 2026-11-25 | Contratos separados: briefing (conteúdo), estilo (configuração), receita (composição com variantes), tokens (marca). Receita sem cor/fonte/tamanho; briefing sem coordenadas | Conteúdo muda sem mexer no estilo; estilo muda sem mexer no adaptador |
| D-055 | 2026-11-25 | Fonte do estilo só por token da marca; tamanho, margem, linhas e contraste **aprovado** abaixo da marca → `REGRA_DA_MARCA_PROTEGIDA` (contraste só proposto = aviso) | Nenhum estilo sobrescreve regra obrigatória da marca |
| D-056 | 2026-11-25 | Texto que não cabe é recusado (compilação + `caber` do adaptador), nunca reduzido abaixo do mínimo; imagem ausente: o estilo escolhe `omitir` ou `falhar` | Tratamento seguro e explícito |
| D-057 | 2026-11-25 | Entrega: `saida_tecnica_concluida` só com todas as peças ok; qualquer falha → `incompleta`; `aprovada_para_publicacao` sempre false (aprovação é do dono, fora do motor) | Separar saída técnica de peça aprovada |
| D-058 | 2026-11-25 | Estilos da P1.3.4 só fictícios e de teste (`testes\composicao\fixtures`); `sistema\estilos\` recebe o estilo da R4 na P1.3.5 | Escopo definido pelo dono |
| D-059 | 2026-11-26 | Composição precisa = **cena** em variante de receita do PROJETO (px num formato-base) + **componentes** do estilo (camadas com coordenadas lineares `[cw, ch, px, cs]`, sem código, ciclo recusado). As receitas genéricas não recebem variante da campanha | Comportamento particular fica na configuração, nunca no motor |
| D-060 | 2026-11-26 | Operações novas do adaptador só as comprovadas pela R4 e genéricas: forma composta, contorno, luz retangular/arredondada + `abaixo_de`, máscara invertida, desfoque como filtro inteligente, `encostar`, `risco`, alinhar a retângulo | Reaproveitar o que existe; editabilidade |
| D-061 | 2026-11-26 | Grão = textura PNG **RGB** gerada por semente (xorshift64* + Box–Muller), conferida por SHA-256, não versionada; nunca 'Adicionar ruído' | Montagens repetíveis pixel a pixel; PNG em cinza clareava o fundo ~13% |
| D-062 | 2026-11-26 | Memória estimada por ÁREA ocupada (luz/efeito/imagem/máscara), mesma fórmula no Python e no ES3; limite de 1536 MB mantido | A fórmula antiga contava cada camada como o documento inteiro e recusava a R4 |
| D-063 | 2026-11-26 | A reconstrução corrige o que a R4 violava nas regras aprovadas (números a 2,86:1; margem em 2 slides) e declara cada mudança no caso de regressão; tolerâncias não mudam | Nenhum estilo sobrescreve a marca; regressão honesta |
| D-064 | 2026-11-26 | O teste 13 da P1.3.4 passa a conferir que os estilos de teste usam só operações/campos da P1.3.3 (o adaptador cresceu de propósito); núcleo, identidade e marcas seguem com diff vazio | Mesma propriedade, prova adequada |
| D-065 | 2026-11-26 | Executor central em `sistema\executar\` (Python): 8 estados com transições fechadas; aprovação visual e publicação FORA dos estados (todo registro diz `pendente`/`bloqueada`) | Concluído tecnicamente ≠ aprovado |
| D-066 | 2026-11-26 | Exclusão mútua por programa com arquivo-trava `O_EXCL` (pid + instante de início + pulso). Trava de quem está vivo nunca é tomada; abandonada é MOVIDA para `_travas\abandonadas`; dono vivo sem pulso ou órfã que não para = intervenção humana | Segurança antes de disponibilidade |
| D-067 | 2026-11-26 | O executor nunca encerra o Photoshop: o cancelamento é cooperativo (arquivo `cancelar` lido pelo ES3 entre operações); se o programa não atender, só a ponte (processo do executor) é encerrada e a trava fica presa até uma pessoa liberar | Documentos do usuário podem estar abertos |
| D-068 | 2026-11-26 | Todo final diferente de `concluido_tecnicamente` MOVE o que a execução criou para `.execucoes\<id>\incompletos` (pasta ignorada pelo Git); nova tentativa = novo id; a pasta de saída volta ao estado anterior | Nada incompleto passa por válido; evidência preservada |
| D-069 | 2026-11-26 | Falha simulada só pela pasta de controle (`simular_falha.txt`, escrita apenas pela API de teste); o trabalho não tem campo para isso | Testes reais de falha sem abrir brecha no contrato |
| D-070 | 2026-11-26 | Regras operacionais permanentes (dono): repositório CONGELADO durante a bateria pré-commit, com assinatura antes/depois (alteração inesperada invalida a bateria); desenvolvimento paralelo só em ambiente isolado; scripts de aplicação com destino explícito e identidade conferida (HEAD, árvore limpa); nada da etapa seguinte no repositório principal antes do commit E do backup da anterior; todo processo que usa o Photoshop sob a trava; comprimento de caminho do Windows conferido antes de gravar; evidências de incidentes preservadas — `REGRAS-OPERACIONAIS.md` seção 8 | Incidente 1 da P1.3.7 |
| D-071 | 2026-11-26 | Cada slide é montado SOZINHO, em posição canônica (`p01`, 'Slide 01'), num documento com uma página de folga de cada lado que tem vizinha (luzes e desfoques são pintados na tela) e recomposto no panorama por DUPLICAÇÃO de camadas (nunca achatado), deslocamento e renomeação | Reutilização com editabilidade; reordenar slides do meio não refaz nada |
| D-072 | 2026-11-26 | Chave de cache = operações canônicas + isolamento (marca, projeto, formato) + contexto da tela + documento + SHA-256 de imagens, texturas e fontes + identidade INTEIRA (conservador) + motor (cada arquivo do adaptador e do núcleo ES3); as outras categorias explicam a reconstrução | O que o Photoshop recebe decide; regra global da marca refaz tudo |
| D-073 | 2026-11-26 | Entrada de cache só vale com SELO gravado por último; toda reutilização reconfere selo, chave, isolamento, SHA-256 e estrutura do PSD; entrada inválida é MOVIDA para `_invalidas` (nunca apagada); `reutilizar=False` remonta tudo; `produzir.produzir` (completa) segue como referência e alternativa | Nunca reutilizar resultado incompleto, corrompido ou incompatível |
| D-074 | 2026-11-26 | Prévias: só as das páginas cujo slide ou vizinho mudou são geradas de novo; as outras são COPIADAS da entrega anterior do mesmo isolamento e conferidas por SHA-256 | Prévias afetadas, sem confiar em arquivo não conferido |
| D-075 | 2026-11-26 | Trava: pulsar/marcar/liberar sob mutex; trava liberada nunca mais é gravada (corrige a trava 'ressuscitada' da P1.3.6) | Incidente 2 da P1.3.7 |
| D-076 | 2026-11-27 | Dois modos explícitos: REVISÃO (incremental, rápido, nome `-revisao`, prévia não aprovada) e FINAL (montagem completa, sem cache, dependências identificáveis, verificações e manifesto de produção). A montagem completa é o modo final obrigatório | P-041; dono |
| D-077 | 2026-11-27 | Três níveis de igualdade (binário, estrutural, pixels). Igualdade binária não é exigida; a estrutural ignora só uma lista FECHADA de metadados voláteis medida em duas montagens completas da R5 | Metadados legítimos do Photoshop mudam a cada salvamento |
| D-078 | 2026-11-27 | Fonte identificada pelo nome PostScript INTERNO; ausente ou ambígua = dependência não identificável → cache do slide invalidado e modo final recusado | `Georgia-Bold` = `georgiab.ttf`; segurança |
| D-079 | 2026-11-27 | O adaptador fixa perfil sRGB, 8 bits, suavização de texto nítida e interpolação bicúbica automática (os valores que a R5 já usava) e registra o ambiente | Não depender das preferências do usuário |
| D-080 | 2026-11-27 | P-041 encerrada como limitação do Photoshop: a mesma coordenada de texto é guardada como 1176,0 num documento de 3 páginas e 1175,9999999999998 no de 5; vetores idem. Não se elimina; a montagem incremental fica só para revisão | Experimento controlado; dono: não gastar tempo além disso |
| D-081 | 2026-11-27 | Bateria por nível (rápida, afetadas, completa) com reaproveitamento por assinatura de entrada; só a completa vale para commit | Menos tempo e contexto sem afrouxar critérios |
| D-082 | 2026-11-27 | Campanha `editorial-papel` na camada de CAMPANHA (papel, tinta, cinza claro, Space Grotesk Light); identidade permanente intocada e agora fixada por hash (test_21); estilo editorial é escolha desta campanha, não padrão | Dono autorizou o Light só nesta campanha |
| D-083 | 2026-11-27 | Nenhuma estatística sem comprovação nas peças: o "3h" do conceito virou a repetição semanal da pergunta | Dono |
| D-084 | 2026-11-27 | Laranja como TEXTO só sobre preto (6,9:1); sobre papel (2,6:1) só em formas — conferido pelo compositor | Regra de contraste aprovada |
| D-085 | 2026-11-27 | Campanha NÃO contorna a marca: o gerador recusa cor de campanha com nome de cor oficial, tipografia de campanha com nome de tipografia oficial (os tokens de campanha têm prioridade) e campos de regra numa campanha; a identidade permanente é fixada por hash e testada contra 11 tipos de mudança | Pedido do dono após a P1.3.9 |
| D-086 | 2026-11-27 | Backup: princípio da deduplicação por SHA-256 aprovado; implementação só após nova aprovação (ver `docs\P-047-POLITICA-DE-BACKUP.md`) | Dono |
| D-087 | 2026-11-28 | Piloto do backup deduplicado: armazém SEPARADO da v2, mesmas origens; evidências de execução, incidentes e a evidência ES3 do Photoshop são FIXADAS; cópia no mesmo disco é só teste funcional; a v2 continua oficial até nova decisão | Dono |
| D-088 | 2026-11-28 | Numeração automática por variável de componente (`$numeracao`), formato restrito a `{pagina}`/`{total}`, desligável (estilo, briefing, página); número real no slide montado sozinho | P-050 |
| D-089 | 2026-11-28 | Fundo por página = fundo NOMEADO do estilo escolhido pelo briefing (nunca cor); entra por último na hierarquia e o contraste é refeito | P-050 |
| D-090 | 2026-11-28 | Corte tipográfico só com autorização + motivo na receita; texto editável, máscara na própria página; sem autorização é violação | P-050 |
| D-091 | 2026-11-28 | Marca e margens medidas no DOCUMENTO FINAL (não no plano); limites de cada identidade; no modo final são alertas de qualidade (não reclassificam a produção técnica) | P-050 |

## Decisões em aberto (aguardando o dono)
- Identidade Git para o commit inicial (nome/e-mail) — PENDENCIAS P-019.
- PA-01, PA-02, PA-06, PA-07 do `marca.json` — PENDENCIAS P-016.
- Homologação visual da R5 — PENDENCIAS P-035.
- P1.3.9: avaliação visual e técnica da campanha 'Improviso custa caro' — PENDENCIAS P-049.
- Política de backup (P-047) — `docs\P-047-POLITICA-DE-BACKUP.md`.
- Homologação visual da candidata a referência da R5 — PENDENCIAS P-044.
- Regularização do software Adobe (ver PENDENCIAS P-004).
