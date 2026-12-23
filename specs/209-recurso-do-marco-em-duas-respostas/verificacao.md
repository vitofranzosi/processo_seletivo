# Verificação: O recurso do marco em duas respostas

Feita em 22/12/2026, na branch `claude/recurso-do-marco-duas-opcoes-d7b6f2`, sobre a `main` em `ab90453a`. A
branch foi depois rebaseada sobre `37e1f8c0`, que só acrescentou documentação (a Visão do Sistema e as Novidades
da `206`); os guardiões de citação, do README e das Novidades foram repetidos sobre ela.

## Suíte

Contra PostgreSQL, em quatro partes ao mesmo tempo, cada uma com o seu banco (`make test-pg DB_NAME=ps_209`),
com o grupo `assistente` e sem o `navegador`.

| Rodada | Passando | Pulados | Falhas e erros | O que aconteceu |
|---|---|---|---|---|
| 1 | 26.261 | 51 | 57 e 27 | a publicação passou a recusar o marco que cala, e os cenários que o publicavam caíram |
| 2 | 26.392 | 51 | 3 e 7 | restavam cenários que recorrem sem prazo declarado, e a escrita de "envelhecer" dentro de transação |
| 3 | 26.401 | 51 | 1 e 0 | uma asserção sobre o campo oculto da unidade, que mudou de lugar no cartão |
| 4 | 26.402 | 51 | nenhuma | a rodada inteira depois da última correção, em 1.028 s |
| 5 | **26.408** | **51** | **nenhuma** | a rodada inteira depois das correções da revisão do código, em 1.059 s |

As causas da primeira rodada, e o que se fez de cada uma — nenhuma delas corrigida caso a caso:

| Causa | O que se fez |
|---|---|
| Marcos montados à mão, sem a declaração, em dezenas de arquivos | `levar_a_publicacao` e `tests/fixtures/legado.py` respondem "não cabe" no marco que **não traz a chave** (`com_o_recurso_respondido`); a chave presente com `None` continua recusada, de propósito |
| Cenários que recorrem pelo comando sobre o marco que calava | `cenario_julgavel`, `montar_marco_com_barema` e os cenários do portal declaram `cabe_recurso()` |
| Cenários que recorrem e depois publicam o definitivo, ou encerram | `cenario_julgavel` entrega o prazo já vencido — a divulgação e a peça recuam dez dias (`envelhecer_a_publicacao`, `recuar_o_recurso`) —, salvo quando o teste pede a janela ou recorre de novo |
| O Edital publicado em silêncio, que é o do acervo de homologação e o do corpus do piloto do assistente | `publicando_em_silencio()` e `montar_marco(janela_recursal=SEM_RESPOSTA)` tiram a recusa do caminho, como `legado.py` já fazia com outras regras |
| O modelo sintético da `201`, com os dois marcos calados | os marcos passaram a responder, e o arquivo foi regerado pelo roteiro dele |
| O orçamento de consultas da confirmação do encerramento do Processo | de 158 e 155 para 149 e 146: saiu a advertência do prazo não declarado, que relia a publicação e o conteúdo por recorte |
| Testes que fixavam as três opções, a declaração do definitivo e a guarda da Retificação | reescritos para a regra nova, um a um, com a razão no docstring |

Também passam: `ruff check`, `ruff format --check`, `manage.py check` e `makemigrations --check` — nenhuma
migration —, e os casos de JavaScript, que a suíte roda.

**Um aviso sobre as minhas leituras parciais.** Entre a primeira e a segunda rodada, as repetições por arquivo
listavam só as falhas, e não os erros de setup (`-rf` no lugar de `-rfE`). Os 27 erros da primeira rodada
só foram tratados quando a segunda os mostrou. Daí em diante as duas listas saem juntas.

## A matriz do achado, com as duas respostas

O teste descartável do achado virou `tests/integration/recursos/test_matriz_do_recurso_por_sorteio.py`: um
Edital por sorteio, pelo caminho real — rascunho, publicação, relação congelada, sorteio constituído, resultado
divulgado —, uma vez com cada resposta. Cada linha é uma asserção.

| | Cabe, em 2 dias | Não cabe |
|---|---|---|
| Documento do Edital, "Como recorrer?" | "no prazo de 2 (dois) dias corridos, contados da divulgação desse resultado" | "Não caberá recurso contra o resultado de “Sorteio público”" |
| Página pública do resultado | "Prazo de recurso aberto, de … até …" | nada |
| Página pública do Edital | "recurso até …" | nada |
| Área do candidato | "pode recorrer até …" e "Recorrer de um resultado" | sem ação |
| Formulário de recurso | abre | volta ao acompanhamento |
| Interposição | aceita, com a abertura e o encerramento gravados | recusada: `appeal_not_provided` |
| 400 dias depois | recusada: `appeal_window_closed`, nomeando os 2 dias | recusada: `appeal_not_provided` |
| Contra o resultado definitivo | não reproduzida: o recurso pendente segura o definitivo | recusada: `appeal_not_provided` |
| Fila da comissão | "Dentro do prazo" | vazia |
| Publicar o definitivo | espera o prazo e o recurso | sai sem esperar, e sem declaração nenhuma |
| Encerrar o Edital | impedido pelo prazo em curso e pelo recurso | nenhuma frase sobre recurso |

A terceira coluna do achado — o marco que cala — não se publica mais. O que resta dela é o conteúdo já
publicado em homologação, e `tests/integration/recursos/test_janela.py` o confere: a ação não aparece, a
interposição é recusada no dia e 400 dias depois, e nenhuma peça nasce sem prazo.

## No navegador

Banco de demonstração novo (`make preparar` e `seed_demo`, em `ps_209_demo`), como elaboradora, a 1280 px e a
375 px.

| O que se fez | O que se viu |
|---|---|
| Rodar o `seed_demo` | Todo Edital que o comando publica continua publicando, com as Retificações e o sorteio; o 76/2027 fica em elaboração, como sempre ficou — o cronograma copiado já venceu. Nenhum marco semeado cala |
| Abrir o PDF do Edital 01/2026 | "7. Como recorrer?" traz as duas frases: o Perfil DOC-INFO em 5 dias corridos, e "Para o Perfil TEC-LAB — não caberá recurso…". Antes, o TEC-LAB não dizia nada |
| Abrir o passo Classificação do Edital 76/2027 | A tabela do conjunto diz "cabe, em 5 dias" e "não cabe" na coluna Recurso |
| Abrir o cartão do Perfil DOC-INFO | A pergunta "Cabe recurso contra o resultado deste marco? *" está à vista, entre o arredondamento e a combinação, com a resposta gravada marcada e o prazo logo abaixo dela |
| Acrescentar um marco | A pergunta nasce com as duas respostas e nenhuma marcada, fora de bloco recolhido |
| Gravar o rascunho sem responder | Grava. A etapa lista "IMPEDE — O marco DOC-INFO, do Perfil DOC-INFO, não diz se cabe recurso contra o resultado. Responda, no cartão do marco…", e a tabela diz "falta responder" e "3 pendências" |
| Abrir a Revisão | A linha do recurso diz "falta responder se cabe recurso — o Edital não publica sem a resposta", ao lado de "Não caberá recurso…" e do prazo de 5 dias dos outros marcos; o impeditivo tem "Corrigir em Classificação" |
| Abrir "Submeter para revisão" | A tela mostra o impedimento e não oferece o botão de confirmar |
| Ver o cartão a 375 px | Sem rolagem horizontal; os rótulos quebram em linhas |

**O que a tela ensinou.** O primeiro rótulo dizia também de quando o prazo conta, e quebrava em duas linhas a
1280 px. A frase passou para o rótulo do prazo — "Prazo, em dias corridos, contados da divulgação do
resultado" —, e cada resposta coube numa linha.

**O que não foi visto no navegador.** A tela da Retificação com as duas respostas no nascimento e a publicação
do definitivo sem o campo da declaração estão provadas pelos testes de interface, sobre o HTML que a view
devolve, e não por clique: o banco de demonstração não tem Edital publicado em silêncio.

## O modelo de referência do bolsista

`v2.json` difere de `v1.json` em dois pontos: a declaração do marco e o efeito esperado do recurso na
verificação. A versão 1 continua no pacote, com os dois resumos intactos. A prévia do derivado da versão 2 tem
7 páginas, como a da 1, e ganha a seção "9. Como recorrer? — Não caberá recurso contra o resultado de
“Classificação pela entrevista”." O registro é
[bolsista-por-carta-e-entrevista-v2.md](../../doc/revisao-de-dominio-dos-modelos-de-referencia/bolsista-por-carta-e-entrevista-v2.md),
e a aprovação é do usuário, no merge.

## Revisão do código

Feita depois de o PR estar aberto, a pedido do usuário ("fez code review?"), sobre o diff inteiro da branch
contra a `main`. Antes dela, o que havia era a suíte e a conferência no navegador — e nenhuma das duas lê
o que **sobrou** da regra antiga. A revisão achou quatro defeitos a corrigir antes do merge; os quatro
estão corrigidos, cada um com um teste que falha sem a correção.

| O que a revisão achou | O que se fez | Teste |
|---|---|---|
| "Aplicar aos demais Perfis", na Retificação, ainda recusava levar o "não cabe" ao marco sem resposta: era uma segunda cópia da guarda da `048`, em `publicacoes/domain/aplicacao.py`, que a retirada de `changes.py` não alcançou. Num Edital de homologação com 16 Perfis, a resposta teria de ser declarada marco a marco | a declaração nasce com a resposta da origem, qualquer das duas; a negativa nasce sem prazo | `test_a_declaracao_de_recurso_nasce_com_a_resposta_da_origem` (reescrito de `test_a_janela_nasce_so_concedendo`) |
| O impeditivo levava ao título da etapa Classificação, e não à pergunta do marco, como a FR-11310 pede — e a etapa mostra um Perfil por vez | a legenda da pergunta leva a identidade do marco, e a pendência aponta para ela, na Revisão e na própria etapa | `test_a_pendencia_leva_a_pergunta_daquele_marco_na_etapa_e_na_revisao` |
| A recusa da Retificação mandava responder "no cartão do marco" e dizia que "o Edital não publica" — numa tela sem cartão, sobre um ato que é a Retificação | a conferência recebe o ato, e a frase da Retificação diz onde se declara ali | `test_na_retificacao_a_recusa_diz_onde_se_declara_ali` |
| Com o marco removido por Retificação depois de divulgado, o candidato era recusado **dentro** do prazo que a divulgação citou: o conteúdo vigente não tinha marco lendo a Etapa, e a recusa nova do recurso sem prazo tomava o lugar da peça sem prazo de antes | sem marco no vigente, a interposição procura os marcos pela versão que a divulgação vigente de cada um citou | `test_removido_o_marco_o_prazo_que_a_divulgacao_citou_continua_valendo`, que falha sem a correção com `appeal_not_provided` |

O último entrou na spec como caso-limite. Depois das quatro correções: `ruff check` e `ruff format --check`
verdes, e a rodada 5 da suíte, inteira, sem falha.

**No navegador, depois da revisão** (banco `ps_209_demo`, Edital 76/2027 em elaboração, como Elaborador): na
Revisão, o impeditivo do marco DOC-INFO leva a `…/compor/classificacao#recurso-do-marco-<id do marco>`; a
etapa abre o cartão daquele Perfil com a pergunta "Cabe recurso contra o resultado deste marco?" no meio da
tela, e a pendência da própria etapa traz o link "Ir para a pergunta". **Não vistos no navegador:** a frase da
recusa na Retificação e o "aplicar aos demais Perfis" com a negativa — só pelos testes.

## O que fica pendente

- **Do usuário, no merge:** a versão 2 do modelo do bolsista (D-007). O Edital 47/2025 cala sobre recurso; o
  derivado passa a dizer que não cabe.
- **Humano:** a SC-5104 — alguém que elabora Editais ler o cartão e dizer o que acontece em cada resposta.
- **Em homologação:** os Editais já publicados com marco sem resposta deixam de receber recurso novo. A
  próxima Retificação de cada um precisa declarar o recurso de cada marco, mesmo que trate de outra coisa. As
  peças já interpostas sem prazo continuam na fila, como estavam.
- **A leitura do conteúdo já publicado mudou**, e isso tensiona o Princípio II. Está em *Complexity Tracking*
  do plano, com a premissa — não há produção — que o usuário deu em 22/12/2026.

## Depois do merge

A regra das Novidades é que a nota só entra com o PR na `main`. Ficam para o PR de documentação que acompanha
o merge:

**1. A nota das Novidades**, em `backend/processo_seletivo/novidades/novidades.toml`. Rascunho, a conferir
contra `doc/curadoria-das-novidades.md` — sem a palavra "marco", que a curadoria veda:

```toml
[[nota]]
id = "recurso-em-duas-respostas"
data = 2026-12-22  # o dia do merge
categoria = "melhoria"
relevancia = "relevante"
titulo = "Diga no Edital se cabe recurso, vendo o efeito de cada resposta"
resumo = """
Na Classificação, você responde se cabe recurso contra cada resultado: sim, com o prazo, ou não. Cada
resposta diz o que o candidato poderá fazer e o que o Edital publica, e acabou a opção que parecia
"sem recurso" e aceitava recurso sem prazo.
"""
exemplo = """
No Edital 3/2027, por sorteio, você marca "Não cabe recurso". O PDF publica que não cabe, o candidato não
vê a opção de recorrer, e o resultado definitivo sai sem pedir declaração de prazo.
"""
documentacao = "classificacao"
prs = []  # o número do PR da 209
specs = ["209"]
```

**2. A Visão do Sistema** (`docs/visao-sistema/index.html`), que descreve o estado anterior em cinco trechos,
e o `CHANGELOG-2026-12.md` dela:

- o roteiro "Definir a classificação", que manda marcar "Admite recurso, no prazo abaixo";
- a tabela de campos do marco, com "Admite, com prazo em dias corridos · Não admite por esta via · Não
  declarar nada";
- o parágrafo das "três respostas distintas" do recurso;
- "Sem janela de recurso computável, o definitivo exige a Declaração de encerramento do prazo recursal";
- a linha "Prazo recursal não declarado", na tabela do que adverte ao encerrar.

**3. Achado registrado, fora do escopo.** A página pública do resultado não diz nada quando o Edital declara
que não cabe recurso; diz o prazo quando cabe. O documento do Edital diz. Não foi alterado aqui — a página
pública do resultado não estava no pedido —, e está registrado, como pergunta de produto, no fim do
[achado](../../doc/achado-recurso-oferecido-no-silencio-do-marco.md).
