# Verificação — 206 · Telefone obrigatório no envio da inscrição

Feita em 22/12/2026, na worktree `candidate-phone-required-c43b3e`, sobre a `main` em `5506cbf9`.

## Na suíte

`make lint check` sem apontamento, e `makemigrations --check` sem mudança: não há migration.

`make test-pg`, contra PostgreSQL, com 4 workers e o grupo `assistente` instalado, sem o `navegador`:
**25 557 passaram, 49 pulados, nenhuma falha**, em 1697 s, com outra suíte dividindo o cluster. São 57
casos a mais que na primeira passada, que rodou antes de os arquivos novos de teste existirem. A suíte
de antes da feature não foi medida nesta worktree.

A primeira passada, com a regra já ligada e antes dos ajustes, teve 6 falhas em 25 500: cinco casos
que seguiam da tela para a revisão sem telefone, e que agora o informam; e um do guardião de
acessibilidade, por uma classe usada sem a base dela, trocada por um seletor de tipo.

## Na revisão de código

Feita depois da implementação, no mesmo dia, sobre o diff inteiro. Dois achados pediam correção antes
do merge, e os dois foram corrigidos:

1. **A jornada de navegador do Requerimento quebraria no CI.**
   `tests/navegador/test_jornada_do_requerimento.py::test_da_vitrine_ao_comprovante_sem_o_voltar`
   aciona "Revisar inscrição" sem preencher o telefone. Ela só roda com o grupo `navegador`, que o CI
   instala e esta worktree não tinha: nas duas suítes acima ela estava entre os 49 pulados, e a suíte
   verde não a viu. O teste passou a preencher o telefone, o grupo foi instalado, e as jornadas
   passaram a rodar aqui.
2. **O número brasileiro escrito com `+55` era embaralhado e recusado.** A máscara cortava os onze
   primeiros dígitos e mostrava `(55) 27999-9900`. O código do país agora sai antes, no servidor e no
   script, só quando vem com o `+`; o campo pede `tel-national` e aceita vinte caracteres. Conferido no
   navegador: `+55 27 99999-0000`, `+55 (27) 99999-0000` e `+55 27 3333-4444` viram o número nacional;
   `55999990000` continua sendo o DDD 55.

Depois das correções, com o grupo `navegador` instalado: `make lint check` sem apontamento; as
jornadas de `tests/navegador` com os diretórios tocados, **3 231 passaram, 2 pulados, 1 falha
esperada**; e a suíte inteira, **25 690 passaram, 27 pulados, 1 falha esperada e 1 erro**, em 1000 s.

### O erro, que não se repetiu

`tests/integration/ocupacao/test_nao_preenchida.py::TestRecusas::test_sem_fundamento` errou **na
montagem do cenário**, com `no_effective_version` ("não havia conteúdo vigente para este Edital no
instante consultado"). O arquivo não é tocado por esta feature e não passa pelo envio de inscrição.
Rodado sozinho, passou três vezes em três (18 de 18); o diretório `tests/integration/ocupacao`, em
paralelo com `tests/performance`, passou duas vezes em duas (314 de 314). Nas duas suítes inteiras
anteriores ele não tinha aparecido. **Não foi reproduzido nem explicado**: fica registrado como
intermitente, e não foi investigado além disso.

## Depois de trazer a `main`

A `main` andou 19 commits durante o trabalho, e a `205` (o município na inscrição) entrou mexendo
nos mesmos arquivos. A `main` foi trazida para a branch em `fe586932`, com conflito em oito arquivos.
A única decisão foi de ordem: no envio, a recusa do telefone vem antes da do município; na tela, as
duas saem juntas, como a `205` já fazia com a recusa de formato. Três arquivos de teste da `205`
enviavam inscrição sem telefone e passaram a informá-lo.

A suíte inteira sobre o resultado, com o grupo `navegador`: **26 024 passaram, 27 pulados, 1 falha
esperada, nenhuma falha e nenhum erro**, em 1441 s. O erro intermitente da rodada anterior não
voltou a aparecer.

## No navegador

Servidor da entrada `telefone-206` (porta 8206), banco `ps_206` semeado pelo `seed_demo`, candidata
de teste entrando por código de acesso no Edital 01/2026, que tem as inscrições abertas e pede o
Requerimento de Matrícula na inscrição.

| O que | Como | Resultado |
|---|---|---|
| O campo é obrigatório e diz para quê | "Sua inscrição" aberta pela vaga | rótulo "Telefone *", sem "opcional"; a frase da finalidade 8 px abaixo do campo; `required` |
| Seguir sem telefone, pelo navegador | "Revisar inscrição" com o campo vazio | a página não muda, o foco vai para o campo, e a frase do navegador é a do contrato, com o exemplo de formato |
| Guardar a modalidade sem telefone | troca da modalidade com o campo vazio | "Escolha guardada. A lista de documentos foi atualizada.", sem recusa |
| Seguir sem telefone, pelo servidor | envio do formulário sem a validação do navegador | a tela volta com a recusa junto ao campo, `aria-invalid`, o foco no campo e a modalidade escolhida guardada |
| DDD que não existe | `(00) 99999-0000` | recusa "Confira o telefone…", o digitado continua no campo, `aria-invalid` mantido |
| Telefone válido | `27999990000` digitado | a máscara forma `(27) 99999-0000`; segue para a revisão, que mostra a linha "Telefone" |
| Revisão de rascunho sem telefone | telefone apagado no banco, revisão recarregada | "Telefone — Falta informar. Informar em Sua inscrição", com o link para `#telefone`; o aviso "Falta informar um telefone válido."; nenhum formulário de envio |
| Largura de celular | 375 × 812 | a página tem 375 px de largura de rolagem: não rola de lado; o campo tem 240 px e a finalidade ocupa duas linhas |
| Detalhe na gestão, com telefone | inscrição enviada do Edital 51, como Gestor | "Telefone (27) 99999-0001" |
| Detalhe na gestão, sem telefone | o rascunho da candidata de teste | "Telefone Não informado" |
| Console | as telas acima | nenhum erro, nenhuma violação da política de conteúdo |

### Um defeito achado e corrigido aqui

O script da máscara refazia a marca de erro do campo ao carregar, pelo comprimento do número. Com
isso apagava a marca que o servidor põe em duas recusas: a do telefone ausente e a do DDD que não
existe, que o script nem conhece. A suíte não o via, porque não roda o script. Corrigido em
`telefone.js`: a marca é do servidor até a pessoa mexer no campo.

## O que o navegador não cobriu

- **O ponto de partida do telefone** (história 3): a candidata de teste não tinha inscrição enviada
  no banco de demonstração. Está coberto pela suíte (`test_telefone_de_partida.py` e os casos do
  Requerimento em `test_telefone_na_inscricao.py`).
- **O envio até o comprovante**: o Edital 01 exige o Requerimento e dois arquivos, e o painel não
  anexa arquivo. Está coberto pela suíte (`test_envio_sem_telefone.py`).
- **Leitor de tela**: conferidos os atributos (`aria-required`, `aria-invalid`, `aria-describedby`),
  e não a leitura em voz.

## O que só se afere em uso

- **SC-4806**: a comissão encontrar telefone para todo convocado na primeira chamada de suplentes de
  um Edital aberto depois desta mudança.
- **Quantas inscrições enviadas em produção estão sem telefone**: não foi medido.

## Fora do GPS

A finalidade do telefone precisa entrar em onde a instituição registra o tratamento de dados
pessoais (resposta 5 de "Operação e ajuda" da spec). Não foi feito: é de quem responde pelos dados na
instituição.
