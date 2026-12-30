# Proposta: experimentar o assistente dentro da administração

> **Aprovada em 30/12/2026, com refinamentos**, e implementada na [`253`](../specs/253-experimentar-o-assistente/spec.md): as duas decisões
> abaixo com "sim", mais a repetição da pergunta em outro modelo, o histórico e a compatibilidade entre Editais e modelos.

*30/12/2026. O texto original da proposta. Protótipo navegável, com nove estados:
[prototipo-experimentar.html](estudo-servico-de-ia-institucional-2026-12-30/prototipo-experimentar.html).*

## O que é

Uma página, "Experimentar", aberta pelo cartão do serviço de IA. À esquerda, o painel que o candidato veria, com a mesma conversa. À direita, o que só a
administração vê sobre a resposta escolhida: se foi mostrada ou barrada, o que o GPS conferiu, os trechos do Edital e, recolhidos, os detalhes técnicos.

- **Edital e versão:** qualquer Edital publicado, na versão vigente ou numa anterior. Nunca um rascunho.
- **Modelo:** o em uso ou outro que já passou na conferência. Experimentar outro não muda o que a equipe e os candidatos usam.
- **Resposta barrada:** mostra o que o modelo escreveu e por que o GPS não mostrou. É o que mais ajuda a comparar modelos.

## Como se faz sem um segundo assistente

A página chama a mesma função que responde ao candidato e usa o mesmo painel. Muda só o que ela mostra ao lado, que o sistema já apura em cada pergunta. O que falta criar: a
página, a origem "experimento" no registro das conversas, a escolha do modelo só para aquela conversa e a exclusão por prazo.

## O que depende de você

1. **Guardar as conversas de experimento por 30 dias?** Recomendo que sim: a conversa precisa existir para ter continuação, e trinta dias bastam para comparar. Elas ficam fora da avaliação dos 95 casos.
2. **Mostrar o texto barrado?** Recomendo que sim, só aqui e com o aviso de que o candidato não viu. A `071` decidiu que nenhuma tela mostra os registros do piloto (FR-1461), e esta seria a exceção.

## O que não proponho

- Comparar dois modelos lado a lado na mesma tela: dobra o uso da GPU a cada pergunta, e trocar o modelo na lista já resolve.
- Dar nota às respostas aqui: a avaliação tem método próprio, com casos fixos e revisão de pessoas.
- Perguntar sobre rascunho de Edital: as fontes do assistente são o texto publicado.
