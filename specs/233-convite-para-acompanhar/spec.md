# Feature Specification: Convite para acompanhar as inscrições de um Edital

**Feature Branch**: `claude/233-convite-para-acompanhar`
**Created**: 2026-12-28
**Status**: Implementada

## Contexto

A central de captação (`232`) mostra a procura por oferta enquanto as inscrições estão abertas. Quem sabe onde há menos concorrência pode mudar de polo
ou esperar o último dia, e o pior caso é só alguns saberem. Em 28/12/2026 o usuário decidiu que o painel é da equipe, e que quem gere o processo pode dar
acesso, Edital a Edital, a quem precisa acompanhar: o coordenador de um programa parceiro, por exemplo, que não tem conta no GPS.

### O que ficou decidido (28/12/2026)

1. Convida o Gestor ou a presidência da comissão, por nome e e-mail, num Edital publicado.
2. O convidado recebe um link e, para entrar, digita um código que chega **ao e-mail convidado**. Encaminhar o link não basta.
3. **O mesmo e-mail pode acompanhar vários Editais**, e os vê num painel só.
4. O código é pedido de novo a cada 7 dias, em cada aparelho. O acesso termina 30 dias depois do fim das inscrições.
5. A presidência vê os Editais do próprio Processo sem convite. Os demais membros, só convidados.
6. O papel Captação fica para quem precisa ver a unidade inteira.
7. Isto responde a P-2 da `232`: a procura não fica à vista de candidatos. Televisão, só em lugar de acesso restrito à equipe.
8. A seleção encerrada fica 30 dias no painel de todos, com o número final, menos na televisão, que mostra só o que está em andamento.

### O que não resolve

O código não impede o repasse: a pessoa pode entregá-lo ou fotografar a tela. Ele torna o repasse consciente, e a tela traz o nome de quem entrou.

### O que fica fora

Convidar várias pessoas ou vários Editais de uma vez; níveis de acesso; conta no GPS para o convidado; conferir se o convidado está inscrito na seleção.

## User Scenarios & Testing

### User Story 1: a coordenação acompanha o Edital dela (Priority: P1)

O Gestor abre o Edital publicado, escolhe *"Convidar para acompanhar as inscrições"* e informa o nome e o e-mail da coordenadora do programa. Ela recebe o
link, pede o código, digita-o e vê aquele Edital, e nada mais.

**Independent Test**: convidar um e-mail, abrir o link num navegador sem sessão, digitar o código e ver só o Edital do convite.

**Acceptance Scenarios**:

1. **Given** um convite, **When** a pessoa abre o link, **Then** a página diz para onde o código vai, com o e-mail mascarado, e nada é enviado ainda.
2. **Given** o código certo, **When** ela o digita, **Then** o painel abre só com os Editais em que aquele e-mail tem acesso.
3. **Given** o link encaminhado a outra pessoa, **When** ela o abre, **Then** só entra com o código que chegou ao e-mail convidado.

### User Story 2: um e-mail, vários Editais (Priority: P1)

A mesma coordenadora é convidada para um segundo Edital. Ele aparece no painel que ela já tem aberto, sem outro código.

### User Story 3: a equipe sabe quem acompanha (Priority: P1)

O Gestor vê quem tem acesso, quem convidou, se o e-mail saiu e quando a pessoa entrou com código pela última vez. Retira um acesso, e a tela da pessoa para na consulta
seguinte.

### Edge Cases

- **EC-1** O e-mail não sai: o convite fica, a tela diz que não saiu e oferece *"Enviar de novo"*.
- **EC-2** O mesmo e-mail convidado duas vezes no mesmo Edital, com maiúsculas ou espaços: é recusado, com a razão.
- **EC-3** O prazo é prorrogado por Retificação: o acesso acompanha a data nova.
- **EC-4** O Edital é encerrado ou cancelado: sai do painel na consulta seguinte.
- **EC-5** O convidado também tem login na gestão: vê a soma do que alcança por um caminho e por outro.
- **EC-7** O correio falha, ou o código já foi usado, e a pessoa pede outro no mesmo minuto: a tela diz quanto falta, e não que enviou.
- **EC-8** O período de inscrições é cancelado por Retificação: o painel diz que encerrou, sem a data que não chegou.
- **EC-6** Todos os acessos do e-mail terminaram: o link diz que terminou e a quem falar, e nenhum código é enviado.

## Requirements

### A. Quem convida

- **FR-13500**: MUST poder convidar, ver quem acompanha e retirar quem gere a comissão do Processo: o papel que a constitui ou a presidência. Só se convida em
  Edital publicado cujas inscrições não encerraram há mais de 30 dias.
- **FR-13501**: O mesmo e-mail MUST poder acompanhar quantos Editais receber, num painel só e com um código só. No mesmo Edital, MUST ter um convite vigente.
- **FR-13502**: O convidado MUST ver só os Editais em que tem acesso, mesmo que o endereço peça outros, e MUST NOT alcançar nenhuma outra tela da gestão.
- **FR-13503**: O convite MUST ser enviado por e-mail depois de gravado. A falha MUST NOT desfazê-lo, e a tela MUST dizê-la e permitir o reenvio.

### B. Como o convidado entra

- **FR-13504**: O link MUST NOT autenticar. O código MUST ir só ao e-mail do convite, por gesto na página, sob os limites do código de acesso da `010`. Confirmado, MUST valer 7 dias
  naquele aparelho.
- **FR-13505**: Retirar MUST valer na consulta seguinte da tela aberta, e MUST NOT apagar quem teve acesso, de quando até quando.
  Convidado de novo, o e-mail MUST passar por outro código naquele Edital, em todo aparelho.
- **FR-13506**: O acesso MUST terminar 30 dias depois do fim das inscrições da versão vigente. Até lá, a seleção encerrada MUST
  aparecer, marcada como encerrada e depois das abertas, a quem entra na central por convite, pela presidência ou pela permissão. A televisão MUST NOT mostrá-la.
- **FR-13507**: A presidência MUST ver os Editais publicados do Processo que preside, sem convite e sem a permissão `captacao:consultar`.
- **FR-13508**: A tela do convidado MUST mostrar o nome dele e o pedido de não divulgar, e MUST oferecer a saída do aparelho.

### C. O registro

- **FR-13509**: Convidar e retirar MUST ir à trilha, com o identificador do convite. Nome e e-mail MUST NOT ir à trilha nem ao log.
- **FR-13510**: Com a central desligada, as telas do convite MUST responder como endereço inexistente, e o Edital MUST NOT oferecê-las.

## Success Criteria

- **SC-7003**: Do link ao painel são três gestos: pedir o código, digitá-lo e abrir.
- **SC-7004**: As contas do painel do convidado são as da central, para o mesmo Edital, no mesmo instante.

## Operação e ajuda

1. **Cria responsabilidade operacional?** Uma, de quem convida: retirar o acesso de quem deixou de precisar. O vencimento cobre o esquecimento.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não. O Edital ganha uma linha em *"Precisa fazer outra coisa?"*.
4. **Muda tutorial ou ajuda?** Não.
5. **Pede procedimento novo?** Não. O correio de produção é o mesmo dos códigos de acesso.
