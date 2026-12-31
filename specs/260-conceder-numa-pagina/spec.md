# Feature Specification: Conceder acesso numa página, e quem falta no Processo

**Feature Branch**: `claude/dar-acesso-numa-pagina`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre a avaliação e o protótipo do mesmo dia, com o escopo fechado abaixo.

> **Faixa de identificadores.** Abre em **FR-16400** e **SC-9400**. O teto medido em 31/12/2026 era o requisito dezesseis mil trezentos e dezessete.

## Por que esta feature existe

A `259` acertou as permissões, e a tela não ajudava quem chega. Medido no sistema em 31/12/2026:

- criado um Processo sem ninguém para elaborar, a página dizia "Aguardando quem elabora" e "Nenhuma condição de atenção";
- entre 61 Processos, o recém-criado ficava na 39ª posição da lista de acessos;
- a Equipe dizia "equipe pronta" sem ninguém nos quatro papéis;
- dar três papéis num Processo novo passava por oito páginas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Conceder respondendo a três perguntas (Priority: P1)

Dora diz quem recebe, onde vale e o que a pessoa pode fazer, na mesma página, confere e confirma.

**Independent Test**: conceder três papéis num Processo recém-criado, entre 61, sem procurar o Processo.

1. **Given** a página aberta, **Then** nenhum alcance vem marcado e nenhum papel aparece.
2. **Given** pessoa e lugar escolhidos, **When** Dora troca um dos dois, **Then** os papéis são os que a pessoa tem na escolha nova, e nenhuma marca anterior permanece.

### User Story 2 — Saber o que falta no Processo recém-criado (Priority: P1)

Gil cria o Processo e lê quem já pode elaborar, o que ainda será preciso e a quem pedir.

**Independent Test**: a página sem ninguém, com quem elabore e com tudo coberto.

### Edge Cases

- **A unidade ativa muda em outra aba, no meio das escolhas.** A escolha seguinte é recusada, com a unidade atual nomeada.
- **A sessão expira, ou quem concede perde a capacidade, com a página aberta.** A escolha leva à entrada, que devolve a pessoa ao mesmo ponto, ou à página que diz o que falta.
- **O Edital já foi enviado, ou homologado.** O que falta agora passa a ser quem homologa, ou quem publica, e quem já fez a sua parte sai da conta.
- **Uma pessoa só tem os três papéis do Edital.** A página avisa que será preciso outra: quem enviou e homologou não publica.
- **A unidade não tem quem conceda acessos.** A página manda pedir à administração institucional.
- **Sem script.** Cada escolha é um endereço, e a página inteira volta.
- **Demonstração.** Não há vínculo, e "ninguém pode" seria falso: continua a frase de antes.

## Requirements *(mandatory)*

- **FR-16400**: Na unidade, conceder e alterar acesso MUST ser uma página só, com quem, onde e o quê, seguida da conferência da `254`, com o motivo e o histórico que já existiam.
- **FR-16401**: Os papéis MUST aparecer só depois de respondidos quem e onde, e nenhum alcance MUST vir marcado.
- **FR-16402**: Trocar a pessoa, o Processo ou o alcance MUST ler de novo os papéis que ela tem ali, sem levar marca nenhuma da escolha anterior.
- **FR-16403**: Os Processos MUST vir do mais novo para o mais antigo, na lista e na página. A página MUST oferecer cinco e a busca por código ou título, e só o que se mostra MUST sair do banco. Revê a ordem decidida na `259`.
- **FR-16404**: A escolha feita numa página aberta em outra unidade MUST ser recusada, como o envio (FR-16314). Nenhuma recusa MUST ficar sem mensagem, e a de uma escolha MUST NOT permanecer na seguinte.
- **FR-16405**: *(Revisto pela [`261`](../261-pagina-do-processo-enxuta/spec.md).)* Na página do Processo com Edital em elaboração, quem conduz MUST ler quem já pode elaborar ou que ninguém pode, o que ainda será preciso para publicar e a quem pedir. A tabela inteira MUST ficar na Equipe, a um clique. Revê a frase da FR-5304 da `147` na entrada institucional.
- **FR-16406**: A falta que para o trabalho agora MUST se distinguir da que só fará falta depois, conforme a etapa em que está cada Edital, e nenhuma MUST impedir ato algum.
- **FR-16407**: A Equipe MUST NOT dizer que está pronta. O cabeçalho MUST dizer os papéis que ainda faltam para publicar, e a tabela, quando cada um faz falta.
- **FR-16408**: Partindo do Processo ou da Equipe, a página MUST abrir com a unidade e o Processo já respondidos.
- **FR-16409**: A lista vazia de quem não conhece todos os Processos da unidade MUST NOT dizer que a unidade não tem nenhum.
- **FR-16410**: Quem só administra acessos MUST continuar vendo dos Processos só o código e o título (FR-16311), e a conferência MUST continuar dizendo a unidade, o alcance e em quantos Processos a pessoa mantém papel (FR-16313).

## Success Criteria *(mandatory)*

- **SC-9400**: Três papéis num Processo recém-criado, entre 61, pedem no máximo 9 cliques e nenhuma busca de Processo.
- **SC-9401**: As jornadas funcionam em 1280 e em 375 pixels, sem rolagem lateral, e pelo teclado, com o foco no que falta responder.

## Fora do escopo

Papéis, permissões, tabelas, notificações, aprovações, filtro por situação, concessão a várias pessoas de uma vez, e qualquer mudança nas competências do Gestor, da presidência ou da administração de acessos.
