# Research: A planilha de matrícula só com quem foi aceito (219)

Lido na `origin/main` em `2e4eab76`, em 24/12/2026.

## D-001 — A planilha lê o seletor da formalização, e não uma cópia dele

**Decisão**: `matriculas/application/populacao.py` chama `aptos(edital, definicao=None, com_exportacoes=False)`, de
`formalizacao/application/conjunto.py`, e fica com quem tem a convocação naquele marco. Sem definição de documentos, a
função devolve só as pessoas, sem ler documento nenhum.

**Por quê**: a FR-12260 pede o mesmo conjunto. Um seletor só não diverge; dois seletores com teste de igualdade divergem
no caso que o teste não tem.

**A dependência cabe.** A `matriculas` é ponta: lê todos e ninguém a lê (`tests/test_matriculas_e_ponta.py`). A
`formalizacao` não a importa, e por isso não há ciclo.

**Alternativas recusadas**:

- *Repetir a regra em `matriculas`*, sobre `desfecho_de` e os desfechos que incluem. São vinte linhas, e a de "chamada mais
  recente" é a que mais fácil divergiria: a versão de hoje não a tem.
- *Levar o seletor para `convocacao/application/selectors.py`.* É o lugar melhor, porque a regra é da convocação. Mexe em
  `conjunto.py`, que a 218 e a 220 usam ao mesmo tempo. Fica como sugestão para depois das três.

## D-002 — Quem está de fora se decide pelas convocações do marco

Para cada pessoa com convocação vigente no marco que não está entre os aptos dele:

| Situação | Razão mostrada |
|---|---|
| renúncia à espera de registro | *renúncia à vaga à espera de registro* (a de hoje) |
| alguma convocação do marco sem desfecho | *convocação ainda sem decisão* |
| nenhuma em aberto, e alguma com aceite ou regularização | *o aceite não vale mais por este marco, porque a convocação mais recente é outra* |
| só desfechos que excluem | não aparece: saiu do certame |

As linhas valem nesta ordem, para quem tem ao menos uma convocação do marco em aberto ou com aceite. A renúncia vem
primeiro, porque é ela que a comissão tem a registrar. Quem só tem desfecho que exclui nunca aparece, nem com renúncia.

**O terceiro caso é real.** A mesma pessoa pode ser chamada por duas listas do curso, aceitar numa e não atender na outra
(`tests/fixtures/duas_listas.py`). Pela FR-3669 da `117`, vale a chamada mais recente. Se foi a que ela não atendeu, ela
some do pacote dos documentos, embora ocupe a vaga da primeira lista. A planilha de hoje a levava.

**Achado, e não escopo**: a regra da `117` parece errada para esse caso. Esta feature segue a `117`, para os dois destinos
não divergirem, e **mostra** a pessoa, para ela não sumir em silêncio. Corrigir a regra corrige os dois de uma vez.

## D-003 — A contagem vai no rótulo da população, sem migration

**Decisão**: `GeracaoDeArquivo.populacao_rotulo` passa a guardar o rótulo seguido de *"(fora do arquivo: 3)"*, quando há
alguém de fora. O texto é cortado para caber nos 255 caracteres da coluna, sempre preservando a contagem.

**Por quê**: o campo existe para quem lê o registro meses depois saber que conjunto foi exportado, e "quantos ficaram de
fora" é parte disso. Nenhum código lê o campo de volta.

**Alternativa recusada**: uma coluna `quantidade_fora_do_arquivo`, nula nas gerações anteriores. É mais limpa para
consultar e custa uma migration numa tabela append-only, sem consulta que a use. Se um relatório precisar do número, a
coluna é o caminho.

## D-004 — A assinatura da prévia não cobre quem ficou de fora

A assinatura responde se o arquivo é o que foi conferido. Indeferir alguém em aberto não muda o arquivo, e recusar o
download por isso obrigaria quem exporta a reler o resumo a cada decisão da comissão. Registrar ou desfazer um aceite muda
as linhas, e a recusa acontece sem código novo.

## D-005 — A hora institucional

`TIME_ZONE` é `America/Sao_Paulo`, e o banco guarda UTC. `strftime` direto sobre o instante escreve UTC. O nome do arquivo
e o rótulo do resultado divulgado passam por `timezone.localtime`. O segundo não estava no relatório: é o mesmo defeito, no
mesmo módulo, e mostra o dia seguinte para o que foi divulgado depois das 21h.

## D-006 — Uma leitura por composição

`compor` lia a população duas vezes: uma para o arquivo e outra para quem ficou de fora. Um desfecho entre as duas daria
uma pessoa em nenhum dos lados, ou nos dois. Uma função devolve os dois lados da mesma leitura.
