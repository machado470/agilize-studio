# sistema\identidade · fonte única da identidade visual (P1.2)

O núcleo não conhece nomes de marca: tudo vem de `marcas\<marca>\identidade\marca.json`, validado contra `esquema-marca.v1.json`.

| Arquivo | Função |
|---|---|
| `esquema-marca.v1.json` | contrato de qualquer marca (campos obrigatórios, formatos, camadas) |
| `identidade.py` | núcleo: esquema, semântica (referências, faixas, contraste, fontes), tokens, geradores, `.ase` |
| `gerar.py` | grava os derivados em `identidade\gerados\` (só se o `marca.json` for válido); `--conferir` só compara |
| `validar.py` | esquema + semântica + derivados em dia (avisos não reprovam) |

## Camadas do marca.json
- **oficial** — identidade permanente (só muda com aprovação do dono).
- **padroes** — regras de produção aprovadas, valem para todas as campanhas.
- **campanhas.<id>** — escolhas criativas de uma campanha; **não** obrigatórias para as próximas.
- **provisorio** — em uso até decisão/arquivo oficial (ex.: wordmark no lugar do logo).
- **pendente_aprovacao** — decisões do dono ainda abertas (PA-NN).

## Derivados (nunca editar à mão; cabeçalho com sha256 da fonte)
`marca.jsx` (ExtendScript: `MARCA_ESTUDIO`, `TOKENS`, `MARCA` compatível com a skill carrossel-photoshop) · `base.css` (variáveis `--<marca>-*` + aliases do base.css legado) · `tokens.json` · `cores.ase` (amostras para Photoshop e Illustrator) · `tabela-de-tokens.md` (com contraste calculado).

## Uso (na raiz AGILIZE)
```
py sistema\identidade\validar.py marcas\agilize
py sistema\identidade\gerar.py marcas\agilize
py sistema\identidade\gerar.py marcas\agilize --conferir
py -m unittest testes\identidade\test_identidade.py -v
```

## Nova marca
Copiar `marcas\_modelo-de-marca` para `marcas\<id>` (id em minúsculas com hífens), preencher só com material oficial, validar, gerar. Nada no núcleo muda.

## P1.3.2a · independência entre marcas (P-024 resolvida)
**Papéis em vez de nomes de cor.** O objeto `MARCA` (skill carrossel-photoshop) e os aliases do `base.css` não procuram mais as cores `laranja`/`preto` pelo nome. Usam **papéis**:
- Papéis existentes: `destaque`, `destaque_2`, `texto_no_destaque`, `escuro`, `gradiente`, `fonte_titulo`, `fonte_texto`.
- O que não estiver declarado em `provisorio.compat_carrossel_photoshop.papeis` sai de uma regra igual para toda marca:
  - `gradiente` é o 1º gradiente oficial;
  - `destaque` e `destaque_2` são o `de` e o `para` desse gradiente;
  - `escuro` é a cor oficial de menor luminância;
  - `texto_no_destaque` é a cor oficial de maior contraste com o destaque;
  - as fontes são `titulo` e `texto`.
- Uma marca sem gradiente oficial **precisa** declarar `papeis.destaque`. O modelo de marca já traz essa declaração.
- Na AGILIZE, a regra genérica escolhe exatamente as mesmas cores de antes: **os derivados oficiais não mudaram nenhum byte** (teste 21 confere os SHA-256).

**Tokens inequívocos (o validador recusa, o gerador não grava):**
- Ids de campanha em que um é prefixo do outro seguido de hífen (`promo` e `promo-natal`). Ids parecidos sem hífen, como `lancamento`, `lancamento2` e `relancamento`, são aceitos.
- Dois ids que viram o mesmo slug (`Promo` e `promo`).
- Dois itens que geram o mesmo nome de token (`menta_escura` e `menta-escura`).
- `papelQuente_campanha` apontando para uma cor inexistente.

**Validador de esquema compartilhado (`_checar`), também usado pelos contratos do núcleo:**
- Novas palavras: `maximum`, `exclusiveMinimum`/`exclusiveMaximum`, `minLength`/`maxLength`, `minItems`/`maxItems` e `additionalProperties: false`.
- `additionalProperties: false` recusa campos desconhecidos. Chaves `_...` são anotações e continuam livres.
- Correções:
  - `pattern` não aceita mais um `\n` no fim;
  - `enum` não confunde `true` com `1`;
  - um `$ref` quebrado ou circular vira erro em vez de exceção.
- `palavras_nao_suportadas(esquema)` lista qualquer palavra que o validador ignoraria.
- O `esquema-marca.v1.json` não mudou e continua válido.

`gerar.py` só roda a semântica quando o esquema é válido. Antes, um `marca.json` sem campo obrigatório dava `KeyError` em vez do relatório de erros.

**Marca fictícia de testes:** `testes\identidade\fixtures\marca-ficticia\` traz paleta, fontes, formatos, regras e campanhas próprias, e uma das campanhas tem o mesmo id de uma campanha da AGILIZE. Os derivados dela são versionados e conferidos pelos testes. O cabeçalho deles cita `marcas\ficticia-teste`, porque o gerador supõe essa pasta; é só texto. A marca **não** fica em `marcas\` para não ser confundida com uma marca real.
