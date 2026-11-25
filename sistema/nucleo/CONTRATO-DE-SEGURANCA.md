# Contrato de segurança do núcleo (P1.3.2a)

O núcleo ES3 roda dentro do Photoshop e, no futuro, do Illustrator. Ali uma configuração errada pode criar um documento enorme, aplicar uma regra de marca errada ou deixar um arquivo pela metade.

Por isso, **toda configuração é validada no Python, antes de qualquer chamada a um programa Adobe**. O lado ES3 só confere o mínimo e recalcula para comparar.

Este documento define o que o futuro executor (P1.3.6) **deve** fazer. **O executor não foi implementado nesta etapa.**

## 1. Validações obrigatórias no Python (nesta ordem; qualquer falha aborta)
| # | Validação | Função | Recusa com |
|---|---|---|---|
| 1 | A identidade da marca é válida e os derivados estão em dia com o `marca.json` | `sistema\identidade\validar.py marcas\<marca>` (esquema, semântica e `comparar_gerados`) | saída 1 |
| 2 | Leitura estrita do JSON: UTF-8, sem `NaN`/`Infinity`, sem chave repetida, sem `__proto__`, números na faixa 0 ou 1e-300..1e300 | `nucleo.config.ler_json` | `ARQUIVO_AUSENTE`, `JSON_INVALIDO` (com linha e coluna) |
| 3 | Esquema e versão iguais ao `$id` do contrato | `nucleo.config.carregar(caminho, "formato-producao.v1")` | `ESQUEMA_INCOMPATIVEL` |
| 4 | O contrato só usa regras que o validador aplica | dentro de `config.validar` (`identidade.palavras_nao_suportadas`) | `CONFIG_INVALIDA` (`motivo: contrato_nao_suportado`) |
| 5 | Validação completa do contrato: tipos, obrigatórios, mínimos e **máximos**, tamanhos, **campos desconhecidos** | `config.validar` | `CONFIG_INVALIDA` (lista `erros`) |
| 6 | Resolvedor de **uma** marca e no máximo **uma** campanha; a campanha não pode substituir regra da marca nem ser ambígua | `nucleo.tokens.criar_resolvedor` | `CAMPANHA_INEXISTENTE`, `REGRA_DA_MARCA_PROTEGIDA`, `CONFIG_INVALIDA` (`motivo: campanha_ambigua`) |
| 7 | Geometria calculada no Python: formato da marca, zona segura e colunas | `nucleo.grade.montar_formato` | `TOKEN_INEXISTENTE`, `GEOMETRIA_INVALIDA`, `FORA_DO_LIMITE` |
| 8 | Limites do programa de destino, que o contrato não conhece. **Ainda não fixados no código.** No Photoshop, o limite documentado pela Adobe é de 300.000 px por lado; ele não foi medido aqui. O limite do Illustrator não foi verificado e fica presumido | adaptador (P1.3.3) | `FORA_DO_LIMITE` |
| 9 | Tipografia e contraste (achados de QA, não bloqueiam por si) | `nucleo.tipografia.verificar_*`, `nucleo.cores.atende_contraste` | achados `nivel: erro` bloqueiam a exportação |

## 2. Como o executor deve recusar uma configuração inválida
- **Recusar antes de abrir o programa.** Qualquer `NucleoErro` nos passos 1 a 8 encerra a execução **sem** chamar o Photoshop ou o Illustrator. Nada fica pela metade porque nada foi criado.
- **Não corrigir sozinho.** Um valor fora do limite não é "ajustado" para caber: o erro vai para o dono com o código, o campo e o valor (`contexto`). A única exceção é `ajustar_ao_espaco`, que reduz o tamanho do texto dentro da faixa da marca e falha com `TEXTO_NAO_CABE` abaixo do mínimo.
- **Registrar.** `log.criar_log(id_execucao, relogio)` → `registrar_erro(etapa, erro)` grava o código estável (o catálogo de 20 códigos não muda sem decisão), a mensagem e o contexto. Nunca grava credenciais.
- **Código de saída diferente de zero** e nenhum arquivo de saída novo além do log.
- **Montar um pacote só com dados já validados.** O que vai ao ES3 é o JSON **canônico** (`jsonc.serializar`) da configuração validada, da geometria calculada no passo 7 e do id da marca e da campanha. O pacote leva também o SHA-256 do texto. O ES3 nunca recebe o `marca.json` nem uma configuração crua.

## 3. Conferências obrigatórias no lado ES3 (defesa em profundidade)
O ES3 **não** repete a validação do contrato, por decisão D-038. Mesmo assim ele deve conferir:
1. `NUCLEO.config.analisar(texto, esquema_id)`: JSON estrito, com as mesmas recusas do Python (chave repetida, `__proto__`, faixa numérica) e a versão do esquema.
2. Recalcular `NUCLEO.grade.montar_formato` com o `tokens.json` e comparar o resultado canônico, **byte a byte**, com a geometria que o Python mandou. Se diferir, abortar **antes** de criar o documento. Isso é possível porque os dois motores dão saída idêntica em todos os 563 vetores.
3. Envolver cada passo em `NUCLEO.erros.capturar(fn, args)`. Erro do host (por exemplo, uma fonte ausente) vira `ERRO_EXTERNO` com o tipo e é devolvido ao Python como JSON, sem lançar uma exceção solta no Photoshop.

## 4. Onde o ES3 poderia receber dados inconsistentes (investigado)
| Situação | O que acontece no núcleo | Proteção |
|---|---|---|
| Configuração **não validada** chega ao ES3 | `montar_formato` confere tipos (`paginas` inteiro ≥ 1, `grade` com colunas e medianiz), mas **aceita** campos desconhecidos, esquema errado e quantidade de páginas acima do contrato (5.000 páginas = documento de 6.000.000 px) | Validação no Python (passos 3 a 5) e pacote só com dados validados (seção 2). A checagem de esquema não entrou no `montar_formato` porque mudaria vetores aprovados da P1.3.2 |
| `tokens.json` editado à mão ou desatualizado | O resolvedor confere a estrutura e as camadas, mas não o valor de cada token. Um texto no lugar de um número vira `TIPO_INVALIDO` na grade | Passo 1 (`comparar_gerados`: derivado diferente do gerado = erro) |
| Campanhas `promo` e `promo-natal` num `tokens.json` antigo ou feito à mão | Pedir `promo` dá `CONFIG_INVALIDA` (`campanha_ambigua`); `promo-natal` resolve normalmente | O gerador recusa esse par de ids; o resolvedor recusa a ambiguidade que consegue detectar |
| Chave repetida no JSON | Antes da P1.3.2a, os dois leitores ficavam com o último valor, em silêncio. Agora recusam com `JSON_INVALIDO` | vetores `p132a-json-*` |
| Chave `__proto__` | Em motores que a tratam como protótipo, ela trocaria o protótipo do objeto. Agora é recusada nos dois leitores | vetor `p132a-json-03` |
| `2.0` contra `2` | O JSON canônico do ES3 não distingue os dois. O Python recusa `2.0` onde o contrato exige inteiro | a validação roda no Python, sobre o texto original |
| Inteiro acima de 2^53 criado no Python | Antes saía por extenso e divergia do ES3. Agora sai como o double, igual ao ES3 (teste 41) | `jsonc.numero_texto` |
| Número fora de 1e-300..1e300 | `analisar` recusa nos dois lados. `serializar` ainda escreve, porque a formatação é exata; a ida e volta é que falha | faixa documentada; o pacote é sempre analisado de novo no ES3 |
| Aninhamento muito profundo (milhares de níveis) | Os dois lados falham de forma diferente (`ERRO_EXTERNO` por recursão) | risco residual; configurações reais têm menos de 5 níveis |
| Texto com caractere fora do plano básico como **chave** | A ordem canônica pode diferir entre ES3 (UTF-16) e Python (ponto de código) | risco residual documentado; ids e chaves do studio são ASCII |

## 5. O que este contrato **não** cobre
- Validação de **conteúdo** criativo (copy, imagens, licenças), que fica com o QA e o dono.
- Integridade contra adulteração intencional. O SHA-256 detecta mudança, mas não autentica quem mudou; o ambiente é local e de um único usuário.
- Limites do Illustrator, que ficam **presumidos** até o programa ser liberado e medido.
