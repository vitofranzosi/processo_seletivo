# Feature Specification: As modalidades explicadas

**Feature Branch**: `claude/276-modalidades-explicadas`, sobre a da `275`

**Created**: 2027-01-01

**Status**: pedida pelo usuário em 01/01/2027, depois do estudo da inscrição guiada (`doc/estudo-inscricao-guiada-2027-01-01.md`): explicar cada modalidade, sem questionário.

> **Faixa de identificadores.** Abre em **FR-18100**, **SC-11100** e **UX-6600**.

## Por que esta feature existe

A inscrição mostrava as modalidades numa lista só de nomes. Quem podia concorrer a uma reserva precisava conhecer a sigla, e nada dizia que escolher a reserva não tira ninguém da ampla concorrência. O Edital já tinha um campo para explicar cada modalidade, que a elaboração escondia e o portal não mostrava.

## User Scenarios

### US1 — O candidato entende as opções antes de escolher (P1)

1. **Given** uma vaga com reservas, **When** a pessoa abre a inscrição, **Then** lê cada modalidade num cartão, com quem pode concorrer, e que quem escolhe uma reserva também concorre à ampla.
2. **When** toca num cartão, **Then** a escolha fica guardada, a lista de documentos muda, e a página continua no mesmo ponto.
3. **When** chega à revisão, **Then** lê a modalidade escolhida em destaque e a consequência dela.

### US2 — O gestor escreve a explicação uma vez, no Edital (P1)

1. **When** elabora o Perfil, **Then** encontra "Explicação para o candidato" em cada Modalidade, e a leva aos demais Perfis pelo gesto que já existe.
2. **Given** uma reserva sem explicação, **Then** a Revisão do Edital o diz, e nada é impedido.
3. **Given** um Edital publicado, **Then** a explicação se corrige por Retificação, como já se corrigia.

### Edge Cases

- **Onde a ampla já vinha marcada** (só as cotas declaradas, com vaga na linha geral): continua marcada. A revisão diz "Você não vai concorrer às vagas reservadas".
- **Vaga sem ampla**: a frase sobre a ampla não aparece, nem na escolha nem na revisão.
- **Uma modalidade só**: continua informada, sem escolha.
- **Sem explicação cadastrada, ou que só repete o nome**: o cartão mostra o nome.
- **Corrigir a escolha antes de a página voltar**: vale a última.
- **Recusa de outro campo depois de escolher**: a página mostra a recusa, e não a modalidade.
- **Explicação em mais de uma linha**: atravessa a Retificação sem mudar.
- **Teclado**: as setas percorrem todas as opções; a escolha se guarda ao sair delas.
- **Com arquivo subindo ou que falhou**: valem as regras da `275`.
- **Sem JavaScript**: escolhe-se e toca-se em "Revisar inscrição".

## Requirements

- **FR-18100**: A escolha da modalidade MUST ser feita em opções à vista, cada uma com o nome e a explicação cadastrada no Edital.
- **FR-18101**: Quando a vaga tem ampla concorrência e reserva, a tela MUST dizer que quem escolhe uma reserva também concorre à ampla. Quando não tem, MUST NOT dizer.
- **FR-18102**: A tela MUST dizer que as explicações são um resumo e que vale o Edital, com o caminho até ele.
- **FR-18103**: A opção marcada ao abrir MUST ser a mesma de antes. A DP-14 não muda.
- **FR-18104**: Guardar a escolha MUST devolver a pessoa ao mesmo ponto da página, com a confirmação ali.
- **FR-18105**: A revisão MUST destacar a modalidade e dizer a consequência: concorrer pela lista reservada e também pela ampla, ou não concorrer às reservas. Onde o Perfil não aponta a ampla, MUST valer o nome dela.
- **FR-18106**: A elaboração do Edital MUST oferecer a explicação de cada Modalidade, e MUST NOT exigi-la. A Revisão MUST dizer qual reserva está sem.
- **FR-18107**: A explicação MUST NOT enquadrar ninguém: nenhuma resposta é pedida, e nenhum dado novo é guardado.
- **UX-6600**: O cartão inteiro MUST ser o alvo do toque. A 375 px a página MUST NOT rolar de lado.
- **UX-6601**: Percorrer as opções com o teclado MUST NOT recarregar a página.

## Success Criteria

- **SC-11100**: Nenhuma etapa a mais na inscrição, e nenhuma migration.

## Fora do escopo

Perguntas, cálculo de renda e enquadramento (adiados pelo usuário). Deixar de marcar a ampla (DP-14). Os textos dos modelos do GPS, que precisam de revisão institucional ([estado](estado.md)).
