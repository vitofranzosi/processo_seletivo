# Implementation Plan: A vaga e a classificação que esperam quem falta

## Onde cada coisa mora

- **Quem ainda espera** (`resultados/application/espera.py`): entre os que não participam da última Etapa que a ordem lê, separa quem nenhum resultado decidiu. A participação continua tendo uma fonte só, `prontidao.participacao_detalhada`.
- **Por que a lista sai vazia** (`classificacao/application/lista_vazia.py`): o motivo, a recusa e a frase, lidos pelo comando, pela conferência, pela tela e pelo andamento.
- **O que segura a vaga reservada** (`ocupacao/application/pendencias.py`): as pendências, na ordem em que se resolvem. Perguntado só quando a conta cederia vaga.
- **A conta sem gravar** (`ocupacao/application/emissao.py`, `conferir_apuracao`): o cálculo da emissão, separado da gravação, para que a conferência, a tela e o Centro façam a pergunta ao próprio comando.
- **O empate** (`ocupacao/domain/apuracao.py`, `frase_do_empate`): o contexto da convocação passa a devolvê-lo como resposta (`empate`), e a chamada nova é recusada.
- **O diagnóstico** (`inventariar_atos_antes_da_hora`): transação só de leitura.

## Decisões

Estão em [research.md](research.md).

## Custo

Sem tabela, migration, permissão, rota ou script novo. O Centro só faz a conta da ocupação onde a resposta pode mudar: na lista reservada que cederia vaga, e no marco com empate sem solução. Medido nos 34 Editais de treinamento: até uma consulta a mais em 32 deles, e 895 contra 839 no de 24 vagas e 96 listas.
