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
