# Feature Specification: O resultado que ainda pode mudar, avisado antes

**Feature Branch**: `claude/291-aviso-do-resultado-preliminar`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, só como mudança de apresentação.

> **Faixa de identificadores.** Abre em **FR-19700**, **SC-12700** e **UX-8100**.

## Por que esta feature existe

Com o prazo de recurso aberto, o GPS recomendava aguardar ao definir quem avança, não dizia nada ao definir as vagas nem ao convocar, e voltava a falar do assunto depois de convocar. O aviso sumia justamente na decisão que manda mensagem às pessoas.

## O limite desta entrega

**Avisa, e não impede.** Nenhum comando muda: define-se e convoca-se em todas as situações em que isso já era possível. O que muda é o que a tela diz e qual botão tem mais peso.

## User Scenarios & Testing *(mandatory)*

1. **Given** o prazo de recurso aberto, **When** a presidência abre o Centro com titulares a chamar, **Then** lê, na própria ação, até quando o prazo vai, e o link continua lá.
2. **Given** o mesmo, **When** abre a conferência da convocação, **Then** o botão principal é "Voltar sem convocar", e convocar continua possível, com "mesmo assim" no rótulo.
3. **Given** o prazo encerrado e o definitivo por publicar, **When** confere, **Then** lê isso, e o botão de convocar é o principal, como sempre.
4. **Given** recurso sem conclusão, **When** confere, **Then** lê que a classificação ainda pode mudar, e a recomendação de aguardar.
5. **Given** o definitivo publicado, **When** confere, **Then** não lê aviso nenhum.

### Edge Cases

- **Resultado ainda não divulgado, com recurso previsto**: diz que o prazo só começa com a divulgação.
- **Edital que não prevê recurso**: sem divulgação, nada a avisar; com o preliminar no ar, diz que falta o definitivo.
- **Listas em situações diferentes**: cada aviso diz a que listas se refere.
- **Recurso interposto com o prazo ainda correndo**: a frase diz os dois fatos.
- **Classificação refeita depois do preliminar**: diz que a nova ainda não foi divulgada, e não que o prazo terminou. Não recomenda aguardar: o que falta ali é divulgar, e não esperar.
- **Só parte das listas tem ato**: na tela das vagas, o aviso diz de quais fala.
- **O mesmo ato em muitas vagas ou Editais**: fechada, a linha diz em quantas o resultado ainda não é definitivo; aberta, cada uma traz o aviso inteiro.
- **Lista já definida**: a tela das vagas não avisa sobre ela.
- **Quem só consulta**: não lê o aviso nas telas da decisão, que não é dele.

## Requirements *(mandatory)*

- **FR-19700**: A tela das vagas e a da convocação MUST dizer que o resultado ainda pode mudar, antes do ato, a quem o pratica e só quando há ato a praticar.
- **FR-19701**: O Centro e Minhas atividades MUST dizer o mesmo junto da ação de definir as vagas e da de convocar. A ação MUST continuar no mesmo grupo, com o mesmo link e a mesma contagem: avisos diferentes em duas listas MUST NOT dividir uma ação em duas.
- **FR-19702**: As conferências das vagas, de uma lista e de várias, e as da convocação, dos titulares e de uma pessoa, MUST mostrar o aviso antes do botão.
- **FR-19703**: Com o prazo aberto, recurso sem conclusão ou nenhum resultado divulgado, o botão principal da conferência MUST ser o de voltar. O do ato MUST continuar disponível, com "mesmo assim". Com o prazo encerrado, o aviso MUST ficar e o botão MUST NOT mudar. Numa conferência de várias listas, o botão só muda quando a recomendação é para todas.
- **FR-19704**: O prazo e os recursos sem conclusão MUST vir da leitura que já impede a publicação definitiva. A tela MUST NOT dizer que o prazo terminou sem que essa leitura o diga, e o Centro e a tela MUST dizer o mesmo da mesma lista.
- **FR-19705**: Nenhum comando MUST consultar o aviso, e nenhuma convocação ou definição que era aceita MUST passar a ser recusada.

- **UX-8100**: O aviso MUST ter um título e uma frase, com a data e a hora quando houver prazo.

## Success Criteria

- **SC-12700**: Não há decisão de vagas ou de convocação, com o resultado ainda preliminar, em que a pessoa só descubra isso depois.
- **SC-12701**: Nenhuma ação sai do Centro nem perde o link por causa do aviso.

## Fora do escopo

- **Dois casos que esperam o usuário**: o definitivo publicado de uma classificação que depois foi refeita, e o recurso contra o resultado de uma Etapa com publicação própria. Hoje o aviso não fala deles.
- Impedir a convocação antes do definitivo: é regra, e é da instituição.
