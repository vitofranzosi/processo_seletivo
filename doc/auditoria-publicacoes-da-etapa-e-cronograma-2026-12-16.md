# Auditoria — as publicações próprias da Etapa e o Cronograma

**Data** 16/12/2026  
**Base** `main` em `c10ce4bb`  
**Origem** Capturas de um Edital em elaboração no ambiente do Cefor, com a Etapa de verificação da
autodeclaração e uma segunda Etapa de "análise de recurso".  
**Escopo** Diagnóstico e proposta. Nenhuma linha de código foi alterada; a reprodução rodou num
teste descartável contra PostgreSQL, apagado depois da medição.

## 1. Resumo

O problema não está no banco de dados: os períodos que o cartão da Etapa pede **são** Eventos do
Cronograma, e a data existe uma vez só. O problema é que o GPS **sempre cria** quatro Eventos novos
quando a Etapa declara publicação própria (D-002 da `185`). Como o passo Cronograma vem antes do
passo Etapas, quem elabora já cadastrou esses mesmos atos à mão. O resultado é um Cronograma com
as linhas repetidas: na reprodução, 7 Eventos viraram 11, e os quatro do GPS foram impressos no fim
da tabela, depois do resultado definitivo.

A correção cabe na infraestrutura que já existe. A marca que liga o Evento à Etapa e ao papel
(D-001) continua igual; muda quem escolhe o Evento. Quem elabora passa a **adotar** um Evento do
Cronograma para cada papel, como o passo Inscrição já faz com o período de inscrições, e só
**cria** um novo quando ele falta. Não há coluna nova, migração de dados nem degrau do conteúdo
canônico. Mudam a tela e as regras FR-8711, FR-8712 e FR-8713 da `185`.

A segunda Etapa, de "análise de recurso", é efeito do mesmo desenho. O cartão mostra o período de
recurso como coisa da Etapa e não menciona o fluxo de recursos que o GPS já tem. A proposta acrescenta
uma orientação, sem proibir nada.

## 2. Os fatos, conferidos no código

| # | Fato | Estado | Evidência |
|---|---|---|---|
| 1 | A data não se duplica no banco: os períodos são Eventos marcados com a Etapa e o papel; a Etapa guarda só o Sim ou Não. | Confirmado | `editais/models/cronograma.py` (`etapa_do_resultado`, `papel_no_resultado`); `editais/models/etapas.py` (`publica_resultado_proprio`); um único leitor, `eventos_do_resultado`, em `editais/domain/etapas.py` |
| 2 | A duplicidade aparece no Cronograma: o GPS cria quatro Eventos sem olhar os que já existem. | Confirmado, e pior do que se descrevia | `com_eventos_da_publicacao_propria`, em `interface/forms.py`: reaproveita só o Evento que **já tem a marca**; o resto nasce com `order` depois do último. Ver §3. |
| 3 | A frase que avisa que o Cronograma ganha quatro Eventos é invisível. | Confirmado | `interface/templates/interface/_etapa.html`, `span.oculto` de `publicaResultadoProprio` |
| 4 | O "Evento do Cronograma" do cartão é o da execução; os quatro períodos se ordenam em torno dele. | Confirmado | `_cronograma_do_resultado_da_etapa`, em `editais/domain/validation.py`: convocação ≤ verificação ≤ preliminar ≤ início do recurso < fim do recurso ≤ definitiva |
| 5 | Dos quatro papéis, a operação só lê o recurso. | Confirmado | `janela_de_recurso` e `_periodo_de_recurso`, em `divulgacao/application/etapas.py`. Convocação, preliminar e definitiva só aparecem na revisão, no documento e na conferência da ordem. Nenhuma publicação acontece porque a data chegou. |
| 6 | Os quatro papéis são obrigatórios, e o Sim só existe na Etapa decisória restrita por Modalidade. | Confirmado | `problemas_da_publicacao_propria` e `admite_publicacao_propria`, em `editais/domain/etapas.py` |
| 7 | A análise de recurso tem fluxo próprio, fora das Etapas. | Confirmado | `recursos/application/`: `interpor`, `admitir`, `instruir`, `julgar` |
| 8 | **Já existe adoção de Evento com marca semântica**: o período de inscrições é um Evento escolhido num seletor do passo Inscrição, e a marca mora no Evento. A D-001 cita esse desenho como modelo. | Novo | `compor_inscricao.html` (seletor "Evento do Cronograma"); `isRegistrationPeriod` |
| 9 | A marca viaja no reaproveitamento, na biblioteca de modelos (`188`) e na importação, com a Etapa remapeada. | Novo | `editais/domain/reaproveitamento.py` (`schedule[].stageResult.stageId`), usado por `application/modelos.py` e `application/importacao.py` |
| 10 | Na Retificação, a marca é "derivada": ligar a publicação própria cria Eventos novos com os períodos do ato, e desligar os remove. | Novo | `editais/domain/mutabilidade.py` (`("schedule", "stageResult"): derivado()`); `interface/retificacao.py` (bloco dos períodos do resultado) |
| 11 | O passo Cronograma preserva a marca, mas não a desenha: ali não se escolhe papel. | Novo | `PRESERVADO_DA_ETAPA["cronograma"]`, em `interface/views.py` |

## 3. Reprodução do caso das capturas

**Montagem.** Um Cronograma com sete Eventos cadastrados à mão no passo 3, como a equipe faz, e as
duas Etapas das capturas: "Entrevistas para verificação da autodeclaração" com **Não**, ligada ao
Evento do procedimento, e "Análise de recurso contra a entrevista" com **Sim**, ligada ao Evento da
análise e com os períodos da captura 1. As duas são decisórias e restritas. Usei a Modalidade PcD
do roteiro de teste no lugar da PPIQ, porque a regra é a mesma para qualquer Modalidade.

**O Cronograma depois de gravar as Etapas** (horários locais):

| Ordem | Tipo | Descrição | Início | Vínculo |
|---:|---|---|---|---|
| 1 | INSCRICAO | Período de inscrições | 01/10 09:00 | — |
| 2 | Convocação | Convocação para a verificação da autodeclaração | 15/12 08:00 | — |
| 3 | Procedimento | Procedimento de verificação da autodeclaração | 16/12 13:40 | — |
| 4 | Resultado | Resultado preliminar da verificação | 17/12 14:00 | — |
| 5 | Recurso | Prazo de recurso contra o resultado preliminar | 18/12 08:00 | — |
| 6 | Análise | Análise de recurso contra o Procedimento de verificação | 16/12 15:00 | — |
| 7 | Resultado | Resultado definitivo da verificação | 21/12 17:00 | — |
| 8 | Convocação para a verificação | Convocação para a verificação — Análise de recurso… | 16/12 08:20 | CONVOCACAO da Etapa "Análise de recurso" |
| 9 | Resultado preliminar | Resultado preliminar — Análise de recurso… | 16/12 08:20 | PRELIMINAR |
| 10 | Período de recurso | Período de recurso — Análise de recurso… | 16/12 08:20 | RECURSO |
| 11 | Resultado definitivo | Resultado definitivo — Análise de recurso… | 16/12 08:00 | DEFINITIVA |

Três observações:

- **Quatro linhas a mais, com o mesmo significado das linhas 2, 4, 5 e 7.**
- **No fim da tabela.** O PDF imprime o Cronograma pela posição (`eventos_no_documento`, em
  `publicacoes/infrastructure/pdf.py`), e não pela data. Quem não reordenar à mão publica a
  convocação depois do resultado definitivo.
- **A publicação recusa a ordem.** O impeditivo é "Os períodos da publicação própria precisam seguir
  esta ordem…", porque a preliminar (08:20) começa antes da análise (15:00) e a definitiva (08:00)
  começa antes do fim do recurso (17:00). O segundo impeditivo que a reprodução mostrou, sobre o
  efeito da decisão desfavorável, vem da minha montagem, que não declarou o efeito, e não da captura.

**A variante que a equipe provavelmente quis**: Sim na Etapa das entrevistas, com as mesmas datas
que já estão no Cronograma. O resultado é o mesmo: 11 Eventos, e as linhas 8 a 11 têm exatamente as
datas das linhas 2, 4, 5 e 7. **Seguir a ordem do compositor produz a duplicação em todos os casos**,
e não só no caso do equívoco.

**O que a operação faria com a configuração das capturas** (lido no código, não executado):

- A Etapa das entrevistas, com Não, não tem preliminar própria: o resultado dela sai só pela
  publicação de um marco da classificação, e o recurso contra ele também.
- A Etapa da análise de recurso, com Sim, exigiria convocação própria pela agenda da Etapa (sem ela,
  `etapa_sem_convocacao`) e um desfecho para cada candidato convocado (`etapa_com_resultado_pendente`).
  A preliminar dela abriria **recurso contra a análise de recurso**.

A configuração inverte a intenção: a verificação fica sem publicação própria, e a análise, que o GPS
já faz pelo fluxo de recursos, vira uma segunda avaliação de todos os convocados.

**Por que alguém configuraria assim.** É hipótese, que só a conversa com quem elaborou confirma. O
cartão põe "período de recurso" e "resultado definitivo" dentro de uma Etapa, e nada na tela diz que
o recurso é recebido e julgado fora das Etapas. Para quem lê o Edital como sequência de atos, a
"análise de recurso" vira uma Etapa e o resultado definitivo vira o "resultado próprio" dela.

## 4. Causa raiz

| Camada | Achado |
|---|---|
| Modelo de domínio | **Sem defeito.** A marca no Evento, com Etapa, papel e constraints, já é a associação semântica explícita que se procura. Ela não depende do tipo, da descrição nem da data. |
| Regra de negócio | **A causa.** A FR-8711 proíbe vincular um Evento existente ("o vínculo é estabelecido pelo GPS"); a FR-8712 remove os Eventos quando a Etapa volta a Não; a FR-8713 cria Eventos novos na Retificação. Combinadas com a ordem correta do compositor (Cronograma antes de Etapas), elas garantem a duplicação. |
| UI/UX | **Agravantes.** O aviso fica oculto; os oito campos se empilham na vertical; o recurso aparece agrupado com as publicações; nada orienta sobre o fluxo de recursos; os Eventos criados entram no fim da tabela. |

A revisão de 11/12 resolveu um problema real: os quatro Eventos eram apontados à mão, sem
integridade referencial, e o papel não morava em lugar nenhum. A solução, porém, misturou duas
decisões. **Onde mora o vínculo** (no Evento, com constraint) estava certo. **Quem escolhe o
Evento** (sempre o GPS, criando) trouxe a duplicação. A proposta mantém a primeira e revê só a
segunda.

## 5. Alternativas

| Alternativa | Como funciona | A favor | Contra |
|---|---|---|---|
| **A — Adotar no cartão da Etapa** (recomendada) | Para cada papel, um seletor com os Eventos do Cronograma e a opção "Novo Evento". As duas escolhas gravam a mesma marca. | Reaproveita a marca, as constraints e a conferência da ordem; segue o precedente do período de inscrições; não tem migração nem degrau canônico. | Quem elabora pode escolher o Evento errado. A conferência da ordem pega a maior parte dos casos, e o cartão mostra a data ao lado da escolha. |
| B — Marcar o papel no passo Cronograma | Cada Evento ganha um campo "Finalidade" com as Etapas e os papéis. | O vínculo fica onde o Evento é editado. | As Etapas ainda não existem no passo 3: o campo só funcionaria na volta. Põe decisão da Etapa fora do cartão dela, que é o problema da FR-8711 pelo outro lado. |
| C — Taxonomia global de tipos de Evento | O `type` vira enumeração (convocação, resultado, recurso…). | Daria filtro "por finalidade" em todo o sistema. | Muda o conteúdo de todos os Editais, exige degrau canônico e migração do texto livre, e a D-001 já descartou deduzir papel pelo tipo. Excesso de engenharia para este defeito. |
| D — Detectar a duplicata | O GPS compara datas e descrições e oferece a fusão. | Nenhum passo a mais para quem elabora. | Decide por texto e proximidade de datas, o que a D-001 e as diretrizes de produto excluem. |

## 6. A proposta recomendada (alternativa A)

**Vínculo.** Continua sendo a marca `stageResult` no Evento (D-001), com as mesmas constraints: marca
inteira e um papel por Etapa. Continuam valendo a recusa da marca órfã, do papel repetido e do papel
que falta.

**Adotar ou criar.** Para cada papel, quem elabora escolhe um Evento existente ou "Novo Evento neste
Cronograma". Na segunda opção, aparecem o início e o término na mesma linha, e a gravação cria o
Evento como hoje. Adotar é o caminho padrão; criar é a facilidade para quem esqueceu o Evento no
passo 3.

**Quais Eventos o seletor oferece.** Os do próprio Edital, em ordem cronológica e com a data no
rótulo, **menos**: o período de inscrições, o Evento de execução da própria Etapa e os Eventos já
marcados para outro papel ou outra Etapa. Não há filtro por tipo nem por descrição (D-001). O Evento
já marcado para este papel aparece como escolhido.

**Ciclo de vida: desvincular, nunca excluir.** Declarar Não, remover a Etapa ou trocar o Evento de
um papel retira a marca; o Evento continua no Cronograma como Evento comum. Os motivos:

- O Evento adotado existia antes da Etapa, e excluí-lo seria a exclusão inadvertida que as
  diretrizes vetam.
- Distinguir "adotado" de "criado" pediria coluna nova, migração e uma regra a mais. Uma regra só,
  para os dois casos, é mais simples e previsível.
- O custo é uma linha que sobra quando a Etapa criou o Evento e depois voltou a Não. A tela diz
  isso na hora ("Os Eventos continuam no Cronograma, sem vínculo. Remova-os lá se não servirem
  mais."), e a remoção é um ato explícito no passo Cronograma.

Ver a pergunta P-1 na §11 se a preferência for remover automaticamente o que a Etapa criou.

**Ordem.** A conferência da publicação continua a mesma. No rascunho, o cartão passa a mostrar a
ordem fora do lugar como **aviso**, e não como impeditivo, mantendo a razão da D-002: o rascunho
admite datas provisórias.

**Recurso.** O papel continua `RECURSO`, obrigatório, lido pela operação como hoje. Muda só a
apresentação: ele sai da lista de publicações e vira a seção "Prazo de recurso", ligada à
preliminar. Os quatro papéis continuam obrigatórios. Flexibilizar isso exigiria um cenário real de
Etapa decisória restrita sem preliminar ou sem recurso, e não encontrei nenhum no código, nas specs
nem nas capturas.

**Obrigatoriedade.** Sim e Não continuam disponíveis, como a `185` deixou e as diretrizes preferem.

**Retificação.** Oferece as mesmas duas escolhas, sob a mesma guarda da FR-8713: sem ato
dependente, ligar adota ou cria, e desligar desvincula. Com ato dependente, o regime não muda e só as
datas dos Eventos se retificam, como hoje. A marca continua "derivada" na tabela de mutabilidade:
quem a estabelece é o ato sobre a Etapa, e não a edição solta do Evento.

**Orientação sobre a análise de recurso.** É um aviso, nunca uma recusa, disparado por sinal
estrutural, e não pelo nome: duas Etapas decisórias restritas que alcançam a mesma Modalidade, em que
a execução da segunda vem depois da execução da primeira. O texto proposto: "Os recursos contra o
resultado de uma Etapa são recebidos e julgados pelo GPS, sem Etapa própria. Se esta Etapa é a
análise de recursos, ela não é necessária." A seção "Prazo de recurso" leva a mesma frase, curta.

**O que não muda.** O modelo, as constraints, a conferência da ordem, a leitura operacional do
recurso, o reaproveitamento, a biblioteca de modelos, a importação, a forma canônica e os Editais
publicados.

## 7. A tela proposta

Os princípios: uma linha por papel, em grade de três colunas (papel, Evento e quando), em vez de oito
campos empilhados. A data só pode ser lida, porque se edita no Cronograma. Execução, publicações e
recurso ficam em grupos distintos. Nada de estilo ou script inline (CSP): a linha "Novo Evento"
aparece pela regra `:has()` da folha, como `so-resultado-proprio` já faz, e a data vai no rótulo de
cada opção, sem JavaScript.

### Estado inicial — Não

```
┌─ Etapa de Avaliação 4 de 4 ───────────────────────────────────────────────────────┐
│ Nome  [Entrevistas para verificação da autodeclaração                          ]  │
│ Execução da Etapa  [Procedimento de verificação · 16/12/2026 13:40          ▾]   │
│ … forma, rótulos, alcance (só PPIQ) …                                              │
│                                                                                    │
│ Publicações próprias da etapa                                                      │
│ (•) Não — o resultado sai com a classificação                                      │
│ ( ) Sim — convocação, resultado preliminar, recurso e resultado definitivo próprios│
└────────────────────────────────────────────────────────────────────────────────────┘
```

### Estado preenchido — Sim, os quatro Eventos adotados

```
│ Publicações próprias da etapa                                                      │
│ ( ) Não   (•) Sim                                                                  │
│                                                                                    │
│  Publicação            Evento do Cronograma                          Quando        │
│  Convocação            [Convocação para a verificação          ▾]   15/12 08:00    │
│  Resultado preliminar  [Resultado preliminar da verificação    ▾]   17/12 14:00    │
│  Resultado definitivo  [Resultado definitivo da verificação    ▾]   21/12 17:00    │
│                                                                                    │
│  Prazo de recurso                                                                  │
│  Contra a preliminar   [Prazo de recurso contra o resultado…   ▾]   18/12 08:00 a  │
│                                                                     19/12 17:00    │
│  Os recursos são recebidos e julgados pelo GPS, sem Etapa própria.                 │
│                                                                                    │
│  As datas são as do Cronograma.  [Gravar e abrir o Cronograma]                     │
```

O botão grava o rascunho antes de sair, para não perder o que foi preenchido no passo.

### Estado incompleto — um papel sem Evento, e um criado na hora

```
│  Publicação            Evento do Cronograma                          Quando        │
│  Convocação            [Convocação para a verificação          ▾]   15/12 08:00    │
│  Resultado preliminar  [— escolha um Evento —                  ▾]   —              │
│    ⚠ Escolha o Evento do resultado preliminar, ou crie um novo.                    │
│  Resultado definitivo  [Novo Evento neste Cronograma           ▾]                  │
│                        Início [21/12/2026 17:00]  Término (opcional) [          ]  │
│                        Será criado no Cronograma: "Resultado definitivo — Entr…"   │
```

A recusa do papel que falta já existe (`stageResult/<PAPEL>`); muda só a âncora, que passa do campo
de data para o seletor.

### Estado inválido — fora de ordem, e o que fica ao voltar a Não

```
│  ⚠ Os períodos precisam seguir esta ordem: convocação, execução (16/12 13:40),     │
│    resultado preliminar, prazo de recurso e resultado definitivo.                   │
│    O resultado definitivo (16/12 08:00) começa antes do fim do recurso (19/12 17:00).│
│    O rascunho grava assim; a publicação recusa.                                     │
```

```
│ Publicações próprias da etapa   (•) Não   ( ) Sim                                  │
│  ℹ Os 4 Eventos continuam no Cronograma, sem vínculo com esta Etapa.               │
│    Remova-os lá se não servirem mais.                                               │
```

E o aviso da Etapa de análise de recurso, no cartão dela:

```
│  ℹ Esta Etapa alcança as mesmas Modalidades da Etapa 4 e acontece depois dela.      │
│    Os recursos contra o resultado de uma Etapa são recebidos e julgados pelo GPS,  │
│    sem Etapa própria. Se esta Etapa é a análise de recursos, ela não é necessária.  │
```

No celular, a grade vira uma linha por papel: rótulo, seletor e, abaixo, a data. É o mesmo padrão de
`data-rotulo` que as tabelas da gestão já usam.

## 8. Compatibilidade e migração

| Situação | Efeito da proposta | Migração |
|---|---|---|
| Edital publicado | Nenhum. O conteúdo publicado não se reescreve (FR-8714); os atos leem a versão que citaram. | Nenhuma |
| Rascunho com Eventos criados pelo GPS | O cartão os mostra como os adotados, com o seletor já escolhido. | Nenhuma |
| Rascunho com Eventos do GPS **e** Eventos à mão em paralelo | Continua duplicado até alguém trocar a escolha no cartão: o Evento do GPS perde a marca e fica para ser removido no Cronograma. Não há fusão automática, porque não existe correspondência inequívoca sem ler texto ou data. | Nenhuma automática; opcionalmente, uma lista dos rascunhos nessa situação para a equipe revisar |
| Retificação em curso | Passa a oferecer adoção, sob a guarda da FR-8713. | Nenhuma |
| Reaproveitamento, biblioteca de modelos e importação | A marca já viaja remapeada (fato 9). | Nenhuma |
| Forma canônica | `stageResult` e `ownResultPublication` não mudam. | Nenhum degrau |

## 9. Cenários de teste

**Funcionais (novos).**

1. Adotar os quatro Eventos existentes: Sim, nenhum Evento novo, as quatro marcas nos Eventos
   escolhidos e o Cronograma com o mesmo número de linhas.
2. Misturar: adotar três e criar um. Só o criado nasce, com a marca e a descrição composta.
3. O seletor não oferece o período de inscrições, a execução da própria Etapa nem Evento marcado
   para outra Etapa ou outro papel.
4. Trocar o Evento de um papel: o anterior perde a marca e continua no Cronograma.
5. Voltar a Não: os quatro perdem a marca, nenhum é removido, e a tela diz isso.
6. Remover a Etapa: idem.
7. Adotar o mesmo Evento em dois papéis da mesma Etapa: recusado (papel único por Etapa e Evento com
   uma marca só).
8. Mudar a data de um Evento adotado no passo Cronograma: o cartão e a revisão mostram a data nova, e
   a conferência da ordem a usa.
9. Ordem errada no rascunho: grava, com aviso; a publicação recusa com a mensagem atual.
10. Aviso estrutural da análise de recurso: aparece com duas decisórias restritas na mesma
    Modalidade em sequência, e não aparece com PPI e PcD (Modalidades diferentes) nem com nome que
    contenha "recurso" sem o sinal estrutural.
11. "Gravar e abrir o Cronograma" grava o passo e preserva o digitado.
12. Acessibilidade: cada seletor com rótulo do papel; a recusa ancorada no seletor; o aviso de "os
    Eventos continuam" com `role="status"`.

**Regressão (existentes que mudam ou se mantêm).**

- `tests/interface/test_composicao_da_publicacao_propria.py`: o caso "Não remove os Eventos
  vinculados" inverte; o caso "Sim cria os quatro Eventos" passa a ser o caminho "Novo Evento".
- `tests/unit/editais/test_publicacao_propria_da_etapa.py` e
  `test_regime_da_publicacao_propria.py`: as constraints e a ordem se mantêm.
- `tests/integration/divulgacao/test_resultado_proprio_da_etapa.py` e
  `test_garantias_da_publicacao_da_etapa.py`: a janela de recurso, lida do Evento adotado, é igual
  à lida do Evento criado.
- `tests/integration/publicacoes/test_retificacoes.py`: a Retificação que liga adota; a que desliga
  desvincula; com ato dependente, recusa como hoje.
- Reaproveitamento e modelos: um Edital com Eventos **adotados** reaproveitado nasce com as marcas
  apontando as Etapas do destino.
- O caso das capturas, como teste de jornada: o Cronograma termina com 7 Eventos, e não 11.

## 10. O que muda na spec 185

Proposta de redação, para a revisão pelo fluxo Spec Kit. As faixas FR-8717, SC-3029 e D-009 em
diante estavam livres em `c10ce4bb`; confira de novo na hora de escrever.

- **FR-8700** — Mantida, com o rótulo **Publicações próprias da etapa** no lugar de "Publicar
  resultado próprio desta etapa": convocação não é resultado.
- **FR-8711** (reescrita) — Ao declarar **Sim**, quem elabora associa a cada papel da publicação
  própria — convocação, resultado preliminar, período de recurso e resultado definitivo — um Evento
  do Cronograma, adotando um existente ou criando um novo pela própria Etapa. A associação é a marca
  da Etapa e do papel no Evento. O GPS não deduz o papel do tipo, da descrição ou da data, nem cria
  Evento que quem elabora não pediu. Um papel por Etapa, e uma marca por Evento.
- **FR-8712** (reescrita) — Enquanto a Etapa declarar **Sim**, a marca não se retira pelo
  Cronograma. Declarar **Não**, remover a Etapa ou trocar o Evento de um papel retira a marca e
  mantém o Evento no Cronograma, e a tela informa isso. Evento marcado para Etapa inexistente ou
  com **Não** é recusado.
- **FR-8713** — Ajuste no último período: "Sem ato dependente, ligar por Retificação associa os
  quatro papéis como na FR-8711, e desligar retira as marcas."
- **FR-8717** (nova) — A associação de cada papel mostra o período do Evento, só para leitura, e o
  caminho para alterá-lo no Cronograma sem perder o que foi preenchido. A ordem fora do lugar
  aparece como aviso no rascunho e continua impedindo a publicação.
- **FR-8718** (nova) — O período de recurso é apresentado à parte das publicações, como prazo contra
  o resultado preliminar, com a indicação de que os recursos são recebidos e julgados pelo fluxo de
  recursos do GPS.
- **FR-8719** (nova) — Quando duas Etapas decisórias restritas alcançarem a mesma Modalidade e a
  execução de uma vier depois da da outra, a composição avisa, sem impedir, que a análise de
  recursos não precisa de Etapa própria.
- **SC-3026** (reescrito) — 100% das Etapas publicadas com **Sim** têm exatamente quatro Eventos
  marcados, um por papel. No caso de referência (Cronograma montado antes das Etapas), a composição
  termina sem nenhum Evento criado pela Etapa.
- **SC-3029** (novo) — Em nenhum cenário de teste a mudança de regime, a troca de Evento ou a
  remoção da Etapa exclui um Evento do Cronograma.
- **D-009** — A escolha do Evento passa a quem elabora; o vínculo continua na marca (revê a D-002 e
  mantém a D-001).
- **D-010** — Desvincular, nunca excluir; uma regra só para Evento adotado e criado.
- **D-011** — A orientação sobre a análise de recurso usa sinal estrutural, e não o nome da Etapa.

A pergunta em aberto das premissas (obrigatoriedade) fica como está, com a preferência registrada por
manter Sim e Não.

## 11. Decisões que dependem do usuário

- **P-1 — O Evento criado pela Etapa sai junto quando ela volta a Não?** Recomendação: não sai;
  desvincular sempre (D-010). A alternativa exige marcar a origem do Evento (coluna e migração) e
  manter duas regras.
- **P-2 — Um Evento pode servir a duas Etapas?** Exemplo: um único "Resultado preliminar das
  verificações" para PPI e PcD. Hoje a marca aponta uma Etapa só, e o ato de publicação também é
  por Etapa. Recomendação: manter uma Etapa por Evento nesta revisão e registrar a demanda, se ela
  aparecer no uso. Permitir exigiria tabela de associação e muda a D-001.
- **P-3 — A Retificação oferece a adoção já nesta revisão?** Recomendação: sim, pelo mesmo
  componente, para que o regime não tenha dois comportamentos conforme o ato.
- **P-4 — O texto do aviso da análise de recurso**, e se ele também deve aparecer na revisão do
  Edital.
- **P-5 — Rascunhos existentes com Eventos duplicados**: só a correção pela tela, ou também uma lista
  para a equipe revisar antes de publicar.

## 12. Encaminhamento

**Revisão da `185`, e não spec nova.** A mudança corrige a funcionalidade já especificada: troca
quem escolhe o Evento, reapresenta o recurso e acrescenta uma orientação. O modelo, a operação e o
regime continuam os mesmos, e não há migração. O caminho:

1. Respostas às perguntas P-1 a P-5.
2. A revisão de 16/12/2026 na `spec.md` (o bloco de abertura, os requisitos da §10 e os casos de
   borda "Evento vinculado no Cronograma" e "Etapa que deixa de ser admitida") e as decisões D-009
   a D-011 no `research.md`.
3. `plan.md` e `tasks.md` da revisão, e `/speckit-analyze` sobre os três.
4. Implementação, com os testes da §9.
5. Validação pelo navegador do caso das capturas, da composição à publicação da preliminar.
