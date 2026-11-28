# Plano mestre · AGILIZE STUDIO

Cada etapa: **entrega · verificação · reversão · critério de aprovação**. Uma etapa por vez, com autorização do dono.

## P0 — Problemas críticos
| Etapa | Status | Critério de aprovação |
|---|---|---|
| P0.1 Trava de custo da `agilize-producao` + backup verificado | ✅ 2026-11-24 | 14/14 testes offline; backup 96/96 íntegro |
| P0.2 Backup externo | ⏳ decisão do dono (P-003) | cópia fora do computador conferida pelo manifesto |
| P0.3 Carrossel piloto R4 | 🟡 montado, aguarda aprovação | dono aprova visual → exportar PNGs + `historico.md` |

## P1 — Fundação e estrutura
| Etapa | Entrega | Verificação | Reversão | Status |
|---|---|---|---|---|
| **P1.1** Raiz, árvore multi-marca, documentos permanentes, plano de versionamento | `C:\Users\william machado\AGILIZE\` | árvore + docs; nada antigo alterado | apagar a raiz nova | ✅ 2026-11-24 |
| P1.2 Git local + `marca.json` v1 + esquema multi-marca + gerador/validador (`marca.jsx`, `base.css`, `tokens.json`, `cores.ase`, tabela) + backup v2 | fonte única | 15/15 testes; compat com legado; `--conferir` em dia | remover arquivos novos; desinstalar Git | ✅ 2026-11-24 (commit aguarda identidade Git) |
| P1.3 Motor central do Photoshop — **proposta em `docs\P1.3-PROPOSTA-MOTOR-PHOTOSHOP.md`**: 1.3.1 arnês de regressão · 1.3.2 núcleo ES3 · 1.3.3 adaptador PS · 1.3.4 estilo como dados · 1.3.5 composições + briefing (R4 a partir de dados) · 1.3.6 executor robusto · 1.3.7 por slide + incremental · 1.3.8 reprodutível (R4-ouro) · 1.3.9 prova de 2º estilo | motor + executor | cada subetapa com aceitação própria | arquivos novos; R4 intacta | ✅ 1.3.1 (`60aad0a`) · ✅ 1.3.2 + 1.3.2a (`7352d73`) · ✅ 1.3.3 (`2fcefd4`) · ✅ 1.3.4 (`86806c0`) · ✅ 1.3.5 (`85e5913`, R5 sem homologação visual) · ✅ 1.3.6 (`76abb34`) · ✅ 1.3.7 (`04d3740`) · ✅ 1.3.8 (`f783e5b`) · 🟡 **1.3.9 (2º estilo): 'Improviso custa caro' aprovada (sem publicação); encerramento técnico em curso** |
| P1.3.10 (planejada, P-050) Recursos GENÉRICOS de composição vistos na P1.3.9 — reutilizáveis por qualquer marca/estilo, nunca exclusivos de uma campanha: (1) numeração automática de slides (variáveis `$pagina`/`$total` nos componentes); (2) fundo controlado por PÁGINA no briefing/cena, não só por tipo; (3) corte tipográfico intencional com permissão EXPLÍCITA na receita (sangria declarada, recortada na página); (4) verificação automática da presença da marca (limiares da marca, % de slides); (5) verificação das margens no documento FINAL (inventário do PSD) | motor | testes sintéticos + reais por recurso; estilos antigos (cobre, editorial) sem mudança de saída | reverter os arquivos | — **não iniciada** (dono: não implementar agora) |
| P1.4 QA como dados (`sistema\qa\regras\regras.json`) + verificadores (PSD, ativos, prévias celular/grade) | regras permanentes da R4 | R4 passa; R3 reprova (marcadores); R4 `_pre-qa` reprova (89 px, anéis) | remover | — |
| P1.5 Biblioteca + catálogo; carga inicial por **cópia** (6 rasters + textura de grão) | `biblioteca\` + `catalogo.json` | duplicata recusada; ativo com franja recusado | remover | — |
| P1.6 Teste do Illustrator 2026 via COM (abre o programa) | doc de teste + SVG/PDF | AI responde; PDF entra no PS como objeto inteligente vetorial editável | apagar teste | — |
| P1.7 Primeiros vetores (ícones curtida/seguidor/comentário/?, ponto da marca, anéis) | masters `.ai` + exportações | R4 de teste com vetores ≥ R4; QA passa | R4 original | — |
| P1.8 Skills: `agilize-studio` (orquestradora) + especializadas | `sistema\skills-fonte\` → instaladas em `.claude\skills` | pedidos de teste acionam a skill certa; sem regra duplicada | remover skills | — |
| P1.9 Manual v1 gerado de `marca.json` + regras | `docs\manual.md` (PDF depois) | coerência com a fonte | — | — |

## P2 — Qualidade visual
Templates por tipo de slide (capa-objeto, problema-UI, pessoa, método, CTA); detector de halo/contorno na entrada; grão fixo (montagens reprodutíveis); checagem da grade do Instagram; ativos ≥ 2048 px; logo oficial.

## P3 — Automação avançada
Carrossel descrito em `briefing.json` → job gerado; montagem por slide (incremental); exportação otimizada (sRGB, compressão) + legenda/hashtags/alt text; executor único Photoshop/Illustrator com tratamento de diálogos; (opcional) reativar API só por decisão do dono.

## P4 — Escalabilidade
Multi-marca (Cachurrasco e clientes via `marcas\<marca>\`); produção em lote e calendário; página de aprovação compartilhável; indicadores (tempo, retrabalho, custo).

## P5 — Audiovisual (futuro)
Pontos de extensão já reservados: `sistema\adaptadores\_video-futuro\`, `templates\_video-futuro\`, `projetos\<marca>\_video-futuro\`. Escopo e ferramentas a decidir (P-014).
