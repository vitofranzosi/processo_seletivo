# Verificação: Grupos de prioridade

Feita em 22/12/2026, na branch `claude/vigorous-engelbart-0945b2`, sobre a `main` em `37e1f8c0`.

## Suíte

Contra PostgreSQL, com o banco `ps_204`, 4 workers, sozinha no cluster, no estado final do código:

| Conferência | Resultado |
|---|---|
| `make test-pg DB_NAME=ps_204` | 26.695 passando, 27 pulados, 1 falha esperada pelo projeto, nenhuma falha; 1010 s |
| `make lint check` | `ruff check`, `ruff format --check`, `manage.py check` e `makemigrations --check` limpos |
| JavaScript (`node --test`) | 324 passando |

**Os 27 pulados, por motivo**, e nenhum é desta entrega: 13 pares de termo e tela da varredura de vocabulário; 7 do
protocolo LDAP, que pedem `slapd` e `openssl`; 2 dos recursos da importação, conferidos em outro arquivo; 2 do piloto do
design system e 1 do lote do veraPDF, sob demanda; o E2E contra a Caixa; e a recusa por vendor.

## No navegador

Edital 14/2026 de demonstração (`DEMO-204`), 1 vaga para a ampla e 1 para PPI, três grupos, com o seletor de identidade.
**O volume foi por script**, com os comandos do domínio: 28 das 29 inscrições, as notas das duas Etapas e a Retificação
que encerrou o período de inscrições.

| O que se fez na tela | O que se viu |
|---|---|
| Declarar os três grupos, a prioridade nos dois marcos e a Prova de Títulos como comprovação | A Revisão impede e adverte como a spec pede; a simulação da Classificação mostra os grupos |
| Submeter, homologar e publicar | O PDF traz «Grupos de prioridade», com a ordem, a comprovação e a reserva antes do grupo |
| Inscrever-se pelo portal sem escolher grupo | «Escolha em qual grupo você concorre.», e nada é enviado |
| Escolher o Grupo 1 e enviar | A revisão e o comprovante dizem o grupo (SC-4602) |
| Consolidar os títulos e rebaixar uma candidata do Grupo 1 ao Grupo 2, com motivo | Só os grupos de prioridade menor são oferecidos; a candidata lê o grupo considerado e o motivo no acompanhamento, com o prazo de recurso |
| Emitir a ordem dos títulos | Grupo 1 nas posições 1 a 5, com notas 60 a 64; Grupo 2 nas 6 a 9; o melhor externo, com 99, na 10 |
| Emitir a ordem da lista PPI | O do Grupo 2, com 75, à frente do Grupo 3, com 81 |
| Emitir o corte de 10 | 5 «pela prioridade», 4 do Grupo 2 e 1 do Grupo 3 «para completar» |
| Publicar o resultado | A página pública em partes, uma por grupo; o motivo do rebaixamento não aparece |
| Emitir a ordem final, o corte e a apuração | O Grupo 1, com 120 a 129, à frente do externo com 198 |
| Convocar a vaga | Chamado o do Grupo 1; o fundamento diz o grupo e a ordem dos grupos (Q-GP-3) |

O corte do quickstart §2 espera 6, 3 e 1. Aqui saiu 5, 4 e 1 porque uma das seis do Grupo 1 já tinha sido rebaixada; o
6, 3 e 1 exato é o caso de `tests/unit/classificacao/test_corte_com_grupos.py`.

## O que só a suíte cobriu

- **A obsolescência depois do rebaixamento e o recurso que devolve o grupo** (quickstart §5):
  `tests/integration/grupos/test_comprovacao_do_grupo.py`. Na tela, o rebaixamento veio antes da primeira ordem.
- **A reserva antes do grupo na sequência de convocação** (quickstart §4, SC-4606):
  `tests/integration/grupos/test_reserva_antes_do_grupo.py`.
- **Edital sem grupos não muda** (quickstart §6, SC-4601): as suítes das features anteriores passam, e o conteúdo
  publicado antes eleva com a lista vazia (`tests/contract/test_elevacao_degrau_31.py`).

## A revisão do código

Antes do PR. Corrigido, cada item com teste:

| Achado | Correção |
|---|---|
| Um caractere que o PDF não imprime, no nome ou na definição do grupo, só falhava ao publicar | A Revisão o acusa antes, com o campo nomeado |
| A lista de grupos podia mudar com vigência marcada, e quem se inscrevesse no intervalo ficaria num grupo que some | A mudança da lista, e da Etapa da comprovação, só vale a partir da publicação |
| A conferência da Retificação mostrava `priorityGroups` | «Grupo de prioridade», com o nome do campo |
| A chamada individual, e a prévia da correção com complemento, não diziam que a frase do grupo entra no fundamento | O cartão avisa, e a prévia da correção é o texto que o ato grava |
| O aviso de que nenhuma Etapa comprova o grupo levava à Classificação | Leva às Etapas |
| Na consolidação, o nome do grupo declarado saía cortado | O nome vem primeiro, num campo mais largo |

## A revisão do PR

Quatro achados, corrigidos em 23/12/2026, cada um com teste que falhava antes: a cláusula que prometia a
prioridade onde o marco não a observa, o esgotamento medido na fila errada ao regularizar, o nome de
grupo sem limite na Retificação e a frase do grupo fora da assinatura da correção. As decisões estão na
T-016 da `research.md`. Só a suíte os cobriu; a tela não foi percorrida de novo.

## O que falta, e não é código

- **A confirmação da procuradoria** de que a reserva de vagas vem antes do grupo (FR-10829).
- Os modelos 5 e 7 da biblioteca do GPS, cada um no seu PR.
