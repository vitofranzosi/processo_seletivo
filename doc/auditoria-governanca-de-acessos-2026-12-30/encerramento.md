# Encerramento com recurso por cumprir

30/12/2026. Reprodução, diagnóstico e proposta. **Corrigido depois, na `256`**; o texto abaixo é o de antes da correção.

## O defeito

Uma decisão favorável ao candidato pode ficar sem cumprimento, porque o Processo encerra com o recurso em aberto e depois recusa os atos que a cumpririam.

Oito casos rodaram pelos comandos do GPS, contra o PostgreSQL ([roteiro](roteiros/reproducao_decisao_que_nao_se_cumpre.py)). Em todos, o Edital já estava encerrado e o recurso chegou depois:

| Decisão | Processo ativo | Processo encerrado |
|---|---|---|
| Indeferido | nada a cumprir | nada a cumprir |
| Deferido com correção | cumpre: a nota muda e a ordem é refeita | **a nota muda, e a classificação não pode ser refeita** |
| Deferido com reavaliação | cumpre: redistribui, avalia, consolida, reclassifica | **nada se cumpre** |
| Deferido com providência | cumpre: nova ordem citando a decisão | **nada se cumpre** |

**Quem trava é o Processo encerrado, e não o Edital encerrado.** Com o Processo ativo, tudo se resolve.

## Por que acontece

Três causas, todas pequenas:

1. **O GPS já sabe e só avisa.** A tela "Encerrar Processo" lista recurso aguardando, prazo em curso, reavaliação e providência pendentes. Foi decidido na `130` (D-003) que ali isso é advertência.
2. **O Edital encerra com prazo de recurso aberto** quando o prazo é o da análise das inscrições. A régua só olha o prazo dos marcos ([roteiro](roteiros/reproducao_prazo_das_inscricoes.py)). Pelo código, o mesmo vale para o resultado próprio de uma Etapa; esse eu não reproduzi.
3. **Dá para divulgar resultado com o Processo encerrado**, o que abre prazo novo num Processo que não aceita mais atos. É leitura do código.

## A correção proposta

| # | Mudança | Tamanho |
|---|---|---|
| 1 | No Processo, as quatro pendências passam a impedir, para Edital **encerrado** | a lista e as frases já existem |
| 2 | A régua do Edital passa a olhar também o prazo das inscrições e o da Etapa | uma função |
| 3 | Resultado por divulgar, em marco que admite recurso, impede encerrar o Processo; e não se divulga depois do fim | uma condição em cada ponto |

Sem tabela, sem tela nova e sem exceção de acesso para o Julgador: quando o Processo encerra, não há mais o que julgar.

**Cancelamento.** Continua sempre aceito. Num Edital cancelado, a pendência segue como aviso na tela, com o que ficou aberto, e não impede o Processo.

**Processos existentes.** Nada muda nos já encerrados, e nenhum reabre. Só há homologação hoje.

**Documentação.** A FR-9803 da `196` e o comentário de `interface/prefiltros.py` dizem que o Edital encerrado se retifica. Não se retifica desde 01/11. Corrige-se no mesmo PR.

## O que não foi testado

O resultado próprio da Etapa, a divulgação com o Processo já encerrado e a comunicação ao candidato depois da decisão tardia.
