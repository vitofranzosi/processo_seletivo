# 5. Construção e validação funcional dos modelos

*16/12/2026. As evidências estão em [`evidencias/`](evidencias/). Tudo foi feito num banco local,
`ps_modelos`, criado para este trabalho.*

## Como cada modelo foi construído

`scripts/construir_biblioteca.py` percorre, para cada modelo, o caminho que uma pessoa faria nas
telas, com um ator para cada passo e só a permissão daquele passo:

1. o Gestor cria o Processo e o **Edital-base**, marcado no título e na descrição: «Base do modelo
   …», «BASE DE MODELO — NÃO É PROCESSO SELETIVO EM CURSO»;
2. o Elaborador **importa o arquivo-modelo** pela importação oficial (`importar_configuracao`),
   respondendo às decisões da conferência com as respostas do catálogo;
3. o Elaborador **completa a Classificação** e o que mais a importação não traz, pela gravação de
   rascunho da tela (`replace_draft`);
4. **submissão, homologação e publicação**, por três atores, com a autoridade fictícia do banco
   local e a conferência do concurso da Loteria Federal na Caixa;
5. o curador **disponibiliza o modelo** (`disponibilizar`, da `188`), que fixa a versão publicada.

Nenhuma regra foi contornada. As recusas que apareceram durante a construção foram todas do domínio,
e cada uma virou ajuste de configuração ou achado (ver [`06-lacunas-do-gps.md`](06-lacunas-do-gps.md)):

| Recusa do GPS | O que ensinou |
|---|---|
| "A publicação própria exige uma Etapa decisória restrita por modalidade" | O resultado e o recurso da análise documental de todos são os do marco, e não da Etapa |
| "O método declara a extração em 26/06, e as inscrições terminam em 27/06" | O cronograma histórico não deixa tempo entre o fim das inscrições e o sorteio para uma extração da Loteria Federal |
| "O marco enumera uma Etapa sem peso declarado" | Mesmo a Etapa única precisa de peso |
| "A Etapa decisória deve publicar os rótulos do resultado" | A verificação PcD não tem rótulos no edital |
| "A Etapa é eliminatória e o Edital não publicou nota mínima" | "Eliminatória", no edital, é o corte; no GPS, é a nota mínima |

A evidência de cada construção (`evidencias/construcao/<modelo>.json`) guarda o resumo do arquivo
importado, as decisões respondidas, o que a importação deixou de fora e por quê, as advertências da
publicação, o resumo da versão-base e o que a biblioteca mostra do modelo.

## O que a validação conferiu

`scripts/validar_biblioteca.py` aplica cada modelo, pelo comando da biblioteca (`aplicar_modelo`), a
um Edital vazio **de outra Unidade** — a Unidade de teste, registrada no banco local —, e confere:

| Conferência do pedido | Como foi feita |
|---|---|
| Aceitação pelo importador oficial | Na construção: importação sem bloqueio, com o relatório guardado |
| Integridade da configuração | As contagens de 14 coleções da versão-base e do derivado, iguais |
| Aplicação pelo mecanismo nativo | `conferir_modelo` (aplicável, sem deixar linha nem avançar a revisão) e `aplicar_modelo` |
| Independência entre o modelo e o novo Edital | O derivado é alterado e gravado; o resumo da versão-base continua o mesmo; uma segunda aplicação entrega os valores da base |
| Ausência de dados operacionais | Zero linha em todos os modelos do banco que apontam o Edital e não são configuração (inscrição, sorteio, resultado, convocação, publicação…) |
| Remapeamento de identidades e referências | Nenhuma identidade da base no derivado; onze tipos de referência conferidos (marco → Etapa, corte → Etapa governada, desempate → fato, Etapa → Evento, resultado da Etapa → Etapa, critério → documento, documento → Perfil, quadro e sequência → Modalidade do mesmo Perfil…) |
| Integridade das Etapas e dos marcos | Nas contagens e nas referências |
| Coerência dos baremas e das modalidades | Critérios e Regras Normativas nas contagens; a publicação da base já os conferiu |
| Associação dos Eventos do cronograma | Eventos ligados a Etapa como execução e como resultado, contados |
| Publicações próprias das Etapas | Um Evento por papel (convocação, preliminar, recurso, definitiva) em cada Etapa |
| Ausência de Eventos duplicados | Nenhum Evento repetido; um só período de inscrições; todos planejados |
| Convocação para etapas × convocação para vagas | Listadas em separado na evidência: de um lado, o Evento de convocação da verificação e o corte que governa Etapa; do outro, a forma de convocação, a sequência, a reversão e o cadastro de reserva |
| Pendências na composição e na revisão | O que a submissão acusaria no derivado, impeditivo e advertência, por código |
| Prévia do documento | Gerada como a tela a gera; guardada em PDF; páginas e menções ao edital de origem contadas |
| Personalização pelo elaborador | Perfil e Evento renomeados e gravados |

## Resultado

| # | Modelo | Aplicável | Contagens | Identidades em comum | Referências quebradas | Dado operacional | Impeditivos ao nascer | Advertências | Prévia | Situação |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Ingresso em curso por sorteio, sem reserva de vagas | sim | iguais | 0 de 55 | 0 | nenhum | 1 (a extração do sorteio) | 28 | 13 pág. | Validado com limitações documentadas |
| 2 | Chamada pública com cadastro por sorteio e documentos na convocação | sim | iguais | 0 de 44 | 0 | nenhum | 1 (a extração do sorteio) | 4 | 8 pág. | Validado com limitações documentadas |
| 3 | Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação | sim | iguais | 0 de 116 | 0 | nenhum | 1 (a extração do sorteio) | 41 | 20 pág. | Validado com limitações documentadas |
| 4 | Ingresso em curso por análise de títulos, com reserva de vagas | sim | iguais | 0 de 127 | 0 | nenhum | nenhum | 49 | 18 pág. | Aguardando revisão de domínio |
| 5 | Seleção de bolsistas por títulos e entrevista, com vagas por código | sim | iguais | 0 de 117 | 0 | nenhum | nenhum | 28 | 20 pág. | Validado com limitações documentadas |
| 6 | Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação | sim | iguais | 0 de 86 | 0 | nenhum | nenhum | 23 | 18 pág. | Aguardando revisão de domínio |
| 7 | Cadastro de reserva de professores por títulos e prova de desempenho didático | sim | iguais | 0 de 262 | 0 | nenhum | nenhum | 54 | 30 pág. | Aguardando revisão de domínio |
| 8 | Seleção de bolsista de pesquisa ou extensão por carta e entrevista | sim | iguais | 0 de 44 | 0 | nenhum | nenhum | 9 | 7 pág. | Validado com limitações documentadas |

**Pendência legítima não é erro estrutural.** O que o Edital derivado acusa ao nascer se reparte
assim, e a ficha de cada modelo, no catálogo, traz a lista dele:

| Pendência | Natureza | Por que é legítima |
|---|---|---|
| Falta a extração do sorteio (impede a submissão) | da edição | A extração é de cada certame e não acompanha o modelo (FR-9023) |
| Remissão a item, quadro ou seção sem destino | texto do edital de origem | O texto diz "conforme o item 5.4"; o GPS renumera e avisa. É a mais numerosa |
| Anexo citado que o Edital não tem | texto do edital de origem | Os anexos não acompanham o arquivo de configuração |
| Evento em ano diferente do ano do Edital | datas de referência | O cronograma de dois modelos atravessa a virada do ano, como o do edital de origem |
| Prazos de recurso a conferir com o cronograma | da edição | O GPS não liga o prazo do marco ao Evento de recurso |
| Etapa sem Evento de execução | do edital de origem | O cronograma do edital não tem linha para a análise documental |
| Sequência de convocação não declarada; ampla concorrência não declarada como lista | do edital de origem | O edital de sorteio com reserva não as declara |
| Perfil só de cadastro de reserva | da família | É o que os cadastros de reserva são |
| Quadro diferente do percentual publicado | do edital de origem | O 154/2025 dá 3 vagas à lista PcD onde 5% daria 2 |

## Conferência na interface, com dados fictícios

Além dos roteiros, dois modelos foram aplicados pela própria tela de composição, num servidor local
sobre o mesmo banco (entrada `biblioteca-de-modelos` do `.claude/launch.json`):

- **A biblioteca** lista os oito modelos, com as características que o GPS deriva do conteúdo, e o
  detalhe de cada um diz o que vem, o que se revê e o que não vem.
- **"Partir de um modelo da instituição"**, num Edital vazio do Cefor: o detalhe diz "Pode ser usado
  neste Edital"; a aplicação leva à etapa Identificação com o banner do modelo, a lista do que
  revisar (52 informações, no modelo de sorteio com reserva) e o aviso de que a extração não veio.
- **"Simular sorteio"**, na etapa Classificação, sobre o modelo de sorteio com reserva: 80 inscritos
  fictícios, três listas sorteadas com a mesma semente, faixa de cada lista igual às vagas do quadro
  mais 15 suplentes, concorrência concomitante e reversão só por esgotamento — o que o edital de
  referência manda. Texto em
  [`simulacao-do-sorteio-com-reserva.txt`](evidencias/interface/simulacao-do-sorteio-com-reserva.txt).
- **"Simular classificação"**, sobre o modelo de títulos e entrevista: a jornada em dois marcos, a
  faixa final de uma vaga mais nove suplentes, e um achado útil a quem vai usar o modelo — com
  desfecho de empate estrito e dois critérios de desempate, um empate residual na última posição
  impede o corte. Texto em
  [`simulacao-da-classificacao-por-titulos-e-entrevista.txt`](evidencias/interface/simulacao-da-classificacao-por-titulos-e-entrevista.txt).

## O que não foi feito

- **A simulação do andamento inteiro** — inscrições, congelamento, sorteio de verdade, avaliação por
  comissão, resultado, recurso, convocação — não foi executada. Exigiria publicar cada derivado e
  conduzir o certame com o relógio adiantado. A simulação feita é a que o GPS oferece a quem compõe
  (as prévias do sorteio e da classificação), em dois dos oito modelos.
- **Os outros seis modelos não foram abertos na interface**; foram validados pelos roteiros.
- **A sessão com a equipe** (SC-3130 da `188`: um elaborador escolhe e aplica o modelo certo em
  cinco minutos) continua pendente, e é ela que valida os nomes e as finalidades.
- **A revisão de domínio** dos três modelos que a aguardam.

## Sobre o banco local

Os oito Editais-base estão publicados em `ps_modelos`, e por isso aparecem na vitrine pública
**daquele banco**, com inscrições que abririam em 2027. É consequência da arquitetura — o modelo é
um Edital publicado — e a razão de o banco ser local e de os Editais se dizerem base de modelo. Em
produção, o mesmo caminho publicaria um Edital que o público vê e em que se inscreve: está em
[`06-lacunas-do-gps.md`](06-lacunas-do-gps.md) e em
[`07-disponibilizacao.md`](07-disponibilizacao.md).
