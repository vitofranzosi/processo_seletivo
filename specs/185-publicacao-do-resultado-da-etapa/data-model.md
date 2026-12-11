# Modelo de dados — Publicação do resultado da Etapa

| Entidade | Relações e atributos |
|---|---|
| Etapa de Avaliação | Identidade estável no Edital. Declara publicação própria (Sim ou Não), admitida só na Etapa decisória restrita por modalidade. Ausência da declaração equivale a Não. O vínculo à verificação continua sendo o Evento da própria Etapa. |
| Evento do Cronograma | Ganha a marca opcional da publicação própria: Etapa (chave estrangeira, sem ação na exclusão) e papel — convocação, preliminar, recurso ou definitiva. A marca é inteira e há no máximo um Evento por papel e Etapa. No conteúdo publicado, `stageResult` com `stageId` e `role`, presente só no Evento marcado. |
| Ato de agenda | Referência à Etapa e à relação congelada de horários e inscrições convocadas. Origem do recorte da verificação. |
| Publicação de resultado da Etapa | Identidade pública, Edital, Etapa, versão normativa, ato de agenda, natureza, predecessor, motivo de sucessão, operador, signatário e instante. A preliminar fixa a referência do prazo aplicável. |
| Desfecho divulgado | Uma linha por inscrição no ato. Identifica o resultado consolidado que a originou e congela protocolo, Perfil e desfecho públicos. |
| Documento oficial | Documento e resumo de integridade vinculados ao ato. Reprodução pelo conteúdo congelado. |
| Recurso | Mantém a relação com inscrição e resultado contestado e cita a preliminar que fundamentou a abertura da janela. |

## Estados e invariantes

- Etapa com Sim tem exatamente um Evento marcado para cada um dos quatro papéis; Evento marcado
  aponta Etapa do mesmo rascunho com Sim. Declarar Não ou remover a Etapa remove os Eventos
  marcados para ela (revisão de 11/12/2026).
- A Retificação que liga ou desliga a publicação própria é recusada quando há ato dependente do
  regime vigente (FR-8713).

- A cadeia começa com a preliminar e avança para a definitiva depois da fase recursal. A
  correção cria um sucessor motivado. Cada estágio conserva os atos anteriores e possui
  um único ato vigente.
- A prévia é revogada se mudar a fonte de convocação, o resultado de origem, a versão
  aplicável ou o predecessor antes de confirmar. A confirmação repetida retorna o mesmo ato.
- A lista é completa para o recorte de convocados e cada linha pertence ao Edital e à Etapa do
  ato. A retirada da reserva conserva a inscrição e a modalidade declarada.
- A definitiva exige prazo encerrado e ausência de contestação ou reavaliação pendente.
- A classificação ou convocação dependente registra a fonte definitiva que consumiu.
- Publicação, linhas e documento são append-only e ficam sob gatilho e privilégios restritos.
