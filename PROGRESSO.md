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
| 2026-11-24 | **P1.2** | Git for Windows 2.56.1 (winget, origem oficial, assinatura válida); repositório **local** com hooks anti-publicação e anti-chave; `marca.json` v1 (camadas oficial/padrões/campanha/provisório/pendente); esquema multi-marca; gerador + validador; 15 testes; backup v2 incluindo a raiz | `sistema\identidade\`, `marcas\agilize\identidade\`, `testes\identidade\`; ver "Validação P1.2" |

## Em andamento
- **P0.3** — R4 aguardando **aprovação visual** do dono → depois exportar PNGs finais e registrar no `historico.md`.

- **Encerramento P1.2 (2026-11-25)** — decisões de identidade aplicadas ao `marca.json` (fontes oficiais confirmadas; V3 = campanha; contraste 4,5:1 / 3:1 **aprovado e bloqueante**; metadados de origem preservados; neutros provisórios; CTA preferencial) · gerador 1.1.0 · **17/17 testes** · hooks versionados em `sistema\git-hooks` (`core.hooksPath`) e retestados · varredura de credenciais: 42 arquivos, 0 achados, nenhum > 1 MB · backups 96/96 e 182/182 íntegros.
- **P1.3.1** — sistema de regressão concluído, **aguardando aprovação do dono e autorização do próximo commit** (ver "Validação P1.3.1").

## Próxima etapa (aguarda autorização)
- **P1.3.2** — núcleo ES3 (ver `docs\P1.3-PROPOSTA-MOTOR-PHOTOSHOP.md`). Aguarda autorização.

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
