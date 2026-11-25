# AGILIZE STUDIO

Estrutura central de produção gráfica da AGILIZE (Photoshop + Illustrator), preparada para várias marcas e, no futuro, audiovisual.
Criada em **2026-11-24** (etapa **P1.1**). Raiz: `C:\Users\william machado\AGILIZE\` (sem acentos no caminho, de propósito).

## Comece por aqui (ordem de leitura em toda sessão nova)
1. **REGRAS-OPERACIONAIS.md** — o que nunca fazer e o que sempre pedir aprovação.
2. **PROGRESSO.md** — onde paramos (última etapa concluída e a que está em andamento).
3. **PENDENCIAS.md** — o que está aberto e quem decide.
4. **PLANO-MESTRE.md** — fases P0–P4 (+ P5 audiovisual), etapas e critérios de aprovação.
5. **DECISOES.md** — por que as coisas são como são (não reabrir sem motivo).
6. **ARQUITETURA.md** — pastas, componentes, fluxos, skills e versionamento.

## Estado atual (2026-11-24)
- P0.1 concluída (trava de custo da API + backup verificado). P0.3: carrossel piloto **R4 montado, aguardando aprovação visual** (não exportado).
- P1.1 (esta estrutura) concluída; **P1.2 aguarda autorização**.
- O trabalho antigo continua onde estava (nada foi movido): `Documents\Carrosséis\AGILIZE\` e as skills em `%USERPROFILE%\.claude\skills\`.

## Mapa rápido
| Pasta | Para quê |
|---|---|
| `sistema\` | código (núcleo comum, adaptadores Photoshop/Illustrator, executores, QA) — **vai para o Git** |
| `marcas\` | identidade de cada marca (`marca.json` = fonte única, a partir da P1.2) |
| `biblioteca\` | elementos gráficos aprovados (raster e vetor), por marca + comum |
| `projetos\` | produção por marca (carrosséis; vídeo no futuro) |
| `templates\` | modelos reutilizáveis por programa |
| `testes\` | regressão e casos de controle |
| `logs\` | registros de execução |
| `exportacoes\` | arquivos finais aprovados |
| `backups\` | ponteiro e procedimento de backup (os backups ficam fora do Git) |
| `docs\` | documentação estendida e registros de decisão (`docs\adr\`) |
