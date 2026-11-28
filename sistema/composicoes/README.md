# sistema\composicoes · motor de estilos criativos configuráveis (P1.3.4)

Produz artes **visualmente diferentes** com o **mesmo núcleo** e o **mesmo adaptador Photoshop**. O estilo é só configuração (JSON): não é motor novo nem script. O compositor transforma tudo num trabalho do contrato da P1.3.3 (`agilize-studio/trabalho-photoshop@1`), e o adaptador não muda quando o estilo muda (teste 13).

## Responsabilidades (contratos separados)
| Camada | Onde | Contém | Não contém |
|---|---|---|---|
| **Identidade da marca** | `marcas\<marca>\identidade\gerados\tokens.json` (P1.2) | cores, fontes, margem segura, mínimos tipográficos, contraste, formatos | nada de estilo |
| **Briefing e conteúdo** | `contratos\briefing.v1.json` | marca, estilo escolhido, formatos, textos e imagens por página, assinatura, saída | coordenada, cor, fonte, tamanho |
| **Estilo criativo** | `contratos\estilo.v1.json` → `sistema\estilos\<id>\estilo.json` | paleta (tokens ou hex), fundo e luzes, hierarquia tipográfica (fonte = token), espaçamento, alinhamento, variante por tipo de página, protagonista (ajuste, sombra, brilho, máscara), decoração, posição da marca, CTA, itens, `por_formato`, `por_tipo`, `herda` | código, tokens próprios, regra da marca |
| **Receita de composição** | `contratos\receita.v1.json` → `receitas\<tipo>.json` | campos que a página aceita e **variantes** (zonas em frações da zona segura; posições livres para a marca) | cor, fonte, tamanho |
| **Elementos gráficos** | `decoracao` (círculo, faixa, pontos) e protagonista (imagem do briefing) | — | — |
| **Operações do adaptador** | `sistema\adaptadores\photoshop` (P1.3.3) | as 10 operações | conhecimento de estilo |
| **Controle de qualidade** | compositor (marca e conteúdo) + validação obrigatória do adaptador (limites, memória, caminhos, sobrescrita) + manifesto e entrega | — | — |

**Trocar o conteúdo** muda só o briefing (teste 04). **Trocar o estilo** muda só o `estilo.json` (testes 03 e 13).

## Receitas disponíveis (6 tipos, 2 ou 3 variantes cada)
- **capa:** `imagem-acima`, `lateral`, `centralizada`
- **problema:** `texto-e-imagem`, `so-texto`
- **conteudo:** `coluna`, `destaque-central`
- **metodo:** `lista`, `grade`
- **beneficios:** `grade`, `lista`
- **cta:** `centro`, `esquerda`

Em todas, o conteúdo ocupa de 12 % a 90 % da altura da zona segura, então a assinatura cabe no topo ou na base.

## Proteções (antes do Photoshop; não duplicam as do adaptador)
1. **Contratos.** Campos desconhecidos são recusados; enums e faixas também. As referências seguem um padrão estrito (`{token}` ou `#RRGGBB`), então um texto como `app.quit()` nunca é aceito como cor.
2. **Herança `herda`.** Ciclos são recusados (`heranca_circular`), inclusive um estilo que herda de si mesmo. Pai ausente também. Limite de 8 níveis.
3. **Estilo × marca.** Viola a marca → `REGRA_DA_MARCA_PROTEGIDA`:
   - token inexistente, ou de outro tipo (uma cor usada como fonte);
   - fonte que não vem da marca;
   - tamanho abaixo ou acima dos limites do papel tipográfico da marca;
   - margem menor que a margem segura;
   - contraste abaixo do mínimo **aprovado** (se o mínimo é só proposto, vira aviso);
   - limite de linhas do papel na marca.
   Estilo restrito a outras marcas (`marcas`) → `estilo_de_outra_marca`.
4. **Conteúdo × receita:**
   - campo inexistente na receita, ou sem lugar na variante escolhida (elemento incompatível);
   - campo obrigatório ausente;
   - caracteres, linhas ou quantidade de itens acima do limite;
   - `{...}` no texto (reservado a tokens).
5. **Texto que não cabe** é **recusado**, nunca reduzido abaixo do estilo:
   - **título:** linhas de ponto com `caber` até o mínimo da marca. O compositor recusa antes a linha que não caberia nem no mínimo, e o adaptador ainda barra na execução (`TEXTO_NAO_CABE`);
   - **parágrafo:** a altura é estimada (largura média de 0,55 do corpo).
6. **Imagem ausente.** O estilo decide: `omitir` (com aviso) ou `falhar`. `cobrir` com `mascara` é recusado.
7. **Determinismo.** O mesmo briefing e estilo geram exatamente o mesmo trabalho, byte a byte, com qualquer ordem de chaves (teste 05). As prévias de duas produções saem iguais (teste 24).
8. **Entrega** (`produzir`):
   - tudo é compilado antes de chamar o Photoshop;
   - o registro `<nome>.entrega.json` é gravado por último, de forma atômica e sem sobrescrever;
   - `saida_tecnica_concluida` só se **todas** as peças tiverem status `ok`. Qualquer falha, inclusive uma exceção na gravação, deixa a entrega `incompleta`;
   - `aprovada_para_publicacao` é **sempre false**: a aprovação é do dono e fica fora do motor;
   - **P1.3.6:** cada peça passa pelo executor central (`sistema\executar\`: trava do programa, tempo, verificação, registro). A peça registra `execucao_executor`, e o registro completo fica em `.execucoes\<id>\`. Reverter: `_executor()` volta a devolver `adaptador_photoshop.executar.executar`.

## Uso
```python
import sys; sys.path.insert(0, r"C:\Users\william machado\AGILIZE\sistema\composicoes\python")
from compositor import compilar, produzir
trabalho, relatorio = compilar.compilar(briefing, "quadrado", [pasta_de_estilos_extra])   # puro, sem Photoshop
entrega = produzir.produzir(briefing, [pasta_de_estilos_extra])                          # peças + registro da entrega
```
Exemplos completos estão em `testes\composicao\fixtures\`:
- estilos contrastantes `noturno-teste` e `editorial-teste`;
- a herança `noturno-variacao-teste`;
- os briefings `a` e `b`.

## Limitações
- **Altura estimada.** A altura dos parágrafos é uma estimativa (não há medição de texto fora do Photoshop). Um parágrafo maior que a caixa ficaria escondido no PSD; a estimativa é conservadora, mas não é prova.
- **Linhas de título.** Cada linha do título é ajustada separadamente pelo `caber`, então duas linhas podem acabar com corpos diferentes (sempre ≥ mínimo da marca).
- **Recursos visuais.** A textura é só por elementos (pontos, faixas, círculos): não há ruído ou grão, porque não existe operação de ruído no adaptador. O mesmo vale para anéis em contorno.
- **Contraste.** É conferido contra a cor de fundo do estilo, não contra a imagem real, as luzes ou a decoração. O QA visual da imagem é da regressão.
- **Assinatura.** É um texto (`assinatura` do briefing) com a fonte da marca. Logotipo em arquivo depende de P-007.
- **Resolução** fixa em 72 ppi (formatos de redes sociais).

## Reverter
Apague:
- `sistema\composicoes\` e `sistema\estilos\README.md`;
- `testes\composicao\`.

Desfaça também a linha do `.gitignore` e as linhas da P1.3.4 nos documentos de continuidade. Núcleo, identidade, adaptador, regressão, PSDs e skills não foram alterados.

## P1.3.5 · cena e componentes (composição precisa por dados)
- **Cena** (`receita.variantes.<v>.cena`): `base` (formato em px), `fundo` (foco da luz e anéis) e `elementos`. Os elementos são `linhas` (texto do campo em lugares exatos), `protagonista` (imagem + tratamento do estilo), `componente`, `lista` (um componente por item) e `luz`. Cor, fonte e tamanho nunca ficam na receita. Uma cena só vale para o formato-base; outro formato é recusado.
- **Componentes** (`estilo.componentes`): elementos gráficos em camadas `forma` / `luz` / `texto` / `componente`, com coordenadas lineares `[cw, ch, px, cs]` (largura, altura, px fixos, corpo do papel). O conteúdo entra por `$texto`, `$numero`, `$icone` e `$assinatura`, e os parâmetros são declarados. Componente, papel, cor ou parâmetro inexistente é recusado, assim como dependência circular (inclusive por `icone-$icone`).
- **Conteúdo novo no briefing:** `enfase` (linha ou palavras; o estilo define a aparência de `destaque` e `negado`), `icones` (um por item, semântico), `contato` e `receitas` (pastas de receitas do PROJETO; nome de variante repetido é ambíguo e recusado).
- **Grão:** `compositor.texturas`. Um PNG RGB é gerado por semente e conferido por SHA-256; o `produzir` gera o arquivo se faltar, e nada é sobrescrito.
- **Exemplo real:** `projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\` (R4 reconstruída), com `MIGRACAO.md`.

**Reverter a P1.3.5:**
1. Rode `git checkout 86806c0 -- sistema/composicoes sistema/adaptadores testes/adaptador_photoshop testes/composicao/test_composicao.py`.
2. Apague `sistema\composicoes\python\compositor\cena.py`, `texturas.py`, `sistema\estilos\agilize-campanha-cobre\`, `testes\composicao\test_cena.py`, `testes\regressao\casos\r4_x_r4-reconstruida.json` e `projetos\agilize\carrosseis\2026-11-20-seguidores-x-clientes\`.
3. Desfaça as linhas da P1.3.5 nos documentos de continuidade.

R3, R4, núcleo, identidade e skills não foram alterados.

## P1.3.7 · montagem por slide e reconstrução incremental
Atualiza só o que uma alteração afeta, reutilizando núcleo, compositor, adaptador, executor e regressão.

**Fluxo** (`compositor.incremental.produzir_incremental`):
1. **Validação.** `compilar.preparar` valida o briefing INTEIRO, como antes; nada é montado com estilo ou conteúdo inválido.
2. **Operações por slide.** `compilar.compilar_slide` gera as operações de UM slide:
   - posição canônica: ids `p01-`, grupo `Slide 01`;
   - documento próprio, com uma página de folga de cada lado que tem vizinha. As luzes são pintadas e desfocadas na tela, então o 1º e o último slide veem a borda do documento e os do meio veem a página vizinha, exatamente como na montagem completa.
   - Teste 02: as operações são as da montagem completa, só deslocadas e com outro prefixo.
3. **Dependências e chave** (`dependencias.py`). Cada slide ganha um manifesto `agilize-studio/dependencias-slide@1`.
   - **Categorias registradas:** conteúdo, imagens (SHA-256), estilo efetivo, receita/variante, identidade, componentes usados, fontes (arquivo instalado), texturas, formato/resolução/contexto da tela, contratos, motor e operações.
   - **O que entra na chave:**
     - isolamento (marca, projeto, formato);
     - contexto da tela;
     - operações canônicas;
     - documento e prévia;
     - SHA-256 das imagens, texturas e fontes;
     - identidade inteira (conservador: uma regra global da marca refaz tudo);
     - motor relevante (cada arquivo do adaptador e do núcleo ES3, contrato e limites).
   - Conteúdo, estilo, receita e componentes chegam ao Photoshop só pelas operações. Por isso uma mudança que não altera as operações de um slide não o refaz. As outras categorias servem para explicar o porquê de cada reconstrução.
4. **Cache** (`cache.py`, em `<cache>\<marca>\<formato>\<chave>\`):
   - a entrada só vale com o **selo**, gravado por último, uma única vez, depois de o executor concluir tecnicamente;
   - antes de reutilizar, tudo é conferido de novo: selo, chave, isolamento, manifesto, SHA-256 de cada arquivo e estrutura do PSD;
   - uma entrada sem selo (montagem interrompida), corrompida, adulterada ou de outro isolamento é **movida** para `_invalidas\` (nunca apagada) e o slide é montado de novo.
5. **Montagem dos slides que faltam:** cada um é um trabalho normal do adaptador, pelo executor (trava, tempo, verificação, registro).
6. **Recomposição** (trabalho `agilize-studio/recomposicao-photoshop@1`, pelo executor):
   - as camadas de cima de cada slide são **duplicadas** para o PSD panorâmico, deslocadas e renomeadas (`p01-` → `pNN-`, `Slide 01` → `Slide NN`);
   - nada é achatado: texto, forma, máscara, objeto inteligente e filtro inteligente continuam editáveis;
   - os PSDs de slide só são lidos. Um slide aberto pelo usuário é recusado, porque fechar o documento dele seria perder trabalho.
7. **Prévias:**
   - geradas de novo só as das páginas cujo slide ou vizinho mudou;
   - as outras são copiadas da entrega anterior e conferidas por SHA-256.
8. **Registro:** `<nome>-<formato>.incremental.json` (slides reutilizados e reconstruídos, motivo e categorias alteradas, tempos) + `<nome>.entrega.json` (`modo: incremental`, `aprovada_para_publicacao: false`).

**Outras formas de uso:**
- `montar_slides(briefing, formato, cache, paginas=[3])`: um slide ou um subconjunto.
- `reutilizar=False`: remonta tudo (as entradas antigas vão para `_invalidas\`).
- `produzir.produzir`: montagem completa num único documento, sem mudança. É a alternativa e a referência de equivalência.

**Limitações:**
- **Folga de uma página:** um efeito que passe de uma página inteira além da borda não seria visto. Os limites atuais (desfoque ≤ 400 px, páginas ≥ 1080 px) cabem nela.
- **Fontes:** ~~só pelo nome do arquivo~~ → desde a P1.3.8, pelo nome PostScript INTERNO (`fontes.py`); fonte ausente ou ambígua invalida o cache do slide.
- **Versão do Photoshop:** registrada, mas fora da chave. O executor avisa quando a versão não foi testada.
- **Identidade:** entra inteira na chave (conservador).
- **Reordenação:** reutiliza só os slides do meio; o 1º e o último mudam de contexto de tela e são refeitos.

**Reverter a P1.3.7:**
1. Apague `incremental.py`, `dependencias.py` e `cache.py` de `compositor\`.
2. Volte `compilar.py` e `cena.py` ao commit da P1.3.6.
3. Os caches ficam nas pastas escolhidas, fora do Git; não precisam ser apagados.

## P1.3.8 · modos de produção, fontes e reprodutibilidade
**Dois modos explícitos** (`compositor.modos`):

| | `produzir_revisao` (REVISÃO) | `produzir_final` (FINAL) |
|---|---|---|
| Montagem | incremental (reaproveita slides válidos do cache) | completa, num único documento (`produzir.produzir`) |
| Cache | lê e grava | **nunca** lê nem reutiliza PSD intermediário |
| Prioridade | velocidade | reprodutibilidade |
| Identificação | nome com `-revisao`; `natureza: previa_de_revisao_nao_aprovada` | `natureza: producao_final_tecnica` + manifesto `<nome>.producao.json` |
| Antes do Photoshop | validação normal | todas as dependências identificáveis com segurança (fontes, imagens, texturas, identidade); senão recusa |
| Depois | registro incremental | verificações técnicas (hashes, inventário, perfil sRGB, sem achatamento, preferências restauradas, documentos do usuário intactos) + assinaturas binária, estrutural e de pixels do PSD |

Nos dois: `aprovacao_visual: pendente`, `publicacao: bloqueada`, `apta_para_publicacao: false`. Uma conclusão técnica não autoriza publicação. A montagem completa é o modo final OBRIGATÓRIO (P-041).

**Fontes** (`fontes.py`): o Photoshop escolhe a fonte pelo nome PostScript interno (tabela `name`, registro 6), não pelo nome do arquivo. O índice lê a tabela de cada `.ttf/.otf/.ttc/.otc` das pastas de fontes do Windows e dos caminhos registrados no Registro (somente leitura). `resolver(nome)` → `identificada` (um único conteúdo), `nao_localizada` ou `ambigua` (dois arquivos diferentes com o mesmo nome). Exemplo real: `Georgia-Bold` está em `georgiab.ttf` (a P1.3.7 não achava).
- Cache: uma fonte não identificada entra no manifesto em `nao_identificaveis`; `cache.conferir` devolve `dependencia_nao_identificada` e o slide é invalidado (movido para `_invalidas\`) e montado de novo — nunca reutilizado. `VERSAO_CACHE = 2`.
- Modo final: recusa antes do Photoshop (`dependencia_nao_identificada`).

**Reverter a P1.3.8:** `git checkout <commit da P1.3.7> -- sistema testes` e apagar `compositor\fontes.py`, `compositor\modos.py`, `sistema\regressao\psd.py`, `sistema\regressao\celular.py`, `testes\bateria.py`, `testes\psd-protegidos.json` e `testes\producao\`. Os caches da P1.3.8 (versão 2) não conferem com o motor antigo e são remontados, nunca reutilizados.

## P1.3.10 · recursos genéricos de composição
Cinco recursos reutilizáveis por qualquer marca, estilo e receita — nenhum é exclusivo de uma campanha. Projetos anteriores compilam IDÊNTICOS (assinaturas fixadas em teste).

**Numeração automática**
- Estilo: `"numeracao": {"formato": "{pagina:02d} / {total:02d}", "ativa": true}` — o formato só aceita `{pagina}` e `{total}` (zeros opcionais); qualquer outra chave é recusada.
- Receita: o lugar é um componente com `$numeracao` (também `$pagina` e `$total`) num elemento marcado `"numeracao": true`; o estilo define o papel tipográfico.
- Desligar: `briefing.numeracao: false` (carrossel), `paginas[].numeracao: false` (uma página, ex.: capa) ou `estilo.numeracao.ativa: false`.
- Cache: o número entra nas operações; adicionar, remover ou reordenar páginas refaz só os slides cujo número mudou. O slide montado sozinho recebe o número REAL.

**Fundo por página**
- Estilo: `"fundos": {"preto": {"paleta": {...}}, ...}` — fundos NOMEADOS que só trocam paleta/fundo.
- Briefing: `paginas[].fundo: "preto"` — só o nome; o briefing nunca traz cor.
- Hierarquia: identidade (tokens) → campanha → estilo → por formato → por tipo → fundo da página. O contraste de TODOS os papéis é conferido de novo contra o fundo escolhido (`REGRA_DA_MARCA_PROTEGIDA`).

**Corte tipográfico intencional**
- Receita, só em `linhas`: `"corte": {"permitido": true, "motivo": "...", "lados": ["direita"]}`.
- O texto não é reduzido para caber, continua EDITÁVEL e recebe máscara de camada igual à PRÓPRIA página (nunca aparece na vizinha, inclusive na montagem incremental). Fica registrado em `cortes_autorizados` (relatório de compilação).
- Sem a autorização, o mesmo texto volta a ser contido (reduzido até o mínimo da marca ou recusado), e um estouro no documento final é violação de margem.

**Verificação do documento final** (`qualidade.py`)
- Mede o PSD produzido: inventário real (caixas, visibilidade, opacidade, texto/cor/tamanho), máscaras de camada e de grupo, base de máscaras de recorte, imagem composta e, quando a caixa passa da página, os pixels reais da camada.
- Marca: só conta um TEXTO igual à assinatura, visível, inteiro na área útil, que aparece na composta (não coberto) e com contraste ≥ o mínimo da identidade contra o fundo medido em volta; nível pelos limiares DA identidade; regras do conjunto (`todos_os_slides`, % médio/alto) da própria marca.
- Margens: fundo (pode tocar a borda, nunca a vizinha) · decorativo (pode sangrar, nunca na vizinha) · texto e logotipo (dentro da margem segura) · exceções autorizadas registradas.
- Modo final: resultado em `pecas[].qualidade_documento` e `alertas_de_qualidade` do manifesto de produção (não reclassifica a produção técnica). Modo revisão: `<nome>.qualidade.json` ao lado da entrega.
