# Implementation Plan: A vaga e a classificação que esperam quem falta

## Onde cada coisa mora

- **Quem ainda espera** (`resultados/application/espera.py`): entre os que não participam da última Etapa que a ordem lê, separa quem nenhum resultado decidiu. A participação continua tendo uma fonte só, `prontidao.participacao_detalhada`.
- **Por que a lista sai vazia** (`classificacao/application/lista_vazia.py`): o motivo, a recusa e a frase, lidos pelo comando, pela conferência, pela tela e pelo andamento.
- **O que segura a vaga reservada** (`ocupacao/application/pendencias.py`): as pendências, na ordem em que se resolvem. Perguntado só quando a conta cederia vaga.
- **A conta sem gravar** (`ocupacao/application/emissao.py`, `conferir_apuracao`): o cálculo da emissão, separado da gravação, para que a conferência, a tela e o Centro façam a pergunta ao próprio comando.
- **O empate** (`ocupacao/domain/apuracao.py`, `frase_do_empate`): o contexto da convocação passa a devolvê-lo como resposta (`empate`), e a chamada nova é recusada.
- **O diagnóstico** (`inventariar_atos_antes_da_hora`): transação só de leitura.

## Decisões

### D-001 — Recusar a ocupação, e não apurar sem ceder

Apurar sem ceder gravaria uma ocupação que, pela regra do Edital, ainda deve mover vaga, e nada avisaria que falta outra. A recusa é o que a `225` já faz na verificação.

### D-002 — A pergunta é das pessoas da lista, e não da Etapa

Esperar a Etapa inteira pararia a lista por causa de gente de outro Perfil ou de outra lista. Só conta quem a vaga reservada ainda pode alcançar.

### D-003 — Quem ficou fora da faixa não segura a vaga

É a D-015 da `155`. Contá-los escolheria as opções A; não os contar mantém o que o GPS faz hoje. A escolha continua com o usuário.

### D-004 — O empate não muda quem a convocação já chamou

A leitura segue com a ampla sem ocupantes conhecidos, e só o que é novo é recusado. Esconder a página inteira por causa de uma lista era o defeito.

## Custo

Sem tabela, migration, permissão, rota ou script novo. O Centro faz a conta da ocupação só nas listas em que a ofereceria. Os orçamentos de consulta da suíte passam sem alteração.
