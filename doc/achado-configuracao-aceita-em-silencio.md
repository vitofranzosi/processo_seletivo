# Achado — configuração do Edital que o GPS aceita em silêncio

Encontrado em 17/12/2026, ao investigar um relato da equipe do Cefor sobre o Edital 101/2026 (UAB,
Processo 97/2026), em `gps.cefor.cefetes.br`. A leitura foi feita em modo somente leitura, na gestão e
na página pública, e conferida no código em `e9c017ee`.

> **Não vira escopo por estar escrito aqui.** Priorizar é do usuário.

## O relato e o diagnóstico

A equipe relatou três sintomas:

1. o avaliador registrou "Indeferido" no parecer da Prova de Títulos, e a consolidação deu
   **Habilitada** a todos;
2. o resultado da Prova de Títulos não foi divulgado;
3. no período de recurso do cronograma, o candidato não via nem o resultado nem o link para recorrer.

**Nenhum dos três é defeito de código.** Todos vêm da configuração do Edital:

- **Prova de Títulos.** Foi cadastrada como etapa pontuada, eliminatória e classificatória, com nota
  mínima **0**. Toda nota é ≥ 0, então todos ficam habilitados (`resultados/domain/regra.py`,
  `consequencia`). O parecer é texto livre e não decide nada na forma pontuada.
- **Classificação.** O perfil tem um único marco, a "Classificação final", que enumera a Prova de
  Títulos **e** a Prova de Desempenho Didático. Sem nota da segunda, ninguém recebe posição, e não há
  `PublicacaoResultado` a emitir. Sem publicação, `resultados_visiveis` e `objetos_recorriveis` não
  devolvem nada ao titular, e por isso não aparece o link de recurso.
- **Etapas a mais.** Recurso e convocação foram cadastrados como **etapas**: "Análise de recurso da
  prova de título", "Convocação para entrevistas…" e "Análise de recurso contra a entrevista…".
- **Verificação PP.** A etapa "Entrevistas para verificação da autodeclaração" é decisória e restrita
  à PPIQ, mas **não** está marcada como eliminatória, e as publicações próprias estão em "Não".

A equipe recebeu um tutorial com as telas. O que fica registrado aqui é o que o **produto** poderia
fazer para que essa configuração não passasse despercebida. Ordem aproximada de gravidade.

> **M-1, M-2, M-5 e M-6 resolvidos em 26/12/2026** (225, FR-12715 e FR-12719). A Revisão avisa, sem
> impedir, as três configurações; a ajuda da Mesa diz que o parecer não defere nem indefere.
> A Revisão avisa também a verificação que vem depois da Etapa que o corte alimenta: ali o
> indeferimento não tira ninguém da reserva (164, FR-7027), e é o caso de dois modelos do GPS.

> **M-3 e M-4 resolvidos em 26/12/2026** (225, FR-12750 e FR-12751). O portal não mostra como passo do
> candidato a Etapa sem efeito, salvo a que declara efeito sobre a pessoa; e o Evento ligado à
> publicação própria da Etapa diz "Aguardando publicação" enquanto o ato não existe.

## M-1 — A verificação da autodeclaração publica sem efeito nenhum

**O que se observou.** Uma etapa decisória, restrita a uma modalidade e não eliminatória passa pela
publicação. `impedimento_da_regra` a classifica como `regra_insuficiente` ("a Etapa é decisória e o
Edital não publicou o efeito da decisão desfavorável"). Mas `_quem_exige_o_resultado` só recusa a
publicação quando um marco consome o resultado da etapa, e nenhum marco consome uma etapa restrita. O
resultado é um Edital publicado em que o indeferimento na heteroidentificação **não tira ninguém da
reserva**, e a etapa nunca se consolida.

**Por que importa.** É a única das seis que tem consequência jurídica para o candidato, e a falha só
apareceria no dia das entrevistas.

**O que resolveria (opções).** Recusar na publicação a etapa restrita e decisória sem caráter
eliminatório, ou ao menos advertir na Revisão. Uma alternativa é perguntar o efeito do indeferimento
ao marcar a restrição, e não só depois de marcar "Eliminatória".

## M-2 — Etapa "sem efeito no GPS" só é apontada depois de publicado

**O que se observou.** O painel do Edital publicado mostra a "Atenção": *"… estão declaradas no
Edital, e nenhum ato do GPS depende do resultado delas"* (`interface/providencias.py`, a partir da
expectativa de `interface/andamento.py`). Pela leitura do código, a Revisão, que vem antes da
publicação, não mostra esse aviso. Isso não foi conferido na tela. Depois de publicado, a Retificação
não remove etapa (`stages/id` e `stages/order` são estruturais em `editais/domain/mutabilidade.py`).

**O que resolveria (opções).** Levar o mesmo aviso à Revisão. A Revisão poderia também nomear o
padrão mais comum: etapa cujo nome começa por "Análise de recurso", "Convocação" ou "Resultado". Essa
segunda parte é heurística, e a decisão sobre ela é do produto.

## M-3 — O candidato lê etapas sem efeito como "falta um passo seu"

**O que se observou.** `portal/passo_da_etapa.py` lista **toda** etapa restrita que alcança a
inscrição e cujo resultado o titular não vê. O candidato PP do Edital 101 lê *"Também falta um passo
seu: Análise de recurso contra a entrevista…"*, que é trabalho da comissão, e não dele.

**O que resolveria (opções).** Não oferecer como passo do candidato a etapa que o andamento classifica
como `SEM_EFEITO`. Corrigir a configuração resolve no Edital, mas o portal continuaria afirmando ao
candidato uma tarefa inexistente sempre que a configuração vier errada.

## M-4 — O cronograma público afirma pela data o que só o ato produz

**O que se observou.** A página pública mostrava *"✓ Resultado preliminar da Prova de Títulos"* e
*"Acontecendo agora: Período de envio de recursos da Prova de Títulos"* sem nenhuma publicação de
resultado e sem nenhum objeto recorrível. A fase do evento sai só do relógio (`editais/domain/
calendario.py`; classes em `portal/leitura.py`, `CLASSE_DA_FASE`).

**Por que importa.** Foi o que levou a equipe e o candidato a esperar o link de recurso. O candidato
lê "acontecendo agora" e não encontra como recorrer.

**O que resolveria (opções).** Para os eventos que têm um ato associado (os da publicação própria da
`185` já têm o papel na etapa), mostrar "aguardando publicação" em vez de "✓" ou "acontecendo agora"
enquanto o ato não existir. Para os eventos sem vínculo, o cronograma não tem como saber. Uma saída
mais simples é a página pública dizer, no período de recurso, que o recurso se faz pelo acompanhamento
quando houver resultado publicado.

## M-5 — O parecer da etapa pontuada parece uma decisão

**O que se observou.** Na Mesa, o campo "Parecer" da etapa pontuada aceita qualquer texto, e a ajuda
diz *"Registre o que fundamenta a pontuação"* (`interface/templates/interface/mesa_inscricao.html`).
A avaliadora escreveu "Indeferido", que é o rótulo de uma decisão, e esperava que ele valesse. A
ficha concluída mostra "PARECER: Indeferido" como se fosse o resultado.

**O que resolveria (opções).** Uma linha na ajuda da etapa pontuada: *"O parecer não defere nem
indefere: quem decide é a nota comparada à mínima"*. Ou advertir quando o texto do parecer for um dos
rótulos de decisão publicados no Edital.

## M-6 — Eliminatória com nota mínima 0 é aceita

**O que se observou.** A recusa de `impedimento_da_regra` cobre a etapa eliminatória **sem** nota
mínima, mas não a eliminatória com mínima 0, que não elimina ninguém. É o caso do Edital 101, e é
plausível que venha de modelo copiado (o 101 foi iniciado a partir do Edital 100/2026).

**O que resolveria (opções).** Advertir na Revisão: *"eliminatória com nota mínima 0 não elimina
ninguém"*. Recusar seria afirmar norma, porque um Edital pode querer exatamente isso.

## M-7 — A classificação esquecida na elaboração não tem conserto

**O que se observou.** A Retificação não acrescenta marco. Não há `fragmento-retificacao-marco`, e
`tests/integration/editais/test_derivacao_nao_alcanca_o_declarado.py` prende essa ausência; a
mutabilidade de `classificationMilestones/stages` diz que *"o caminho para mudar o que se mede é
declarar marco novo"*. No Edital 101, o resultado preliminar da Prova de Títulos, que o texto do
próprio Edital promete (convocar os 4 mais bem classificados nos títulos), não tem como ser publicado
pelo GPS.

**O que resolveria (opções).** Admitir na Retificação o acréscimo de marco **novo** enquanto nenhuma
ordem do perfil tiver sido emitida. Nenhum ato dependeria dele, e a guarda da derivação continuaria
valendo para marco já declarado. É decisão de norma: a Constituição trata a publicação como ato
imutável, e acrescentar marco muda o que o Edital promete ao candidato.

## O que não foi verificado

- Se a Retificação aceita, na tela, marcar a etapa PP como eliminatória e ligar as publicações
  próprias depois da publicação. As regras (`mutabilidade.py`) dizem que sim; isso não foi exercido.
- Se a Retificação aceita mudar a nota mínima da Prova de Títulos depois de os resultados terem sido
  consolidados.
- Se a Revisão mostra algum aviso equivalente ao da M-2: só se leu o código.
