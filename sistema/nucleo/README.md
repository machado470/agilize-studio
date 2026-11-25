# sistema\nucleo · núcleo compartilhado do motor (P1.3.2)

São funções puras, **sem nenhuma API da Adobe**. Existem duas implementações com o mesmo contrato:
- `python\nucleo\`: usada pela orquestração, pelo QA e pela validação antes de chamar o programa.
- `jsx\`: ES3 puro, carregado pelos adaptadores do Photoshop e, no futuro, do Illustrator.

As duas são provadas iguais pelos **mesmos vetores** (`testes\nucleo\vetores\*.json`).

## Camadas (o que fica onde)
| Camada | Onde | Exemplo |
|---|---|---|
| **Funções puras compartilháveis** | `python\nucleo\*.py` ⇄ `jsx\*.jsx` | geometria, grade, cores, tipografia, JSON canônico |
| **Contratos e configurações** | `contratos\*.json` (subconjunto de JSON Schema) | `formato-producao.v1.json` |
| **Regras da marca** | `marcas\<marca>\identidade\gerados\tokens.json` (gerado pela P1.2, camadas `oficial`/`padrao`) | margem segura, mínimos tipográficos, formatos |
| **Escolhas criativas de campanha** | mesmos tokens, camada `campanha` (`camp-<id>-*`) | cores e fonte do cobre V3 |
| **Operações de cada programa** | `sistema\adaptadores\<programa>\` (**não faz parte do núcleo**; P1.3.3) | criar camada, medir texto, aplicar cor |

O núcleo **não contém nenhum valor de marca nem da R4**: não há cor, fonte, 1080×1350, 96 px nem mínimo de 90 px no código. Tudo vem dos tokens ou do chamador, e o teste 12 confere isso.

## Módulos e funções (mesmos nomes nas duas linguagens)
| Módulo | Funções |
|---|---|
| `erros` | `NucleoErro(codigo, mensagem, contexto)` · `erro` · `normalizar(e)` · `capturar(fn, args)` · `codigos()`. São 20 códigos estáveis; um código fora do catálogo vira `CODIGO_DESCONHECIDO` |
| `validacao` | `numero(v, nome, min, max)` · `inteiro` · `texto(v, nome, nao_vazio)` · `booleano` · `um_de(v, nome, opcoes)` · `objeto(v, nome, obrigatorios)` · `lista(v, nome, min_itens)` |
| `json` (Python: `jsonc`) | `serializar(v)`, que produz a forma **canônica** (chaves em ordem, ASCII, números no formato do JavaScript) · `analisar(texto)`, que segue JSON estrito, aceita BOM e tem faixa numérica fixa · `numero_texto(x)` |
| `cores` | `normalizar_hex` · `hex_para_rgb` · `rgb_para_hex` · `luminancia` · `contraste` · `atende_contraste(frente, fundo, minimo)` · `misturar(a, b, t)` |
| `geometria` | `arredondar(x, casas)` (meio para longe do zero) · `converter(valor, de, para, ppi)` (px, pt, mm, cm, in) · `retangulo` · `validar_retangulo` · `de_limites` · `limites` · `centro` · `deslocar` · `uniao` · `intersecao` · `contem` · `escala_para_caber(l, a, max_l, max_a, ampliacao_max_pct)` |
| `grade` | `margens` · `pagina(n, l, a)` · `area_util(pagina, margens)` (= zona segura) · `colunas(area, n, medianiz)` · `vao(colunas, inicio, qtd)` · `verificar_dentro(r, zona)` → excessos por lado · `paginas_tocadas(r, largura_pagina)` · `montar_formato(config, resolvedor)` |
| `alinhamento` | `alinhar(r, ref, horizontal, vertical)` · `distribuir(rets, eixo, inicio, fim, "espaco"\|"centros")` · `empilhar(alturas, topo, espacamento)` |
| `tipografia` | `regras_de_tokens(resolvedor)` · `verificar_tamanho(regras, papel, px)` e `verificar_linhas` (devolvem **achados** para o QA) · `ajustar_ao_espaco(tam, medida, disponivel, minimo, passo)` (nunca amplia e lança `TEXTO_NAO_CABE` abaixo do mínimo) · `rastreamento_px` · `entrelinha_px` |
| `tokens` | `criar_resolvedor(tokens_json, {campanha, permitir_provisorio})` → `valor` · `detalhe` (camada e origem) · `existe` · `nomes` · `resolver_referencias(obj)` (`"{token}"`) · `marca` · `campanha` |
| `elementos` | `slug` · `id_elemento(pagina, papel, indice)` → `pNN-papel-NN` · `ler_id` · `criar_registro()` → `registrar` (recusa duplicado) · `obter` · `listar` (ordem determinística) · `por_pagina` · `quantidade` |
| `log` | `hash_curto` (FNV-1a 32) · `id_execucao(carimbo, entrada)` · `criar_log(id, relogio)` → `registrar` · `registrar_erro` · `entradas` · `contagem` · `jsonl()` |
| `config` | Python: `ler_json` · `contrato` · `validar` · `carregar(caminho, contrato)` · `analisar`. ES3: só `analisar(texto, esquema_id)` |

**Regras do resolvedor de tokens:**
- Cada resolvedor serve **uma marca** e no máximo **uma campanha**. Ele copia os dados ao ser criado, então ninguém altera a marca por fora.
- Token de campanha só aparece com a campanha escolhida. Pedir `camp-*` ou `prov-*` direto é recusado.
- Token provisório só aparece com `permitir_provisorio`.
- Uma campanha que tenta substituir uma regra da marca (camada `padrao`) é recusada com `REGRA_DA_MARCA_PROTEGIDA`.

## Reuso (sem duplicar)
- O núcleo **lê o `tokens.json` gerado** pela P1.2 e não relê o `marca.json`. O gerador continua sendo a única fonte.
- No Python, `cores.luminancia` e `cores.contraste` **chamam** `identidade.luminancia` e `identidade.contraste`. O teste 30 confere todos os pares de cores da marca.
- `config.validar` **reutiliza** o validador de esquema da identidade (`identidade._checar`).
- A regressão (P1.3.1) não foi tocada.

## Compatibilidade
| Ambiente | Situação | Evidência |
|---|---|---|
| Python 3.13 | **comprovada** | `testes\nucleo\test_nucleo.py` |
| JScript 5.8 (Windows Script Host, ES3 puro, **sem nenhum programa Adobe**) | **comprovada**, a cada execução dos testes | testes 17–20: vetores, saída idêntica ao Python byte a byte, dois processos iguais e só o global `NUCLEO` |
| ExtendScript 4.5.11 · Photoshop 22.5.1 | **comprovada** | `testes\nucleo\executar_es3_photoshop.ps1` grava `resultados\photoshop_*`. Os testes 21–23 só aceitam a evidência se o SHA-256 de cada arquivo usado for igual ao atual; senão o teste é pulado com aviso |
| ExtendScript · Illustrator 2026 | **presumida** | mesmo motor de script, mas nada foi executado (o Illustrator não pode ser aberto nesta etapa) |

**Diferenças medidas no ExtendScript do Photoshop 22.5, e o que o núcleo faz:**
- `String(numero)` só gera 15 dígitos, `toPrecision` erra negativos (`(-1.44).toPrecision(3)` dá `"-1"`) e ler um número com 16–17 dígitos de texto pode devolver o double vizinho.
  - Para gerar o texto, o núcleo usa um algoritmo próprio (Steele-White/Burger-Dybvig, todo em inteiros exatos).
  - Para ler, usa o caminho rápido exato de Clinger (até 15 dígitos e expoente de −22 a 22) ou uma correção exata até o double mais próximo.
  - Resultado: a saída canônica é **idêntica byte a byte** à do Python nos 563 vetores (543 da P1.3.2 + 20 da P1.3.2a), incluindo 327 números montados bit a bit.
- Números perto de 1e-308 viram 0 no ExtendScript. A faixa aceita nas duas linguagens passou a ser **0 ou 1e-300 ≤ |x| ≤ 1e300**, com o erro `JSON_INVALIDO` fora dela.

**Regras ES3 conferidas pelo `verificar_es3.py`:**
- arquivo em ASCII puro, com acentos em `\uXXXX`;
- nada de ES5/ES6;
- nenhuma vírgula antes de `]` ou `}`;
- nenhuma palavra reservada usada como propriedade;
- nenhuma API de host (`app`, `$`, `File`, `executeAction`, `WScript` e outras);
- nenhum `Math.random` ou `Date`;
- o único código de topo permitido é o que cria `NUCLEO`.

## Uso
Python:
```python
import sys; sys.path.insert(0, r"C:\Users\william machado\AGILIZE\sistema\nucleo\python")
from nucleo import config, tokens, grade, tipografia, cores
cfg = config.carregar(r"...\meu-formato.json", "formato-producao.v1")          # valida antes de tudo
res = tokens.criar_resolvedor(config.ler_json(r"...\marcas\agilize\identidade\gerados\tokens.json"),
                              {"campanha": "v3-campanha-cobre"})
fmt = grade.montar_formato(cfg, res)            # páginas, zona segura e colunas a partir dos tokens da marca
regras = tipografia.regras_de_tokens(res)
tipografia.verificar_tamanho(regras, "manchete", 88.993)   # → [{"nivel": "erro", "codigo": "ABAIXO_DO_MINIMO", ...}]
cores.atende_contraste("#FFFFFF", res.valor("cor-base"), res.valor("contraste-apoio-min"))
```
ES3 (num adaptador; a leitura de arquivo é do adaptador, não do núcleo):
```javascript
// carregar cada arquivo listado em sistema/nucleo/jsx/ordem.txt com $.evalFile, nessa ordem
var res = NUCLEO.tokens.criar_resolvedor(NUCLEO.json.analisar(textoDoTokensJson), { "campanha": "v3-campanha-cobre" });
var tam = NUCLEO.tipografia.ajustar_ao_espaco(120, larguraMedida, 888, res.valor("tipo-manchete-min"), 1);
var r = NUCLEO.erros.capturar(funcaoQuePodeFalhar, [a, b]);     // {ok, valor} ou {ok: false, erro: {codigo, ...}}
```

## Testes
```
py -m unittest testes\nucleo\test_nucleo.py -v                   # Python + JScript + evidência do Photoshop
py testes\nucleo\vetores_py.py                                     # só os vetores no Python
py sistema\nucleo\verificar_es3.py                                 # checagem estática ES3
powershell -NoProfile -ExecutionPolicy Bypass -File testes\nucleo\executar_es3_photoshop.ps1   # executa no Photoshop (não abre documentos)
```

## P1.3.2a · consolidação (o que mudou)
- **Contratos:**
  - o validador reutilizado ganhou `maximum`, limites exclusivos, `minLength`/`maxLength`, `minItems`/`maxItems` e `additionalProperties: false` (campos desconhecidos recusados; chaves `_...` são anotações livres);
  - um contrato com qualquer palavra fora do subconjunto é **recusado** (`CONFIG_INVALIDA`, `motivo: contrato_nao_suportado`), em vez de ter a regra ignorada;
  - `formato-producao.v1` agora tem máximos (`paginas` ≤ 20, `colunas` ≤ 24, `medianiz_px` ≤ 1000, ids ≤ 64 caracteres) e recusa campos desconhecidos.
- **Campanhas:** o resolvedor recusa a campanha ambígua (`CONFIG_INVALIDA`, `motivo: campanha_ambigua`) em vez de misturar tokens. O gerador já não deixa criar ids em que um é prefixo do outro.
- **JSON:** os dois leitores recusam **chave repetida** e `__proto__`. No Python, inteiros acima de 2^53 saem como no ES3 (`1e+22`, e não `10000000000000000000000`).
- **Marca fictícia** (`testes\identidade\fixtures\marca-ficticia`): usada pelo núcleo sem nenhuma adaptação. Tem outro formato (1200×1200 e 1600×900), outra margem (64), outros mínimos e campanhas com nomes parecidos.
- **Contrato de segurança:** o que é obrigatório no Python antes da execução Adobe, e como recusar, está em [CONTRATO-DE-SEGURANCA.md](CONTRATO-DE-SEGURANCA.md).
- **Vetores:** 563 (os 543 da P1.3.2 intactos, conferidos por SHA-256, mais 20 novos em `06-p132a-consolidacao.json`). Saída idêntica byte a byte no Python, no JScript 5.8 e no Photoshop 22.5.1.

**Desempenho medido no JScript 5.8** (motor ES3 de referência; o ExtendScript do Photoshop rodou os 563 vetores × 2 em 43 s):

| Operação | Tempo por operação |
|---|---|
| `json.analisar` do `tokens.json` da AGILIZE (6,7 mil caracteres) | 14,6 ms |
| `criar_resolvedor` | 2,1 ms |
| `montar_formato` com 20 páginas × 4 colunas | 2,9 ms |
| `distribuir` 15 retângulos | 0,75 ms |
| `verificar_dentro` | 0,06 ms |
| `serializar` a geometria de 20 páginas | 11,6 ms |
| `numero_texto` de um inteiro | 0,002 ms |
| `numero_texto` de 12.5 | 0,42 ms |
| `numero_texto` de 346.6666666666667 | 1,35 ms |
| `numero_texto` de 1,7e-300 (extremo) | 59 ms |

Não há gargalo nas operações gráficas comuns. A formatação exata de números decimais custa 0,4 a 1,4 ms cada. Um caminho rápido para decimais curtos foi **avaliado e não implementado**: dependeria do `String()` do ExtendScript, que já se mostrou não confiável, e o ganho não se justifica hoje.

## Limitações
- **Validação completa de configuração só no Python.** No ES3, `config.analisar` confere apenas o JSON e o esquema/versão. O `montar_formato` confere tipos, mas aceita campos desconhecidos e páginas acima do contrato. Por isso o executor (P1.3.6) **deve** seguir o [CONTRATO-DE-SEGURANCA.md](CONTRATO-DE-SEGURANCA.md).
- **Subconjunto do validador:**
  - não há `oneOf`/`anyOf`/`allOf`, `const`, `multipleOf`, `uniqueItems`, `null` nem tipo múltiplo, mas um contrato que os use é recusado, nunca ignorado;
  - `integer` exige inteiro literal (`2.0` é recusado, ao contrário do JSON Schema), o que é coerente com o Python validar o texto original.
- **Desempenho no ExtendScript.** A formatação exata é lenta para expoentes extremos (cerca de 59 ms por número no JScript). Inteiros usam o caminho rápido.
- **Campanha ambígua num `tokens.json` feito à mão.** O resolvedor detecta o caso comum (`promo` contra `promo-natal`). O caso patológico em que o id de outra campanha começa por `<id>-cor-` ou `<id>-fonte-` só é barrado pelo gerador e pela conferência dos derivados (`comparar_gerados`).
- **Hash curto.** FNV-1a de 32 bits identifica, mas não protege. A integridade de arquivo continua sendo SHA-256.
- **Ordem das chaves.** O JSON canônico ordena por unidade de código UTF-16 (ES3) e por ponto de código (Python). Isso só diverge em chaves com caracteres fora do plano básico.
- **Aninhamento extremo** (milhares de níveis) falha de forma diferente nos dois lados, por estouro de recursão.

## Reverter a P1.3.2
Remova `sistema\nucleo\python\`, os arquivos de `sistema\nucleo\jsx\` (a pasta já existia vazia), `sistema\nucleo\contratos\`, `sistema\nucleo\verificar_es3.py`, `sistema\nucleo\README.md` e `testes\nucleo\`. Depois desfaça as linhas da P1.3.2 nos documentos de continuidade e no `.gitignore`. A identidade, a regressão, os PSDs e a skill não foram alterados.

## Reverter só a P1.3.2a (voltar ao estado entregue na P1.3.2)
Nada foi commitado. O estado anterior dos arquivos tocados está em `C:\Users\william machado\Backups\AGILIZE\AGILIZE_pre-P1.3.2a_2026-11-25.tar` (110 entradas, SHA-256 no `.tar.sha256`). O arquivo cobre `sistema\identidade`, `sistema\nucleo`, `testes\nucleo`, `marcas\_modelo-de-marca`, `.gitignore` e os documentos de continuidade.
1. Extraia o `.tar` sobre a raiz da AGILIZE: `tar -xf <arquivo.tar> -C <raiz>`.
2. Remova o que a P1.3.2a criou:
   - `testes\identidade\fixtures\`;
   - `sistema\nucleo\CONTRATO-DE-SEGURANCA.md`;
   - `testes\nucleo\vetores\06-p132a-consolidacao.json`;
   - `testes\nucleo\fixtures\tokens-campanhas-prefixo.json`.
3. Restaure `testes\identidade\test_identidade.py` com `git checkout -- testes/identidade/test_identidade.py`. Ele está no commit `60aad0a`.

Os derivados da AGILIZE não precisam de reversão, porque não mudaram.
