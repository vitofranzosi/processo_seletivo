# Modelo de dados — o Requerimento de Matrícula dentro da jornada

**Nenhuma tabela, coluna, restrição ou gatilho muda.** O que muda são as transições admitidas.

## Transições do `RequerimentoDeMatricula`

| De | Para | Ato | Antes | Depois desta feature |
|---|---|---|---|---|
| — | raiz `RASCUNHO` | abrir | *na inscrição*: sempre | *na inscrição*: inscrição em rascunho **e** Edital recebendo inscrições **e** Processo não final |
| raiz `RASCUNHO` | raiz `RASCUNHO` | guardar | idem | idem |
| raiz `RASCUNHO` | raiz `ENVIADO` | enviar | idem | idem |
| `ENVIADO` | sucessor `RASCUNHO` | *Salvar a atualização* | sob chamada em aberto | **não existe mais** |
| `ENVIADO` | sucessor `ENVIADO` | *Enviar atualização* | — | sob chamada em aberto, prazo não decorrido, Processo não final, com aceite, num ato |
| sucessor `RASCUNHO` (legado) | sucessor `ENVIADO` | enviar | sob chamada em aberto | idem, com aceite; nunca sem ele |

## Invariantes que esta feature passa a garantir

- Nenhum ato da aplicação cria sucessor em `RASCUNHO`.
- O vigente de uma cadeia cuja última ação foi um envio é sempre um `ENVIADO`.
- O Requerimento raiz *na inscrição* não recebe escrita depois que a inscrição deixa de poder ser
  enviada.

## Leituras afetadas

| Leitor | Lê | Efeito |
|---|---|---|
| convocação e acompanhamento (`portal/obrigacoes.py`, `portal/situacao.py`) | `vigente_de` | depois de uma atualização, continua *enviado* |
| dossiê (`requerimentos/application/selectors.para_o_dossie`) | `vigente_de` | idem |
| exportação (`matriculas/application/populacao.declaracoes_de`) | `vigente_de` enviado | idem; o legado da Q-1 continua recusando |
