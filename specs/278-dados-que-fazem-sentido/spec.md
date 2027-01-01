# Feature Specification: Os dados exigidos pelo Edital, conferidos e à vista

**Feature Branch**: `claude/278-dados-que-fazem-sentido`

**Created**: 2027-01-01

**Status**: correção de defeitos reproduzidos na auditoria da jornada de inscrição de 01/01/2027, dentro da autorização do usuário para PRs pequenos.

> **Faixa de identificadores.** Abre em **FR-18300**, **SC-11300** e **UX-6800**.

## Por que esta feature existe

Três dos seis modelos do GPS pedem, na revisão, dados que decidem a classificação: meses de experiência e data de nascimento (`015`). Eles congelam no envio e não mudam mais. No navegador:

1. **Valores impossíveis entravam e congelavam**: -5 meses, nascimento no ano 200.
2. **Um número grande demais derrubava o envio** com erro 500, e a pessoa perdia o que tinha digitado.
3. **Depois do envio, eles sumiam**: nem a conferência os mostrava, embora a `010` exija ali "os dados informados" (FR-067). Quem errou um dígito não tinha como perceber a tempo de cancelar e refazer.
4. **Sair da revisão antes de enviar perde o que foi digitado**, e a tela não avisava.

## User Scenarios

### US1 — O engano de digitação é dito antes de congelar (P1)

1. **When** a pessoa informa um número negativo, um número grande demais ou uma data anterior a 1900, **Then** nada é enviado, a tela diz qual dado conferir, e o resto continua preenchido.

### US2 — Vejo o que declarei (P1)

1. **Given** a inscrição enviada, **When** a pessoa abre "Minha inscrição", **Then** lê cada dado exigido com o valor que informou.

### Edge Cases

- **Zero meses**: vale. É a resposta de quem não tem experiência.
- **Data futura**: passa. O dado pode ser o de algo que ainda vai acontecer, e o sistema não sabe que um campo é "nascimento".
- **Valor exagerado, mas possível**: passa. Quem julga é a comissão.
- **Edital sem dado exigido**: nada muda.
- **Retificação posterior**: a conferência usa os nomes da versão que a pessoa aceitou.
- **Navegador que não confere os limites**: o servidor confere.

## Requirements

- **FR-18300**: O envio MUST recusar número negativo ou maior que o que o sistema guarda, e data anterior a 1900, dizendo qual dado conferir. A recusa MUST NOT depender do navegador.
- **FR-18301**: A recusa MUST conservar na tela os outros dados e as declarações, e MUST ser registrada para o atendimento (`235`).
- **FR-18302**: O sistema MUST NOT recusar valor possível por parecer exagerado, nem data futura.
- **FR-18303**: A conferência da inscrição enviada MUST mostrar cada dado exigido com o valor congelado.
- **UX-6800**: A revisão MUST dizer que sair antes de enviar perde esses dados, enquanto isso for verdade. *(Deixou de ser verdade com a `280`, que os guarda no rascunho: a frase saiu.)*

## Success Criteria

- **SC-11300**: Nenhum valor digitado nesses campos termina em erro 500.
- **SC-11301**: Todo dado que entra na classificação pode ser lido por quem o declarou.

## Fora do escopo

- **Guardar esses dados no rascunho.** Pede campo novo no banco com dado pessoal, e está proposto ao usuário na auditoria.
- **Aproveitar a data de nascimento do cadastro.** A `180` decidiu que não (FR-8318), e rever isso é do usuário.
- **Mostrá-los no comprovante e no e-mail.** Muda o documento que a pessoa guarda, e segue como proposta.
