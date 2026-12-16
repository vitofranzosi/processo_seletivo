# Roteiro de validação — Publicação do resultado da Etapa

## Preparação

Usar a implantação local de desenvolvimento com PostgreSQL, papéis provisionados, migrações
aplicadas e unidade semeada. Seguir a [preparação do ambiente](../../README.md) e habilitar o
seletor de desenvolvimento para demonstrar os papéis. Preparar uma autoridade signatária vigente
e atores para elaboração, agenda, avaliação, publicação e julgamento.

## Jornada após a implementação

1. Na gestão, compor e publicar um Edital com verificação PPI e verificação PcD independentes.
   Habilitar a publicação própria e conferir as datas de cada Etapa na revisão.
2. Inscrever candidatos nos recortes e publicar pela gestão as convocações. Na página pública,
   conferir a presença dos protocolos convocados e o acesso às orientações.
3. Consolidar a Etapa PPI com uma permanência e uma retirada da reserva. Na gestão, abrir
   **Publicações das inscrições** e escolher a Etapa em **Resultados das etapas de verificação**.
   Conferir a prévia, escolher a autoridade e publicar a preliminar. Conferir no portal a
   continuidade na ampla e o prazo para recorrer.
4. Registrar um recurso e tentar publicar a definitiva com a fase ainda em curso. Confirmar
   a recusa. Julgar o recurso, verificar a decisão no portal e concluir eventual reavaliação.
5. Após o prazo, publicar a definitiva de PPI enquanto PcD aguarda a própria fase recursal.
   Conferir que a definitiva inclui os resultados mantidos e alterados, e que a preliminar
   ainda abre com o documento original.
6. Emitir um ato dependente da reserva e conferir o desfecho definitivo aplicado. Repetir com uma
   Etapa ainda pendente para verificar a recusa no recorte dependente. Conferir também a
   preservação do fluxo anterior em um Edital sem publicação própria.

## Casos de teste manual no navegador

### Massa de teste

Use um Edital de teste com um Perfil, ampla concorrência e reservas PPI e PcD. Cadastre duas
Etapas decisórias e não classificatórias, uma para cada modalidade reservada. Marque o caráter
eliminatório e selecione **Deixa de concorrer pela reserva e continua na ampla concorrência**
como efeito desfavorável. Prepare um marco classificatório posterior à verificação que dependa
da reserva e uma autoridade signatária vigente.

| Inscrição | Modalidade | Desfecho planejado |
|---|---|---|
| PPI 1 | PPI | Favorável. Permanece na reserva em todas as listas de verificação. |
| PPI 2 | PPI | Desfavorável. Segue apenas na ampla na preliminar e retorna à reserva após recurso deferido. |
| PPI 3 | PPI | Desfavorável. Segue apenas na ampla também na definitiva. |
| PcD 1 | PcD | Favorável. Usa o calendário e a lista da Etapa PcD. |
| AC 1 | Ampla | Inscrita no Perfil. Fica fora das listas de verificação. |

Anote o protocolo real de cada inscrição. Use perfis de navegador separados para a gestão,
o candidato e a consulta pública sem sessão. Na gestão, alterne entre Elaborador, Homologador,
Publicador, presidência da comissão, avaliador alocado e Julgador de recursos. Use um julgador
distinto dos responsáveis pelo resultado contestado. Para testar autorização, prepare também
uma conta sem o papel Publicador e outra de unidade diferente.

Planeje o Cronograma a partir da data do ensaio. Cada Etapa precisa do evento da verificação,
escolhido no Cronograma, e dos quatro períodos da publicação própria, informados no cartão da
Etapa, em ordem: convocação, verificação, preliminar, período de recurso com início e fim e
definitiva. Programe o fim do recurso PPI antes do fim do recurso PcD. Reserve tempo
para interpor o recurso e conferir os bloqueios antes desses vencimentos. Use o prazo efetivo
mostrado no portal como referência, inclusive se a preliminar sair com atraso.

### CT-01 — Cadastro, revisão e validação do Cronograma

1. Como Elaborador, abra a composição do Edital na etapa **Etapas**. Crie uma Etapa pontuada
   e confira que **Publicar resultado próprio desta etapa** não aparece. Marque **Decisória**
   e deixe o alcance em **Todas as inscrições**: a opção continua ausente.
2. Restrinja o alcance à modalidade PPI. A opção aparece, em **Não**. Selecione **Sim**,
   mantenha **Classificatória** desmarcada e associe o evento da verificação em **Evento do
   Cronograma**. Preencha os quatro períodos que o cartão mostra: convocação, resultado
   preliminar, período de recurso (início e fim) e resultado definitivo.
3. Salve e abra o **Cronograma**. Confira os quatro Eventos criados, cada um com o nome da Etapa
   e sem botão de remover. Altere o local de um deles, salve e volte às **Etapas**: o cartão
   mostra os mesmos períodos, e o local continua o que foi digitado.
4. Repita para PcD. Depois apague o fim do recurso de PPI e tente salvar: confira a recusa ao
   lado do período. Restaure, submeta, homologue e publique pelos papéis respectivos.
5. Num Edital de rascunho de teste, troque **Sim** por **Não** e salve: os quatro Eventos da
   Etapa saem do Cronograma.

**Esperado** — A opção aparece só na Etapa decisória restrita. Os Eventos vinculados são criados
pelo GPS, preservados entre os passos e removidos com o **Não**. A composição sem um período é
recusada no cartão da Etapa. A revisão e o Edital publicado mostram a previsão de publicação
própria e os Eventos de cada Etapa. As duas Etapas continuam não classificatórias.

### CT-02 — Convocar somente quem participa da verificação

1. Com as inscrições de teste enviadas, abra **Distribuição** da Etapa PPI e configure a agenda
   da Etapa. Preencha horários, confira a relação e publique pelo fluxo da agenda.
2. Na página pública do Edital, abra **Convocação para verificação**, na seção **Agendas**.
   Pesquise o protocolo de PPI 2 e depois os protocolos de PcD 1 e AC 1.
3. Como PPI 2, abra o acompanhamento em **Minhas inscrições** e confira o horário e as orientações.

**Esperado** — A convocação PPI contém os protocolos de PPI 1, 2 e 3. PcD 1 e AC 1 ficam fora.
A lista pública identifica as inscrições por protocolo. Horário, local ou acesso e orientações
estão disponíveis nos canais previstos pela agenda.

### CT-03 — Impedir publicação com desfecho pendente

1. Após a verificação, registre e consolide as avaliações de PPI 1 e PPI 2. Deixe PPI 3 pendente.
2. Como Publicador, abra **Publicações das inscrições → Resultados das etapas de verificação**,
   selecione a Etapa PPI e confira a opção **Preliminar**.
3. Volte à **Distribuição** e consolide o resultado desfavorável de PPI 3. Reabra a prévia.

**Esperado** — A primeira tentativa indica que há convocados sem desfecho e impede a confirmação.
Com todos os resultados consolidados, a prévia mostra três inscrições, a convocação de origem
e a informação sobre o prazo de recurso.

### CT-04 — Publicar a preliminar e conferir o portal

1. Antes de confirmar a publicação, consulte o Edital público e a inscrição de PPI 2.
2. Na gestão, confira a preliminar, selecione a autoridade e clique em **Confirmar publicação**.
3. Na página pública, abra o resultado da Etapa e o **Documento oficial em PDF**. Guarde o
   endereço da preliminar para comparar depois da definitiva.
4. Em **Minhas inscrições**, entre como PPI 2 e confira o resultado e o prazo de recurso.

**Esperado** — A lista preliminar fica acessível após a confirmação. PPI 1 aparece como
**Permanece na reserva**. PPI 2 e PPI 3 aparecem como **Segue apenas na ampla concorrência**.
A página e o PDF apresentam os mesmos protocolos e desfechos, com prazo de recurso. As listas
ficam livres de notas, posições, pareceres, motivos individuais e documentos comprobatórios.

### CT-05 — Recorrer e bloquear a definitiva enquanto houver pendências

1. Como PPI 2, abra a ação de recurso da verificação, escreva a fundamentação e clique em
   **Interpor recurso**. Guarde o protocolo da peça.
2. Como Publicador, escolha **Definitiva** e clique em **Conferir** enquanto o prazo estiver aberto.
3. Após o vencimento exibido no portal, repita com o recurso ainda sem julgamento.
4. Se houver uma rodada separada com decisão que determine reavaliação, repita antes de consolidar
   a reavaliação. Preserve essa rodada para testar a pendência específica.

**Esperado** — O candidato recebe o protocolo do recurso. A definitiva é impedida durante o
prazo, enquanto houver julgamento pendente e durante a reavaliação determinada. A recusa
identifica a pendência aplicável e a preliminar continua disponível.

### CT-06 — Julgar o recurso e publicar a definitiva de PPI

1. Em **Recursos recebidos**, localize a peça de PPI 2. Registre a admissibilidade e julgue com
   correção favorável, restaurando a participação na reserva.
2. Antes da definitiva, consulte a decisão em **Minhas inscrições** como PPI 2. Em outra sessão,
   abra a página pública da preliminar.
3. Com a fase recursal encerrada, abra a publicação da Etapa PPI, escolha **Definitiva**,
   confira as três linhas e confirme com a autoridade signatária.
4. Abra a definitiva na página pública e, pelo histórico, retorne à preliminar e ao PDF original.

**Esperado** — PPI 2 consulta individualmente a decisão. A lista preliminar conserva o
desfecho que divulgou. A definitiva mostra PPI 1 e PPI 2 na reserva e PPI 3 apenas na ampla.
Os três protocolos permanecem na lista. O histórico mantém os dois atos e o PDF da
preliminar conserva o conteúdo original.

### CT-07 — Conferir independência das Etapas e efeito na classificação

1. Publique também a convocação e a preliminar da Etapa PcD. Mantenha seu prazo de recurso
   aberto quando concluir CT-06.
2. Confira a página pública do Edital. Tente publicar a definitiva de PcD durante seu prazo.
3. Na classificação, tente emitir a ordem dos recortes PPI e PcD em um marco que dependa da
   verificação. Garanta que os demais resultados exigidos pelo marco já estejam consolidados.
4. Após o prazo PcD, sem recursos pendentes, publique sua definitiva e repita a emissão.

**Esperado** — PPI tem definitiva mesmo enquanto PcD permanece na preliminar. A ordem PPI
aplica a reserva restaurada de PPI 2 e a retirada de PPI 3. A ordem dependente da verificação
PcD indica a Etapa pendente até sua definitiva. Após a definitiva, o bloqueio específico da
verificação é removido.

### CT-08 — Conferir autorização, confirmação repetida e fluxo legado

1. Copie o endereço da tela de publicação na gestão. Tente abri-lo como usuário da mesma
   unidade sem o papel Publicador e como Publicador de outra unidade.
2. Em outro Edital de teste no ponto da preliminar, abra a mesma prévia em duas abas. Confirme
   em uma e tente confirmar a prévia antiga na outra. Confira o histórico público.
3. Abra **Publicações das inscrições** em um Edital com publicação própria marcada como **Não**
   ou anterior à funcionalidade.

**Esperado** — O usuário sem permissão recebe recusa de acesso. O Publicador de outra unidade
recebe recurso inexistente. A confirmação antiga é recusada ou devolve a publicação já
confirmada se o navegador reenviar a mesma operação. O histórico tem um único ato preliminar
para essa confirmação. No Edital legado, a seção de publicação própria fica ausente e os atos
de publicação das inscrições continuam acessíveis conforme as permissões.

### CT-09 — Mudar o regime por Retificação

1. Num Edital publicado sem nenhum ato sobre a Etapa PcD, abra a Retificação, selecione **Não**
   em **Publicar resultado próprio desta etapa** e confira: os quatro Eventos da Etapa aparecem
   como removidos no resumo.
2. Descarte essa Retificação. No Edital do CT-06, em que a Etapa PPI já tem preliminar
   publicada, tente a mesma mudança.
3. Num Edital publicado com a opção em **Não** e o resultado de um marco que lê a Etapa já
   publicado, tente ligar a publicação própria.

**Esperado** — Sem ato dependente, a Retificação é aceita e os Eventos acompanham o regime. Com a
preliminar publicada, ou com o resultado do marco divulgado, a Retificação é recusada, e a
mensagem nomeia o ato que a impede.

### Registro da execução

Para cada caso, anote o ambiente, o Edital, a Etapa, os protocolos usados, o papel, a data e a
hora, o resultado **Aprovado**, **Falhou** ou **Bloqueado** e o endereço ou a evidência do passo
decisivo. Use dados fictícios nas capturas. Registre como **Bloqueado** o teste que depende
de um prazo ainda aberto.

## Verificações automatizadas

Executar de `backend` a suíte de integração afetada em PostgreSQL durante o desenvolvimento
e `make lint check test-pg` na validação final. Cobrir concorrência da confirmação,
imutabilidade, escopo institucional, acesso individual, retorno à reserva, ausência e
preservação das publicações anteriores.

## Revisão de 16/12/2026 — adotar os Eventos do Cronograma

### Caso de referência (o das capturas)

1. Criar o Edital e, no passo Cronograma, cadastrar sete Eventos: período de inscrições,
   convocação para a verificação, procedimento de verificação, resultado preliminar da verificação,
   prazo de recurso contra o resultado preliminar, análise de recurso e resultado definitivo.
2. No passo Etapas, configurar a Etapa de verificação (decisória, restrita à Modalidade PPIQ, com o
   procedimento como Evento de execução). Em **Publicações próprias da etapa**, escolher **Sim** e
   adotar os quatro Eventos, sem digitar data. Gravar. O Cronograma continua com **sete** Eventos.
3. No Cronograma, mudar a data do resultado preliminar e voltar às Etapas: o seletor mostra a data
   nova. Tentar remover o Evento do prazo de recurso: o cartão não oferece, e o POST forjado é
   recusado com a Etapa e o papel.
4. Revisar e publicar. No PDF e na página pública, o Cronograma tem as sete linhas, na ordem dada.
5. Seguir o roteiro das seções anteriores: convocar, avaliar, publicar a preliminar, interpor e
   julgar um recurso pelo fluxo nativo, publicar a definitiva.

A segunda Etapa das capturas ("Análise de recurso…", com **Sim**) é configuração que o GPS não
recusa. Quem a compõe lê, junto do prazo de recurso da Etapa de verificação, que os recursos já
são recebidos e julgados pelo fluxo de recursos.

### Jornadas complementares

| Jornada | Resultado esperado |
|---|---|
| Criar os quatro pelo cartão ("Novo Evento") | Quatro Eventos novos, cada um na posição da data, já associados. |
| Misturar: adotar três e criar um | Só um Evento nasce. |
| Trocar o Evento de um papel | O anterior perde a marca e continua no Cronograma; a etapa o nomeia depois de gravar. |
| Declarar Não com Eventos associados | Antes de gravar, o cartão diz o que acontece; depois, nenhum Evento sai do Cronograma. |
| Remover a Etapa com Sim | Os Eventos ficam, sem vínculo, nomeados na etapa. |
| Gravar com um papel sem Evento | Grava; aviso ao lado do seletor; a revisão o lista como impeditivo. |
| Ordem inválida | Aviso no cartão nomeando o par fora de ordem; a publicação recusa. |
| Mesmo Evento em dois papéis | Recusa ao lado do segundo seletor; o digitado volta. |
| "Novo Evento" sem início | Recusa ao lado do papel. |
| Duas Etapas decisórias restritas na mesma Modalidade | Cada uma associa os seus; o Evento de uma não aparece no seletor da outra. |
| Retificar: ligar adotando, criar, trocar, desligar | As mesmas marcas da composição; o criado entra no fim; desligar mantém o Evento. Com ato dependente, recusa nomeando o ato. |
| Reaproveitar e aplicar um modelo da 188 | As marcas chegam apontando as Etapas do destino. |
| Larguras 1280 px e 375 px | Uma linha por papel; no estreito, rótulo, seletor e datas empilhados. |

### Rascunhos com Eventos duplicados — consulta somente leitura

A regularização é pela tela (FR-8720, D-016). Para medir o alcance antes de decidir, esta consulta
lista os rascunhos com Eventos associados e, ao lado, os Eventos sem marca que começam no mesmo
instante. O segundo é **indício**, e não correspondência: nada é gravado.

```bash
cd backend && set -a && . ./.env && set +a && uv run python manage.py shell
```

```python
from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.processos.models import Edital

rascunhos = Edital.objects.filter(status__in=["EM_ELABORACAO", "EM_REVISAO", "HOMOLOGADO"])
for evento in EventoCronograma.objects.filter(
    etapa_do_resultado__isnull=False, cronograma__edital__in=rascunhos
).select_related("cronograma__edital", "etapa_do_resultado"):
    indicios = EventoCronograma.objects.filter(
        cronograma=evento.cronograma, etapa_do_resultado__isnull=True, start_at=evento.start_at
    ).values_list("description", flat=True)
    print(evento.cronograma.edital_id, evento.etapa_do_resultado.name, evento.papel_no_resultado,
          evento.description, "| indício:", list(indicios) or "—")
```
