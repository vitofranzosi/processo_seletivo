# Roadmap do fluxo documental

*De 23/12/2026, a partir da [auditoria](auditoria-fluxo-documental-2026-12-23.md) e das prioridades
decididas pelo usuário no mesmo dia. Aprovado pelo usuário em 23/12/2026. A
Frente 1 está implementada ([`211`](../specs/211-seguranca-do-nao-atendimento-e-do-aceite/spec.md)); a Frente 3,
especificada ([`213`](../specs/213-lembretes-e-notificacoes-da-convocacao/spec.md)); e a Frente 2 tem os
[wireframes](wireframes-acompanhamento-documental-2026-12-23.html). Cada entrega tem aprovação própria, e
nenhuma autoriza código da seguinte.*

## Visão geral

```mermaid
flowchart LR
  F1["Frente 1<br/>Segurança<br/>spec 211"] --> F2A["2A · Quadro da entrega"]
  F2A --> F2B["2B · Planilha"]
  F2A --> F2C["2C · Prorrogação coletiva"]
  F1 --> F3A["3A · Lembrete"]
  F2A --> F3B["3B · Aviso de desconformidades"]
  F1 --> F3C["3C · Recebimento da entrega"]
  F1 --> F3D["3D · Aviso do desfecho<br/>spec 156"]
  F2C --> F3E["3E · Aviso de prazo prorrogado"]
  F4A["4A · Desenho conceitual"] --> F4B["4B · Documento na Etapa"]
  F2A --> F4B
```

| Ordem | Entrega | Tamanho | Depende de | Antes do código |
|---|---|---|---|---|
| 1 | **Frente 1**, spec `211` | média, 3 PRs | sua aprovação | — |
| 2 | **3A** Lembrete | pequena | `211` | decidir as perguntas dela |
| 3 | **2A** Quadro da entrega | média | `211` | wireframe e demonstração com os 100 |
| 4 | **3D** Aviso do desfecho | pequena, já especificada | `211` | rever a `156` |
| 5 | **2C** e **3E** Prorrogação coletiva e o aviso dela | média | 2A | wireframe |
| 6 | **3C** Recebimento da entrega | pequena | `211` | — |
| 7 | **3B** Aviso de desconformidades | pequena | 2A | conferir se o gesto da `134` já basta |
| 8 | **2B** Planilha | pequena | 2A | — |
| 9 | **4A** e **4B** Documento na Etapa | estudo; depois, grande | Edital real que peça | desenho e wireframes aprovados |

**Por que o lembrete vem antes do quadro.** Ele evita o vencimento, em vez de ajudar a tratar quem já
venceu; é menor; e a situação da resposta da `211` já responde "quem ainda precisa agir".

**O que a Frente 1 deixa pronto para todas.** Uma leitura única, por pessoa: o que foi pedido, o que ela
enviou, o que falta e de quem é a vez.

## Três perguntas que não se misturam

Vale para todas as frentes, e é o vocabulário do quadro:

| Pergunta | Valores | Quem muda |
|---|---|---|
| **Entrega**: o que a pessoa enviou? | nada · parte · tudo | a pessoa |
| **Conferência**: o que a comissão já olhou? | por conferir · com pendência · conforme | a comissão |
| **Desfecho**: como a convocação terminou? | em aberto · aceite · não atendimento · … | quem conduz |

O **Requerimento de Matrícula** é mais uma linha da entrega, com três valores: não começado, começado e não
enviado, enviado.

---

## Frente 2 — Acompanhamento documental

**Problema.** Com 100 convocados, a tela tem 46 alturas de monitor, o total de "documentos a conferir"
mistura entrega completa e parcial, e nada se filtra nem se exporta.

**Onde.** Nas telas de hoje: a da convocação e a de inscrições recebidas. Nenhuma tela ou menu novo.

### 2A · Quadro, filtro e página

- Três contagens no alto (tudo, parte, nada), cada uma levando à lista já filtrada.
- Filtros por entrega, conferência, documento que falta e requerimento, somáveis e no endereço da página.
- Uma linha por pessoa, com o que falta pelo nome do documento; o cartão de hoje abre a partir dela.
- 25 por página, como as inscrições.
- Na lista de inscrições, o mesmo filtro de entrega para os rascunhos. Nas enviadas ele não serve: a
  inscrição só é enviada completa.

| | |
|---|---|
| **Reaproveita** | a leitura documental por recorte, a situação da resposta (`211`), a paginação e os filtros da lista de inscrições, o índice da `143` |
| **Risco** | as âncoras `#chamada-N` das providências (`139`) supõem todos os cartões na página: a paginação precisa resolver para onde cada providência leva. É o ponto técnico mais delicado da frente |
| **Risco** | os gestos em lote leem o recorte inteiro, e o filtro não pode estreitar o alcance deles em silêncio |
| **Antes do código** | wireframe sobre as telas reais e demonstração com os mesmos cenários de 100 candidatos, medindo cliques e tempo para "quem não enviou o diploma?" |

### 2B · Planilha

Uma linha por pessoa e uma coluna por documento, com as três perguntas separadas, respeitando o filtro.

- **Reaproveita** a geração de planilha da `031`.
- **Risco**: é dado pessoal fora do sistema. Precisa de permissão explícita, registro na trilha e do
  mínimo de colunas; sem CPF por padrão.

### 2C · Prorrogação coletiva

Um gesto que corrige o vencimento de várias convocações, com motivo e prévia do alcance.

- **Reaproveita** "Corrigir esta convocação", que já sucede o ato e preserva o que chegou, e o padrão dos
  gestos em lote da `050`: um ato por pessoa, assinatura do alcance, trilha.
- **Risco**: isonomia. Prorrogar só para alguns precisa de motivo, e o Edital pode ter publicado o prazo:
  aí o caminho é a Retificação. A correção também exige apuração não obsoleta.
- **Risco**: convocação **por publicação** pode exigir nova publicação da relação (`149`).

**Perguntas suas:** a prorrogação alcança quem já entregou tudo? Vale depois do vencimento? Quem pode ver
a planilha?

---

## Frente 3 — Comunicação

**Problema.** Nada avisa antes de o prazo acabar, nem quem não enviou, nem que a entrega chegou, nem como
terminou.

**Base comum, já pronta.** A `066` tem fila, até três tentativas, histórico e resultado por mensagem. A
`134` tem o limite de um aviso por pessoa, por chamada, por dia, e **relê a situação antes de cada
tentativa**, interrompendo o que deixou de caber. Cada entrega acrescenta uma origem ao aviso, e não um
mecanismo.

**O que precisa ser revisto em todas.** A regra que lista as mensagens que o sistema pode enviar (FR-084 da
`010`) é nominal e fechada, com teste que a confere. O lembrete está expressamente fora dela. Cada spec
desta frente a emenda.

### 3A · Lembrete

- Automático, uma vez, dois dias antes do vencimento, só a quem ainda pode e precisa agir: *nada* ou
  *parte* enviada, pendência a corrigir, requerimento não enviado.
- Diz o que falta e o prazo; nunca o motivo da pendência, que fica no portal.
- **Uma vez por vencimento**, e não por pessoa: prazo corrigido é prazo novo, com lembrete novo.

| Situação | Proposta |
|---|---|
| Prazo prorrogado antes do lembrete | vale a data nova |
| Prazo prorrogado depois do lembrete | outro lembrete, dois dias antes da nova data |
| Prazo menor que dois dias | nenhum lembrete: a convocação acabou de sair (**decisão sua**) |
| Convocação sem vencimento | nenhum |
| Pessoa que completou a entrega entre a fila e o envio | o envio é interrompido |

- **Risco**: é o primeiro aviso **sem gesto humano**. A `134` foi feita por gesto por decisão sua, e a
  autoria do ato automático precisa estar na trilha.
- **Risco**: o despacho é um temporizador que alguém configura; parado, o lembrete não sai. A tela
  precisa dizer que está previsto e se saiu.
- **Fica a decidir**: lembrete também para o rascunho de inscrição? É outro público, muito maior, e outro
  prazo.

### 3B · Aviso consolidado de desconformidades

Acionado pela comissão, depois da conferência, com todas as pendências da pessoa numa mensagem. **A `134`
já faz quase isso**: um e-mail por pessoa, com os documentos pendentes. Falta poder escolher as pessoas
pelo filtro da 2A e incluir quem enviou só parte. Pode ser uma emenda à `134`, e não uma spec.

### 3C · Recebimento da entrega

Quando a entrega fica completa, um e-mail diz o que foi recebido e quando, e que **isso não é aprovação**:
a comissão ainda vai conferir.

- **Reaproveita** o molde da confirmação da inscrição.
- **Risco**: "completa" muda. Uma pendência reabre a entrega, e o reenvio a completa de novo: enviar uma
  vez por vez que ela se completa, com o limite por dia.

### 3D · Aviso do desfecho

**Já especificado na `156`**, com decisões suas de 11/11 e sem código. Falta rever o que a `208` e a `211`
mudaram e implementar. Depois da `211`, porque avisar um não atendimento errado seria pior que calar.

### 3E · Prazo prorrogado

A correção da convocação já emite comunicação própria. O que falta é o texto dizer que é o **mesmo**
chamado com prazo novo, e sair uma vez por pessoa na prorrogação coletiva.

---

## Frente 4 — Documentos em Etapas intermediárias

**Só investigação.** Hoje "Quando é pedido" tem dois valores, na inscrição e na convocação. O documento
não se liga a Etapa nem a Evento.

### Desenho conceitual de partida

| Peça | Proposta de partida | Reaproveita |
|---|---|---|
| **Composição** | terceiro valor em "Quando é pedido": *numa Etapa*, com a Etapa e o Evento que dá o prazo | o cartão do documento e o vínculo de Etapa a Evento |
| **Público** | quem participa da Etapa pela regra dela: todos, ou quem o corte alcançou | o panorama de participantes e o corte (`014`) |
| **Prazo** | início e fim do Evento, e não data digitada | o Cronograma; a evidência da `182` já lê prazo assim |
| **Submissão** | arquivo por documento, com versões, no passo da Etapa | o passo da `171`; o item e a apresentação da `115` |
| **Avaliação** | conforme, pendente ou não se aplica, por documento, na Mesa, ao lado do juízo da inscrição | o vocabulário da `115` |
| **Complementação** | só se o Edital previr, com prazo publicado | o pedido de complementação da `182` |
| **Resultado** | nenhum documento decide sozinho: o avaliador conclui, e o parecer cita os documentos | a conclusão da Etapa; o vídeo da `166`, que já separa prova de juízo |
| **Trilha** | versões e conferências append-only | os modelos da `115` e da `182` |
| **Aviso** | o do passo, e depois o lembrete | `171`, 3A |

### O que precisa ser respondido antes

1. **Há Edital real que peça isso?** Sem um, não vale começar. Os da amostra a conferir são os de
   heteroidentificação e os de entrevista com títulos.
2. A falta do documento **elimina**, ou só pesa no juízo?
3. O documento novo pode **melhorar nota** de quem já se inscreveu? É questão de isonomia, e não de tela.
4. O recurso contra a Etapa pode trazer documento? Hoje o recurso é só texto.
5. Generalizar a lista de documentos da convocação, ou criar uma lista da Etapa com o mesmo domínio? A
   primeira evita repetir; a segunda não mexe no que a convocação já garante.

### Riscos

- **Módulo paralelo.** Já há três caminhos de arquivo depois da inscrição: convocação, evidência de CPF e
  vídeo. Um quarto escrito do zero é o que esta frente existe para evitar.
- **Versão do conteúdo publicado.** Um valor novo em "Quando é pedido" é degrau de esquema, com leitura do
  que já foi publicado.
- **Dado sensível.** Documento de heteroidentificação ou de deficiência pede regra de acesso própria.

**Entregas antes de qualquer código:** desenho funcional, wireframes da composição, do portal e da Mesa, e
um Edital real percorrido no papel.

---

## Riscos que atravessam as frentes

| Risco | Tratamento |
|---|---|
| A tela da convocação recebe quatro frentes seguidas | uma por vez, e o wireframe da 2A já reserva o lugar das outras |
| Orçamento de consultas | cada spec mede com 3 e com 100 |
| Mais e-mails, mais reclamação de repetição | limite por pessoa e por dia comum a todas as origens, a decidir na 3A |
| Equipe de duas ou três pessoas | automático só onde não há juízo: lembrete e recebimento. O resto, por gesto |

## Fora deste roadmap

- Marcar, na Mesa, qual documento não atende (L8 da auditoria): pequeno, e pode ir junto da Frente 4 ou
  sozinho.
- Rever um não atendimento registrado por engano: a [`212`](../specs/212-revisao-do-nao-atendimento/spec.md).
- Quem entra na planilha de matrícula: o
  [estudo](estudo-exportacao-de-matriculas-e-convocacao-em-aberto-2026-12-23.md), à espera de validação.
- O portal que segue dizendo "Convocação aberta" depois do vencimento (L13): entra na 2A.
