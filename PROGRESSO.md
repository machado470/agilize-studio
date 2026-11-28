# Progresso

Atualizar ao fim de cada etapa (data · etapa · resultado · evidência).

## Concluído
| Data | Etapa | Resultado | Evidência |
|---|---|---|---|
| 2026-11-13 | Instalação | skill `carrossel-photoshop` instalada | `%USERPROFILE%\.claude\skills\carrossel-photoshop\` (18 arquivos, idêntica à cópia do Desktop) |
| 2026-11-20 | Ambiente | Python 3.13 + Pillow; Photoshop 2021 (22.5) via COM validado; fontes Space Grotesk, Inter e Barlow Condensed instaladas para o usuário | `TESTE-CARROSSEL.psd`; log das sessões |
| 2026-11-20 | Marca | AGILIZE cadastrada | `Documents\Carrosséis\AGILIZE\marca.jsx`, `marca.md`, `base.css`, `historico.md` |
| 2026-11-20 | V1/V2 | carrossel editorial preto exportado (hoje obsoleto) | `...\2026-11-20 Seguidores x Clientes\png\` |
| 2026-11-20 | Padrão visual | regras de presença de marca e legibilidade | `...\AGILIZE\padrao-visual.md` |
| 2026-11-20 | `agilize-producao` | módulo de API criado e depois **pausado** | `%USERPROFILE%\.claude\skills\agilize-producao\` |
| 2026-11-24 | Auditoria | diagnóstico completo do ambiente | relatório na conversa de 2026-11-24 |
| 2026-11-24 | **P0.1** | trava de custo (14/14 testes offline) + backup 96 arquivos / 205,6 MB verificado | `agilize-producao\PAUSA.md`; `C:\Users\william machado\Backups\AGILIZE\AGILIZE_2026-11-24_222752\` |
| 2026-11-24 | P0.3 (montagem) | **R4** com os 5 ativos reais, QA automático e visual, 3 correções | `...\V3\V3_r4_seguidores-x-clientes.psd`, `qa_r4.txt`, prévias `previa_r4_*` |
| 2026-11-24 | **P1.1** | raiz AGILIZE STUDIO, 56 pastas, 7 documentos permanentes, `.gitignore` planejado, pontos de extensão | esta pasta; ver seção "Validação P1.1" abaixo |
| 2026-11-25 | Commit inicial | `e4bbcd1` (P1.1 + P1.2, identidade Git só local) + backup `AGILIZE_2026-11-25_003459` (262/262, restauração do histórico testada) | `git log` |
| 2026-11-27 | **P1.3.9** aprovada (demonstração funcional e visual, SEM publicação) + commit | `970f47e` (28 arquivos; `testes\bateria.py completa` **243/243, 0 pulados**, repositório congelado, 0 travas, 0 execuções órfãs, 7/7 PSDs protegidos, 0 credenciais, 563 vetores em Python, JScript e Photoshop). Backup `AGILIZE_2026-11-27_232529` (17899/17899; restauração testada em caminho curto: 9 suítes, 243 testes, OK sem Photoshop) | `.execucoes\baterias\20261127-223502-completa\`; `RESTAURAR.md` do backup |
| 2026-11-27 | **P1.3.8** aprovada (condicional) + commit | `f783e5b` (25 arquivos; `testes\bateria.py completa` 241/241 em sequência, repositório congelado, assinatura igual antes/depois, 0 travas, 0 execuções órfãs, 7/7 PSDs protegidos, 0 credenciais, 563 vetores). Backup `AGILIZE_2026-11-27_185438` (13189/13189; restauração testada em caminho curto: 9 suítes OK sem Photoshop) | `.execucoes\baterias\20261127-180256-completa\`; `RESTAURAR.md` do backup |
| 2026-11-27 | **P1.3.7** aprovada (funcional) + commit | `04d3740` (36 arquivos; bateria pré-commit com repositório congelado: 227/227 em sequência, 563 vetores, assinatura igual antes/depois; comparador de pixels validado com alterações propositais em R, G, B e alfa; trava sem ressurreição confirmada). Backup `AGILIZE_2026-11-27_075544` (9104/9104; restauração testada num clone em caminho curto: todas as suítes OK) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-26 | **P1.3.6** aprovada (técnica) + commit | `76abb34` (30 arquivos; bateria pré-commit refeita do zero depois do incidente 1: 199/199 em sequência, 563 vetores, assinatura igual antes/depois). Backup `AGILIZE_2026-11-26_185353` (4678/4678; restauração por clone testada) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-26 | **P1.3.5** aprovada (técnica) + commit | `85e5913` (40 arquivos; 168/168 testes em sequência; 563 vetores; credenciais, hooks, finais de linha e binários conferidos; PSDs intactos; regressão R4 × R5 refeita: 0 regressões). R5 **não** homologada visualmente. Backup `AGILIZE_2026-11-26_080642` (1830/1830; restauração por clone testada) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-25 | **P1.3.4** aprovada (técnica) + commit | `86806c0` (27 arquivos; 141/141 testes; 563 vetores; credenciais, hooks, finais de linha e binários conferidos; PSDs intactos) + backup `AGILIZE_2026-11-25_225320` (1119/1119, com histórico Git; restauração por clone testada) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-25 | **P1.3.3** aprovada + commit | `2fcefd4` (25 arquivos; 119/119 testes; 563 vetores; credenciais, hooks, finais de linha e binários conferidos; PSDs intactos) + backup `AGILIZE_2026-11-25_193509` (715/715, com histórico Git; restauração por clone testada) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-25 | **P1.3.2 + P1.3.2a** aprovadas + commit | `7352d73` (68 arquivos; 93/93 testes; 563 vetores idênticos em Python/JScript/Photoshop; hooks, finais de linha e binários conferidos; PSDs intactos) + backup `AGILIZE_2026-11-25_185722` (541/541, com histórico Git e PNG de referência; restauração por clone testada) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-25 | **P1.3.1** aprovada + commit | `60aad0a` (só arquivos da P1.3.1; 26/26 + 17/17; hooks e `.gitattributes` validados; PSDs intactos) + backup `AGILIZE_2026-11-25_070618` (381/381, com as PNG de referência; restauração por clone testada: 26/26 e 17/17) | `git log`; `RESTAURAR.md` do backup |
| 2026-11-24 | **P1.2** | Git for Windows 2.56.1 (winget, origem oficial, assinatura válida); repositório **local** com hooks anti-publicação e anti-chave; `marca.json` v1 (camadas oficial/padrões/campanha/provisório/pendente); esquema multi-marca; gerador + validador; 15 testes; backup v2 incluindo a raiz | `sistema\identidade\`, `marcas\agilize\identidade\`, `testes\identidade\`; ver "Validação P1.2" |

## Em andamento
- **P0.3** — R4 aguardando **aprovação visual** do dono → depois exportar PNGs finais e registrar no `historico.md`.

- **Encerramento P1.2 (2026-11-25)** — decisões de identidade aplicadas ao `marca.json` (fontes oficiais confirmadas; V3 = campanha; contraste 4,5:1 / 3:1 **aprovado e bloqueante**; metadados de origem preservados; neutros provisórios; CTA preferencial) · gerador 1.1.0 · **17/17 testes** · hooks versionados em `sistema\git-hooks` (`core.hooksPath`) e retestados · varredura de credenciais: 42 arquivos, 0 achados, nenhum > 1 MB · backups 96/96 e 182/182 íntegros.
- **P1.3.10** — cinco recursos genéricos de composição (numeração, fundo por página, corte autorizado, presença da marca e margens no documento final) implementados e demonstrados; **aguardando avaliação do dono**. Nada commitado.
- **R5 — candidata a referência visual** gerada no modo final; **não homologada** (P-044).
- **R5** (P1.3.5) — aprovada tecnicamente; **homologação visual pendente** (P-035).

## Próxima etapa (aguarda autorização)
- **P1.4** — não iniciada; aguarda autorização.

## Validação P1.2 (2026-11-24)
- Git: `winget show Git.Git` → fornecedor The Git Development Community, instalador de github.com/git-for-windows, SHA-256 verificado pelo winget; instalado em `C:\Program Files\Git` (o instalador pediu elevação); assinatura Authenticode **válida** (CN=Johannes Schindelin). `git init -b main` local, sem remotos.
- Hooks: `pre-push` bloqueia qualquer publicação (testado com remoto local: 0 commits saíram); `pre-commit` bloqueia conteúdo com formato de chave (testado: commit normal aceito, chave falsa bloqueada). Testes em repositório descartável.
- `.gitignore`: 12/12 casos proibidos ignorados (PSD, AI, PNG, PDF, exportações, backups, logs, .env, segredos, chaves) e 9/9 obrigatórios versionados; corrigido o padrão `*token*` que escondia `tokens.json`.
- Identidade: `validar.py` → VÁLIDA, sem avisos (fontes encontradas, contraste dos 6 pares acima do proposto); `gerar.py --conferir` → derivados em dia; **15/15 testes** (reprodutibilidade, divergência/edição manual, campo ausente, hex inválido, referência inexistente, faixas, contraste, campanha ≠ identidade, `.ase` ida-e-volta, compatibilidade com o `marca.jsx` legado — diferenças só em `chrome`, `cta`, `fonteMedia`, todas esperadas —, modelo multi-marca); o Photoshop carregou o `marca.jsx` gerado (leitura).
- Nada alterado em projetos antigos, R3/R4, Cachurrasco, `carrossel-photoshop`; Illustrator não aberto; API travada; nenhum crédito.

## Validação P1.1 (2026-11-24)
- Nenhum arquivo antigo movido, excluído ou alterado (R3/R4 conferidos por hash).
- Git: ausente no Windows (PATH, Program Files, LocalAppData), sem GitHub Desktop; VS Code 1.147 presente sem Git; WSL com pacote Ubuntu presente (não iniciado); winget disponível.
- Nada instalado, nenhuma API chamada, R4 não exportada, Cachurrasco intocado.

## Validação P1.3.1 (2026-11-25) — regressão visual e funcional
- **Arquivos:** `sistema\regressao\{imagens.py, inventario.py, regressao.py, tolerancias.json, README.md}` (genérico, sem Photoshop) · `sistema\adaptadores\photoshop\regressao\{inventario_psd.jsx, extrair_referencia.ps1}` · `testes\regressao\{test_regressao.py, calibrar.py, casos\*.json, referencias\...}` · `docs\P1.3.1-CALIBRACAO.md` · `.gitattributes` · `.gitignore` (resultados).
- **Referências extraídas somente leitura**, SHA-256 do PSD idêntico antes/depois: R4 `0171db0a…` (104 s), R4-pre-qa `df5b0bda…`, R3 `70fb63ca…`; 0 documentos deixados abertos.
- **Testes: 26/26** (20 sintéticos + 6 reais) com avisos de recurso tratados como erro; identidade 17/17.
- **Casos reais:** R4×R4 APROVADO (5 IGUAL, diferença 0) · R4-pre-qa×R4 com as 3 correções declaradas APROVADO (slides 1 e 5 INTENCIONAL; posição −12 px medida; 89→90 px; cursor +22 px) · correção não declarada vira REGRESSÃO só no item correto · R3×R4 REPROVADO (34 regressões, slides 1/2/4/5; slide 3 igual) · render PNG × prévia JPEG da R4: igual nos 5.
- **Correções feitas por evidência:** detector estrutural (desvio da diferença assinada) no lugar de bordas; deslocamento medido só nos pixels alterados; ilhas de blocos (alterações independentes não se fundem); prioridade de rótulo transparência > posição > cor > composição; operador de borda trocado (Laplaciano não respondia a bordas suaves → IoU sem sentido); fonte com acentos nos mapas; relatórios em LF.
- **`.gitattributes` provado:** clone com o `core.autocrlf=true` do sistema → sem ele os hooks e o `marca.jsx` viram CRLF e os derivados DIVERGEM; com ele tudo LF e derivados em dia.
- **Calibração:** margens 60–100% sobre o ruído nos blocos; média global com margem de 16% mantida (FP-1 registrado); falso negativo de sombras suaves na imagem coberto pelo inventário (FN-1). Ver `docs\P1.3.1-CALIBRACAO.md`.
- **Restrições:** PSDs intactos; R4 sem presunção de aprovação; nada instalado; Illustrator fechado; API travada; nada publicado; **nenhum commit** desde `e4bbcd1`; P1.3.2 não iniciada.

## Validação P1.3.2 (2026-11-25) — núcleo compartilhado do motor
- **Arquivos:** `sistema\nucleo\python\nucleo\` (12 módulos) · `sistema\nucleo\jsx\` (13 arquivos ES3 + `ordem.txt`) · `sistema\nucleo\contratos\formato-producao.v1.json` · `sistema\nucleo\verificar_es3.py` · `sistema\nucleo\README.md` · `testes\nucleo\` (testes, 5 arquivos de vetores, fixtures sintéticas, executores ES3, `executar_es3_photoshop.ps1`, gerador de vetores numéricos) · `.gitignore` (resultados do núcleo).
- **Reuso, sem duplicar:** lê o `tokens.json` gerado pela P1.2; contraste e luminância chamam `identidade.py`; validação de contrato usa `identidade._checar`; regressão intocada.
- **Vetores compartilhados: 543** (Python × ES3, positivos e negativos em todos os módulos), sendo 327 de formatação de números montados bit a bit.
- **Compatibilidade comprovada:** Python 3.13 · **JScript 5.8** (ES3 puro, sem programa Adobe) · **ExtendScript 4.5.11 no Photoshop 22.5.1**. Os três motores dão saída canônica **idêntica byte a byte**, repetições idênticas, 0 documentos abertos. **Illustrator: presumida** (não aberto).
- **Achado no ExtendScript (medido):** `String(número)` limita a 15 dígitos; `toPrecision` erra negativos; leitura de 16–17 dígitos e números perto de 1e-308 são inexatas. Corrigido no núcleo: formatação exata (Steele-White/Burger-Dybvig) e leitura exata (Clinger + correção). Faixa numérica fixa nas duas linguagens: 0 ou 1e-300 ≤ |x| ≤ 1e300.
- **Isolamento:** resolvedor por marca/campanha; regra da marca protegida contra a campanha; nenhum valor de marca ou da R4 no código (teste 12); só o global `NUCLEO` no ES3 (teste 20); Python sem automação Adobe (testes 13–14); checagem estática ES3 (teste 15) e o próprio verificador testado com um arquivo ruim (teste 16).
- **Defeito pré-existente encontrado (não corrigido, fora do escopo):** o gerador da P1.2 (`marca_compat`) usa nomes de cor da AGILIZE e quebra ao gerar a marca-modelo → PENDENCIAS P-024. *(Resolvido na P1.3.2a.)*
- **Restrições:** PSDs intactos; identidade aprovada inalterada; Illustrator fechado; nada instalado; API travada; nada publicado; Cachurrasco intocado; **sem commit** da P1.3.2; P1.3.3 não iniciada.

## Validação P1.3.2a (2026-11-25) — consolidação do núcleo compartilhado
- **Testes:** núcleo **41/41** (32 anteriores + 9 novos, **nenhum pulado**) · identidade **26/26** (17 + 9) · regressão **26/26** (`-W error::ResourceWarning`). Os 75 testes anteriores continuam passando.
- **Vetores: 563** = os 543 da P1.3.2 (arquivos 01–05 intactos, SHA-256 conferido no teste 33) + 20 novos (`06-p132a-consolidacao.json`). Saída **idêntica byte a byte** no Python, no JScript 5.8 e no **Photoshop 22.5.1** (evidência `testes\nucleo\resultados\photoshop_20261125-184409`: 563/563, repetições idênticas, 0→0 documentos, 43 s).
- **1. Validação de configurações:**
  - o validador compartilhado (`identidade._checar`) ganhou `maximum`, limites exclusivos, `minLength`/`maxLength`, `minItems`/`maxItems` e `additionalProperties: false`;
  - lacunas corrigidas: `pattern` aceitava `\n` final; `enum` confundia `true` com `1`; `$ref` quebrado dava exceção; uma palavra desconhecida era ignorada em silêncio e agora é recusada (`palavras_nao_suportadas`);
  - o contrato `formato-producao.v1` passou a ter máximos e a recusar campos desconhecidos;
  - o `esquema-marca.v1.json` não mudou e continua válido.
- **2. Campanhas:**
  - o gerador recusa ids em que um é prefixo do outro, slugs iguais e tokens gerados duas vezes;
  - o resolvedor recusa a campanha ambígua (`CONFIG_INVALIDA`, `campanha_ambigua`);
  - foram testadas campanhas com nomes parecidos (`lancamento`, `lancamento2`, `relancamento`) e o mesmo id em marcas diferentes;
  - a proteção das regras da marca segue em vigor e é checada antes.
- **3. P-024 resolvida:**
  - o gerador usa **papéis** (regra genérica ou declarada em `papeis`), não nomes de cor;
  - a prova funcional renomeia todas as cores da AGILIZE e obtém o mesmo `MARCA`;
  - a **marca fictícia** de teste (`testes\identidade\fixtures\marca-ficticia`) gera e valida os 5 derivados, e o núcleo a usa sem nenhuma adaptação;
  - o modelo de marca ganhou `papeis.destaque` e agora gera tudo;
  - **os derivados da AGILIZE estão idênticos byte a byte** (teste 21) e `VERSAO_GERADOR` segue 1.1.0.
- **4. Contrato de segurança:** `sistema\nucleo\CONTRATO-DE-SEGURANCA.md` define as validações obrigatórias no Python, como recusar e as conferências no ES3 (inclusive recalcular a geometria e comparar byte a byte). Também mapeia onde o ES3 poderia receber dados inconsistentes. O executor **não** foi implementado.
- **5. Revisão técnica (achados corrigidos):**
  - os dois leitores de JSON aceitavam **chave repetida** (ficavam com o último valor) e `__proto__`;
  - o Python escrevia inteiros acima de 2^53 diferente do ES3 (comprovado no JScript);
  - `gerar.py` dava `KeyError` em vez do relatório quando o esquema era inválido;
  - `verificar_es3.py` deixava arquivos abertos (ResourceWarning).
  - Desempenho medido (README do núcleo): operações gráficas comuns custam de 0,06 a 3 ms no JScript; sem gargalo.
- **Restrições:** PSDs da R3/R4 intactos (`70fb63ca`, `0171db0a`, `df5b0bda`); identidade da AGILIZE inalterada; Illustrator não aberto; o Photoshop foi aberto pelo script de evidência (sem documentos); nada instalado; API travada; nenhum crédito externo; nada publicado; skills antigas intocadas; Cachurrasco intocado; **sem commit**; P1.3.3 não iniciada.
- **Reversão:** `sistema\nucleo\README.md`, "Reverter só a P1.3.2a" (estado anterior em `Backups\AGILIZE\AGILIZE_pre-P1.3.2a_2026-11-25.tar`).

## Validação P1.3.3 (2026-11-25) — adaptador profissional do Photoshop
- **Arquivos:** `sistema\adaptadores\photoshop\` (`jsx\ps-base/validar/elementos/saida/executar.jsx` + `ordem.txt`, `executar_trabalho.jsx/.ps1`, `python\adaptador_photoshop\{validar,executar,limites}.py`, `python\executar_trabalho.py`, `contratos\trabalho-photoshop.v1.json`, `limites.json`, `README.md`) · `testes\adaptador_photoshop\` (`test_adaptador.py`, `apoio.py`, `es3\documento_usuario.jsx`) · `.gitignore` (resultados do adaptador). Núcleo, identidade, regressão e skill **não** foram alterados.
- **Análise prévia:** R4 (`previa_r4.jsx`) e skill (`lib_base`/`lib_carrossel`). Extraído só o necessário:
  - texto editável com ajuste à largura;
  - grupos;
  - objeto inteligente sem ampliar além do limite;
  - sombra e brilho em camadas próprias feitas da silhueta;
  - máscara e recorte;
  - luz desfocada;
  - formas e gradiente;
  - PSD e prévias.
  Problemas da skill **não** copiados: formas raster (agora vetoriais), imagens coladas como pixels (agora objetos inteligentes), troca silenciosa de fonte por Arial (agora recusa `fonte_ausente`), fechar documento de mesmo nome sem salvar (agora só o da execução, pelo `documentID` e pela marca).
- **Testes:** adaptador **26/26** (15 sintéticos + 11 **reais no Photoshop 22.5.1**). Anteriores: núcleo 41/41, identidade 26/26, regressão 26/26 (**119 no total**).
- **Testes reais**, em documentos temporários em `testes\adaptador_photoshop\resultados\`, ignorados pelo Git:
  - criação de documento;
  - textos editáveis (ponto e parágrafo; 'caber' parou no mínimo da marca);
  - grupos;
  - formas vetoriais e gradiente;
  - objeto inteligente (nativo 600×600, escala 70 %);
  - máscara de camada e recorte;
  - sombra e brilho independentes;
  - alinhamento à zona segura e à página;
  - rotação e escala;
  - salvar e **reabrir o PSD** pelo extrator da regressão, com SHA-256 igual antes e depois;
  - execuções repetidas idênticas: inventário igual e prévias "igual" pela comparação de imagens da regressão;
  - documento do usuário preservado (continua aberto, inalterado e ativo; preferências restauradas);
  - recusa no ES3 sem criar documento (40000 px, 100000 px, operação desconhecida, campo estranho, fonte ausente, hash adulterado, saída na pasta da R4, sobrescrita);
  - recuperação após falha (imagem corrompida no meio: documento fechado sem salvar, nenhum PSD ou JPG);
  - 144 ppi com o tamanho do texto exato.
- **Marca fictícia:** a demonstração usa só os tokens dela: formato 1200, margem 64, Georgia e Verdana, menta e carvão. O teste 07 confere que o adaptador não tem cores, fontes nem medidas de marca ou da R4.
- **Limites reais medidos:** o PSD salva até 30000 px por lado (30001 falha); o documento chega a 300000 px; a resolução aceita de 0,5 a 30001. Limites operacionais (`limites.json`): lado 20000, área 60 Mpx, 20 páginas, resolução 72–600, memória estimada 1536 MB, 400 operações, texto até 1296 px e 2000 caracteres. Tetos absolutos no código: Python e ES3 iguais.
- **Problemas encontrados e corrigidos:**
  - `$.evalFile` dentro de função não cria globais;
  - alças de Bezier invertidas (`leftDirection` = saída);
  - as aspas inteligentes do PS alteravam o texto (`'` → `’`);
  - camada vazia inicial em documento transparente;
  - método de lista ES5 (`lastIndexOf`) acusado pelo verificador;
  - expectativas de teste erradas, minhas.
- **Restrições:** PSDs da R3/R4 intactos (`70fb63ca`, `0171db0a`, `df5b0bda`); R4 não reconstruída; projetos antigos intocados; Illustrator não aberto; nada instalado; API travada; nenhum crédito; nada publicado; Cachurrasco intocado; skill idêntica ao backup (18/18); P1.3.4 não iniciada; **sem commit**. O Photoshop ficou aberto, com 0 documentos.

## Validação P1.3.4 (2026-11-25) — motor de estilos criativos configuráveis
- **Escopo redefinido pelo dono:** a proposta original da 1.3.4 ("v3-campanha-cobre como dados") virou um motor de estilos genérico. O estilo da R4 fica para a P1.3.5 e o segundo estilo profissional para a P1.3.9.
- **Arquivos:**
  - `sistema\composicoes\`: `contratos\{briefing,estilo,receita}.v1.json`, `receitas\{capa,problema,conteudo,metodo,beneficios,cta}.json`, `python\compositor\{carregar,compilar,produzir}.py` e `README.md`;
  - `sistema\estilos\README.md`;
  - `testes\composicao\`: `test_composicao.py`, `fixtures\estilos\{noturno-teste,editorial-teste,noturno-variacao-teste}`, `fixtures\briefings\{briefing-a,briefing-b}.json`;
  - `.gitignore` (ativos de teste).
  O **adaptador, o núcleo, a identidade e a regressão não foram alterados**; o teste 13 confere isso pelo `git diff`.
- **Arquitetura:** briefing (conteúdo) + estilo (configuração) + receita (composição) + tokens (marca) → compositor Python puro e determinístico → trabalho do contrato da P1.3.3 → validação obrigatória do adaptador → Photoshop. Um estilo novo é um JSON; o adaptador não muda.
- **Testes:** composição **22/22** (16 sintéticos + 6 **reais no Photoshop**). Anteriores: núcleo 41, identidade 26, regressão 26, adaptador 26 — **141 no total**.
- **Demonstrado:**
  - o mesmo conteúdo em dois estilos contrastantes (noturno: gradiente escuro, luz, título grande à esquerda, cartões; editorial: papel claro, centralizado, faixa, botão retangular), com prévias "alterado" pela comparação da regressão;
  - o mesmo estilo com conteúdos diferentes, e variação por formato (quadrado 1200 e paisagem 1600×900);
  - herança de estilo e recusa de ciclos;
  - isolamento entre marcas: estilo de outra marca e token inexistente na AGILIZE;
  - proteção das regras da marca: o mesmo estilo neutro passa na fictícia e é barrado na AGILIZE (margem 96, apoio ≥ 34 px, no máximo 2 linhas, contraste aprovado);
  - recusa de estilos inválidos (12 casos) e de conteúdo incompatível ou que não cabe;
  - imagem ausente (omitir ou falhar);
  - determinismo: trabalho idêntico byte a byte e prévias "igual" entre duas produções;
  - entrega `incompleta` quando qualquer peça falha (simulado e real), e `aprovada_para_publicacao` sempre false.
- **Achados do QA durante a implementação:**
  - a variação herdada do noturno (destaque mais escuro) cai abaixo do contraste 4,5:1 proposto pela marca fictícia — aviso, porque o mínimo é só proposto;
  - na paisagem, o botão de 120 px e o título de 84 px não cabiam: recusados e resolvidos com `por_formato`, sem reduzir nada em silêncio;
  - o alinhamento da variante impunha o título à esquerda num estilo centralizado → `alinhamento` opcional no estilo;
  - o círculo decorativo virava elipse na paisagem (a caixa é fração da página) → diâmetro = menor lado da caixa (verificado no teste 12).
- **Restrições:** R3/R4 intactas e não reconstruídas; identidade oficial inalterada; skills antigas intocadas; Illustrator não aberto; nada instalado; API travada; nenhum crédito; Cachurrasco intocado; nada publicado; P1.3.5 não iniciada; **sem commit**. O Photoshop ficou aberto, com 0 documentos.

## Validação P1.3.5 (2026-11-26) — reconstrução profissional da R4
- **Migração por dados** (sem código do `previa_r4.jsx`): `projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\` com `briefing.json` (textos, ênfases, ícones semânticos, imagens), `receitas\*.json` (5 cenas, uma por tipo de página), `ativos\` (cópias SHA-256 idênticas das 5 imagens de IA), `montar.py`, `qa_r4_reconstruida.py`, `previas_tecnicas.py`, `MIGRACAO.md`; estilo `sistema\estilos\agilize-campanha-cobre\estilo.json` (paleta por tokens da campanha, papéis tipográficos, ênfase, luzes do foco, anéis, grão, vinheta, tratamentos do protagonista por tipo e 11 componentes gráficos).
- **Funcionalidades novas (genéricas):** adaptador — forma `composta`, `contorno_px`, luz retangular/arredondada + `abaixo_de`, máscara `inverter`, `desfoque_px` em imagem (filtro inteligente), operações `encostar` e `risco`, alinhar a `retangulo`, memória estimada por área (mesma fórmula Python/ES3), filtros inteligentes no inventário; compositor — `cena` por variante, componentes com coordenadas lineares (sem código) e detecção de ciclo, ênfase por linha/palavra, `icones`, receitas do projeto (variante ambígua recusada), grão determinístico (`texturas.py`); regressão — o extrator usa o nome legível (sem o id técnico).
- **Montagem final:** `psd\20261126-000006\seguidores-x-clientes-r5-feed-retrato.psd` (105 MB, 267 operações, memória estimada 896 de 1536 MB), **369 s** (montagens entre 294 e 399 s); 238 camadas: 40 textos editáveis, 85 formas vetoriais, 12 objetos inteligentes (2 com filtro inteligente), 48 camadas de luz/sombra separadas, 53 grupos, 21 máscaras, 4 recortes; todas com id estável. Entrega `saida_tecnica_concluida`, `aprovada_para_publicacao: false`.
- **Repetibilidade:** duas montagens (`234552` e `235314`) com prévias **idênticas pixel a pixel** e trabalho idêntico byte a byte (fora pasta e carimbo); o teste real `test_cena.B` refaz isso a cada execução.
- **Regressão** (`testes\regressao\casos\r4_x_r4-reconstruida.json`): **APROVADO, 0 regressões**; todas as alterações declaradas com motivo; tolerâncias **inalteradas**. Os 40 textos casam com a R4 em conteúdo, fonte, corpo, rastreamento, cor, alinhamento e posição (≤ 2 px), fora as mudanças intencionais. Aviso honesto: a diferença global do slide 5 (grão) foi declarada e nem sempre aparece (o ruído da R4 é aleatório).
- **Diferenças intencionais:** números das placas em #1F0A00 (branco = 2,86:1, abaixo do contraste aprovado); "CLIENTES." +2 px e "@_grupoagilize" −16 px (a R4 invadia a margem segura de 96 px); grão fixo; anéis/ícones/borda/risco vetoriais; ecos e grão como objetos inteligentes; brilho da face do botão com o raio possível. Ver `MIGRACAO.md`.
- **Achados corrigidos durante a P1.3.5:** PNG de grão em tons de cinza clareava o fundo ~13% (perfil de cinza do Photoshop) → textura RGB; `encostar` passou a usar a origem tipográfica nos textos (como um espaço digitado); textos de componentes sem limite de largura → `caber` automático (zona segura) e explícito nas notificações.
- **QA técnico** (`qa_20261126-000652`): 0 textos abaixo do mínimo, 0 fora da margem, contraste MEDIDO no render com mediana acima do alvo em 40/40; menor corpo no celular (390 px) 13 px. Atenção (P1.4, P-036): "ESTRATÉGIA." pior 5% 2,33 (o anel de medição pega o texto vizinho e a luz) e "SEGUIDORES." negado 3,07 de mediana / 2,63 no pior caso (ênfase apagada de propósito, com risco laranja).
- **Testes:** **168/168** — núcleo 41 · identidade 26 · adaptador 37 (+11: 3 sintéticos das operações novas e 8 reais no Photoshop, incluindo duas execuções idênticas) · composição 22 (teste 13 reformulado, D-064) · cena 16 (13 sintéticos + 3 reais com DUAS montagens da R4 idênticas pixel a pixel) · regressão 26; 563 vetores (núcleo inalterado). Achado pelos testes e corrigido: `recortar_em` igual ao documento inteiro fazia o Photoshop recusar 'Excluir' (defeito da P1.3.3, invisível em documentos de várias páginas).
- **Restrições:** R3/R4 e PSDs intactos (`70fb63ca`, `0171db0a`, `df5b0bda`); identidade oficial inalterada; skills antigas intocadas; Illustrator não aberto; nada instalado; API travada; nenhum crédito; Cachurrasco intocado; nada publicado; nenhuma peça exportada para publicação (só prévias técnicas com faixa); P1.3.6 não iniciada; **sem commit**.

## Validação P1.3.6 (2026-11-26) — executor profissional e recuperação segura
- **Encerramento da P1.3.5:** 168/168 testes em sequência (uma suíte por vez no Photoshop); 563 vetores iguais no Python e no JScript; 40 arquivos revisados (sem credenciais, binários ou CRLF; hooks ativos); PSDs originais intactos (`70fb63ca`, `0171db0a`, `df5b0bda`); regressão R4 × R5 refeita: APROVADO, 0 regressões, as mesmas diferenças intencionais; R5 (`3b82027b`) **não** homologada visualmente. Commit `85e5913` (40 arquivos). Backup `AGILIZE_2026-11-26_080642` (1830/1830, 2,3 GB: histórico Git, ativos do projeto, PSD da R5, referências da regressão); restauração por clone testada.
- **Incidente durante o encerramento (registrado):** uma rodada de testes interrompida deixou o laço vivo e duas suítes disputaram o Photoshop. Os processos de teste foram encerrados (o Photoshop não), os trabalhos em andamento terminaram e a rodada pré-commit foi refeita do zero. É exatamente o caso que a trava do executor impede.
- **Executor** (`sistema\executar\`):
  - estados explícitos (8), transições fechadas e registradas com id único;
  - trava exclusiva por programa (pid + instante de início, pulso), com recuperação segura de trava abandonada e de execução órfã;
  - sonda somente leitura do Photoshop (não abre o programa);
  - disco e memória livres; limites de tempo; pulso do ES3 (sem resposta); cancelamento cooperativo entre operações;
  - integridade dos ativos (estrutura + SHA-256) e dos resultados (PSD e JPEG);
  - isolamento de incompletos em `.execucoes\<id>\incompletos\`;
  - registro estruturado sem dados sensíveis;
  - interface pronta para o Illustrator (sem integração).
- **Adaptador:** 3º argumento opcional (pasta de controle): pulso, cancelamento, tempos por operação e falha simulada (só testes). `executar.py` separado em `gravar_trabalho` · `comando` · `interpretar` · `classificar`; sem controle, o comportamento é o da P1.3.5. O compositor (`produzir`) passa pelo executor.
- **Achados corrigidos durante a P1.3.6:**
  - erro de escape no ES3 novo (barra invertida), que o teste estático antigo não pegava → o teste do executor agora COMPILA o ES3 no JScript;
  - a sonda classificava ProgID inexistente como erro genérico (o PowerShell embrulha a COMException) → usa o HRESULT interno;
  - a recuperação de órfã acontecia depois da checagem de sobrescrita → a trava (com a recuperação) vem antes da validação;
  - um cancelamento atendido antes da vigilância perceber virava 'falhou' → vale o motivo gravado no pedido.
- **Tempos reais:**
  - trabalho pequeno (400×500, 2 páginas) em ~18 s;
  - do pedido de cancelamento à parada em ~1,7 s;
  - recusa por trava ocupada ou ativo corrompido em 0,1 s, sem tocar no Photoshop;
  - sonda em ~0,6 s.
- **Testes:** nucleo 41 · identidade 26 · adaptador 37 · composição 22 · cena 16 · regressão 26 · executor 31 (22 sintéticos + 9 reais no Photoshop) = **199/199**, em sequência; inclui duas montagens completas da R5 pelo executor (267 operações, ~440 s cada, 20 verificações próprias, `concluido_tecnicamente`).
- **Restrições:** R3/R4/R5 intactas; identidade oficial inalterada; skills antigas intocadas; Illustrator não aberto (a sonda nunca abre programas); nada instalado; API travada; nenhum crédito; Cachurrasco intocado; nada publicado; nenhuma peça exportada; P1.3.7 não iniciada; **P1.3.6 sem commit**.

## Validação P1.3.7 (2026-11-26) — montagem por slide e reconstrução incremental
- **Encerramento da P1.3.6:** commit `76abb34` (30 arquivos). Bateria pré-commit refeita do zero: 199/199 em sequência; 563 vetores; assinatura dos arquivos igual antes e depois; PSDs protegidos intactos; nenhuma execução órfã nem trava ativa. Backup `AGILIZE_2026-11-26_185353` (4678/4678, 3,1 GB, `git fsck --full` OK); restauração por clone testada (todas as suítes OK sem Photoshop).
- **Incidente 1 — bateria pré-commit da P1.3.6 contaminada (registrado):**
  - **O que houve:** durante a 1ª rodada, eu apliquei por engano o patch da P1.3.7 no repositório principal, e não no clone descartável. O script de aplicação tinha destino padrão.
  - **Recuperação:**
    - o repositório foi restaurado em ~40 s a partir do clone feito antes do patch; diff e hashes foram conferidos com o retrato pré-bateria;
    - a ponte que estava rodando tinha começado antes do patch;
    - só os processos de teste foram encerrados (o Photoshop não);
    - a trava abandonada foi recuperada pelo executor (`recuperar` + `liberar`, evidência em `.execucoes\20261125-120000-af0cb792` e `_travas\abandonadas`);
    - a bateria foi refeita do zero.
  - **Consequência:** as regras operacionais da seção 8 de `REGRAS-OPERACIONAIS.md` (D-070).
- **Incidente 2 — trava "ressuscitada" (defeito da P1.3.6, corrigido):**
  - **Sintoma:** depois de uma execução concluída, a linha de pulso regravou a trava no mesmo milissegundo da liberação (pulso 19:39:51,127 × liberação 19:39:51,128). As execuções seguintes foram RECUSADAS como "sem resposta" (falha segura, nada inseguro).
  - **Reprodução no clone isolado:** a versão da P1.3.6 ressuscita a trava em 300 de 300 voltas.
  - **Correção:** `trava.py` tem um mutex, e a trava liberada nunca mais é gravada. Teste 22 (300 voltas, 0 falhas). Trava preservada em `_travas\abandonadas\photoshop.20261126-150000-82c323a5.*`.
- **Achado — comparação de pixels cega (corrigido):**
  - **Sintoma:** a 1ª comparação "exata" usava `getbbox()` em RGBA, que só olha o canal alfa, e dava "igual" para diferenças de cor.
  - **Correção:** a comparação passou a ser byte a byte, com a contagem por canal. O relatório antigo fica como evidência, ao lado do corrigido.
- **Arquitetura:**
  - **Compilação por slide:** `compilar.preparar` / `compilar_slide`. Cada slide fica em posição canônica `p01`, num documento próprio, com uma página de folga de cada lado que tem vizinha.
  - **Dependências:** `dependencias.py`, 12 categorias. A chave reúne operações canônicas, isolamento, contexto da tela, documento, SHA-256 de imagens, texturas e fontes, identidade inteira e motor.
  - **Cache:** `cache.py`, com selo gravado por último. Toda reutilização é reconferida; uma entrada inválida é MOVIDA para `_invalidas`, e o caminho é conferido antes de gravar.
  - **Orquestração:** `incremental.py` (`montar_slides`, `produzir_incremental`).
  - **Recomposição:** trabalho `recomposicao-photoshop@1` (`ps-recompor.jsx`). Duplica as camadas sem achatar, desloca, renomeia e recusa um slide aberto pelo usuário.
  - **Prévias:** `previa.paginas` gera só as afetadas; as outras são copiadas e conferidas.
  - **Tempos:** `etapas_ms` por tipo de etapa.
  - **Exclusão mútua:** `executor.exclusao` põe todas as chamadas diretas ao Photoshop sob a trava; o comando `executar.py exclusivo` cobre os comandos manuais.
- **Equivalência (incremental × completa), da mais forte para a mais fraca:**
  1. **Operações:** as operações de cada slide = as da montagem completa, deslocadas (teste 02: R5 e briefing de teste).
  2. **Testes pequenos:** 3 slides de 1200 px, marca fictícia. Pixels idênticos byte a byte; regressão APROVADA; inventário (tipos, textos, máscaras, objetos inteligentes, ordem do painel) idêntico.
  3. **Cópia de teste da R5:**
     - inventário idêntico (0 diferenças em ~250 camadas) e regressão APROVADA (inc1×A, inc2×A, inc3×B);
     - pixels: slides 1 e 5 idênticos; nos slides 2, 3 e 4, de 7 a 17 pixels de 1 458 000 diferem, na borda de traços de texto (máximo de 2 níveis nos slides 2 e 4 e de 46 numa coluna de uma letra do slide 3);
     - origem: a montagem por slide (duas montagens completas saem idênticas entre si); a causa exata dentro do Photoshop não foi isolada (P-041).
- **Demonstração R5 (cópia de teste, R5 original intacta por SHA-256):** alteração controlada do subtítulo do slide 3 ("escolha" → "decisão"):
  - **Reconstruído:** só o slide 3, com as categorias `conteudo` e `operacoes` registradas como alteradas.
  - **Reutilizados:** os slides 1, 2, 4 e 5.
  - **Prévias:** geradas de novo só as das páginas 2, 3 e 4; as das páginas 1 e 5 foram copiadas.
- **Desempenho medido (R5, 5 slides de 1080×1350):**

  | Montagem | Tempo |
  |---|---|
  | Completa | 312 s (operações 213 s; inventário 42 s; prévias 5 a 7 s; PSD 3 a 5 s; executor +4 s) |
  | Incremental a frio | 402 s (+29 %) |
  | Sem alteração | 134 s (−57 %) |
  | Um slide alterado | 178 s (−43 %) |

  - **Recomposição:** ~115 s (cópia das camadas 60 s; inventário 40 s; prévias 1 a 5 s; PSD 2,6 s; executor +6 a 7 s).
  - **Por slide:** montagem de 42 a 70 s; compilação de ~3,7 s por slide (mesmo quando reutilizado); dependências de 0,02 a 0,07 s; validação do briefing 0,08 s.
  - **Trabalho pequeno:** completa 99 s · a frio 146 s · sem alteração 42 s · uma frase 58 s.
- **Testes:** núcleo 41 · identidade 26 · adaptador 37 · composição 22 · cena 16 · regressão 26 · executor 31 · **incremental 28** (22 sem Photoshop + 6 reais) = **227/227** em sequência, com o repositório congelado e assinatura igual antes/depois. A composição falhou na 1ª rodada (falso positivo do teste 02: 'menta' casava com 'incremental'); o teste passou a exigir palavra inteira e a suíte foi refeita: 22/22. Demonstração R5 (`testes\incremental\demonstrar_r5.py`, ~25 min) à parte.
- **Restrições:** R3/R4/R5 originais intactas; identidade oficial inalterada; skills antigas intocadas; Illustrator não aberto; nada instalado; API travada; nenhum crédito; Cachurrasco intocado; nada publicado; nenhum trabalho anterior excluído (entradas inválidas são movidas); P1.3.8 não iniciada; **P1.3.7 sem commit**; aprovação visual e publicação pendentes.

## Validação P1.3.8 (2026-11-27) — modos de produção e reprodutibilidade
- **Encerramento da P1.3.7:**
  - 228 × 227: o "228" foi um erro de soma meu numa nota de raciocínio; o registro bruto sempre deu 41+26+37+22+16+26+31+28 = 227. Nenhum teste removido: os 7 arquivos da P1.3.6 têm a mesma contagem e só mudaram em duas linhas (trava; regex por palavra inteira, que ainda pega "menta").
  - comparador de pixels validado com 8 alterações propositais (R, G, B e alfa em um pixel, bloco, canto, tamanho); o antigo dava "igual" em todas as de cor.
  - bateria congelada 227/227; commit `04d3740`; backup `AGILIZE_2026-11-27_075544` (o `--help` da ferramenta não existe e disparou o backup direto — era o backup autorizado, do estado já commitado).
  - restauração: o 1º teste, num clone em pasta profunda, falhou por caminho longo (proteção correta) e faltavam os arquivos fora do Git; refeito num caminho curto com os ativos do backup: todas as suítes OK. A incremental da P1.3.7 não respeitava `AGILIZE_SEM_PHOTOSHOP` e rodou os 6 testes reais a partir do clone (corrigido).
- **Desenvolvimento isolado:** os módulos novos foram escritos num clone na pasta temporária enquanto a bateria rodava; o patch só entrou no repositório principal depois do commit e do backup, com conferência de HEAD e árvore limpa.
- **Modos:** revisão (incremental, `-revisao`, prévia não aprovada) e final (completa, sem cache, manifesto de produção). Ver `sistema\composicoes\README.md`.
- **Reprodutibilidade (R5, modo final, duas execuções):** binário diferente; **estrutura e pixels idênticos**. Contra o PSD original da R5 (motor da P1.3.5): **estrutura e pixels idênticos** — o endurecimento não mudou a saída.
  - O binário só difere em metadados legítimos: XMP (datas, ids), IPTC, EXIF, fatias, horário de cada camada, UUID dos 12 objetos inteligentes, índice interno de texto e ruído de 1e-13 num ponto de referência de efeito.
  - Itens conferidos: texturas determinísticas (semente → mesmo SHA-256); ordem e posição das camadas e textos; fontes pelo nome interno; perfil sRGB; 8 bits; 72 ppi; objetos inteligentes, máscaras, efeitos e luzes com pixels por camada idênticos; preferências fixadas e restauradas; motor no manifesto.
- **P-041 (encerrada como limitação do Photoshop):**
  - Experimento: o mesmo texto em `x = 1176` em documentos de 2160, 3240 e 5400 px. O Photoshop guarda 1176,0 nos dois menores e 1175,9999999999998 no de 5400 (a leitura pelo script dá 1176 nos três). Na R5, o mesmo vale para as bordas dos vetores (caixas 1 px maiores na incremental).
  - Esse resíduo muda o arredondamento da borda de algumas letras e formas: slides 2 a 4 da R5, 22, 7 e 12 pixels pela imagem composta (17, 7 e 7 na extração da P1.3.7, que compara outra renderização).
  - Decisão: a montagem completa é o modo final obrigatório; a incremental fica para revisão.
- **Endurecimento do ambiente:** perfil sRGB, 8 bits, suavização nítida e interpolação bicúbica automática fixados com os mesmos valores de antes; configuração de cor registrada ("Europe General Purpose 3").
- **Testes da P1.3.8:** `testes\producao\test_producao.py` 14/14 (11 sintéticos + 3 reais).
- **Bateria completa do marco** (`testes\bateria.py completa`, repositório congelado): **240/241** em 9 suítes. Repositório inalterado, 0 travas, 0 execuções órfãs, 7/7 PSDs protegidos intactos, 0 credenciais.
  - A falha: a regra "sem valores de marca no motor" pegou a palavra 'Georgia' (fonte da marca fictícia) num exemplo da docstring do `fontes.py`.
  - Exemplo corrigido; nível rápido das suítes afetadas: 80/80 (composição, cena, incremental, produção).
  - Uma rodada 'afetadas' foi interrompida por mim logo no início, ao perceber que o nível certo era o rápido. Só testes sintéticos tinham rodado; não ficou trava nem processo.
  - Bateria completa refeita antes do commit: **241/241**, válida para commit (`.execucoes\baterias\20261127-180256-completa\`).
- **Referência candidata da R5:** `projetos\...\psd\20261127-085650-referencia-candidata\pacote\` — 5 prévias + panorâmica, celular (`celular-v2\`), inventário, manifestos, comparações (`comparacoes-v2.json`), relatório e adendo. **Não homologada.**
- **Desempenho (R5, modo final):** 431,5 s e 433,8 s (operações 315 s, inventário 56 s, integridade 35 s, prévias 7 s, PSD 2,6 s; executor +3 s; manifesto de produção e assinaturas ~8 s; comparação em três níveis 3,5 s; celular 3,3 s). Ontem a completa levou 312 s; a lentidão é uniforme em todos os tipos de operação e já aparecia nas suítes de hoje antes de qualquer mudança (P-046).
- **Eficiência:** `testes\bateria.py` (rápida / afetadas / completa; reaproveitamento por assinatura de entrada; relatório resumido + detalhe local). Comparação de pixels sem Photoshop (~1 s contra 40 s ou mais).
- **Restrições:** PSDs originais intactos (7 conferidos); identidade oficial inalterada; skills antigas intocadas; Illustrator não aberto; nada instalado; API travada; nenhum crédito; Cachurrasco intocado; nada publicado; nenhuma peça exportada para publicação; P1.3.9 não iniciada; **P1.3.8 sem commit**; aprovação visual e publicação pendentes.

## Validação P1.3.9 (2026-11-27) — segundo estilo profissional
- **Escolha do dono:** conceito 1 "Improviso custa caro"; Space Grotesk Light autorizada só para esta campanha.
- **Marca:** campanha `editorial-papel` ACRESCENTADA na camada de campanha do `marca.json` (papel #F5F2EE, tinta #4A4642, cinza claro #B8B2AA, Space Grotesk Light) e derivados regenerados pelo gerador oficial. Identidade permanente (oficial, padrões, provisório, pendências) e campanha cobre idênticas — fixadas por hash.
- **Estilo:** `sistema\estilos\agilize-editorial-papel\estilo.json` (só dados). Projeto: `projetos\agilize\carrosseis\2026-11-27-improviso-custa-caro\` (briefing, 5 receitas de cena, `produzir.py`, `pacote.py`, `RELATORIO.md`).
- **Produção:** revisão 1 (392,7 s, 5 slides), revisão 2 (193,5 s; slides 1–3 reaproveitados, 4 e 5 refeitos), final (200,6 s, `producao_final_tecnica_concluida`). Pacote: 5 prévias, panorâmica, celular, PSD editável (135 camadas), legenda, hashtags, `qualidade.json`.
- **Qualidade:** tamanhos acima dos mínimos; nenhum texto fora da margem; contraste mínimo 5,6:1; marca com destaque médio/alto em 5/5; final × revisão: 4 slides idênticos, slide 2 com 11 pixels (máx. 1 nível, P-041).
- **Primeira compilação** recusou a palavra riscada a 55 % (2,73:1 < 3:1, regra da marca) — subida para 75 %. O "3h" do conceito foi retirado (estatística sem comprovação).
- **Testes por dependência:** rápida de todas as suítes (mudou a marca): 3 proteções dispararam por causa da campanha nova — hashes fixados da identidade, prova de independência do gerador que só renomeava cores da campanha cobre, e diff de `marcas` na composição. Ajustadas sem afrouxar: a identidade PERMANENTE passou a ser fixada por hash; a prova cobre todas as campanhas; a composição confere o código do núcleo e da identidade. Rápida das afetadas: 106/106. **Bateria completa fica para o encerramento técnico, depois da aprovação visual.**
- **P-047:** proposta de política de backup em `docs\P-047-POLITICA-DE-BACKUP.md` (nada implementado; nenhum backup excluído).
- **Restrições:** projetos anteriores intactos; Illustrator não aberto; nada instalado; API travada; nenhum crédito; nada publicado; Cachurrasco intocado; P1.4 não iniciada; **P1.3.9 sem commit**.

### P1.3.9 · avaliação e preparação do encerramento (2026-11-27)
- **Dono:** implementação aprovada funcionalmente; aprovação visual dos 5 slides PENDENTE. Bateria completa, commit e P1.4: aguardando.
- **P-050:** cinco recursos genéricos registrados no PLANO-MESTRE como P1.3.10 (planejada, não iniciada).
- **Identidade:** `test_27` prova que a proteção pega 11 tipos de mudança na identidade permanente (cor e fonte oficiais, margem, contraste, mínimos, wordmark, pendências, metadados, seção nova ou removida) e aceita uma campanha nova; `test_28` prova que uma campanha não redefine cor oficial (nem com outra grafia), não ocupa tipografia oficial, não declara padrões nem contraste e não passa par abaixo do aprovado — na AGILIZE e na marca fictícia. O gerador ganhou essas recusas (`identidade.py`). Identidade: 28/28. O `test_13` da composição deixou de exigir `git diff` vazio (reprovava qualquer etapa que mudasse a identidade de propósito antes do commit) e passou a provar direto que compilar estilos não altera nenhum arquivo de núcleo, identidade e marcas (SHA-256 antes/depois). Rápida das suítes afetadas: identidade 28, composição 22, cena 16, incremental 28, produção 14 — tudo OK.
- **P-047:** detalhamento completo em `docs\P-047-POLITICA-DE-BACKUP.md`; simulação somente leitura `sistema\backup\simular_deduplicacao.py` com os SHA-256 reais: 22,9 GB → 1,42 GB (−93,8 %). Nenhum backup tocado.

### P1.3.9 · encerramento técnico (2026-11-27)
- **Dono:** campanha 'Improviso custa caro' aprovada como demonstração funcional e visual do segundo estilo; **publicação NÃO autorizada**. Encerramento técnico autorizado; P-047 só como protótipo isolado.
- **Proteções da identidade conferidas:** os hashes (`HASHES_AGILIZE`, `HASH_IDENTIDADE_PERMANENTE`) são constantes literais no teste; nenhum teste ou código grava neles, no `marca.json` ou nos derivados (o gerador só grava em `gerados` e só quando chamado à mão); as mutações de `test_27`/`test_28` são feitas em cópias em memória.
- **1ª bateria completa (descartada):** 240 testes, 0 falhas, mas **1 pulo** no núcleo — a evidência dos vetores ES3 no Photoshop (gravada em 25/11) ficou desatualizada porque o `tokens.json` mudou com a campanha nova; a ferramenta a dava como válida. Correções: `testes/bateria.py` passou a exigir **0 testes pulados** na completa; evidência regenerada sob a trava (`executar.py exclusivo -- executar_es3_photoshop.ps1`: Photoshop 22.5.1, 46 s, 0 documentos abertos); núcleo 41/41, 0 pulados. Bateria completa refeita com o repositório congelado.
- **Bateria definitiva:** 243/243, 0 pulados, válida para commit. **Commit `970f47e`**; backup `AGILIZE_2026-11-27_232529` (17899/17899, 11,75 GB) e restauração testada.
- **P-047 · protótipo isolado:** `sistema\backup\armazem.py` — 10 testes (integridade, deduplicação, restauração histórica, corrupção, manifesto adulterado, interrupção em 3 pontos, cópia externa independente, caminhos longos) + validação com dados reais (363 arquivos, 1,06 GB; 2º backup sem mudança: 0 byte novo; restauração idêntica; cópia externa verificada). A validação real achou o limite de 260 caracteres do Windows na árvore — corrigido com caminhos estendidos. Protótipo **sem commit**; nenhum backup existente tocado.


## Validação piloto P-047 (2026-11-28) — backup deduplicado (a v2 continua oficial)
- **Dono:** protótipo aprovado tecnicamente para validação piloto controlada, sem substituir a v2; nada de excluir, converter ou sobrescrever backups; cópia no mesmo disco não é backup externo.
- **Ferramenta piloto:** `sistema\backup\backup_v3_piloto.py` (mesmas origens e filtros da v2; armazém separado `%USERPROFILE%\Backups\AGILIZE_piloto_v3`). Proteções novas no `armazem.py`: trava por armazém, origens e destinos validados, caminhos de manifesto seguros, filtros por origem. `test_armazem.py`: 15/15.
- **Restauração integral** (pasta nova): 3.322 arquivos idênticos ao manifesto e à origem; Git completo (fsck OK, 10/10 commits, HEAD `970f47e`, log e status idênticos); 7/7 PSDs protegidos; 18 arquivos de referência conferidos pelos próprios manifestos; 31 ativos idênticos; suítes rodadas da cópia restaurada: 240 OK sem Photoshop. A evidência ES3 do Photoshop passou a ser FIXADA (sem ela a restauração pulava a conferência dos vetores).
- **Proteções no piloto real:** criação simultânea recusada; backup MORTO no meio → trava e incompleto na quarentena, nova execução concluída, verificação 0 problema; cópia autocontida (2.982 objetos) verificada e restaurada sozinha — **no mesmo disco, só teste funcional** (só existe C:).
- **Espaço:** 5 backups completos do piloto = 1,5 GB (a v2 gravaria ≈ 59 GB). Detalhes: `docs\P-047-POLITICA-DE-BACKUP.md` seção 7.
- Pastas de teste do piloto em `%TEMP%` (`rp10`, `rp11`, `rp12`, `ext_piloto`): cópias de restauração, podem ser apagadas quando o dono quiser.


## Validação P1.3.10 (2026-11-28) — recursos genéricos de composição
- **Escopo:** só os cinco recursos da P-050, genéricos (qualquer marca, estilo e receita). Ver `sistema\composicoes\README.md`.
- **Numeração:** `$numeracao`/`$pagina`/`$total` em componentes; formato configurável e restrito a `{pagina}`/`{total}`; desligável no estilo, no briefing e por página; o slide montado sozinho recebe o número real; adicionar, remover ou reordenar páginas refaz só os slides cujo número mudou.
- **Fundo por página:** fundos NOMEADOS no estilo, escolhidos por página no briefing (só o nome); contraste de todos os papéis conferido de novo; um fundo que quebre o contraste é recusado (`REGRA_DA_MARCA_PROTEGIDA`).
- **Corte tipográfico:** só com `corte.permitido` + motivo na receita (em `linhas`); texto editável, sem redução, máscara igual à PRÓPRIA página; registrado; sem autorização o mesmo texto vira violação de margem.
- **Documento final:** `compositor\qualidade.py` mede marca e margens no PSD (inventário real, máscaras de camada e de grupo, recortes, composta e pixels reais da camada). Modo final: `qualidade_documento` + `alertas_de_qualidade` no manifesto de produção; revisão: `<nome>.qualidade.json`.
- **Demonstração descartável:** `projetos\_demonstracoes\2026-11-28-p1310-recursos\` (3 páginas). Revisão 102 s; final 58 s, `producao_final_tecnica_concluida`, 0 alerta; final × revisão: pixels idênticos; a palavra cortada fica texto editável de 226 px com máscara, sem passar para a página 2.
- **Projetos anteriores:** R5 e 'Improviso custa caro' compilam idênticos (hash fixado contra o commit `970f47e`). Verificador aplicado a eles: 'Improviso' OK; **R5: o 'AGILIZE' do slide 3 fica a 63 px da base (margem segura 96 px)** — achado real, R5 não alterada (P-051). A caixa da sombra do slide 2 da R5 passava da página, mas os pixels reais mostraram 0 visível fora dela (exceção registrada, não violação).
- **Testes:** nova suíte `recursos` 18/18 (13 sem Photoshop + 5 reais: revisão e final, corte sem invasão, marca positiva e por identidade, 7 casos negativos de marca, margens). Rápida de todas as suítes afetadas OK; `producao` com Photoshop 14/14 (`test_11` atualizado: o compositor agora também seleciona `recursos`). Total previsto da bateria completa: **261** (243 + 18; o 18º, acrescentado no encerramento, prova a decisão real do cache quando só o TOTAL muda). Bateria completa não executada (reservada ao encerramento).
- **Achados durante o desenvolvimento:** o validador do núcleo recusou `uniqueItems` no contrato (tirado; conferido no código); a regra 'sem `getattr`' e 'sem cor no motor' pegaram dois trechos meus (corrigidos); o verificador media o fundo dentro da própria caixa da marca (corrigido: faixa em volta).
