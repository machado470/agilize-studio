# Arquitetura · AGILIZE STUDIO

## Princípio
**Regras e dados num lugar. Código comum num lugar. Cada programa só com um adaptador fino.** Nada de regra copiada entre skills, scripts ou documentos.

## Árvore
```
AGILIZE\
  README.md · PLANO-MESTRE.md · PROGRESSO.md · DECISOES.md · ARQUITETURA.md · PENDENCIAS.md · REGRAS-OPERACIONAIS.md
  .gitignore                      ← versionamento planejado (Git ainda não instalado)
  sistema\                        ← CÓDIGO (Git)
    nucleo\jsx\                   (P1.3.2) ES3 puro comum a Photoshop e Illustrator — erros, validação, JSON canônico, cores, geometria, grade, alinhamento, tipografia, tokens, elementos, log, config; ordem.txt
    nucleo\python\nucleo\         (P1.3.2) espelho Python das mesmas funções (validação completa de contratos fica aqui)
    nucleo\contratos\             (P1.3.2) contratos de configuração (formato-producao.v1.json) — ver nucleo\README.md
    nucleo\CONTRATO-DE-SEGURANCA.md (P1.3.2a) validações obrigatórias no Python antes da execução Adobe; recusa; conferências no ES3
    composicoes\                 (P1.3.4) contratos briefing/estilo/receita + receitas\<tipo>.json + python\compositor (estilo → trabalho do adaptador); P1.3.5: cena.py (cena + componentes) e texturas.py (grão determinístico) — ver README
    estilos\<id>\estilo.json     (P1.3.4) estilos de produção: agilize-campanha-cobre (P1.3.5, com componentes); agilize-editorial-papel (P1.3.9); estilos fictícios de teste ficam em testes\composicao\fixtures
    adaptadores\photoshop\        (P1.3.3) adaptador profissional: jsx\ps-*.jsx (global PSA) + python\adaptador_photoshop (validação obrigatória, execução COM) + limites.json + contratos\trabalho-photoshop.v1.json — ver README
    adaptadores\illustrator\      vetores, pranchetas, amostras, exportação SVG/PDF/PNG
    adaptadores\_video-futuro\    ponto de extensão (P5)
    identidade\                   (P1.2) esquema-marca.v1.json · identidade.py · gerar.py · validar.py — ver README da pasta
    regressao\                    (P1.3.1) comparação genérica de imagens + inventários, casos, relatórios e mapas; (P1.3.8) psd.py: igualdade binária/estrutural/pixels sem Photoshop · celular.py — ver README da pasta
    adaptadores\photoshop\regressao\   (P1.3.1) leitura de PSD sem salvar: inventario.json + slide-NN.png + manifesto com hash
    git-hooks\                    (P1.2) pre-commit anti-chave · pre-push anti-publicação · instalar-hooks.ps1 (core.hooksPath)
    estilos\ · composicoes\       (P1.3, proposto) estilos de campanha como dados · receitas de slide
    executar\                     (P1.3.6) executor central: estados, trava por programa, recuperação, registro; (P1.3.7) exclusao.py: chamadas diretas sob a trava — ver README da pasta (Illustrator: só a interface)
    qa\regras\                    regras.json (dados) · qa\verificadores\ (PSD/AI, ativos, prévias)
    skills-fonte\                 fonte versionada das skills (agilize-studio e especializadas)
  marcas\
    _modelo-de-marca\             molde para nova marca (copiar, nunca editar no lugar)
    agilize\identidade\           marca.json (fonte única, P1.2) · gerados\ (não editar)
    agilize\docs\                 manual e documentos da marca
  biblioteca\
    comum\raster\texturas · comum\vetor\formas      elementos neutros, servem a qualquer marca
    agilize\raster\{objetos-3d,pessoas,maos}        PNG transparentes aprovados
    agilize\vetor\{icones,marca,ui}                 masters .ai + .svg/.pdf/.png@2x
    _entrada\  (quarentena)  ·  _obsoletos\  (sai de uso, não apaga)
  projetos\agilize\carrosseis\<AAAA-MM-DD tema>\     briefing.json · montagem.jsx · psd\ · previas\ · qa\ · export\ · log
  projetos\agilize\_video-futuro\
  templates\{photoshop,illustrator,_video-futuro}\
  testes\{regressao,fixtures,nucleo,identidade}\   (identidade\fixtures\marca-ficticia = marca SÓ de teste, P1.3.2a)
  logs\  ·  exportacoes\agilize\  ·  backups\ (ponteiro)  ·  docs\adr\
```

## Fluxos
1. **Identidade:** `marcas\<m>\identidade\marca.json` → gerador → `gerados\marca.jsx` (PS e AI), `base.css`, amostras, tabela de tokens. Gerados levam cabeçalho "não editar"; teste acusa divergência.
2. **Ativo novo:** arquivo do dono → `biblioteca\_entrada\` → validação (transparência, franja/halo, resolução, duplicata) → limpeza em cópia → `biblioteca\<m>\...` + registro no catálogo (origem, licença, hash, uso máximo).
3. **Vetor:** Illustrator (adaptador) cria/edita master `.ai` → exporta PDF/SVG/PNG → Photoshop insere o **PDF como objeto inteligente vetorial** (duplo clique abre no Illustrator).
4. **Carrossel:** `briefing.json` → montagem (núcleo + adaptador Photoshop, via executor) → prévias (1080×1350, panorâmica, celular 390 px, grade 3:4) → **QA** (regras.json) → aprovação do dono → exportação → `historico.md`.
5. **Comunicação entre programas:** sempre por arquivos (JSON + ativos), orquestrada de fora (PowerShell/Python). Sem BridgeTalk.

## Motor do Photoshop (P1.3, proposto)
Cinco camadas separadas — conteúdo (`briefing.json`), identidade (`marca.jsx` gerado), estilo (`sistema\estilos`), composição (`sistema\composicoes`), execução (núcleo + adaptador + executor). Detalhes, testes e etapas: `docs\P1.3-PROPOSTA-MOTOR-PHOTOSHOP.md`.

## Skills (P1.8)
| Skill | Papel |
|---|---|
| **agilize-studio** | **orquestradora**: lê os documentos de continuidade, entende o pedido, chama as especializadas na ordem certa, garante os portões de aprovação |
| agilize-marca | fonte única de identidade e geração de derivados |
| agilize-biblioteca | entrada, validação, catálogo e busca de ativos |
| agilize-vetor | produção vetorial no Illustrator |
| agilize-carrossel | montagem no Photoshop, prévias e exportação aprovada |
| agilize-qa | regras de qualidade e relatórios |
| *(existentes)* `carrossel-photoshop` | motor base, sem modificações · `agilize-producao` pausada com trava |

As skills são finas: apontam para `sistema\` e para os documentos desta raiz; não copiam regras.

## Multi-marca
Cada marca é uma pasta em `marcas\` + `biblioteca\<marca>\` + `projetos\<marca>\` + `exportacoes\<marca>\`. O código não conhece nomes de marca; recebe o caminho da marca por parâmetro. O Cachurrasco **não** é migrado agora.

## Audiovisual (P5)
Reservado: `sistema\adaptadores\_video-futuro\`, `templates\_video-futuro\`, `projetos\<marca>\_video-futuro\`. Contrato previsto: o vídeo consome a mesma `marca.json` e a mesma biblioteca (vetores exportados), com seu próprio adaptador.

## Identidade (P1.2, implementado)
`marca.json` (5 camadas: oficial · padroes · campanhas · provisorio · pendente_aprovacao) → `gerar.py` → `gerados\{marca.jsx, base.css, tokens.json, cores.ase, tabela-de-tokens.md}`. `marca.jsx` serve a Photoshop e Illustrator (ES3) e expõe `MARCA` no formato da skill `carrossel-photoshop`; `cores.ase` carrega as amostras nos dois programas.

## Versionamento (P1.2: Git for Windows 2.56.1 instalado; repositório local com hooks anti-push e anti-chave)
- **Recomendado: Git for Windows** (nativo): caminhos Windows/acentos, integração com PowerShell, VS Code e o executor Adobe. WSL/Ubuntu existe, mas acessar `C:\` pelo WSL é mais lento e traz problemas de fim de linha e permissões; não serve bem ao fluxo Adobe.
- Repositório em `AGILIZE\` versionando **só** `sistema\`, `marcas\*\identidade\*.json`, documentos `.md` e configurações. O `.gitignore` já exclui PSD/AI pesados, imagens, exportações, backups, logs e credenciais.
- Binários: protegidos pelos backups datados com manifesto SHA-256 (`backups\README.md`). Git LFS não é necessário agora.
