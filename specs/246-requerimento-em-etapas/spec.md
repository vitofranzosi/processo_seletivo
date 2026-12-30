# Feature Specification: O Requerimento de Matrícula em etapas

**Feature Branch**: `claude/requerimento-em-etapas`

**Created**: 2026-12-29

**Status**: Implementada e mergeada em 30/12/2026 (#789)

**Input**: "Aprovo a direção proposta. Pode avançar com a implementação da versão em quatro etapas, na largura padrão do GPS, com a barra de progresso horizontal, conforme o primeiro protótipo."

**Numeração**: `FR-14800` a `FR-14816`, `SC-8010` a `SC-8013`, `UX-4170` a `UX-4177`.

**Depende de**: `029`, `189`, `242` e `245`, todas na `main`. O protótipo aprovado está em [doc/prototipo-requerimento-em-etapas-2026-12-29](../../doc/prototipo-requerimento-em-etapas-2026-12-29/LEIAME.md).

## Por que esta feature existe

O Requerimento era um formulário só, com mais de vinte campos numa coluna e todos os erros numa lista no topo. Funcionava, e parecia um papel de balcão. Quem perdia a conexão perdia o que tinha escrito, e quem deixava a sessão vencer via "não encontrado".

O que se pergunta **não muda**: os campos, as obrigações, o PDF, o dossiê e a planilha são os da `029`, da `221` e da `242`. Muda como se responde.

### Palavras

**Parte** é cada página do Requerimento. **Conferência** é a última, que mostra as respostas e envia. **Janela** é cada aba ou aparelho em que a mesma pessoa tem a página aberta.

## Clarifications

### Session 2026-12-29

- **Do usuário:** quatro etapas; a largura do GPS; salvar ao continuar; um contador numerado por página; atendimento só para quem precisa; responsável legal como etapa de quem é menor; abrir na conferência o que já foi enviado; nenhuma sobrescrita em silêncio; e a calculadora de renda fica fora.
- **Do usuário, depois de ver as etapas prontas:** a estrutura fica, e o acabamento muda. A proposta visual foi aprovada em 29/12, antes do código: [doc/refino-visual-do-requerimento-2026-12-29](../../doc/refino-visual-do-requerimento-2026-12-29/LEIAME.md). Ver D-011.
- Q: A filiação fica à vista ou recolhida? → A: À vista. Ver D-006.
- Q: O CPF aparece inteiro? → A: Sim. Ver D-009.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Lia responde pelo celular, em duas vezes (Priority: P1)

Lia foi convocada. Responde os dados pessoais no ônibus, toca em *Continuar* e guarda o telefone. À noite abre no computador: a página está em *Contato e endereço*, e o que ela disse continua lá. Digita o CEP, o endereço aparece, e ela só escreve o número. Confere, aceita e envia. A página volta à convocação, que diz o que vem depois.

**Independent Test**: percorrer as partes em dois navegadores e enviar, sem usar o Voltar.

1. **Given** uma parte respondida, **When** ela continua, **Then** está salva, **and** a página seguinte abre.
2. **Given** algo em branco, **When** ela continua, **Then** o resto está salvo, **and** só o que falta é marcado.
3. **Given** o Requerimento pela metade, **When** ela volta depois, **Then** abre na primeira parte em que falta algo.
4. **Given** a conferência, **When** ela edita uma parte, **Then** volta à conferência ao salvar.

### User Story 2 — Nada se perde (Priority: P1)

A internet de Rui cai quando ele toca em *Continuar*. A página fica como está e diz que não conseguiu salvar. Ele toca de novo quando a rede volta, e segue.

**Independent Test**: cortar a rede, a resposta, a sessão e abrir uma segunda janela, uma falha de cada vez.

1. **Given** a rede fora, ou o servidor com erro, **When** ele continua, **Then** as respostas ficam na tela, com o que fazer.
2. **Given** a sessão vencida, **When** ele continua, **Then** a página fica e oferece entrar de novo noutra janela; depois, o mesmo botão salva.
3. **Given** outra janela que gravou no meio, **When** ele continua, **Then** nada é sobrescrito, **and** ele escolhe entre o que está salvo e o que está na tela.
4. **Given** dois toques em *Enviar*, ou um envio cuja resposta se perdeu, **When** ele tenta de novo, **Then** há um envio só, sem erro.

### User Story 3 — Bia corrige o que já enviou (Priority: P1)

Bia mudou de casa. Abre o enviado, edita o endereço, vê o de antes ao lado do novo e envia a atualização. Até ali, valia o primeiro.

**Independent Test**: alterar, cancelar e conferir que nada mudou; alterar, enviar e conferir o novo e o anterior.

### User Story 4 — Caio tem 17 anos, e Tomás nasceu em Lisboa (Priority: P2)

Caio vê uma parte a mais, a do responsável, depois da data de nascimento. Tomás escolhe *Estrangeira*, e a UF dá lugar ao país.

**Independent Test**: percorrer os dois casos da `242` pelas partes.

### Edge Cases

- **EC-1 A correção da data faz a pessoa ficar menor.** A parte do responsável passa a existir, e é para lá que ela vai (FR-14804).
- **EC-2 Emancipação declarada, e a data corrigida para menos de 16 anos.** O envio é recusado, e a página abre na parte do responsável (FR-14806).
- **EC-3 O prazo vence com a página aberta.** O salvamento é recusado com a frase de sempre, e as respostas ficam na tela.
- **EC-4 A declaração do Edital muda entre a leitura e o envio.** O aceite é pedido de novo (FR-14815).
- **EC-5 Sem script.** Os campos ficam todos à vista e os botões enviam a página. A pessoa conclui.
- **EC-6 A pessoa marca que precisa de atendimento e não escreve nada.** *Continuar* pede o texto; *Salvar e sair* não (D-005).

## Requirements *(mandatory)*

### A. As partes

- **FR-14800**: O Requerimento MUST ter quatro partes: dados pessoais; contato e endereço; renda e atendimento; e conferir e enviar. Quem tem menos de 18 anos MUST ter uma a mais, a do responsável legal, logo depois dos dados pessoais, e os demais MUST NOT vê-la.
- **FR-14801**: Cada página MUST mostrar uma parte só, com o próprio endereço.
- **FR-14802**: Sem parte pedida, MUST abrir na primeira em que falta algo, ou na conferência. A parte que ainda não cabe MUST levar à primeira incompleta. Voltar e atualizar no navegador MUST mostrar a mesma parte, com o que está salvo.
- **FR-14803**: *Continuar*, *Voltar* e *Salvar e sair* MUST salvar o que está na página, mesmo incompleto.
- **FR-14804**: A conferência MUST mostrar o que está gravado, com um caminho para editar cada parte, que devolve à conferência. Se o gravado mudou desde que ela abriu, enviar MUST ser recusado, e a página MUST mostrar o que vale agora.

### B. O que a pessoa sabe

- **FR-14805**: A página MUST dizer quando salvou, e que o Requerimento ainda não foi enviado. Sair com resposta por salvar MUST pedir confirmação, e só então.
- **FR-14806**: O que falta MUST ser marcado no campo, com o cursor no primeiro e o total ao lado do botão. O valor que não se lê MUST voltar com a frase do que fazer, sem apagar nada. Página que a pessoa ainda não respondeu MUST NOT cobrar nada.
- **FR-14807**: A marca de opcional MUST sair da mesma regra que o envio aplica, para as duas nunca divergirem.
- **FR-14808**: RG e título de eleitor MUST ficar recolhidos, e abertos quando houver resposta. A cidade de quem nasceu no Brasil MUST ser escolhida na lista do estado.
- **FR-14809**: O endereço MUST aparecer depois do CEP, preenchido por ele no oitavo número, com o cursor no número da casa. CEP desconhecido MUST abrir os campos.
- **FR-14815**: O aceite dado MUST continuar marcado quando o envio volta por outro motivo, e MUST NOT continuar se o texto da declaração mudou.

### C. Nada se perde

- **FR-14810**: O que outra janela gravou MUST NOT ser sobrescrito sem a pessoa dizer. Salvar de novo o que já está gravado MUST NOT ser conflito. Quem já enviou por outra janela MUST ler isso, e não uma falha de conexão.
- **FR-14811**: Com a sessão vencida, a página MUST levar ao acesso com a volta, e o salvamento MUST avisar sem apagar o que está na tela.
- **FR-14812**: Enviar de novo o mesmo Requerimento, ou a mesma atualização, MUST levar aonde o primeiro envio levou, sem outro ato e sem erro.
- **FR-14816**: Quando a resposta não chega, a página MUST ficar com as respostas, dizer que não salvou e deixar tentar de novo.

### D. Depois de enviar

- **FR-14813**: A atualização do que já foi enviado MUST abrir na conferência e MUST mostrar o valor de antes no que mudou. Nada MUST ser gravado antes de *Enviar atualização*.
- **FR-14814**: Enviar, na convocação, MUST levar à página da convocação, com a confirmação e o próximo passo. Na inscrição, continua a FR-9102 da `189`.

### Experiência

- **UX-4170**: Toda linha completa de campos MUST terminar na margem direita do painel, dentro da largura do GPS.
- **UX-4171**: O campo em branco MUST levar uma palavra ao lado do rótulo. A frase fica para o que precisa de explicação.
- **UX-4172**: MUST haver um contador numerado por página. Na inscrição é o dela, e as partes vão sem número. O progresso MUST distinguir, sem depender da cor, a parte respondida, a de agora e a que vem, e MUST NOT parecer completo antes do envio.
- **UX-4173**: O percurso inteiro MUST funcionar só com o teclado, e a 320 px sem rolagem lateral.
- **UX-4174**: Toda etapa MUST ter a mesma composição: à esquerda o assunto, à direita as respostas, e no pé as ações, na linha dos campos. No celular, tudo se empilha.
- **UX-4175**: O que já se sabe e não se muda ali MUST ser texto, e não campo: nome, CPF, e o município e o estado que vieram do CEP. Os campos MUST voltar quando o CEP não é achado.
- **UX-4176**: As faixas da renda MUST ficar à vista, e *Prefiro não declarar*, à parte delas. A conta MUST ficar à vista, e só o exemplo se recolhe.
- **UX-4177**: Na conferência, o endereço MUST se ler como num envelope, e a resposta em branco MUST se dizer no lugar dela. O que falta fazer, *Ainda não enviado*, MUST ficar junto do botão, sem sinal de concluído.

## Success Criteria *(mandatory)*

- **SC-8010**: Os seis casos — inscrição, convocação, retomada, atualização, menor e estrangeiro — chegam ao fim sem o Voltar do navegador.
- **SC-8011**: Em cada falha da História 2, nenhuma resposta some da tela e nenhuma se sobrescreve sem aviso.
- **SC-8012**: O que se coleta, o PDF, o dossiê e a planilha saem iguais aos de antes.
- **SC-8013**: Três pessoas que nunca viram a tela concluem pelo celular, sem ajuda. *(Humana.)*

## O que muda em outras specs

| Onde | O quê |
|---|---|
| `029`, `UX-053` | O que o sistema já sabe fica junto da parte a que pertence, e a inscrição, na conferência |
| `118`, `FR-3755` | O aviso do envio aparece na página da convocação, e diz "Veja abaixo" |
| `189`, `FR-9103` | *Guardar* passa a se chamar *Salvar e sair*, e a mensagem diz "salvo" |
| `189`, `FR-9111` | O envio na convocação leva à convocação, e não à página do enviado |
| `189`, `FR-9114` | *Continuar* e *Voltar* também gravam, e a frase diz isso |
| `189`, `UX-1141` | A ação principal das partes é *Continuar* |
| `189`, decisão contra o aviso ao sair | Passa a haver o aviso. Ver D-008 |

## O que fica de fora

- **Calculadora de renda.** Oportunidade futura: a pessoa daria a soma e o número de moradores, e a página marcaria a faixa sem guardar os dois números. Até lá, a conta se explica em texto (D-010).
- **Mudar o que se pergunta**, ou o nome social, que é a `243`.
- **Salvar a cada campo.** O que se salva é a parte, num gesto da pessoa.
- **Guardar respostas no navegador.** O aparelho pode ser de outra pessoa, e a regra do portal o proíbe.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Nenhum dado novo.** A caixa do atendimento não é gravada nem enviada com nome.
- **Na sessão** ficam só a parte, a versão da declaração e o que faltou; nunca o que a pessoa respondeu.
- **No navegador**, nada. **Na trilha**, nada além do que a `029` já registra.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Ninguém roda nem configura nada.
2. **Gera pendência para Minhas atividades?** Não. A pendência do Requerimento é a mesma.
3. **Altera um fluxo existente?** Sim: o do candidato ao preencher o Requerimento. O da comissão não muda.
4. **Muda tutorial ou ajuda contextual?** Sim: a Visão do Sistema e as Novidades, em PR próprio depois do merge.
5. **Pede procedimento novo?** Não.

## Assumptions

- O GPS não está em produção, e os rascunhos da homologação continuam abrindo: as partes saem dos campos que já existem.
- O leitor de tela foi verificado pelos nomes, descrições e ordem que ele lê, e não por uma pessoa que o usa.
