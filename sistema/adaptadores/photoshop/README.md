# sistema\adaptadores\photoshop · adaptador profissional do Photoshop (P1.3.3)

Transforma um **trabalho declarativo** (JSON) num PSD profissional: textos editáveis, formas vetoriais, gradientes, objetos inteligentes, máscaras, recortes e efeitos em camadas próprias.

- Consome o núcleo compartilhado (`sistema\nucleo`) e não repete nenhuma regra dele.
- Não conhece marca, campanha nem a R4: cores, fontes e medidas chegam pelos tokens da marca ou pelo próprio trabalho.

## Arquitetura
```
trabalho.json ──► Python (OBRIGATÓRIO)                      ──► ES3 no Photoshop (DEFENSIVO + execução)
                  adaptador_photoshop.validar                   executar_trabalho.jsx → PSA.executar
                  · tokens da marca resolvidos (núcleo)         · hash do trabalho = o que o Python validou
                  · contrato trabalho-photoshop.v1              · limites (limites.json + tetos no código)
                  · regras por operação, limites, memória       · lista fechada de operações, campos, ids
                  · tipografia da marca (núcleo)                · fontes instaladas, arquivos, caminhos
                  · caminhos, sobrescrita                       · cria o documento → operações → inventário
                  → <nome>.trabalho.json (resolvido, canônico)   → .parcial.psd/.jpg → fecha → renomeia p/ final
                  ◄── resultado ── manifesto (status, SHA-256)
```

| Camada | Onde | Depende de |
|---|---|---|
| Regras puras (geometria, alinhamento, tipografia, cores, ids, erros, JSON) | `sistema\nucleo` | nada da Adobe |
| Operações do Photoshop | `jsx\ps-*.jsx` (único global: `PSA`) | `NUCLEO` + DOM e Action Manager do PS |
| Validação obrigatória e execução | `python\adaptador_photoshop\` | núcleo Python; PowerShell/COM (sem dependências) |
| Limites operacionais | `limites.json` (arquivo fixo, nunca vindo do trabalho) | lido pelos dois lados |
| Contrato do trabalho | `contratos\trabalho-photoshop.v1.json` | validador compartilhado |

## Operações (lista fechada, neutra de programa)
| Operação | O que faz no Photoshop | Funções do núcleo usadas |
|---|---|---|
| `grupo` | grupo de camadas (pode ter `pai`) | `elementos` (id) |
| `texto` | **camada de texto editável**: ponto (`x`, `y` = linha de base) ou parágrafo (`caixa`); `fonte` PostScript, `tamanho_px`, `cor`, `alinhamento`, `rastreamento`, `entrelinha_px`; `caber` reduz até a largura sem passar do mínimo | `tipografia.ajustar_ao_espaco`, `cores` |
| `forma` | **camada de forma vetorial** (`retangulo`, `retangulo_arredondado` + `raio_px`, `elipse`, `poligono` + `pontos`), com cor sólida ou **gradiente** linear/radial editável | `cores` |
| `imagem` | **objeto inteligente** (Place) em uma `caixa`, `ajuste` `conter` ou `cobrir` (com máscara), sem passar de `ampliacao_max_pct`. Usa o tamanho nativo lido do PS | `geometria.escala_para_caber` |
| `mascara` | máscara de camada (`retangulo`/`elipse`, `suavizar_px`) | — |
| `recorte` | máscara de recorte na camada de baixo | — |
| `efeito` | `sombra` ou `brilho` em **camada própria**, feita da silhueta do alvo: cor, deslocamento, desfoque, opacidade, modo, área de recorte | — |
| `luz` | luz/brilho suave (elipse desfocada) em camada própria | — |
| `transformar` | escala, rotação, mover para (x, y), deslocar | — |
| `alinhar` | alinhar a `documento`, `pagina` ou `zona_segura` (margem da marca) | `alinhamento.alinhar`, `grade` |

- **Ids estáveis:** a camada se chama `<id> | <nome>`, onde o id segue o formato `pNN-papel-NN` do núcleo. O inventário lê os ids de volta.
- **Coordenadas:** são absolutas no documento, ou locais da página quando a operação traz `pagina`. O Python converte.
- **Saídas:** `<nome>.psd`, `<nome>.previa.jpg`, `<nome>.pagina-NN.jpg`, `<nome>.inventario.json` e `<nome>.manifesto.json`.

**Para o futuro adaptador Illustrator:**
- O contrato e a validação Python servem igual.
- Ele precisa implementar as mesmas 10 operações em ES3.
- `efeito` e `luz` são raster no Photoshop; no Illustrator viram efeitos com desfoque ou objetos com opacidade, então essa equivalência ainda precisa ser decidida.
- Nada do adaptador Photoshop é necessário para o Illustrator.

## Segurança (não depende das instruções do Claude: está no código e é testada)
- **Validação obrigatória no Python.** O ES3 só aceita o trabalho **resolvido** (`trabalho-photoshop-resolvido@1`) cujo hash FNV-1a confere com o calculado pelo Python. Trabalho adulterado → `hash_divergente`.
- **Validação defensiva no ES3, antes de criar o documento:**
  - limites;
  - lista fechada de operações e de campos por operação;
  - ids, pais e alvos;
  - fontes instaladas;
  - imagens dentro das raízes de entrada, com extensão e tamanho permitidos;
  - saída dentro das raízes e fora das pastas protegidas;
  - nenhum arquivo de saída existente.
- **Nenhum código vindo de dados.** Não há `eval` nem `Function`. O único `$.evalFile` carrega os arquivos listados nos `ordem.txt` do repositório, a partir do local do próprio script. O texto do trabalho só passa por `NUCLEO.json`. Um texto que parece código vira texto (teste 21).
- **Sobrescrita proibida:**
  - o Python recusa se existir qualquer `<nome>.*`;
  - o ES3 confere de novo;
  - a gravação usa `.parcial` e só renomeia no fim;
  - Python grava com `open(..., "x")`.
- **Documentos do usuário preservados:**
  - o documento da execução recebe a marca `AGILIZE-STUDIO adaptador-photoshop execucao=<id>` e o `documentID` dele é guardado;
  - só esse documento é fechado, e sem salvar;
  - o documento ativo e as preferências voltam ao que eram (réguas, unidades, diálogos, aspas inteligentes).
- **Falha:** o documento da execução é fechado sem salvar e nenhum arquivo final é declarado (`status: falha`, `arquivos_finais` vazio).

## Limites (`limites.json`)
| Limite | Operacional | Real medido no PS 22.5.1 (2026-11-25) |
|---|---|---|
| lado do documento | 1–**20000 px** | cria até 300000; **salva PSD só até 30000** (30001 falha) → teto no código 30000 |
| área | 60 Mpx | — (20 páginas de 1080×1920 = 41,5 Mpx) |
| páginas | 20 | — |
| resolução | 72–600 ppi | aceita 0,5–30001 |
| memória estimada | 1536 MB | máquina com 16 GB; fórmula igual nos dois lados (teste 06) |
| operações | 400 | — |
| texto | 1–1296 px; 2000 caracteres; rastreamento −1000..1000 | aceita acima de 1296 px e 30000 caracteres por script |
| desfoque | 400 px | — (a R4 usa até 260) |
| imagem | 100 MB; png/jpg/jpeg/tif/tiff/psd | — |
| saída | `testes/adaptador_photoshop/resultados`, `projetos` | protegidas: `Documents/Carrosséis`, `CACHURRASCO-ORIGINAL`, `.claude`, `marcas`, `sistema`, `.git` |

Os **tetos absolutos** (`TETO` no Python e em `ps-validar.jsx`, conferidos iguais pelo teste 04) valem mesmo que o `limites.json` seja afrouxado.

## Uso
```
py sistema\adaptadores\photoshop\python\executar_trabalho.py <trabalho.json> --so-validar
py sistema\adaptadores\photoshop\python\executar_trabalho.py <trabalho.json>
py -m unittest testes\adaptador_photoshop\test_adaptador.py -v
```
O exemplo completo está em `testes\adaptador_photoshop\apoio.py`, em `trabalho_demo`: as 10 operações, com a marca fictícia.

## Achados medidos ao implementar
- `$.evalFile` chamado dentro de função não cria os globais, por isso a carga fica no nível de cima.
- O Place reduz a imagem para caber no documento. A escala real é calculada sobre o tamanho nativo, lido em `smartObjectMore.size`.
- Em `PathPointInfo`, `leftDirection` é a alça de **saída**: invertidas, a elipse virou estrela.
- Com "aspas inteligentes" ligado, o PS troca `'` por `’`. A preferência fica desligada durante a execução e é restaurada depois.
- Num documento transparente, o PS cria uma camada vazia. Ela é removida se continuar vazia.

## Limitações
- `efeito` e `luz` são camadas de pixels, separadas e não destrutivas para o alvo, mas não editáveis como estilo de camada. É o padrão da R4 ("efeitos em camadas separadas").
- `mascara` é máscara de camada (raster); a máscara vetorial fica só nas formas.
- `recorte` e `efeito` não valem para grupos.
- O texto não tem estilos mistos na mesma camada (negrito parcial, cores por trecho).
- O texto não pode conter `{palavra}` literal quando o trabalho tem `marca`, porque vira referência de token.
- As prévias são JPEG e reduzidas; servem para conferência técnica e não são exportação final (fora do escopo).
- A memória é uma estimativa conservadora (fórmula simples), não uma medição.
- O adaptador Illustrator **não existe** ainda: a compatibilidade é só de contrato.

## Reverter
Apague:
- `sistema\adaptadores\photoshop\{jsx\, python\, contratos\, limites.json, executar_trabalho.jsx, executar_trabalho.ps1, README.md}`. A subpasta `regressao\`, da P1.3.1, fica.
- `testes\adaptador_photoshop\`.

Desfaça também a linha do `.gitignore` e as linhas da P1.3.3 nos documentos de continuidade. O núcleo, a identidade, a regressão, os PSDs e a skill não foram alterados.

## P1.3.5 · operações novas (só as que a R4 exigiu, todas genéricas)
| Campo / operação | Faz | Por quê |
|---|---|---|
| `forma.tipo = "composta"` + `partes` | várias formas SOMADAS numa única camada vetorial | ícones editáveis numa camada só |
| `forma.contorno_px` | a forma menos ela recuada (subcaminho subtraído) | anéis e bordas vetoriais |
| `luz.forma` (`elipse`, `retangulo`, `retangulo_arredondado`) + `raio_px` | brilho/sombra suave com outras formas | sombras de cartões e faixas escuras |
| `luz.abaixo_de` | coloca a luz logo abaixo de outra camada | sombra de contato sob o objeto |
| `mascara.inverter` | esconde DENTRO da forma | vinheta |
| `imagem.desfoque_px` | desfoque gaussiano como FILTRO INTELIGENTE | ecos desfocados, reversíveis |
| `encostar` (`alvo`, `em`, `espaco_px`) | põe o alvo depois da borda direita medida de outro elemento (textos: pela origem tipográfica) | palavra em destaque na mesma linha; ponto da assinatura |
| `risco` (`alvo`, `cor`, `espessura_px`, `folga_px`) | tachado medido sobre o texto, em camada de forma própria | ênfase "negado" |
| `alinhar.referencia = "retangulo"` + `referencia_retangulo` | alinha a um retângulo qualquer | centralizar componentes num ponto |
| memória estimada | por ÁREA ocupada (mesma fórmula no Python e no ES3) | a fórmula antiga recusava um carrossel real |

O inventário passou a informar `filtros_inteligentes` dos objetos inteligentes.

**Reverter só a P1.3.5 no adaptador:** `git checkout 86806c0 -- sistema/adaptadores/photoshop testes/adaptador_photoshop`.

## P1.3.6 — controle pelo executor
- **Ponte:** `executar_trabalho.ps1` aceita `-Controle <pasta>`, que vira o 3º argumento do ES3. É a pasta do executor em `<raiz>\.execucoes\<id>`; o ES3 recusa qualquer outra (`controle_invalido`).
- **ES3:** com essa pasta, a cada etapa e operação ele
  - grava `pulso.txt`;
  - para se existir `cancelar`, fechando só o documento dele;
  - registra `tempos_ms` por operação e `duracao_ms`.
- **Falha simulada:** só em teste, `simular_falha.txt` (prefixo de etapa) força uma falha.
- Sem a pasta de controle, nada muda em relação à P1.3.5.
- **Python:** `executar.py` foi separado em `gravar_trabalho`, `comando`, `interpretar` e `classificar`, que o executor usa. `executar()` continua sendo a chamada direta, sem trava; a produção passa por `sistema\executar\`.

**Reverter só a P1.3.6 no adaptador:** `git checkout 85e5913 -- sistema/adaptadores/photoshop`.

## P1.3.7 · recomposição e prévias por página
- **Novo trabalho `agilize-studio/recomposicao-photoshop@1`** (contrato `contratos\recomposicao-photoshop.v1.json`; Python em `adaptador_photoshop\recompor.py`; ES3 em `jsx\ps-recompor.jsx`).
  - Monta o PSD panorâmico a partir de PSDs de slide já montados.
  - Para cada slide, o Python confere o caminho (raízes de entrada), o SHA-256, a altura e o deslocamento que leva a página ao lugar dela.
  - Para cada slide, o ES3:
    1. recusa o slide se o usuário estiver com o PSD aberto;
    2. abre o PSD (só leitura);
    3. duplica as camadas de cima para o panorama e fecha o PSD sem salvar;
    4. desloca e renomeia o prefixo do id.
  - Nada é achatado.
  - Inventário, PSD, prévias e finalização são os mesmos de um trabalho normal; os dois tipos passam pelo `executar()`.
- **`previa.paginas`** (trabalho e recomposição): gera só as prévias das páginas listadas. Sem o campo, gera todas, como antes.
- **Tempos por tipo de etapa** (`etapas_ms`: operacao, recompor, inventario, psd, previas, fechar, finalizar): registrados só nas execuções do executor.
- **Chamada direta** (`executar.executar` / `chamar_photoshop` sem pasta de controle): passa pela **trava do executor** (`executor.exclusao`). O mesmo vale para os scripts de apoio dos testes e o extrator da regressão nos testes.
- **Reverter:**
  1. Apague `ps-recompor.jsx` (e a linha dele no `ordem.txt`), `recompor.py` e o contrato da recomposição.
  2. Rode `git checkout <commit da P1.3.6> -- sistema/adaptadores/photoshop testes/adaptador_photoshop`.

## P1.3.8 · endurecimento do ambiente
O que vinha do Photoshop do usuário agora é fixado pelo adaptador, com os MESMOS valores que a R5 já usava (a saída não mudou: a R5 refeita é igual à original em estrutura e pixels):
- documento criado com perfil `sRGB IEC61966-2.1`, 8 bits e pixel quadrado (antes: o perfil de trabalho das configurações de cor);
- suavização de texto `Nítida` (`AntiAlias.CRISP`) explícita (antes: o padrão do programa);
- interpolação `bicúbica automática` durante a execução, restaurada no fim e conferida em `preferencias_restauradas`;
- o resultado registra o ambiente (`ambiente`: configuração de cor, interpolação, perfil, bits, suavização).
