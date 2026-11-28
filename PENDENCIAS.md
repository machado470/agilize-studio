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
| P-021 | P1 | ~~Aprovar a P1.3.1~~ ✅ 2026-11-25; commit `60aad0a` + backup `AGILIZE_2026-11-25_070618` | — | — |
| P-022 | P2 | FP-1: margem de 16% da média global sobre o grão real — reavaliar com mais amostras ou após o grão fixo (P1.3.8) | C | — |
| P-024 | P2 | ~~Resolvida na P1.3.2a (2026-11-25): papéis genéricos; marca fictícia e modelo geram tudo; AGILIZE byte a byte igual~~ — texto original: Gerador de identidade (`identidade.marca_compat`) usa nomes de cor da AGILIZE (`laranja`, `preto`) → `gerar.py marcas\_modelo-de-marca` falha (KeyError). Pré-existente da P1.2; corrigir quando uma 2ª marca for gerada | D autoriza · C | multi-marca |
| P-025 | P1 | ~~Aprovar a P1.3.2a e o commit~~ ✅ 2026-11-25; commit `7352d73` + backup `AGILIZE_2026-11-25_185722` | — | — |
| P-029 | P1 | ~~Aprovar a P1.3.3~~ ✅ 2026-11-25; commit `2fcefd4` + backup `AGILIZE_2026-11-25_193509` | — | — |
| P-032 | — | ~~Aprovar a P1.3.4~~ — **resolvida** 2026-11-26: aprovada tecnicamente, commit `86806c0` | — | — |
| P-035 | P1 | R5 (P1.3.5): ~~avaliação técnica e commit~~ ✅ 2026-11-26, commit `85e5913`. **Falta a homologação visual** da R5 | D | — |
| P-039 | — | ~~Aprovar a P1.3.6~~ ✅ 2026-11-26, commit `76abb34` | D | — |
| P-041 | P2 | ✅ 2026-11-27 (P1.3.8, D-080): origem no Photoshop (coordenada guardada com resíduo de ponto flutuante que depende do tamanho do documento); a montagem completa é o modo final obrigatório. Histórico: montagem incremental da R5: 7 a 17 pixels por slide (de 1,46 milhão) diferem da montagem completa nos slides do MEIO, na borda de traços de texto (máx. 2 níveis; 46 numa coluna do slide 3). Inventário e regressão iguais. Investigar a causa no Photoshop (documento de 3 páginas × panorama) e decidir se a saída final usa sempre a montagem completa | C | antes da P1.3.8 |
| P-042 | P3 | Incremental: a compilação por slide custa ~3,7 s mesmo quando o slide é reutilizado, e o inventário da recomposição ~40 s; otimizar só se o dono quiser | C | — |
| P-043 | P1 | ~~Aprovar a P1.3.7~~ ✅ 2026-11-27, commit `04d3740` + backup `AGILIZE_2026-11-27_075544` | — | — |
| P-044 | P1 | **Avaliar visualmente a candidata a referência da R5** (`projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\psd\20261127-085650-referencia-candidata\pacote\`): prévias, panorâmica, celular, relatórios. Não homologada até a aprovação | D | homologação da R5 (P-035) |
| P-045 | P1 | ~~Aprovar a P1.3.8~~ ✅ 2026-11-27, commit `f783e5b` + backup `AGILIZE_2026-11-27_185438` | — | — |
| P-047 | P3 | Backup deduplicado: **validação piloto concluída (2026-11-28)** com a ferramenta `sistema\backup\backup_v3_piloto.py` — restauração integral, Git, PSDs protegidos, referências, ativos, trava, interrupção real, corrupção, caminhos e cópia autocontida OK (`docs\P-047-POLITICA-DE-BACKUP.md` §7). **A v2 continua oficial.** Para substituir: cópia externa em outro dispositivo, retenção e destino dos backups antigos | D decide | — |
| P-048 | P1 | ~~P1.3.9: escolher um dos três conceitos~~ ✅ 2026-11-27: conceito 1 + Space Grotesk Light só na campanha. Histórico: (`docs\P1.3.9-CONCEITOS.md`) e decidir os tokens de campanha para Space Grotesk Light (camada campanha, sem tocar na oficial); se o conceito pedir imagem nova, o dono gera no ChatGPT | D | montagem da P1.3.9 |
| P-049 | P1 | ~~Avaliar a campanha 'Improviso custa caro'~~ ✅ 2026-11-27: aprovada pelo dono como demonstração funcional e visual do 2º estilo, **SEM autorização de publicação**. Encerramento técnico (bateria completa, commit, backup) autorizado | — | — |
| P-050 | P3 | ~~Recursos genéricos da P1.3.9~~ ✅ 2026-11-28: implementados na **P1.3.10** (aguardando avaliação, P-053) | — | — |
| P-051 | P2 | R5 (não homologada): o 'AGILIZE' do slide 3 está a 63 px da base, fora da margem segura (96 px) — achado do verificador da P1.3.10; a R5 não foi alterada | D decide | homologação da R5 |
| P-052 | P3 | Demonstração P1.3.10: no fundo laranja o ponto laranja da marca some (o texto 'AGILIZE' continua legível e aprovado). Um estilo com fundo laranja deve trocar a cor do ponto | — | — |
| P-053 | P1 | **Avaliar a P1.3.10** e autorizar o encerramento (bateria completa de 261 testes) e o commit — separado do commit da P-047 | D | P1.4 |
| P-046 | P3 | Desempenho: o Photoshop desta sessão ficou ~20-40% mais lento ao longo do dia em TODAS as operações (completa da R5: 312 s ontem → 431 s hoje; suítes da P1.3.7 +11-22% antes de qualquer mudança da P1.3.8). Hipótese: sessão longa do programa; medir depois de reiniciar o Photoshop (o motor nunca o reinicia) | D reinicia · C mede | — |
| P-040 | P2 | Executor: o cancelamento é ENTRE operações (salvar um PSD grande ou gerar uma prévia termina antes); um diálogo aberto no Photoshop aparece como 'sem resposta'; uma trava de outra máquina nunca é tida como abandonada; ~~as chamadas diretas ao adaptador (testes antigos) não passam pela trava~~ (resolvido na P1.3.7: `executor.exclusao`) | C | P1.3.8+ |
| P-036 | P2 | Contraste em regiões com imagem, gradiente e luz (P1.4): o compositor confere contra a superfície declarada; o QA mede no render. Achados: "ESTRATÉGIA." (pior 5% 2,33 perto da luz/do texto vizinho) e "SEGUIDORES." negado (2,63–3,07, de propósito). Falta: regra de decisão para a ênfase 'negado', medição com a máscara real do texto (hoje é um anel em volta da caixa) e bloqueio automático no pior caso | D decide · C | P1.4 |
| P-037 | P2 | Cena só vale para o formato-base (1080×1350): outro formato é recusado. Escala proporcional da cena e variantes por formato da campanha ficam para quando houver outro formato | C | P1.3.7+ |
| P-038 | P3 | Ênfase por palavra só em linha alinhada à esquerda, sem medir a largura TOTAL da linha (cada trecho tem `caber`); o grão precisa do PNG gerado (não versionado, ~4 MB, regenerado pela semente e conferido por SHA-256) | C | P1.3.7 |
| P-033 | P2 | Compositor: altura de parágrafo estimada (não medida); linhas de título ajustadas uma a uma pelo `caber`; contraste conferido contra a cor do fundo, não contra luzes ou imagem; sem textura de ruído e sem contorno (o adaptador não tem essas operações). Reavaliar na P1.3.5 com a R4. **P1.3.5:** grão e contorno resolvidos; contraste medido no QA (P-036); parágrafo continua estimado (a R4 não usa parágrafo) | C | P1.4 |
| P-034 | P2 | O estilo `v3-campanha-cobre` precisa de grão, vinheta e anéis em contorno (R4): ~~decidir na P1.3.5~~ — **resolvida**: operações genéricas novas (`contorno_px`, máscara `inverter`, grão por textura determinística) | — | — |
| P-030 | P2 | Adaptador Illustrator (quando liberado): implementar as 10 operações do contrato e decidir a equivalência de `efeito`/`luz` (raster no PS) | D decide · C | P1.4 |
| P-031 | P3 | Adaptador PS: estilos mistos no mesmo texto, máscara vetorial avulsa, recorte/efeito em grupo e medição real de memória ficaram fora (sem necessidade comprovada). **P1.3.5:** recorte em grupo e estilos mistos continuaram desnecessários (a R4 usa camadas separadas + `encostar`); a memória passou a ser estimada por área (D-062) | C | P1.4 |
| P-027 | — | ~~resolvida na P1.3.6~~: o executor valida tudo no Python antes de tocar no programa (o ES3 revalida, como na P1.3.3) e os limites do programa estão em `limites.json`. Texto original: Executor (P1.3.6) deve seguir `sistema\nucleo\CONTRATO-DE-SEGURANCA.md`: validar tudo no Python, recusar antes de abrir o programa e, no ES3, recalcular a geometria e comparar byte a byte. Também deve fixar os limites do programa (Photoshop 300.000 px por lado, conforme a documentação da Adobe; Illustrator a medir) | C | P1.3.6 |
| P-028 | P3 | Riscos residuais do núcleo: aninhamento JSON extremo falha de forma diferente nos dois motores; chave fora do plano básico ordena diferente; campanha patologicamente ambígua num `tokens.json` feito à mão só é barrada pelo gerador e pela conferência dos derivados. Reavaliar se algum caso real aparecer | C | — |
| P-026 | P3 | Re-executar `testes\nucleo\executar_es3_photoshop.ps1` após qualquer mudança no núcleo ES3 (o teste pula a evidência desatualizada) e, quando o Illustrator for liberado, rodar os mesmos vetores nele | C | compatibilidade comprovada |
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
