<!-- GERADO AUTOMATICAMENTE a partir de marcas/agilize/identidade/marca.json — NÃO EDITE ESTE ARQUIVO. -->
<!-- Para mudar: edite marca.json e rode  py sistema\identidade\gerar.py marcas\agilize -->
<!-- fonte sha256=32b8fd79030481ff48a5a6d2bf6f81a5a1ed43dbeaf757f59265508684cd81ba · gerador 1.1.0 · esquema agilize-studio/marca@1 -->

# Tokens · AGILIZE

Camadas: **oficial** (identidade permanente) · **padrao** (regras de produção aprovadas) · **campanha** (escolha criativa, não obrigatória) · **provisorio** (até decisão).

## oficial

| token | valor | tipo | origem |
|---|---|---|---|
| `cor-preto` | #0B0B0B | cor | medido na foto de perfil do Instagram (2026-11-20) |
| `cor-laranja` | #FF6B00 | cor | código do site (gradiente #FF6B00 → #FF8C00) |
| `cor-laranja-2` | #FF8C00 | cor | código do site |
| `cor-branco` | #FFFFFF | cor | site e posts |
| `gradiente-laranja` | linear-gradient(135deg, #FF6B00, #FF8C00) | gradiente | código do site |
| `fonte-titulo` | Space Grotesk | fonte | código do site (títulos) |
| `fonte-titulo-ps-700` | SpaceGrotesk-Bold | postscript | código do site (títulos) |
| `fonte-texto` | Inter | fonte | código do site (texto) |
| `fonte-texto-ps-400` | Inter-Regular | postscript | código do site (texto) |
| `fonte-texto-ps-500` | Inter-Medium | postscript | código do site (texto) |
| `fonte-texto-ps-600` | Inter-SemiBold | postscript | código do site (texto) |

## padrao

| token | valor | tipo | origem |
|---|---|---|---|
| `margem-segura` | 96 | px |  |
| `tipo-manchete-min` | 90 | px |  |
| `tipo-manchete-max` | 170 | px |  |
| `tipo-destaque-min` | 140 | px |  |
| `tipo-destaque-max` | 240 | px |  |
| `tipo-apoio-min` | 34 | px |  |
| `tipo-apoio-ideal-max` | 42 | px |  |
| `tipo-apoio-max-linhas` | 2 | linhas |  |
| `tipo-rotulo-min` | 18 | px |  |
| `tipo-rotulo-ideal` | 22 | px |  |
| `tipo-assinatura-min` | 40 | px |  |
| `marca-limiar-selo` | 48 | px |  |
| `marca-limiar-medio` | 56 | px |  |
| `marca-limiar-alto` | 100 | px |  |
| `marca-min-slides-destaque-pct` | 60 | pct |  |
| `celular-verificacao` | 390 | px |  |
| `contraste-apoio-min` | 4.5 | razao | APROVADO pelo dono em 2026-11-25 — referência mínima (PA-04) |
| `contraste-manchete-min` | 3.0 | razao | APROVADO pelo dono em 2026-11-25 — referência mínima (PA-04) |
| `ampliacao-max-pct` | 100 | pct |  |
| `formato-feed-retrato-largura` | 1080 | px |  |
| `formato-feed-retrato-altura` | 1350 | px |  |
| `formato-quadrado-largura` | 1080 | px |  |
| `formato-quadrado-altura` | 1080 | px |  |
| `formato-stories-largura` | 1080 | px |  |
| `formato-stories-altura` | 1920 | px |  |

## campanha

| token | valor | tipo | origem |
|---|---|---|---|
| `camp-v3-campanha-cobre-cor-base` | #2A1205 | cor | V3, derivado dos posts reais |
| `camp-v3-campanha-cobre-cor-luz-1` | #672706 | cor | medido nos posts (~#672706) |
| `camp-v3-campanha-cobre-cor-luz-2` | #853509 | cor | V3 |
| `camp-v3-campanha-cobre-cor-creme` | #F3E3D3 | cor | V3 |
| `camp-v3-campanha-cobre-cor-cobre-claro` | #D9A27A | cor | V3 |
| `camp-v3-campanha-cobre-cor-texto-escuro` | #1F0A00 | cor | V3 R3/R4 |
| `camp-v3-campanha-cobre-cor-lateral-3d` | #A63F00 | cor | V3 R3/R4 |
| `camp-v3-campanha-cobre-fonte-display` | Barlow Condensed | fonte | escolha criativa da campanha — NÃO é fonte oficial da AGILIZE (D-006) |
| `camp-v3-campanha-cobre-fonte-display-ps-800` | BarlowCondensed-ExtraBold | postscript |  |
| `camp-v3-campanha-cobre-fonte-display-ps-900` | BarlowCondensed-Black | postscript |  |
| `camp-editorial-papel-cor-papel` | #F5F2EE | cor | neutro provisório 'papel' (PA-05) adotado nesta campanha |
| `camp-editorial-papel-cor-tinta` | #4A4642 | cor | P1.3.9, cinza quente derivado do papel |
| `camp-editorial-papel-cor-cinza-claro` | #B8B2AA | cor | P1.3.9, cinza quente derivado do papel |
| `camp-editorial-papel-fonte-display` | Space Grotesk | fonte | peso Light autorizado pelo dono só para esta campanha (2026-11-27); a fonte oficial de títulos segue Space Grotesk Bold |
| `camp-editorial-papel-fonte-display-ps-300` | SpaceGrotesk-Light | postscript |  |

## provisorio

| token | valor | tipo | origem |
|---|---|---|---|
| `prov-cor-papel` | #F5F2EE | cor | escolhido no cadastro 2026-11-20 (não oficial) |
| `prov-cor-grafite` | #121212 | cor | escolhido no cadastro 2026-11-20 (não oficial) |
| `prov-cor-tinta-2` | #5A5A5A | cor | escolhido no cadastro 2026-11-20 (não oficial) |
| `prov-cor-muted` | #9CA3AF | cor | cinza do site (rgb 156,163,175) |

## Contraste · campanha v3-campanha-cobre (limiares APROVADO pelo dono em 2026-11-25)

| texto | fundo | papel | razão | alvo | ok |
|---|---|---|---|---|---|
| branco | base | manchete | 17.69:1 | 3.0:1 | sim |
| laranja_2 | base | manchete | 7.58:1 | 3.0:1 | sim |
| creme | base | apoio | 14.10:1 | 4.5:1 | sim |
| texto_escuro | laranja | apoio | 6.68:1 | 4.5:1 | sim |
| branco | luz_2 | manchete | 8.36:1 | 3.0:1 | sim |
| laranja_2 | luz_2 | manchete | 3.59:1 | 3.0:1 | sim |

## Contraste · campanha editorial-papel (limiares APROVADO pelo dono em 2026-11-25)

| texto | fundo | papel | razão | alvo | ok |
|---|---|---|---|---|---|
| preto | papel | manchete | 17.64:1 | 3.0:1 | sim |
| tinta | papel | apoio | 8.38:1 | 4.5:1 | sim |
| papel | preto | manchete | 17.64:1 | 3.0:1 | sim |
| cinza_claro | preto | apoio | 9.36:1 | 4.5:1 | sim |
| laranja | preto | manchete | 6.89:1 | 3.0:1 | sim |
| preto | laranja | apoio | 6.89:1 | 4.5:1 | sim |

## Pendente de aprovação do dono

- **PA-01** · Logotipo oficial em arquivo (vetor/PNG alta) — não será redesenhado (P-007) — aguardando dono
- **PA-02** · Fontes reais dos posts (títulos condensados e apoio arredondado) — as oficiais seguem Space Grotesk e Inter (2026-11-25) (P-012) — aguardando dono
- **PA-03** · Estilo V3 'campanha cobre': padrão da marca ou só desta campanha? (D-005) — aprovado · 2026-11-25: permanece escolha criativa de campanha
- **PA-04** · Limiares de contraste (apoio 4.5:1, manchete grande 3:1) (padroes.contraste) — aprovado · 2026-11-25: aprovados como referência mínima
- **PA-05** · Neutros provisórios (papel, grafite, tinta_2) como parte oficial? (provisorio.neutros) — aprovado · 2026-11-25: permanecem provisórios
- **PA-06** · Política de rótulo 'conteúdo de IA' (C2PA) no Instagram — metadados de origem devem ser preservados quando disponíveis (2026-11-25) (P-010) — aguardando dono
- **PA-08** · CTA 'Fale com a AGILIZE' (P-017) — aprovado · 2026-11-25: preferencial, não obrigatória
- **PA-07** · Zona segura da grade do perfil (3:4) (P-011) — aguardando dono
