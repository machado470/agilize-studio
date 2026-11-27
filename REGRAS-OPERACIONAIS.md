# Regras operacionais (valem em toda sessão)

## 1. Preservação
- **Nunca** mover, excluir ou sobrescrever arquivos existentes. Versão nova = arquivo novo com sufixo (`_r5`, `_v2`, `_pre-qa`). Arquivo antigo pode ser **renomeado** só para preservar um passo intermediário, e isso é registrado.
- Antes de mudar algo existente: mostrar o plano e aguardar aprovação.
- R3 e R4 do piloto são intocáveis. Conferir por hash quando relevante.
- Trabalho legado fica onde está (`Documents\Carrosséis\AGILIZE\`); migração para esta raiz só por **cópia**, em etapa autorizada.

## 2. Aprovação (portões)
- Uma etapa do PLANO-MESTRE por vez; a próxima só com autorização explícita do dono.
- Nada é mostrado para aprovação com regra de QA "bloqueia" pendente.
- **Exportação final** e **atualização de `historico.md`** só depois do "aprovado" do dono.
- Permissão vale para a ação pedida, não se estende a outras.

## 3. Custos, credenciais e software
- API de imagens **desligada** (`agilize-producao` pausada com trava no código). Não reativar sem decisão do dono. Nenhum crédito externo.
- Chaves nunca no chat, em arquivos do projeto, no Git ou em logs.
- **Não instalar programas** sem autorização. **Não executar instaladores Adobe** existentes (ex.: `Desktop\PS\`).
- Imagens de IA são geradas pelo dono (fora daqui) e entram pela quarentena da biblioteca.

## 4. Escopo
- **Cachurrasco não é tocado** até etapa própria autorizada (projeto em `Desktop\CACHURRASCO-ORIGINAL`).
- Skills originais (`carrossel-photoshop`) não são modificadas; o sistema novo as usa por referência.

## 5. Elementos gráficos
- Individuais, transparência real, **sem sombra, halo, brilho ou contorno** embutidos (efeitos são camadas separadas no programa).
- Sem duplicatas na biblioteca (hash + semelhança visual).
- Nunca ampliar imagem acima de 100% do tamanho nativo.
- Origem e licença registradas antes do uso.

## 6. Identidade visual
- **Fonte única:** `marcas\<marca>\identidade\marca.json` (desde a P1.2). Os arquivos em `gerados\` **nunca** são editados à mão: edite o `marca.json` e rode `py sistema\identidade\gerar.py marcas\<marca>`; confira com `validar.py`.
- Camada **oficial** muda só com aprovação do dono; camada **campanhas** não vira obrigatória para campanhas futuras sem decisão (PA-03).
- AGILIZE: marca forte em todo slide (≥ 3/5 com destaque médio/alto), celular primeiro, mínimos de tamanho, campanha (não apresentação). O `padrao-visual.md` legado continua como registro histórico.

- Contraste mínimo **aprovado** (apoio 4,5:1; manchete grande 3:1) — validação bloqueia abaixo disso.
- Preservar metadados de origem das imagens (ex.: C2PA) quando disponíveis.

## 6b. Git
- Repositório **só local** (hook `pre-push` versionado em `sistema\git-hooks` bloqueia envio; reinstalar com `instalar-hooks.ps1`). Versiona código, configuração e documentação; nada de PSD, AI, imagens, exportações, backups, logs ou credenciais (`.gitignore` + hook anti-chave).

## 7. Continuidade
- Ao concluir qualquer etapa: atualizar **PROGRESSO.md**, **PENDENCIAS.md** e, se houve escolha, **DECISOES.md**.
- Antes de mudanças grandes: novo backup datado (ver `backups\README.md`).

## 8. Validação, desenvolvimento paralelo e Photoshop (dono, 2026-11-26 — DECISOES D-070)
Definidas pelo dono em 2026-11-26 (DECISOES D-070), depois do incidente da bateria pré-commit da P1.3.6 (ver PROGRESSO, "Validação P1.3.7"). Valem para todas as etapas. Só o dono muda esta lista.

### Bateria pré-commit
1. **Repositório congelado.** Enquanto uma bateria pré-commit roda, nada no repositório em validação é criado, alterado, movido ou apagado.
   - Vale também para arquivos de etapas futuras e documentos.
   - A exceção são os resultados que os próprios testes geram, em pastas ignoradas pelo Git.
2. **Assinatura antes e depois.** O estado dos arquivos é registrado antes e depois da bateria:
   - SHA-256 de cada arquivo novo ou alterado;
   - SHA-256 do `git diff`.
3. **Alteração inesperada invalida a bateria.** Qualquer diferença de assinatura, ou qualquer escrita fora dos resultados dos testes:
   - invalida a rodada inteira;
   - exige restaurar o estado anterior a partir de uma cópia verificada;
   - exige refazer a bateria do zero.

### Desenvolvimento
4. **Desenvolvimento paralelo só em ambiente isolado.** Durante uma bateria ou antes do commit da etapa anterior, o trabalho novo acontece só em um clone descartável fora do repositório principal.
5. **Scripts de aplicação.** Exigem um destino explícito: não existe destino padrão. Antes de escrever, conferem a identidade do ambiente:
   - o destino é um repositório Git;
   - o commit atual (HEAD) é o esperado;
   - a árvore está limpa, quando o destino é o repositório principal;
   - o caminho do destino é mostrado antes de qualquer escrita.
6. **Ordem das etapas.** Nenhuma implementação da etapa seguinte entra no repositório principal antes do **commit e do backup verificado** da etapa anterior.

### Photoshop e Windows
7. **Exclusão mútua.** Todo processo que usa o Photoshop passa pela trava do executor (`sistema\executar`):
   - execuções do executor;
   - chamadas diretas do adaptador;
   - scripts de apoio dos testes;
   - extrator da regressão.

   Para rodar à mão um comando que usa o Photoshop:

   ```powershell
   py sistema\executar\python\executar.py exclusivo -- <comando>
   ```
8. **Comprimento de caminho.** O comprimento dos caminhos é conferido ANTES de gravar. O limite do Windows é de 260 caracteres, e o motor recusa a partir de 240. O motor usa nomes curtos nas pastas que ele mesmo cria.

### Incidentes
9. **Evidências preservadas.** Todo incidente é registrado no PROGRESSO com o que aconteceu, como foi recuperado e a evidência.
   - O que entra no registro: execuções e travas recuperadas, cópias e hashes.
   - Nada da evidência é apagado. Travas e execuções recuperadas ficam em `.execucoes\`, e as entradas de cache invalidadas ficam em `_invalidas\`.

## 9. Testes por nível (dono, 2026-11-27 — DECISOES D-081)
1. **Alteração pontual:** testes rápidos das suítes afetadas (`testes\bateria.py rapida`).
2. **Integração:** as suítes afetadas com o Photoshop (`afetadas`).
3. **Marco de aprovação:** bateria COMPLETA (`completa`), única válida para commit; repositório congelado.
4. Não repetir baterias completas sem necessidade; nenhum critério de aceitação é afrouxado.
5. Relatório resumido na conversa; evidência detalhada guardada localmente.
