# Contrato: inventário das rotas do não publicado

**Refeito em 26/12/2026**, sobre o código em que a feature foi implementada. O de 01/11 listava 99
rotas uma a uma, para um guardião que leria a tabela; hoje a gestão tem mais de 250, e a tabela
envelheceria calada. **A classificação passou a ser por parâmetro da rota, e quem a confere é uma
varredura** (`D-009`): `backend/tests/authorization/test_leitura_do_nao_publicado.py` percorre as
rotas que o Django resolve, e a rota nova entra nela sozinha.

## Rotas com identificador

| Parâmetro | O que a rota exige antes da view | Rotas, em 26/12 |
|---|---|---|
| `edital_id` | **O conteúdo**. Exceções, a que basta a existência: `detalhe` (a página reduzida), `centro-do-edital` (o endereço antigo, que leva a ela) e `auditoria` (porta própria, `D-005`) | composição, importação, reaproveitamento, prévias, anexos, fragmentos, confirmação de ato; e tudo o que só trata do publicado: relatório, kit de divulgação, assistente, dúvidas, comunicados, suspensão, avisos, agenda da Etapa, distribuição, verificação por vídeo, coincidências, ordenação, corte, sorteio, ocupação, convocação, validade, formalização, recursos, matrículas, mesa |
| `retificacao_id` | O conteúdo: publicada, ou `rascunho:ler` | `retificacao-detalhe`, `retificacao-editar`, `retificacao-ato` |
| `processo_id` (sem `edital_id`) | Conhecer o Processo: ao menos um Edital conhecido, ou vínculo de comissão | `processo-detalhe`, `processo-ato`, `supervisao`, `edital-criar`, `comissao`, `alocacoes`, `auditoria-comissao` |
| nenhum dos três | nada na porta; a tela filtra (abaixo) | as demais |

A rota nova com `edital_id` **nasce fechada**: abri-la a quem só sabe que o Edital existe é
acrescentar o nome dela a `BASTA_A_EXISTENCIA`, em `interface/porta_do_nao_publicado.py`.

As rotas que recebem o identificador de outro objeto — inscrição, recurso, aviso, convocação —
penduram-se em Edital publicado: antes da Publicação nenhum deles existe.

## Telas sem identificador, e onde cada uma filtra

| Onde aparece | Como filtra |
|---|---|
| Lista de Processos, abas, contagens e **busca** | `editais_conhecidos` e `processos_conhecidos`, na própria consulta (`processos/application/selectors.py`). A busca não acha Processo pelo número nem pelo título de Edital que a pessoa não conhece |
| Marca "Retificação … aguarda …", na lista, no Edital, no Processo, em Minhas atividades e em Retificar | `atos_retificacao.em_curso_por_edital`, a única leitura delas |
| Página do Processo, os pulsos dela e a confirmação de ato do Processo | `editais_conhecidos` |
| Visão Geral e relatório consolidado | `editais_conhecidos` |
| Minhas atividades e "Aguardando outros responsáveis" | Já era por capacidade ou por presidência, e só de Edital com andamento |
| Agenda, trilha da unidade, gestão de acessos | Só tratam do publicado, ou não nomeiam Edital: nada mudou |
| Fragmentos da composição e a conferência do concurso, por `?edital=` | `exigir_a_leitura`, a mesma da porta. Quem mais lê um Edital da query ou do formulário está em `LEEM_DA_QUERY`, no teste, que reprova o leitor novo |
| "Nenhuma Retificação em curso", no Centro e na página anterior | Só a quem lê o não publicado: aos demais a frase não vem, porque pode haver uma |
| Ações do Edital cancelado | As do publicado só quando houve Publicação (`acoes._foi_publicado`) |
| Assistente na página pública, do administrador institucional | O Edital nunca publicado é como o inexistente |
| Biblioteca de modelos, por `?edital=` | Só o Edital em elaboração de quem elabora; as bases são publicadas |

## O que não passa pela gestão

- **API administrativa** (`/api/v1/admin/`): só comandos, e cada um confere a permissão do ato
  **antes** de buscar o Edital — quem não a tem recebe a mesma recusa para qualquer identificador. A
  leitura da trilha exige `auditoria:consultar`.
- **API pública, portal e e-mails**: só o publicado.
