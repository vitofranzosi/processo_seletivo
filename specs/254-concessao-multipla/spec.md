# Feature Specification: Vários papéis numa operação

**Feature Branch**: `claude/254-concessao-multipla`

**Created**: 2026-12-30

**Status**: autorizada pelo usuário em 30/12/2026, com ordem de implementar e a condição de evitar over-engineering.

> **Faixa de identificadores.** Abre em **FR-15800** e **SC-8800**. O teto medido em 30/12/2026, com as branches abertas, era o requisito quinze mil setecentos e setenta e um.

## Por que esta feature existe

Dar três papéis à mesma pessoa pedia três vezes a mesma jornada: 12 cliques, 3 escolhas, 3 buscas, 3 motivos e 9 envios, medidos na tela em 30/12/2026. E quem concedia nunca via o conjunto: a lista tinha uma linha por vínculo, e o papel repetido só era recusado depois da conferência.

O dado já acumula papéis. O limite era da tela.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Definir de uma vez o que a pessoa faz (Priority: P1)

Dora busca João, marca Elaborador, Homologador e Julgador, confere, informa a portaria e confirma.

**Independent Test**: conceder três papéis a quem não tem nenhum, e ler os vínculos e a trilha.

1. **Given** João sem papel, **When** Dora confirma três, **Then** ele tem três vínculos, cada um com o seu evento, o mesmo motivo e a mesma correlação.
2. **Given** João com dois papéis, **When** Dora desmarca um e marca outro, **Then** a conferência mostra o que entra, o que sai e o que continua, e os dois atos são gravados juntos.

### User Story 2 — Ver quem tem o quê (Priority: P2)

Dora abre Acessos e lê uma linha por pessoa. Para saber quem homologa, lê por papel.

**Independent Test**: uma pessoa com três papéis aparece uma vez na leitura por pessoa.

### Edge Cases

- **Outra pessoa muda o acesso entre a página e o envio.** Nada é gravado, e a página volta com o que vale agora.
- **Um dos papéis é recusado.** Nenhum é gravado.
- **Nada foi marcado nem desmarcado.** Recusa que diz isso.
- **A pessoa está suspensa na unidade.** Não ganha papel; pode perder.
- **A pessoa também é Administradora de acessos.** Esse papel é do nível acima: não aparece entre os marcáveis, e não muda.

## Requirements *(mandatory)*

- **FR-15800**: A lista de Acessos da unidade MUST ter uma linha por pessoa, com todos os papéis dela, e MUST poder ser lida por papel, inclusive os que ninguém tem.
- **FR-15801**: A tela MUST mostrar marcados os papéis que a pessoa já tem. Marcar concede e desmarcar revoga; não há outro caminho para revogar na unidade.
- **FR-15802**: Os papéis MUST vir agrupados pela natureza do trabalho, cada um com a frase do que permite. Todo papel concedível MUST estar em um grupo, e em um só.
- **FR-15803**: Uma conferência MUST mostrar o que a pessoa passa a ter, deixa de ter e continua tendo, inclusive pelas comissões, com um motivo único. Revê a FR-3116 da `107`, que descrevia um papel por confirmação.
- **FR-15804**: A alteração MUST ser gravada inteira ou não ser gravada. Cada papel MUST manter o seu vínculo, ou a sua revogação, e o seu evento de trilha, com a correlação comum.
- **FR-15805**: O comando MUST recusar quando os papéis vigentes não são os que a tela mostrou.
- **FR-15806**: As recusas da `106` e da `107` MUST continuar: autoconcessão, motivo, papel de acesso, pessoa inativa, suspensão e unidade fora do formulário.
- **FR-15807**: Acumular elaborar, homologar e publicar MUST ser permitido, e a conferência MUST lembrar que a mesma pessoa não conclui os três atos no mesmo Edital.

## Success Criteria *(mandatory)*

- **SC-8800**: Dar três papéis a uma pessoa pede uma busca, um motivo, uma conferência e no máximo 8 cliques.

## Fora do escopo

Papel por Processo, mudança em qualquer permissão, tabela nova e o nível institucional, que concede um papel só.
