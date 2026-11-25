# Pendências

Prioridade: **P0** crítico · **P1** fundação · **P2** qualidade · **P3** automação · **P4** escala. "Quem": D = dono, C = Claude (após autorização).

| # | Prioridade | Pendência | Quem | Bloqueia |
|---|---|---|---|---|
| P-001 | P0 | **Aprovar visualmente a R4** do carrossel piloto | D | exportação final, `historico.md` |
| P-002 | P0 | Exportar os 5 PNGs finais da R4 (com compressão) e registrar no `historico.md` | C | — (depende de P-001) |
| P-003 | P0 | Cópia externa do backup (OneDrive, HD externo ou nuvem) | D decide · C executa | recuperação fora do computador |
| P-004 | P0 | **Regularizar o software Adobe**: Photoshop 2021 roda de pasta no Desktop; há instalador não oficial em `Desktop\PS\` (não executar); app Creative Cloud ausente. Recomendação: Photoshop + Illustrator atuais pelo Creative Cloud oficial | D | conformidade/segurança; atualização futura exige teste de regressão |
| P-005 | P1 | ~~Instalar o Git~~ ✅ 2026-11-24 (2.56.1). **Falta: nome e e-mail do dono para a identidade Git** do commit inicial | D fornece | commits |
| P-006 | P1 | ~~`marca.json` v1 + gerador~~ ✅ 2026-11-24 | — | — |
| P-016 | P1 | Decisões de identidade **ainda abertas** no `marca.json`: PA-01 logo (não redesenhar) · PA-02 fontes dos posts (oficiais seguem Space Grotesk/Inter) · PA-06 política C2PA no Instagram · PA-07 zona da grade. ~~PA-03, PA-04, PA-05, PA-08~~ decididas em 2026-11-25 | D | — |
| P-017 | P1 | ~~CTA padrão~~ ✅ 2026-11-25: "Fale com a AGILIZE" preferencial, não obrigatória | — | — |
| P-019 | P1 | ~~Identidade Git~~ ✅ 2026-11-25 (só local); commit `e4bbcd1` | — | — |
| P-020 | P1 | ~~Autorizar a P1.3~~ ✅ arquitetura aprovada 2026-11-25 | — | — |
| P-021 | P1 | **Aprovar a P1.3.1** e autorizar o commit dela (inclui `.gitattributes`, que normaliza finais de linha) | D | P1.3.2 |
| P-022 | P2 | FP-1: margem de 16% da média global sobre o grão real — reavaliar com mais amostras ou após o grão fixo (P1.3.8) | C | — |
| P-023 | P2 | FN-1: sombras suaves passam abaixo do limiar de imagem (cobertas pelo inventário). Decidir se vale baixar `bloco_media` para 4,0 após a P1.3.8 | D | — |
| P-018 | P2 | Os projetos legados ainda usam o `marca.jsx` antigo (`Documents\Carrosséis\AGILIZE\marca.jsx`); passar a usar o gerado só a partir da P1.3, por cópia/referência | C | consistência |
| P-007 | P1 | Logo oficial da AGILIZE em vetor/PNG de alta resolução (wordmark atual é provisório) | D fornece | marca definitiva nos templates |
| P-008 | P1 | Teste de automação do Illustrator 2026 (abre o programa) | D autoriza · C executa | biblioteca vetorial |
| P-009 | P2 | Corrigir contradições de documentação legada (Space Grotesk vs. Barlow; `chrome: "minimo"` no `marca.jsx`; `base.css` sem Barlow) — será resolvido pela fonte única (P1.2) | C | consistência |
| P-010 | P2 | Política de rótulo "conteúdo de IA" (C2PA) no Instagram | D | publicação |
| P-011 | P2 | Validar a capa no recorte da grade do perfil (miniatura 3:4) | C | — |
| P-012 | P3 | Fontes confirmadas dos posts originais (títulos condensados/apoio arredondado) | D | fidelidade tipográfica |
| P-013 | P4 | Migração do Cachurrasco para `marcas\` | D autoriza | multi-marca |
| P-014 | P5 | Audiovisual (ferramentas, templates, pipeline) | D decide | — |
| P-015 | — | Leitura do cofre do Windows no `agilize-producao` nunca testada (só relevante se a API voltar) | C | reativação da API |
