# Feature Specification: A base de CEP vem com o sistema

**Feature Branch**: `claude/cep-que-vem-com-o-sistema`

**Created**: 2026-12-29

**Status**: Implementada e mergeada em 29/12/2026 (#787)

**Input**: "Esse lance do CEP TEM QUE SER ALGO MAIS PRÁTICO NO SERVIDOR. NÃO QUERO FAZER NADA NO TERMINAL."

**Numeração**: `FR-14700` a `FR-14706`, `SC-8000`.

## Por que esta feature existe

O Requerimento de Matrícula preenche o endereço pelo CEP, e **o campo não preenchia nada em ambiente nenhum**. O código estava certo. A base é que dependia de alguém baixar 379 MB, pôr no servidor, rodar um comando e repetir todo mês. Ninguém fazia, o responsável nunca foi definido, e o diagnóstico do ambiente chamava a falta de "não se aplica".

**A página do Requerimento não muda aqui.** O redesenho dela é outra entrega, ainda em protótipo, e esta não depende dele.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O CEP preenche o endereço, em qualquer servidor (Priority: P1)

Quem instala ou atualiza o GPS não faz nada pelo CEP: a base vem com o sistema.

**Independent Test**: num banco recém-criado, sem comando além dos de sempre, digitar um CEP no Requerimento.

**Acceptance Scenarios**:

1. **Given** um ambiente novo, **When** a pessoa informa o CEP, **Then** rua, bairro, município e UF aparecem.
2. **Given** a atualização do sistema com dados novos, **When** ela entra no ar, **Then** a consulta já responde pelos dados novos.
3. **Given** a base ausente ou ilegível, **When** a pessoa informa o CEP, **Then** ela preenche à mão e envia; **And** o diagnóstico do ambiente acusa a falha.
4. **Given** um servidor com o temporizador antigo ligado, **When** a nova versão é ativada, **Then** ele sai sozinho.

### Edge Cases

- **EC-1. CEP de cidade, sem rua.** Município e UF aparecem, e a pessoa escreve a rua.
- **EC-2. CEP que a base não tem.** Preenche-se à mão, e o envio conclui.

## Requirements *(mandatory)*

- **FR-14700**: A base de CEP DEVE vir com o sistema e responder desde a primeira subida, sem comando, sem arquivo a baixar e sem rotina agendada.
- **FR-14701**: A base DEVE trazer todos os CEPs da fonte, com rua, bairro, município, UF e código IBGE; sem latitude nem longitude (FR-391 da `029`); e com a data dos dados e a licença da fonte.
- **FR-14702**: O diagnóstico do ambiente DEVE consultar a base e tratar como falha a que não puder ser lida.
- **FR-14703**: Deixam de existir a tabela de CEPs, os comandos de carga e de situação, o temporizador mensal e o roteiro de operação deles.
- **FR-14704**: A troca dos dados DEVE ser uma mudança do sistema como outra qualquer. Os mesmos dados DEVEM gerar o mesmo arquivo.
- **FR-14705**: O CEP de quem preenche NÃO PODE sair da instituição nem ir a log. Continua valendo a decisão 009 da `029`: nenhuma consulta a serviço de terceiro.
- **FR-14706**: Base que não responde NÃO PODE impedir preenchimento nem envio (FR-390 da `029`).

## Success Criteria *(mandatory)*

- **SC-8000**: Num ambiente novo, o CEP responde com zero comandos além dos da instalação de sempre.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Tira uma: ninguém mais baixa, repõe nem carrega a base de CEP.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não. O preenchimento assistido que já existia passa a funcionar.
4. **Muda tutorial ou ajuda contextual?** Sim. O manual de implantação perde a carga do CEP, e o roteiro da base deixa de existir.
5. **Pede procedimento novo?** Não. Há duas migrations, aplicadas pela atualização de sempre.

## Assumptions

- A fonte continua a mesma da `029`, `gpfconfea/banco-ceps`, de licença MIT. Os dados são de 28/09/2025, os mais recentes que ela publicou.
- CEP muda pouco. O que ainda não estiver na base se digita à mão, como sempre foi.
- O arquivo tem 13 MB e entra no repositório. É o preço de não depender de ninguém no servidor.

## O que muda em outras specs

| Onde | O quê |
|---|---|
| `029`, T-015 | A carga por geração, o comando e o job mensal são substituídos pela base que vem com o sistema. As decisões 008 e 009 da `029` continuam |
| `222`, FR-12432, FR-12436 e FR-12470 | Base ausente passa de "não se aplica" a falha; a rotina da base de CEP deixa de existir |

## O que fica de fora

- A página do Requerimento.
- Consultar os Correios ou outro serviço em tempo real.
