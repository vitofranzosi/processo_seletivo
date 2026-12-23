"""O envio dos eventos de conversão ao ifes-ads (210).

**O GPS avisa o sistema de campanhas do Ifes de que um ato aconteceu**: o Edital publicado,
retificado, encerrado ou cancelado, a inscrição enviada ou cancelada, a convocação e o desfecho
dela. O ifes-ads liga esses atos às pessoas que as campanhas alcançaram e mede o funil até a vaga.

**Nenhum ato do GPS conhece este app** (FR-11400). Um comando periódico lê os atos já gravados,
registra cada um como evento e o entrega fora da transação de quem o praticou. Uma falha aqui nunca
alcança a inscrição, a convocação ou o desfecho.

**Ponta da leitura, como `matriculas`** (D-013). O app lê `processos`, `publicacoes`, `inscricoes`,
`convocacao` e `identidade`, e nenhum deles o importa de volta:
`tests/test_integracao_ifes_ads_e_ponta.py` prende essa direção. Some inteiro, se a integração
acabar, sem que o produto perceba.

O contrato entre os dois sistemas é o v1 da H17, copiado em
`specs/210-eventos-de-conversao-ao-ifes-ads/contracts/ifes-ads-eventos.md`.
"""
