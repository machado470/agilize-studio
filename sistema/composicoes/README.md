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
