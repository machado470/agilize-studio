# sistema\regressao · testes de regressão visual e funcional (P1.3.1)

Protege a qualidade enquanto o motor de produção evolui: compara uma **referência** com um **candidato**, página por página, e separa **alteração intencional** (declarada) de **regressão** (não declarada).

## Peças
| Arquivo | Papel | Depende de programa? |
|---|---|---|
| `imagens.py` | compara imagens: dimensão, composição, posição (com deslocamento medido), cor (ΔE Lab), transparência; ilhas de blocos alterados; mapa de diferenças | **não** (Pillow) |
| `inventario.py` | compara inventários `agilize-studio/inventario@1`: textos (conteúdo, fonte, tamanho, cor, rastreamento, alinhamento, posição), objetos, grupos | **não** |
| `regressao.py` | executa um caso, classifica (intencional / regressão / informativo), escreve `relatorio.json`, `relatorio.md`, `mapas\*.png` numa pasta **nova** | não |
| `tolerancias.json` | limites com justificativa medida (ver `docs\P1.3.1-CALIBRACAO.md`) | — |
| `..\adaptadores\photoshop\regressao\inventario_psd.jsx` | lê o PSD (sem salvar), gera `inventario.json` e `slide-NN.png` | Photoshop |
| `..\adaptadores\photoshop\regressao\extrair_referencia.ps1` | executa o JSX com SHA-256 do PSD antes/depois, recusa pasta existente, grava `manifesto.json` | Photoshop |

Para o Illustrator (futuro): basta um adaptador que produza o mesmo `inventario.json` + PNGs; o núcleo não muda.

## Uso (na raiz AGILIZE)
```
# 1) extrair uma referência (somente leitura do PSD)
powershell -NoProfile -ExecutionPolicy Bypass -File sistema\adaptadores\photoshop\regressao\extrair_referencia.ps1 -Psd "<arquivo.psd>" -Saida "testes\regressao\referencias\<projeto>\<versao>"
# 2) rodar um caso
py sistema\regressao\regressao.py testes\regressao\casos\<caso>.json
# 3) testes e calibração
py -m unittest testes\regressao\test_regressao.py -v
py testes\regressao\calibrar.py
```
Código de saída de `regressao.py`: 0 sem regressões · 1 com regressões · 2 uso errado.

## Caso (JSON)
`id`, `referencia`, `candidato`, `esperadas` (lista). Cada esperada declara **página**, **origem** (`imagem` com `categorias` + `regiao`, ou `inventario` com `tipo` + `alvo`) e **motivo**. Declare cada alteração com precisão (uma entrada por item, região justa): coringas largos escondem regressões. Esperadas que não aparecem são listadas como aviso.

## Referências atuais (`testes\regressao\referencias\agilize-seguidores-x-clientes\`)
| versão | origem | PSD intacto |
|---|---|---|
| `r4` | `V3_r4_seguidores-x-clientes.psd` — **referência técnica provisória** (aprovação visual pendente) | sim (sha256 0171db0a…) |
| `r4-pre-qa` | `V3_r4_seguidores-x-clientes_pre-qa.psd` | sim (df5b0bda…) |
| `r3` | `V3_r3_seguidores-x-clientes.psd` | sim (70fb63ca…) |
PNG de referência ficam fora do Git (`*.png`); `inventario.json` e `manifesto.json` são versionados. Resultados (`testes\regressao\resultados\`) não são versionados.

## Reverter a P1.3.1
Nada fora destas pastas foi alterado. Para desfazer: remover `sistema\regressao\`, `sistema\adaptadores\photoshop\regressao\`, `testes\regressao\`, `docs\P1.3.1-CALIBRACAO.md` e `.gitattributes`, e voltar o `.gitignore` (bloco "regressão"). Os PSDs originais não são tocados em nenhum momento.

## P1.3.5
- O extrator (`inventario_psd.jsx`) usa o **nome legível** das camadas do adaptador (`"<id técnico> | <nome>"` → `<nome>`) e guarda o id em `id_tecnico`. Assim, páginas, grupos e objetos casam com PSDs feitos de outra forma. Nomes sem esse padrão (R3/R4) não mudam.
- Caso `testes\regressao\casos\r4_x_r4-reconstruida.json`: R4 × R4 reconstruída, com cada diferença declarada. O candidato fica em `testes\regressao\resultados\candidatos\r4-reconstruida\` (regenerável: `montar.py` + `extrair_referencia.ps1`). As tolerâncias não mudaram.

## P1.3.8 · três níveis de igualdade e simulação em celular
`psd.py` (somente leitura, biblioteca padrão + Pillow, **sem Photoshop**):
- `comparar(a, b, largura_pagina)` → nível `binario` | `estrutural_e_pixels` | `pixels` | `estrutural` | `diferente`:
  1. **binário:** SHA-256 do arquivo;
  2. **estrutural:** cabeçalho, perfil, recursos e, por camada, nome, ordem, caixa, registro, máscaras, texto, vetores, efeitos e objetos inteligentes — com os metadados voláteis neutralizados;
  3. **pixels:** a imagem composta salva no PSD (idêntica à página que o Photoshop renderiza), byte a byte, por página, sem tolerância.
- `assinaturas(psd, largura_pagina)` → assinaturas binária, estrutural, de pixels (inteira e por página) e dos pixels de cada camada: duas execuções são comparadas sem guardar o PSD anterior.
- **Lista FECHADA de metadados voláteis** (medida em duas montagens completas da R5): XMP (datas, DocumentID, InstanceID), IPTC, EXIF, resumo de legenda, fatias, horário de criação da camada (`shmd`), ids de camada (`lyid`, 1044, 1069), UUID de instância dos objetos inteligentes (`SoLd`/`PlLd`, o resto do bloco é comparado), `fxrp` com diferença < 1e-6 px e o índice interno de texto (`TextIndex`/`Txt2`, só quando o resto de cada texto é idêntico). Fora disso, toda diferença aparece.
- Comparar pixels pela imagem composta leva ~1 s por PSD da R5; a extração pelo Photoshop leva 40 s ou mais.

`celular.py`: simulação de leitura em celular para AVALIAÇÃO (moldura genérica, sem interface de rede social real; rótulo "revisão visual — não é peça de publicação").

## P1.3.10 · leitura de máscaras e pixels de camada
- `ler()` devolve `mascara_ret` (retângulo e cor padrão da máscara de camada) para cada camada que tem máscara.
- `alfa_visivel_fora(psd, id, ret, largura_doc, altura_doc)`: maior alfa REAL da camada fora de um retângulo e dentro do documento — a caixa de uma camada inclui pixels fora da tela, que o Photoshop guarda mas nunca mostra (caso medido na sombra do slide 2 da R5).
