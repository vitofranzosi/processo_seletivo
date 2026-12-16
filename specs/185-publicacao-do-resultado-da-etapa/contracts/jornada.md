# Contrato da jornada

| Canal e ator | Entrada e operação | Resultado ou recusa |
|---|---|---|
| Gestão, Elaborador | Edital em elaboração, Etapa admitida, Sim ou Não e, por papel, um Evento do Cronograma ou "Novo Evento" com o período | O GPS marca os Eventos escolhidos, cria os novos na posição da data e desvincula os que deixaram de ser escolhidos, sem excluir nenhum. O papel sem Evento grava, com aviso ao lado; Evento inexistente, repetido, de outra função estrutural ou "Novo" sem início é recusado ao lado do seletor. A opção não aparece em Etapa fora do recorte. Revisão e documento exibem a previsão. *(16/12/2026)* |
| Gestão, Elaborador | Passo Cronograma sem um Evento associado | Recusa que nomeia a Etapa e o papel e diz onde trocar o Evento. *(16/12/2026)* |
| Gestão, Elaborador | Retificação que liga, desliga ou troca o Evento de um papel | Sem ato dependente, as mesmas escolhas da composição: adotar marca, criar acrescenta no fim, desligar e trocar desvinculam. Com ato dependente, recusa que nomeia o ato. *(Revisado em 16/12/2026)* |
| API do rascunho | Etapa com `ownResultPublication` e Eventos com `stageResult` | Recusa Sim fora do recorte, marca órfã, papel repetido e marca no período de inscrições ou no Evento de execução de uma Etapa. O papel que falta é recusado na publicação, e não na gravação. *(Revisado em 16/12/2026)* |
| Gestão, equipe autorizada na agenda | Etapa, relação e orientação de comparecimento | Convocação assinada e acessível na página pública. A autorização segue a do ato de agenda. |
| Gestão, Publicador da unidade | Etapa, natureza, signatário e confirmação da prévia | Publicação e documento. A gestão mostra motivos de recusa como falta de resultado, prazo em curso, recurso pendente ou prévia desatualizada. |
| Página pública do Edital | Identidade pública do ato | Convocação ou lista de resultados, documento, vigência e histórico. |
| Portal, titular da inscrição | Inscrição própria, desfecho e recurso | Desfecho, janela aplicável, acesso ao recurso e decisão individual com eventual indicação de reavaliação. |
| Gestão, operador de classificação ou convocação | Ato e recorte operacional | Aplica a definitiva vigente quando exigida. Se pendente, identifica a Etapa que impede a operação. |

A confirmação deve prever repetição segura e nova conferência quando a prévia estiver obsoleta.
O ato deve apresentar conteúdo e consequência do recorte antes da confirmação. O acompanhamento
do recurso exige autorização sobre a inscrição mesmo quando a identidade pública do ato é conhecida.
