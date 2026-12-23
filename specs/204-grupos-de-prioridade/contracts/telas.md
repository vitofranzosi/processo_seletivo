# Contrato: as telas

*Todas server-side, sob a CSP da `091`/`092`: nenhum estilo nem script inline; classe nova no template
exige regra na folha. Nenhuma tela nova: os grupos entram em telas que existem. Uma rota nova, a do
fragmento que acrescenta um grupo à lista (`fragmentos/grupo`), sob a autorização das irmãs dela.*

## Composição — etapa Classificação (`interface:compor-etapa`, `etapa="classificacao"`)

- Bloco **Grupos de prioridade**, antes dos marcos: lista ordenada com nome e definição; acrescentar,
  remover, subir e descer; a primeira posição rotulada "maior prioridade" (UX-2500). Vazio por padrão.
  Gravado por `editais/application/grupos.py`, `atualizar_grupos`, antes do `replace_draft`.
- No formulário de cada marco, ao lado da regra de corte: caixa **Prioridade por grupo** — "convocar o
  primeiro grupo antes do seguinte, e cada grupo pela nota". Só aparece num Edital com grupos. No marco
  terminal, a explicação de que é obrigatória (FR-10831).
- Na etapa das Etapas de avaliação: caixa **É nesta Etapa que o grupo se comprova**, só num Edital com
  grupos.
- Recusas da gravação nomeiam o campo: grupo sem nome, sem definição, nome repetido, um grupo só.

## Revisão e Retificação

- A revisão lista os grupos, os marcos com prioridade e a Etapa da comprovação, e mostra os achados da
  T-008 da pesquisa.
- A Retificação edita nome e definição; acrescentar, remover ou reordenar depois da primeira inscrição
  enviada é recusado com a frase: "Há inscrição enviada neste Edital: os grupos podem ter nome e
  definição corrigidos, mas não podem ser acrescentados, retirados nem reordenados."

## Prévia da classificação e simulação (`094`)

- Cada linha mostra o grupo; o corte mostra, por convocado, "pela prioridade" ou "para completar".
- Os cenários fictícios ganham grupos quando o Edital tem grupos.

## Portal — inscrição

- Grupo de rádios **Em qual grupo você concorre?**, com o nome em destaque e a definição abaixo de
  cada opção (UX-2501), depois da escolha do Perfil e antes da Modalidade. Obrigatório num Edital com
  grupos; a recusa nomeia o campo.
- Comprovante e área do candidato: a linha "Grupo".

## Consolidação da Etapa da comprovação

- Por inscrição, o campo **Grupo comprovado**, com "<nome> (comprovou o declarado)" como padrão e só os
  grupos de prioridade menor como alternativa (UX-2503). Escolher outro exige o motivo que a
  consolidação já pede.
- O candidato lê, no acompanhamento, "Grupo considerado: <nome>" e o motivo, e o recurso da Etapa.

## Publicações

- **Lista de inscritos**: dentro de cada lista do Perfil, uma parte por grupo, com o nome do grupo como
  título (UX-2502).
- **Resultado do marco e resultado final**: a mesma divisão, com a posição que o resultado dá.
- **Documento do Edital**: a cláusula gerada dos grupos (FR-10803) e, havendo Modalidade, a frase da
  precedência da reserva (FR-10820).
