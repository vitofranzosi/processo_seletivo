# Feature Specification: Seis decisões da força-tarefa

**Created**: 2026-12-26

**Status**: Implementadas cinco. **A do concurso que a Caixa não realizou (decisão 8) saiu da entrega** depois da revisão independente: ver a seção dela.
Aprovadas pelo usuário em 26/12/2026 (*"Pode implementar as seis"*), pelas recomendações de
[`decisoes-para-o-usuario.md`](../225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md), linhas 4, 7, 8, 10, 20 e 24.

> **Uma spec só, de propósito**: são seis acertos pequenos, sem conceito novo. Faixa: **FR-12900** e **SC-6500**. A menor mudança que
> resolve: nenhuma tela nova, papel novo ou degrau novo do conteúdo publicado, salvo o que o requisito disser.

## Requirements

### Presidência suspensa (decisão 4)

- **FR-12900**: A pessoa com o acesso suspenso MUST NOT contar como presidência em nenhuma leitura que decida **quem conduz**: o Centro, Minhas atividades, "Quem faz o quê", os casos de CPF e a tela da comissão. Sem outra presidência, a condução MUST aparecer como do Gestor da unidade, e a tela MUST dizer por quê.
- **FR-12901**: As regras de **composição** da comissão — não ficar sem presidente ao retirar ou trocar alguém, exigir presidente para alocar — MUST continuar lendo o vínculo. Suspender alguém não impede o Gestor de alocar. Retirada a suspensão, tudo volta ao que era, sem gesto nenhum.

### A data da extração (decisão 7)

- **FR-12905**: Na Loteria Federal, a conferência do sorteio MUST avisar quando a data declarada cai em dia da semana sem extração, e quando o número do concurso não é o que se obtém contando as extrações regulares desde o último realizado. MUST ser aviso, e nunca recusa: a Caixa muda calendário em feriado. Sem resposta da Caixa, só o dia da semana se confere. *O calendário regular é uma extração na quarta e uma no fim de semana (desde 19/07/2026, em geral no domingo). Como a Caixa também retira extração em feriado, o aviso diz a contagem como estimativa, e nas semanas de feriado pode acusar um par certo.*

### O concurso que a Caixa não realizou (decisão 8) — fora da entrega

> Construída e retirada em 26/12/2026; está em `claude/227-concurso-nao-realizado`. A revisão independente mostrou que (1) a Caixa pode
> responder "não existe" a um concurso que existe, e a declaração, que não se desfaz, descartaria a extração; (2) ao declarar, o resultado do
> concurso seguinte já é conhecido, e a comissão poderia rejeitar uma semente; (3) o único salto encontrado, de 5490 a 5498 em 2020, passa do
> limite de cinco substitutas. A saída continua a de antes: Retificação com outro concurso, ainda por acontecer, e relação nova. **A FR-12910
> e a SC-6502 não foram entregues**, e a FR-12911 ficou na forma da FR-12912.

- **FR-12910**: Passado o instante declarado, quando a Caixa responde que o concurso não existe **e** o último concurso que ela informa é maior que ele, a tela do sorteio MUST oferecer, a quem conduz, declarar que ele não foi realizado, com motivo e ciência de que não se desfaz. A declaração registra a indisponibilidade com a evidência das duas respostas, e a regra de substituição publicada passa ao seguinte.
- **FR-12911**: Fora disso, nada se registra: falta de conexão, erro da Caixa sem a resposta de que o concurso não existe, ou último concurso menor ou igual. O comando MUST refazer a conferência, e não confiar na tela.

- **FR-12912**: A observação da extração MUST separar "a Caixa não respondeu" de "a Caixa diz que o concurso não existe", dizendo nesta a saída por Retificação; e, na Loteria Federal, resposta incompleta MUST NOT descartar a extração: nada se grava, e observar de novo continua possível.

### A frase do empate (decisão 10)

- **FR-12915**: A frase do Edital sobre o empate na última posição do corte MUST dizer qual é a posição, contados os suplentes, quando o Edital a fixa em número; quando não fixa, MUST dizer que é a última das posições, contados os suplentes. Vale para os próximos Editais: o que já foi publicado, e a Retificação dele, MUST continuar com a redação com que saiu.

- **FR-12916**: A opção que faz o corte esperar o empate MUST chamar-se "O corte espera resolver o empate" na composição, na Retificação, na prévia da classificação e no histórico do corte. Era "A faixa para no alvo", que se lia como "entram só os que cabem". O funcionamento não muda. *(Pedido pelo usuário em 26/12, depois das seis; responde à DP-1 da `094`.)*
- **FR-12917**: A regra da extração que o GPS sugere, e a dos três modelos por sorteio, MUST NOT dizer o dia da semana, que a Caixa muda. *(Idem.)*

### Quem avalia e ficou sem entrevista (decisão 20)

- **FR-12920**: Quem recebeu o aviso da programação e ficou sem nenhuma entrevista ainda por acontecer MUST entrar no próximo "Avisar as mudanças", com uma mensagem própria: não tem mais entrevistas naquela Etapa. Recebe uma vez; se voltar a ter entrevista, recebe a programação nova. Sem e-mail ou com o acesso suspenso, continua fora, com o motivo na tela.

### Dois campos que ninguém lê (decisão 24)

- **FR-12925**: "Informações sobre a classificação" e "sobre a convocação" do Perfil MUST deixar de ser gravadas: a composição, a API, o reaproveitamento, a importação e a semente não guardam mais valor nelas. O conteúdo publicado mantém as duas chaves, vazias, e o que já foi publicado MUST NOT mudar.

## Success Criteria

- **SC-6500**: Com o único presidente suspenso, o Gestor abre Minhas atividades e encontra a condução daquele certame como dele.
- **SC-6501**: Um Edital com extração em dia sem sorteio não chega à publicação sem que a Revisão o diga.
- **SC-6502** *(fora da entrega)*: Um concurso pulado pela Caixa deixa o sorteio seguir para o concurso seguinte sem Retificação.
- **SC-6503**: O documento de um Edital publicado antes desta spec sai idêntico, byte a byte.
