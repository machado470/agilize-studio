# R4 → arquitetura nova (P1.3.5)

A R4 original (`Documents\Carrosséis\AGILIZE\2026-11-20 Seguidores x Clientes V3\V3_r4_seguidores-x-clientes.psd`, gerada por `previa_r4.jsx`) continua **intocada** e é **referência técnica provisória**, não peça homologada (P-001).
A reconstrução não usa nenhum trecho do script antigo: cada decisão dele foi traduzida em **dados**, no contrato certo.

| Na R4 (`previa_r4.jsx`) | Agora | Onde |
|---|---|---|
| Textos, quebras de linha, palavras em destaque/riscadas | conteúdo + `enfase` (linha ou palavras) + `icones` semânticos | `briefing.json` |
| `fundoCampanha()`: base, 3 luzes no foco, anéis, luz de topo, grão, vinheta | `fundo.foco.luzes`, `fundo.foco.aneis`, `fundo.grao`, `fundo.vinheta` | estilo `agilize-campanha-cobre` |
| Ponto do foco de luz e raios dos anéis de cada slide | `cena.fundo.foco` / `cena.fundo.aneis` | receitas do projeto (`receitas\*.json`) |
| `head()`/`apoio()`: fontes, corpos, rastreamento, cores | papéis tipográficos (`titulo`, `destaque`, `titulo_forte`, `rotulo`…) + `por_tipo` | estilo |
| Posição de cada linha (linha de base, x, centro) | `linhas` com `slots` | receitas do projeto |
| `silhuetaDe()` (sombra, brilho, contorno de luz), ecos, luz recortada, sombra de contato | `protagonista.efeitos` por tipo de página | estilo (`por_tipo`) |
| `placeSO()` (centro/topo + largura/altura) | elemento `protagonista` | receitas do projeto |
| `marcaAG()`, `notificacao()`, `placa()`, botão 3D, tela do app, ícones, anéis de clique | `componentes` (camadas com coordenadas lineares, sem código) | estilo |
| Posição das notificações, placas, botão, tela | `componente` / `lista` com `caixa` | receitas do projeto |
| Ativos de IA (`referencias\ia\*.png`) | cópias (SHA-256 idêntico) em `ativos\` | projeto |

Nada disso virou regra universal: as receitas genéricas (`sistema\composicoes\receitas`) não mudaram e não têm variante da campanha.

## Funcionalidades novas (genéricas) que a R4 exigiu
Só o que foi comprovadamente necessário:
- **Adaptador:** forma `composta` (ícone numa camada vetorial), `contorno_px` (anel vetorial), luz retangular/arredondada e `abaixo_de`, máscara `inverter` (vinheta), `desfoque_px` em imagem (filtro inteligente), `encostar` (palavra depois de outra; ponto depois da assinatura), `risco` (tachado medido), alinhar a um `retangulo`.
- **Compositor:** cena por variante, componentes do estilo, ênfase, ícones semânticos, receitas do projeto e grão determinístico.

## Diferenças intencionais em relação à R4
Todas estão declaradas, com motivo, em `testes\regressao\casos\r4_x_r4-reconstruida.json`.

| Slide | Diferença | Por quê |
|---|---|---|
| 1 | "CLIENTES." 2 px à direita | na R4 a tinta começava em x = 94, dentro da margem segura de 96 px |
| 4 | números 01–05 em #1F0A00 (antes branco) | branco sobre #FF6B00 = 2,86:1, abaixo do contraste aprovado (4,5:1 para apoio; nem 3:1 passaria). O motor recusa a cor antiga |
| 5 | "@_grupoagilize" 16 px acima | na R4 a tinta descia até y = 1270, dentro da margem segura inferior |
| todos | grão fixo (semente) no lugar do ruído aleatório | duas montagens iguais dão PSD igual |
| todos | anéis, ícones, borda e risco vetoriais; ecos e grão como objetos inteligentes; brilho da tela por máscara de recorte | editabilidade (antes eram pixels apagados ou rasterizados) |
| 2 · 3 | assinatura com 1 px de diferença sub-pixel | âncora pela caixa medida no Photoshop |
| 5 | brilho da face do botão com raio limitado à meia altura | a R4 pedia raio 58 numa faixa de 53 px, um polígono que se cruzava; o vetor limita ao raio possível |
