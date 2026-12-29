# Feature Specification: A carta da convocação

**Feature Branch**: `claude/gps-convocation-communication-d9e587`

**Created**: 2026-12-27

**Status**: implementada. Aprovada pelo usuário em 27/12/2026, a partir do [estudo](../../doc/estudo-carta-da-convocacao-2026-12-27.md) e dos
[protótipos](../../doc/estudo-carta-da-convocacao-2026-12-27/prototipos.html).

> **Faixa de identificadores.** Esta spec abre em **FR-13300** e **SC-6900**; o teto anterior é o da `230`, FR-13208 e SC-6801.

## Por que esta feature existe

A convocação é a melhor notícia que o GPS dá, e o e-mail dela tem por título o próprio assunto: *"Ifes · Convocação no Edital 57/2026:
prazo até 19/01"*. Quem não precisa fazer nada recebe um e-mail que quase não diz o que aconteceu.

Esta spec muda o **tom e a forma** do e-mail que já sai e do alto da página que já existe. **Não muda** quem recebe, quando, o prazo, a
vaga, os desfechos, a publicação oficial nem a lista de mensagens do sistema (FR-084 da `010`): nenhum envio novo.

### O que o usuário decidiu (27/12/2026)

1. No e-mail, uma **carta assinada**, com o primeiro nome. Isto revê a decisão de 05/11/2026, que deixava o nome de fora.
2. No portal, o **painel verde** no alto da página da convocação.
3. Assina a carta **quem assina a publicação** dos convocados.
4. *"O caminho até a sua vaga."* entra no rodapé do e-mail.
5. Sem área nova de modelos: o texto é do sistema.

### O que fica fora

Texto da unidade ou da comissão na carta; carta em PDF; logomarca, imagem ou assinatura à mão no e-mail; comemoração do aceite; destaque em
"Minhas inscrições"; tipo de seleção como dado do Edital.

## User Scenarios & Testing

### User Story 1: a pessoa convocada recebe uma carta (Priority: P1)

Ana é convocada. O e-mail começa por *"Ana,"* e *"Parabéns!"*, diz a vaga, o próximo passo e o prazo, e termina com o nome e o cargo de
quem assinou a publicação. Bruno, chamado depois, lê *"Chegou a sua vez!"*.

**Independent Test**: convocar por publicação e por mensagem individual, despachar e ler o e-mail de cada um.

**Acceptance Scenarios**:

1. **Given** uma convocação para vaga inicial, **When** o e-mail sai, **Then** ele é a carta, com *"Parabéns!"*.
2. **Given** uma convocação para vaga que ficou livre, **When** o e-mail sai, **Then** ele é a carta, com *"Chegou a sua vez!"*.
3. **Given** uma chamada para regularizar ou uma convocação corrigida, **When** o e-mail sai, **Then** ele continua como antes.
4. **Given** uma convocação que não pede nada, **When** o e-mail sai, **Then** a carta diz que não há nada a fazer e não fala de prazo.

### User Story 2: a página da convocação recebe a pessoa (Priority: P2)

Ana abre a convocação e lê *"Parabéns, Ana! Você tem uma convocação."* num painel verde. O prazo e o próximo passo vêm logo abaixo. Depois que
ela faz a parte dela, a página volta ao título de sempre.

### User Story 3: a comissão vê o e-mail antes de convocar (Priority: P2)

Na conferência, a presidência lê o texto que cada pessoa vai receber e abre o e-mail como ele chega. Hoje, na convocação por publicação, ela
só lê quantas pessoas serão avisadas.

### Edge Cases

- **EC-1** Inscrição sem nome: a carta começa pelo título, sem saudação.
- **EC-2** Publicação feita fora do GPS, ou convocação por mensagem individual: nenhuma publicação do GPS veio antes do e-mail, e assina a
  unidade (`research.md`, D-003).
- **EC-3** O aviso que já estava na fila quando a versão nova sobe sai com o texto que tinha, na forma antiga.
- **EC-4** A forma HTML da carta não se compõe: o texto sai sozinho, como nos outros avisos.
- **EC-5** Convocação corrigida que nunca foi comunicada: é a primeira que a pessoa lê, e é carta.
- **EC-6** A página volta de um envio de documento: a confirmação do envio é o que vem primeiro, sem o painel.
- **EC-7** Endereço longo no e-mail: quebra de linha, e a mensagem não passa da largura do celular.

## Requirements

### A. O e-mail

- **FR-13300**: O e-mail da convocação MUST ser a carta quando a convocação for para vaga inicial ou para vaga que ficou livre e não
  corrigir outra já comunicada. MUST valer nas duas formas de convocar: o aviso da convocação publicada e a mensagem individual. A chamada para
  regularizar e a correção MUST continuar com o texto de antes.
- **FR-13301**: A carta MUST trazer, nesta ordem: o primeiro nome; o título, *"Parabéns!"* ou *"Chegou a sua vez!"*; a abertura com o Edital,
  a vaga e o processo; uma frase sobre o caminho da pessoa e o Ifes; o próximo passo; o prazo, quando há o que fazer; o link; a ressalva; a
  despedida; quem assina; e, depois da assinatura, o que os e-mails da convocação já diziam.
- **FR-13302**: O nome MUST ser só o primeiro. Sobrenome, CPF, protocolo, modalidade, lista, posição e nome de documento continuam fora.
- **FR-13303**: A carta MUST ser assinada pelo nome e pelo cargo gravados na publicação do GPS que convoca. Sem ela, MUST assinar a unidade.
  MUST NOT levar imagem de assinatura.
- **FR-13304**: A carta MUST dizer que a convocação ainda não é o resultado ou, com o Requerimento exigido, que ainda não é a matrícula.
- **FR-13305**: Nenhuma frase da carta MUST afirmar aprovação, matrícula, contratação, ingresso ou direito à vaga, elogiar desempenho nem supor o
  gênero. O texto MUST servir a estudante, bolsista e servidor, e a sorteio, títulos e entrevista.
- **FR-13306**: O assunto MUST NOT mudar. O texto puro MUST dizer tudo o que o HTML diz.
- **FR-13307**: Nenhum e-mail do GPS MUST passar da largura da tela por causa de um endereço longo.

### B. A página da convocação

- **FR-13310**: Com a convocação comunicada, aberta e ainda sem resposta da pessoa, ou sem nada a fazer, a página MUST abrir com o painel: a vaga e o
  Edital, o título com o primeiro nome e a frase de por que a pessoa foi chamada, a de hoje.
- **FR-13311** *(revista em 29/12/2026 pela FR-14301 da `241`: a vaga confirmada também tem painel)*: O painel MUST NOT aparecer na chamada para regularizar, na convocação corrigida, antes da comunicação, depois de a pessoa enviar o
  primeiro documento ou atender, com o prazo vencido, com o resultado registrado ou na volta de um envio. Nesses casos vale o título de hoje.
- **FR-13312**: A ordem do resto da página MUST NOT mudar. No celular de 375 px, o prazo e o botão da ação
  MUST caber na primeira tela, como a `214` já pedia.
- **FR-13313**: O desenho do caminho MUST ser decorativo e parado para quem pede menos movimento.

### C. A conferência

- **FR-13320**: A conferência de convocar MUST mostrar o texto do e-mail que sai também na convocação por publicação no GPS. O nome e o link de
  cada pessoa aparecem como lugares marcados.
- **FR-13321**: MUST oferecer o e-mail na forma em que chega, composto pela mesma função do envio, com o que está preenchido na página. Abri-lo
  MUST NOT gravar, enviar nem reservar nada, e MUST exigir a mesma base do ato.

## Success Criteria

- **SC-6900**: As duas formas de convocar dizem a mesma carta, frase a frase, no que as duas têm em comum.
- **SC-6901**: A 375 px, nenhuma mensagem da galeria rola na horizontal, e o prazo da carta está nos primeiros 812 px.
- **SC-6902**: Convocar não ganha passo, campo nem confirmação.

## O que esta spec revê nas anteriores

| Spec | Requisito | O que muda |
|---|---|---|
| `121` | FR-3858 | o título da página, com o painel |
| `121` | FR-3883 | a mensagem inicial é a carta, salvo para regularizar |
| `121` | FR-3886 | o primeiro nome entra na carta |
| `214` | FR-11838 | o primeiro nome entra na carta |
