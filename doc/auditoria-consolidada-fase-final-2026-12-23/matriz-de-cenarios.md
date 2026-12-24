# Matriz de cenários

*Execução de 23/12/2026. **Tela** é o que percorri nas duas versões. **Teste** é o que a suíte da fase final prova na
versão atual: 2.139 casos passaram, 2 pulados, 1 falha esperada.*

## 1. Comportamentos verificados

| Cenário | Em 11/11 | Hoje | Como | Resultado |
|---|---|---|---|---|
| Convocar três titulares, com documentos | Conferência longa; relação fora do GPS | Conferência de uma tela e relação pública | Tela | Melhorou |
| Chamar o suplente com prazo de 2 minutos | Convocou num clique, sem alerta | *"Prazo de 1 minuto. Confira se é isso que o Edital manda"* | Tela | Melhorou |
| Correio fora do ar ao convocar | Convocação de pé, prazo parado, reenvio oferecido | Igual | Tela | Correto nas duas |
| Enviar dois documentos | O envio do primeiro apagou a escolha do segundo | Os dois num botão | Tela | Melhorou |
| Confirmação depois do envio | Legível | **Lista letra a letra** | Tela, de 375 a 1920 px | **Regressão, AC-01** |
| O mesmo arquivo em dois documentos | Sem aviso | *"Este arquivo é o mesmo que você escolheu para…"* | Tela | Melhorou |
| Documentação regular até o aceite | Funciona | Funciona, com o arquivo ao lado | Tela | Melhorou; falta o nome, AC-02 |
| Documento pendente, aviso, correção e reenvio | Funciona | Funciona; o aviso é oferecido na hora | Tela | Melhorou |
| "Conforme" sem abrir o arquivo | Recusado depois do clique | Avisado antes, e recusado | Tela | Melhorou |
| Indeferir quem não tem pendência | O atalho aparecia | O atalho some; a via geral continua | Tela | Melhorou |
| Aceitar com documento por conferir | Oferecido, e recusado no fim | Não oferecido, com o motivo | Tela | Melhorou |
| Aceitar sem o Requerimento de Matrícula | Aceitava, segundo a auditoria documental de 23/12 | Recusado | Teste | Melhorou |
| Requerimento enviado, aceite e planilha | Funciona | Funciona, na mesma página | Tela | Melhorou no portal; planilha igual |
| Convocado sem nada a enviar | *"Siga as instruções do Edital"* | "Nada a fazer agora", e onde está | Tela | Melhorou |
| Desistência | A comissão transcrevia | A pessoa renuncia com código; a comissão registra | Tela | Melhorou; desligada em produção |
| Desistência em duas listas do curso | Valia só numa | Vale em todas | Teste | Melhorou |
| Vaga reaberta | "Nenhum ato a praticar" ao lado de "Chamar a próxima" | "1 vaga a ocupar", com o nome da próxima pessoa | Tela | Melhorou |
| Prazo vencido sem envio | Um clique registrava todos | Conferência com o que não chegou | Tela | Melhorou |
| Prazo vencido com envio parcial ou total | Entrava no lote, segundo a auditoria documental | Fica fora do lote | Teste | Melhorou |
| Página do candidato com prazo vencido | Clara | Clara | Tela | Correto; a lista diz "Convocação aberta", AC-07 |
| Cota sem nenhum concorrente | Oferecia a faixa seguinte, que era recusada | Declara a vaga não preenchida | Tela | Melhorou; 5 atos, AC-08 |
| Entrega presencial, no modelo de chamada pública | Não existia o modelo | Quem entrega em papel não pode ser aceito | Tela, por roteiro | **Contradição, AC-03** |
| Convocar por publicação | — | Funciona, sem e-mail a ninguém | Teste | PR 723 |
| Setor da formalização | Dependia de outro acesso | Designado pela presidência; pacote com manifesto | Tela | Melhorou |
| Encerrar com vaga aberta e 2 aptas | "Nenhuma pendência" | 5 providências, com quem resolve | Tela | Melhorou |
| Depois de encerrar, quem foi aceito | "Vaga aceita" | "Vaga aceita" | Tela | Sem orientação do que vem depois, AC-06 |
| Depois de encerrar, o suplente | "Aguardando chamada" | "Aguardando chamada" | Tela | Não cita o encerramento, AC-14 |
| Celular, 390 px | Sem rolagem lateral | Sem rolagem lateral | Tela, 23 páginas | Correto; Centro 21% mais longo |

## 2. Passos e decisões

| Ato | Em 11/11 | Hoje | O que se ganha |
|---|---|---|---|
| Definir o corte | 1 clique, irreversível | 2 cliques, com conferência | Um passo a mais que evita um ato sem volta |
| Convocar os titulares | 2 cliques | 2 cliques e 1 escolha: quem assina | A relação sai publicada no mesmo ato |
| Chamar um suplente | 1 clique, e o e-mail sai | 2 cliques e 1 escolha | Prazo curto é percebido antes |
| Enviar 2 documentos | 5 gestos; 4 para quem já conhecia a armadilha | 3 gestos | Nenhuma escolha perdida |
| Conferir 1 documento | Abrir aba, fechar, marcar, registrar, reencontrar o lugar | Abrir ao lado, marcar, registrar | A página não recarrega |
| Escolher o desfecho | 7 opções, sempre | 3 ou 4, com o motivo das outras | Menos escolha errada |
| Não atendimento em lote | 1 clique | 2 cliques, com a lista | Evita desfecho sem volta em quem cumpriu |
| Fechar uma cota vazia | Sem saída | 5 atos, 2 papéis | Tem saída, e é cara |

## 3. Quem abre o quê

Testei nove papéis em dez telas do mesmo Edital, nas duas versões. **A única diferença é esperada:** o conferente
alocado passou a abrir a convocação e os documentos, porque o cenário novo o aloca.

| Papel | Convocação | Documentos | Formalização | Área do setor | Planilha de matrícula |
|---|---|---|---|---|---|
| Presidência | sim | sim | sim | não | não |
| Conferente alocado | sim | sim | não | não | não |
| Avaliador | não | não | não | não | não |
| Gestor | sim | sim | sim | não | não |
| Auditor | sim | não | sim | não | não |
| Publicador, julgador | não | não | não | não | não |
| Setor da formalização | não | não | não | só onde foi designado | não |
| Exportador | não | não | não | não | sim |

A tela "Encerrar" abre para todos e diz a quem não pode qual permissão falta, sem botão.

## 4. Como repetir

Os roteiros estão em [roteiro/](roteiro/). Eles pedem dois servidores, nas portas 8211 (versão `1b467b4f`) e 8212
(atual), com os cenários carregados em bancos próprios, o `sink.py` recebendo os e-mails e `AUDITORIA_PASTA`
apontando para a pasta de trabalho. Rodam em ordem numérica, porque cada um continua o certame do anterior.
