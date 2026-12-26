# Feature Specification: Seis decisões da força-tarefa

**Created**: 2026-12-26

**Status**: Em implementação. Aprovadas pelo usuário em 26/12/2026 (*"Pode implementar as seis"*), pelas recomendações de
[`decisoes-para-o-usuario.md`](../225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md), linhas 4, 7, 8, 10, 20 e 24.

> **Uma spec só, de propósito**: são seis acertos pequenos, sem conceito novo. Faixa: **FR-12900** e **SC-6500**. A menor mudança que
> resolve: nenhuma tela nova, papel novo ou degrau novo do conteúdo publicado, salvo o que o requisito disser.

## Requirements

### Presidência suspensa (decisão 4)

- **FR-12900**: A pessoa com o acesso suspenso MUST NOT contar como presidência em nenhuma leitura que decida **quem conduz**: o Centro, Minhas atividades, "Quem faz o quê", os casos de CPF e a tela da comissão. Sem outra presidência, a condução MUST aparecer como do Gestor da unidade, e a tela MUST dizer por quê.
- **FR-12901**: As regras de **composição** da comissão — não ficar sem presidente ao retirar ou trocar alguém, exigir presidente para alocar — MUST continuar lendo o vínculo. Suspender alguém não impede o Gestor de alocar. Retirada a suspensão, tudo volta ao que era, sem gesto nenhum.

### A data da extração (decisão 7)

- **FR-12905**: Na Loteria Federal, a conferência do sorteio MUST avisar quando a data declarada cai em dia da semana sem extração, e quando o número do concurso não é o que se obtém contando as extrações regulares desde o último realizado. MUST ser aviso, e nunca recusa: a Caixa muda calendário em feriado. Sem resposta da Caixa, só o dia da semana se confere.

### O concurso que a Caixa não realizou (decisão 8)

- **FR-12910**: Passado o instante declarado, quando a Caixa responde que o concurso não existe **e** o último concurso que ela informa é maior que ele, a tela do sorteio MUST oferecer, a quem conduz, declarar que ele não foi realizado, com motivo e ciência de que não se desfaz. A declaração registra a indisponibilidade com a evidência das duas respostas, e a regra de substituição publicada passa ao seguinte.
- **FR-12911**: Fora disso, nada se registra: falta de conexão, erro da Caixa sem a resposta de que o concurso não existe, ou último concurso menor ou igual. O comando MUST refazer a conferência, e não confiar na tela.

### A frase do empate (decisão 10)

- **FR-12915**: A frase do Edital sobre o empate na última posição do corte MUST dizer qual é a posição, contados os suplentes, quando o Edital a fixa em número; quando não fixa, MUST dizer que é a última das posições, contados os suplentes. Vale para os próximos Editais: o que já foi publicado, e a Retificação dele, MUST continuar com a redação com que saiu.

### Quem avalia e ficou sem entrevista (decisão 20)

- **FR-12920**: Quem recebeu o aviso da programação e ficou sem nenhuma entrevista ainda por acontecer MUST entrar no próximo "Avisar as mudanças", com uma mensagem própria: não tem mais entrevistas naquela Etapa. Recebe uma vez; se voltar a ter entrevista, recebe a programação nova. Sem e-mail ou com o acesso suspenso, continua fora, com o motivo na tela.

### Dois campos que ninguém lê (decisão 24)

- **FR-12925**: "Informações sobre a classificação" e "sobre a convocação" do Perfil MUST deixar de ser gravadas: a composição, a API, o reaproveitamento, a importação e a semente não guardam mais valor nelas. O conteúdo publicado mantém as duas chaves, vazias, e o que já foi publicado MUST NOT mudar.

## Success Criteria

- **SC-6500**: Com o único presidente suspenso, o Gestor abre Minhas atividades e encontra a condução daquele certame como dele.
- **SC-6501**: Um Edital com extração em dia sem sorteio não chega à publicação sem que a Revisão o diga.
- **SC-6502**: Um concurso pulado pela Caixa deixa o sorteio seguir para o concurso seguinte sem Retificação.
- **SC-6503**: O documento de um Edital publicado antes desta spec sai idêntico, byte a byte.
