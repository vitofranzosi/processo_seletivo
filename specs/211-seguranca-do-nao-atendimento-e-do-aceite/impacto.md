# Impacto: classificação, ocupação, formalização e matrícula

Lido no código em 23/12/2026. "Hoje" é a `main` em `bf3e8c20`.

## Resumo

| Área | Muda alguma conta já feita? | O que muda daqui em diante |
|---|---|---|
| Classificação | não | nada na ordem; a regularização sem requerimento deixa de gerar resultado sucessor |
| Ocupação de vagas | não | quem enviou algo continua ocupando até a decisão; menos vagas voltam à fila por engano, e algumas voltam mais tarde |
| Formalização | não | o conjunto dos aptos deixa de receber gente sem requerimento |
| Matrícula | não | pessoa aceita nunca mais bloqueia a planilha por falta de requerimento |

## Classificação

- **Ordem, corte, sorteio e recursos** não leem convocação, documento da convocação nem requerimento. Nada
  muda, e a dependência continua proibida por teste (`test_dependencia_da_convocacao.py`).
- **Regularização.** É o único desfecho que grava no resultado: cria o sucessor que habilita a pessoa. Sem
  o requerimento exigido, ele passa a ser recusado antes disso, e o resultado indeferido continua vigente.

## Ocupação de vagas

- **O não atendimento tira a pessoa da contagem e devolve a vaga à fila.** No cenário da auditoria, o lote
  de hoje soltaria 97 vagas; o novo solta 14. As outras 83 pessoas continuam ocupando.
- **O suplente espera mais.** Enquanto a comissão não decidir as 83, as vagas delas não são chamadas. É o
  comportamento certo, porque a vaga ainda é delas, e é o custo mais visível para a rotina.
- **Uma apuração por decisão.** O lote emite uma apuração seguinte para todos; 83 decisões individuais
  emitem até 83. O aceite já funciona assim. A história cresce, e a conta não muda.
- **Reversão entre recortes e vaga não preenchida** (`155`) continuam sendo atos próprios. A tela só
  oferece declarar a vaga não preenchida quando não há providência antes dela: a providência nova precisa
  entrar nessa lista, senão a tela proporia declarar vazia uma vaga com gente à espera de decisão (tarefa
  T012, caso RT-37).
- **Validade do processo seletivo** (`187`). Mais convocações podem estar em aberto perto do fim da
  validade. Nada muda na regra; a lista de trabalho passa a mostrá-las.

## Formalização

- O conjunto dos aptos é de quem tem desfecho que inclui e não renunciou. Ele não confere requerimento, e
  não passa a conferir: a garantia vem de antes, do aceite.
- O pacote de documentos não muda de conteúdo nem de formato.
- Quem hoje receberia não atendimento por engano deixa de ficar fora do pacote.

## Matrícula

- A população da exportação inclui as convocações **aceitas e as ainda em aberto**, e recusa a planilha
  inteira se faltar o requerimento de alguém. Para as aceitas, a causa acaba.
- **Para as em aberto, continua.** Quem está vencido, sem requerimento e fora do lote bloqueia a planilha
  até ser decidido. Hoje já é assim; o que muda é que o lote deixa de "resolver" isso encerrando essas
  pessoas. **É o efeito mais provável de surpreender a equipe**: o caminho para gerar a planilha passa a
  ser decidir as vencidas, e a recusa já nomeia quem falta.
- O conteúdo e o formato do arquivo (`031`) não mudam.

## Outras áreas tocadas

- **Portal.** Quem enviou tudo deixa de ler "o prazo terminou sem que ela fosse atendida". Enquanto espera
  a decisão, continua lendo que o prazo terminou e o que foi recebido.
- **Renúncia** (`208`). Continua à frente de tudo, inalterada.
- **Aviso de pendência** (`134`). Inalterado: já exclui vencidas.
- **Relatório do Edital.** Mostra menos não atendimentos e mais convocações sem desfecho.
- **Cenários de treinamento** (`134`) **e `seed_demo`.** Os que registram aceite num Edital com
  requerimento precisam enviá-lo antes; a tarefa T040 os confere.
