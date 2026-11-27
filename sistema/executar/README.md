# Executor central (P1.3.6)

Controla o ciclo completo de **uma** execução gráfica: valida, reserva o programa, executa, verifica e registra.
Ele é independente das decisões criativas: recebe um trabalho pronto (do compositor ou de um script) e um programa.
Hoje só o Photoshop está implementado. O Illustrator tem a vaga na interface (`programas.py`), sem integração.

```
compositor (produzir) ──► executor ──► adaptador Photoshop (validar · gravar trabalho · classificar)
                              │              └─► ponte COM (executar_trabalho.ps1) ─► ES3 no Photoshop
                              ├─ trava por programa      (.execucoes\_travas\photoshop.trava)
                              ├─ pasta da execução       (.execucoes\<id>\: eventos, estado, registro, incompletos)
                              └─ sonda somente leitura   (sondar_photoshop.ps1: GetActiveObject, nunca abre o programa)
```

## Estados
`aguardando_execucao → validando → em_execucao → verificando_resultados → concluido_tecnicamente`.
De qualquer estado não final também se vai para `falhou`, `cancelado` ou `interrompido`. Estados finais não têm saída.
As transições são fechadas (`estados.py`) e cada uma vira um evento com o id da execução.
**Aprovação visual e publicação não são estados**: todo registro diz `aprovacao_visual: pendente` e `publicacao: bloqueada`.

| Estado final | Quando |
|---|---|
| `concluido_tecnicamente` | o adaptador disse ok **e** todas as verificações próprias passaram |
| `falhou` | erro de configuração, trabalho, ativo, recurso, programa indisponível, trava ocupada, erro no programa ou validação técnica reprovada |
| `cancelado` | pedido de cancelamento (`executar.py cancelar <id>` ou Ctrl+C) |
| `interrompido` | tempo esgotado, programa sem pulso, programa que não atendeu ao cancelamento, ou controlador encerrado no meio (marcado pela execução seguinte) |

## Fluxo
1. **validando**:
   - configuração fixa `executor.json` (faixas no código);
   - execuções órfãs sem trava são marcadas como interrompidas;
   - **trava exclusiva do programa**, que recupera uma trava abandonada; o que a órfã deixou na pasta de saída é isolado antes da validação, que recusa qualquer `<nome>.*` existente;
   - validação obrigatória do adaptador (contrato, limites, caminhos de entrada e saída, pastas protegidas, sobrescrita);
   - ativos: existência, estrutura (CRC de cada bloco PNG, fim do JPEG, seções do PSD) e SHA-256;
   - disco livre (mínimo + memória estimada do trabalho) e memória física livre;
   - sonda do Photoshop: aberto, versão, quantos documentos abertos (só contagens, nenhum nome).
2. **em_execucao**:
   - a ponte COM roda como processo filho, com a pasta de controle;
   - o ES3 grava um pulso a cada etapa e operação, e olha o arquivo `cancelar` antes de cada uma;
   - o executor vigia o tempo total (`tempo_max_s`), o pulso (`sem_resposta_s`) e o pedido de cancelamento.
3. **verificando_resultados**:
   - manifesto do adaptador;
   - arquivos esperados (PSD, prévia e páginas) com SHA-256 conferido;
   - PSD íntegro (cabeçalho, dimensões, seções e imagem composta) e JPEG que decodifica por inteiro;
   - ativos inalterados durante a execução;
   - documentos do usuário intactos e mesma contagem de documentos abertos;
   - preferências restauradas, nenhum parcial, inventário gravado.

## Proteções
- **Uma execução por programa.** A trava é criada com `O_EXCL` e guarda o pid e o instante de início do controlador e da ponte, mais um pulso a cada `pulso_trava_s`.
- **Trava abandonada** (controlador e ponte mortos): movida, não apagada, para `_travas\abandonadas`. A execução dona é marcada como `interrompido` e o que ela deixou é isolado. Um pid reutilizado por outro processo é reconhecido pelo instante de início.
- **Execução órfã ainda rodando** (controlador morto, ponte viva): o executor pede o cancelamento cooperativo dela e espera. Se ela não parar, a trava fica em `intervencao_humana`.
- **Dono vivo sem pulso:** recusa, com pedido de intervenção humana. Nunca se toma a trava de quem está vivo.
- **Cancelamento seguro:** o ES3 para entre operações, fecha **só** o documento dele sem salvar e devolve as preferências.
  - O executor **nunca encerra o Photoshop**.
  - Se o programa não atender, o executor encerra só a ponte (processo dele), registra `intervencao_humana` e prende a trava até uma pessoa conferir: `executar.py liberar photoshop --motivo "..."`.
- **Resultados incompletos:** em qualquer final diferente de `concluido_tecnicamente`, os arquivos `<nome>.*` que **esta** execução criou na pasta de saída vão para `.execucoes\<id>\incompletos\` (movidos, com SHA-256 registrado).
  - Arquivos que já existiam na pasta não são tocados.
  - Uma nova tentativa ganha id próprio e pode usar a mesma pasta; as evidências anteriores ficam.
- **Sem dados sensíveis:**
  - caminhos da raiz viram `<raiz>/…` e a pasta do usuário vira `~`;
  - chaves com nome de credencial e valores com cara de chave ou e-mail viram `[removido]`;
  - da sonda, só contagens de documentos.
- **Falha simulada (só testes):** `_simular_falha="psd"` grava `simular_falha.txt` na pasta de controle e o ES3 falha naquela etapa. O trabalho não tem como pedir isso, e a produção nunca usa.

## Arquivos
| Arquivo | Papel |
|---|---|
| `executor.json` | configuração (limites de tempo, espera, disco, memória, versões testadas) |
| `sondar_photoshop.ps1` | sonda somente leitura |
| `python\executor\estados.py` | estados e transições |
| `python\executor\trava.py` | exclusão mútua, trava abandonada, liberação manual |
| `python\executor\executor.py` | ciclo completo, isolamento, recuperação, registro |
| `python\executor\integridade.py` | ativos de entrada e PSD/JPEG produzidos |
| `python\executor\registro.py` | eventos, estado, registro final, limpeza de dados sensíveis |
| `python\executor\sistema.py` | processo vivo (pid + início), memória e disco livres |
| `python\executor\programas.py` | interface de programa: Photoshop (implementado) e Illustrator (vaga) |
| `python\executar.py` | linha de comando |

No adaptador, a P1.3.6 acrescentou:
- o 3º argumento opcional (pasta de controle) e, no ES3, o pulso, o cancelamento entre operações, os tempos por operação e a falha simulada;
- a separação de `executar.py` em `gravar_trabalho`, `comando`, `interpretar` e `classificar`.

Sem a pasta de controle, o adaptador se comporta como na P1.3.5.

## Uso
```
py sistema\executar\python\executar.py executar <trabalho.json>
py sistema\executar\python\executar.py cancelar <id>
py sistema\executar\python\executar.py estado <id>
py sistema\executar\python\executar.py sondar
py sistema\executar\python\executar.py liberar photoshop --motivo "conferi o Photoshop"
```
O compositor (`produzir`) já usa o executor; cada peça da entrega registra `execucao_executor`.

## Limitações
- O cancelamento é **entre** operações: uma operação longa (salvar um PSD grande, uma prévia) termina antes de o pedido ser visto.
- A ponte COM bloqueia enquanto o Photoshop está ocupado: um diálogo aberto pelo usuário aparece como "sem resposta".
- As chamadas diretas ao adaptador (`adaptador_photoshop.executar`, usadas pelos testes antigos) não passam pela trava. A produção passa pelo executor.
- Uma trava de outra máquina nunca é considerada abandonada.

## Reversão
1. Em `compositor\produzir.py`, voltar `_executor()` para `adaptador_photoshop.executar.executar`.
2. Apagar `sistema\executar\` e `testes\executor\`.
3. Reverter os trechos P1.3.6 do adaptador (`git revert` do commit), que funcionam sem o executor.

A pasta `.execucoes\` (ignorada pelo Git) pode ser arquivada.

## P1.3.7
- **`executor\exclusao.py`.** Coloca toda chamada DIRETA ao Photoshop sob a mesma trava do executor, com a mesma recuperação. Essas chamadas incluem:
  - a chamada direta do adaptador;
  - os scripts de apoio dos testes;
  - o extrator da regressão nos testes.

  Cada sessão tem pasta própria em `.execucoes\<id>\`, do tipo `sessao_exclusiva`, e é reentrante no mesmo processo.
- **Comandos manuais.** Para rodar um comando à mão sob a trava:

  ```powershell
  py sistema\executar\python\executar.py exclusivo -- powershell -File sistema\adaptadores\photoshop\regressao\extrair_referencia.ps1 ...
  ```
- **Correção (D-075).** `Trava.pulsar`, `marcar_intervencao` e `liberar` passaram a ser mutuamente exclusivos, e uma trava liberada nunca mais é gravada.
  - O defeito: na P1.3.6, o pulso podia regravar a trava logo depois da liberação; a trava "ressuscitava" e as execuções seguintes eram recusadas.
  - A prova: teste `testes\incremental` 22, com 300 voltas.
- **Recomposição.** O programa Photoshop aceita também o trabalho `recomposicao-photoshop@1`, e `esperados` respeita `previa.paginas`.
