# sistema\estilos · estilos criativos da produção

Cada estilo é **uma pasta com um `estilo.json`** no contrato `sistema\composicoes\contratos\estilo.v1.json`. Ele é só configuração: o compositor (`sistema\composicoes`) o lê, e o adaptador Photoshop não muda.

```
sistema\estilos\<id>\estilo.json      ← "id" igual ao nome da pasta; "herda" opcional; "marcas" opcional
```

**Ainda não há estilo de produção aqui, por decisão de escopo:**
- **P1.3.5:** o estilo da campanha da R4 (`v3-campanha-cobre`) vira dados aqui, para remontar a R4.
- **P1.3.9:** homologação de um segundo estilo profissional.

Os estilos da P1.3.4 são **fictícios e só de teste**: ficam em `testes\composicao\fixtures\estilos\`.

**Regras:**
- Cores e fontes só como `{token}` da marca. Cores também podem ser `#RRGGBB` da paleta do estilo.
- Tamanhos, margem e contraste nunca abaixo das regras da marca: o compositor recusa com `REGRA_DA_MARCA_PROTEGIDA`.
- Nada de código.
- Ver `sistema\composicoes\README.md`.

## Estilos de produção
| id | marca | uso |
|---|---|---|
| `agilize-campanha-cobre` | agilize (campanha `v3-campanha-cobre`) | R4 reconstruída (P1.3.5): luz em foco, anéis, grão, vinheta, manchete condensada, objetos cromados e 11 componentes. É escolha **criativa da campanha** (PA-03), não padrão da marca |
