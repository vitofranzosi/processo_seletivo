# Feature Specification: Papéis na unidade ou num Processo só

**Feature Branch**: `claude/259-papeis-no-processo`

**Created**: 2026-12-30

**Status**: autorizada pelo usuário em 30/12/2026, com entregas por papel, prova em múltiplas unidades e a condição de evitar over-engineering.

> **Faixa de identificadores.** Abre em **FR-16300** e **SC-9300**. O teto medido em 30/12/2026, com as branches abertas, era o requisito dezesseis mil duzentos e vinte e nove.

## Por que esta feature existe

Um papel valia em todos os Processos da unidade. Para alguém elaborar os Editais de um só, a unidade dava o poder sobre todos. O catálogo de papéis estava certo; faltava dizer **onde** cada um vale.

A alternativa descartada foi marcar "elabora" na comissão: seria uma solução para um papel, repetida a cada papel novo.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Dar um papel num Processo (Priority: P1)

Dora administra os acessos da unidade. Ela escolhe o Processo pela busca, procura João, marca Elaborador, confere e confirma.

**Independent Test**: conceder num Processo e ler que os outros da unidade continuam inexistentes para João.

1. **Given** João sem papel, **When** Dora o faz Elaborador do Processo A, **Then** ele elabora os Editais do A, os de hoje e os futuros, e não alcança o B.
2. **Given** João com papel num Processo, **When** o Processo termina, **Then** o papel termina junto, e os outros vínculos dele continuam.

### User Story 2 — Trabalhar com papel num Processo só (Priority: P1)

João entra na unidade sem integrar comissão e sem outro papel, encontra o Edital em Minhas atividades e o envia para homologação.

**Independent Test**: comparar, rota a rota, o que ele vê com o que vê quem tem o papel na unidade.

### User Story 3 — Atuar em várias unidades (Priority: P1)

Ana elabora em todo o Cefor, só num Processo em Serra e só noutro em Vitória.

**Independent Test**: três unidades com Processos de código igual, e o que ela alcança em cada uma.

### User Story 4 — Encontrar o Processo entre muitos (Priority: P2)

A unidade tem 120 Processos em andamento. Dora encontra o certo pelo código ou pelo título.

**Independent Test**: 120 Processos, página de 20, duas opções fixas.

### Edge Cases

- **A unidade ativa muda em outra aba.** O envio da página antiga é recusado, e nada é gravado.
- **A pessoa já tem o papel na unidade inteira.** O do Processo é recusado: não acrescentaria nada.
- **A pessoa tem o papel no Processo e o recebe na unidade.** Os dois ficam, e revogar um não toca o outro.
- **O Processo terminou.** Ninguém mais recebe papel nele, e ele sai da escolha.
- **A pessoa está suspensa na unidade.** Nenhum dos dois alcances vale, e ela não recebe papel.
- **Unidades com Processos de código igual.** A unidade é dita em toda página que concede.

## Requirements *(mandatory)*

### O papel e o alcance

- **FR-16300**: Um papel MUST poder valer na unidade inteira ou num Processo só, com o mesmo nome e as mesmas permissões, num catálogo só.
- **FR-16301**: O papel num Processo MUST alcançar todos os Editais dele, atuais e futuros, e MUST terminar com ele. Não há papel por Edital.
- **FR-16302**: Os dois alcances MUST somar, e revogar um vínculo MUST NOT tocar os outros.
- **FR-16303**: Quem só tem papel em Processo MUST entrar na unidade e trabalhar sem comissão e sem outro papel.
- **FR-16304**: O papel num Processo MUST NOT dar acesso a outro: os demais MUST responder como inexistentes, nas rotas e nas listas.
- **FR-16317**: O papel num Processo MUST NOT dar mais leitura do que dá na unidade: quem não lê rascunho só sabe do Edital depois da publicação.
- **FR-16305**: Cada comando MUST conferir o Processo do objeto que altera, e não o da tela aberta. O comando que não disser o objeto MUST recusar.
- **FR-16306**: Quem pergunta pelos papéis da unidade MUST NOT receber o de um Processo.
- **FR-16307**: Um vínculo MUST NOT juntar unidade e Processo de unidades diferentes. O servidor recusa, e o banco também.
- **FR-16308**: A suspensão MUST parar os dois alcances. Impedimentos e segregação de funções comparam a pessoa, e MUST NOT mudar.
- **FR-16316**: O papel num Processo MUST NOT alterar o que é da unidade inteira, como os modelos de aviso.
- **FR-16309**: Só MUST ser oferecido num Processo o papel cujos comandos já conferem o objeto.

### Quem concede, e como

- **FR-16310**: A administração de acessos da unidade MUST conceder e revogar nos dois alcances, pelas mesmas regras: ninguém concede a si, e todo ato tem motivo e trilha. Ela MUST NOT ver nem alterar o acesso de outra unidade.
- **FR-16311**: Para isso, ela MUST ver o código e o título dos Processos em andamento da unidade, e nada mais deles.
- **FR-16312**: A tela MUST ter duas opções fixas, "Toda a unidade" e "Processo seletivo específico", e a segunda MUST escolher o Processo por busca, uma página por vez.
- **FR-16313**: Toda página que concede, e a conferência, MUST dizer a unidade e onde o papel vale. Ao mudar a unidade, a conferência MUST dizer em quantos Processos a pessoa continua com papel.
- **FR-16314**: O envio de uma página aberta em outra unidade MUST ser recusado, também na suspensão.
- **FR-16315**: A Equipe do Processo MUST mostrar os papéis separados da comissão, com a origem de cada um, sem permitir alterá-los a quem só organiza a comissão.

## Success Criteria *(mandatory)*

- **SC-9300**: Todos os comandos do papel, chamados contra outro Processo, são recusados sem alterar nada.
- **SC-9301**: No Processo dela, a pessoa vê as mesmas ações de quem tem o papel na unidade, em toda rota da gestão.
- **SC-9302**: O número de consultas não cresce com o número de Processos.

## Os papéis nos dois alcances

| Papel | No Processo | Razão |
|---|---|---|
| Elaborador, Homologador, Publicador, Julgador de recursos | Sim | |
| Exportador de matrículas, Comunicação | Podem vir pelo mesmo caminho | Ninguém pediu ainda |
| Gestor | Não | Cria e encerra Processos; dentro de um, isso é a presidência |
| Formalização, Captação | Não | Já têm designação e convite por Edital |
| Apoio ao atendimento | Não | O alcance é a inscrição da pessoa atendida |
| Auditor | Não | Fiscaliza de fora do Processo |
| Administrador de acessos, Integrante, piloto do assistente | Não | Não são de Processo |

## Fora do escopo

Papel por Edital, portarias, vigência, papéis novos, permissão configurável, e um Processo conduzido por várias unidades.
