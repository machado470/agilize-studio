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
