# Improviso custa caro · relatório da candidata (P1.3.9)

**Estado:** CANDIDATA — aguarda a avaliação visual e técnica do dono. Publicação bloqueada. Nenhuma peça exportada.

## Peças (fora do Git, em `psd\`)
| | Pasta | Tempo |
|---|---|---|
| Revisão 1 (incremental a frio: 5 slides + recomposição) | `psd\20261127-202344-revisao\` | 392,7 s |
| Revisão 2 (ajustes nos slides 4 e 5; 1–3 reaproveitados) | `psd\20261127-203116-revisao\` | 193,5 s |
| **Final (candidata)** — montagem completa, sem cache | `psd\20261127-203452-final\` | 200,6 s |

Pacote de avaliação: `psd\20261127-203452-final\pacote\` — 5 prévias + panorâmica (`previas\`), celular (`celular\`), `qualidade.json`, `legenda.txt` (legenda + hashtags), `resumo.json`.
PSD editável: `improviso-custa-caro-feed-retrato.psd` (SHA-256 `6fbc14d9…`, 40 MB, 135 camadas: 46 grupos, 46 textos, 38 formas, 5 objetos inteligentes de grão).

## Direção de arte por slide
1. **Capa (papel):** cabeçalho de revista (AGILIZE + chapéu + fio); IMPRO- / VISO em Space Grotesk Light 226 px; CUSTA CARO. em Bold; a **linha do improviso** (zigue-zague laranja irregular); apoio em duas linhas.
2. **Pergunta (preto):** chapéu "toda semana, a mesma pergunta"; O QUE EU / POSTO / HOJE? em três pesos, HOJE? em laranja; **faixa da semana** com um ponto laranja por dia (a pergunta se repete — sem estatística).
3. **Sintomas (papel):** índice editorial 01/02/03 com numerais Light, fios pretos e marcadores laranja; muito espaço negativo à direita.
4. **Citação (papel):** abre-aspas; PROCESSO / TRANSFORMA / PRESENÇA em Bold e *em venda.* em Light; a **linha do método** (reta com seta, resposta ao zigue-zague); "É assim que trabalhamos na" + AGILIZE grande.
5. **Troca (preto):** TROQUE O / ~~IMPROVISO~~ (riscado em laranja) / POR / MÉTODO. (laranja); botão "FALE COM A AGILIZE" com a reta do método; AGILIZE grande e @_grupoagilize.

O "3h" do conceito foi **retirado** (seria uma estatística sem comprovação); o slide 2 passou a mostrar a repetição semanal da pergunta.

## Qualidade (medida em `qualidade.json`)
- Tamanhos: manchete ≥ 108 px (mín. 90) · destaque ≥ 150 px (mín. 140) · apoio ≥ 34 px · rótulo ≥ 22 px · assinatura ≥ 64 px.
- Nenhum texto fora da margem segura de 96 px.
- Contraste mínimo **5,6:1** (palavra riscada a 75 % sobre preto); laranja como texto só sobre preto (6,9:1); laranja sobre papel só em formas.
- Marca com destaque médio ou alto em **5/5** slides.
- Modo final: hashes, inventário, perfil sRGB, sem achatamento, preferências restauradas e documentos do usuário intactos — tudo OK.
- Final × revisão: slides 1, 3, 4 e 5 idênticos pixel a pixel; slide 2 difere em 11 pixels (máx. 1 nível) — o resíduo de coordenada da P-041.

## Reaproveitamento da infraestrutura
- Nenhum arquivo de código mudou em `sistema\` (núcleo, compositor, adaptador, executor, regressão): `git diff -- sistema` vazio; só entrou o estilo (dados) `sistema\estilos\agilize-editorial-papel\estilo.json`.
- Tudo é dado: campanha na camada de campanha do `marca.json`, estilo, 5 receitas de projeto e o briefing.
- 10 execuções pelo executor (trava, verificação, registro), todas `concluido_tecnicamente`.
- Modo revisão (incremental + cache) nos ajustes; modo final (completa) na candidata; pacote com o comparador de três níveis e a simulação em celular comuns.

## Limitações encontradas
- Componentes de texto aceitam só conteúdo do briefing (ou glifos até 3 caracteres): não dá para pôr fólio "01/05" sem mudar o motor — ficou fora.
- Um elemento de texto do briefing ocupa linhas fixas da cena; mudar o número de linhas exige mudar a receita.
- A sangria de palavra para fora da página não é possível (o texto é sempre contido na margem e a página vizinha é outra prancheta).
- Fundo por TIPO de página: dois slides do mesmo tipo não podem ter fundos diferentes.
- O motor não confere presença da marca nem margens no inventário final; isso foi medido no pacote (`pacote.py`).
