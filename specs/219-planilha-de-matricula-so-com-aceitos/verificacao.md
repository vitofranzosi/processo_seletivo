# Verificação: A planilha de matrícula só com quem foi aceito

Feita em 24/12/2026, num navegador de verdade, sobre um Edital com três convocados do mesmo marco, os três com Requerimento
de Matrícula enviado: `INS-2026-0601` aceita, `INS-2026-0602` com documento pendente e `INS-2026-0603` sem decisão. O
arquivo foi baixado pela tela e aberto.

| Passo | Resultado |
|---|---|
| Abrir a prévia dos convocados | 1 linha; *2 convocações ainda sem decisão não vão neste arquivo*, com os dois protocolos; nenhuma marca a confirmar |
| Baixar e abrir a planilha | uma linha de dados: `INS-2026-0601` |
| Nome do arquivo | `matriculas-01-2026-20261224-0815.xlsx`, com o relógio local em 08:15; em UTC eram 11:15 |
| Registro da geração | *… (fora do arquivo: 2)*, sem protocolo nem nome |
| Aceitar a `INS-2026-0603` e gerar de novo | duas linhas: `INS-2026-0601` e `INS-2026-0603` |
| Outro Edital, com dois convocados e nenhum aceito | recusado: *Ninguém de «…» pode ir no arquivo agora. Ficaram de fora: INS-2026-0601, INS-2026-0602 (convocação ainda sem decisão).* |
| Rolagem lateral a 375 px | nenhuma |

## A igualdade com a formalização

Provada em `tests/integration/matriculas/test_so_os_aceitos.py`, comparando a planilha com a lista de aptos: aceite,
regularização, em aberto, indeferimento, aceite corrigido, convocação corrigida, segunda chamada no mesmo marco, em outra
lista e em outro marco, renúncia à espera, registrada e tornada sem efeito. Os dois conjuntos são iguais em todos.

## O que falta, e é humano

- **P-1**: se alguém exporta hoje sem registrar o aceite no GPS.
- **P-2**: se o sistema acadêmico aceita importar mais de uma vez.

## Captura

- [A prévia, com quem ficou de fora](capturas/previa-com-quem-ficou-de-fora.png)

## Os testes

No PostgreSQL, sem a suíte inteira: `tests/interface`; em `tests/integration`, `matriculas`, `convocacao`, `formalizacao`,
`requerimentos`, `suspensao` e o que mais lê a planilha; `tests/guia` e os guardiões da raiz. `make lint` e
`makemigrations --check` limpos.

Um teste falha com o `.env` local e passa sem ele, na `main` também:
`test_portal_jornada_consolidada.py::test_sem_documento_e_sem_requerimento_o_que_o_gps_sabe`. Ele supõe
`PORTAL_ATENDIMENTO` vazio.
