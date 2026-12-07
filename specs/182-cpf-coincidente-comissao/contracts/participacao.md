# Contract: participação efetiva e gates

## Entrada central

`participacao.aferir(edital, inscricoes, instante)` recebe um recorte explícito de inscrições
enviadas e devolve:

- casos pendentes que intersectam o recorte;
- IDs efetivos, substituídos e sem efeito por incompatibilidade de identificação;
- decisão e fundamento de cada efeito;
- assinatura canônica do recorte, das revisões e das decisões.

Não interpreta habilitação, avaliação, deferimento, classificação ou contemplação. Em Edital sem
regra, todas as inscrições recebidas são efetivas para esta dimensão.

`participacao.exigir_estavel(...)` produz recusa de domínio com quantidade e destino da fila quando
há pendência/revisão. Nunca inclui CPF, nascimento ou ID público do caso.

`participacao.inscricoes_efetivas(...)` filtra somente depois de estabilidade e exige que o chamador
declare o universo do ato.

## Ordem e teto

1. exigir compatibilidade explícita para todas as identidades, coerente dentro do grupo e com no
   máximo um grupo compatível;
2. materializar `SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL` para todas as inscrições incompatíveis;
3. agrupar as identidades compatíveis reconhecidas como a mesma pessoa pela decisão vigente;
4. em cada Perfil, manter a maior `(submetida_em, protocolo)`;
5. se o snapshot publicar teto `N`, manter as `N` maiores entre as vencedoras dos Perfis;
6. materializar todos os efeitos, inclusive `EFETIVA`.

Pessoas distintas continuam com identidades e históricos independentes, mas somente o grupo cuja
identificação é compatível com o CPF pode produzir vantagem. Sem decisão, nenhuma regra escolhe e
o gate permanece fechado.

## Pontos obrigatórios

| Consumidor | Gate |
|---|---|
| relação de recebidas/preliminar/homologação | prévia e confirmação |
| relação de habilitados/sorteio | formação e confirmação |
| distribuição/avaliação | criação de trajetória e gravação de efeito |
| resultado | prontidão, ocorrência e consolidação |
| classificação | cálculo e emissão do ato |
| recurso | interposição dependente de resultado |
| ocupação | emissão/aplicação |
| convocação | seleção, confirmação e publicação |

## Compatibilidade da relação de recebidas

A publicação de recebidas sempre lista todas as inscrições enviadas. Preliminar e homologação usam
o efeito vigente e apresentam substituída ou sem efeito por incompatibilidade como situação
própria, sem CPF, sem Caso e sem Resultado de Etapa artificial.

## Concorrência

Prévia guarda assinatura. Confirmação recalcula sob trava do Processo; assinatura divergente recusa
o comando. Nova integrante ou revisão altera a assinatura. Repetição com a mesma chave de
idempotência devolve o ato anterior sem duplicá-lo.

## Revisão tardia

Atos já publicados não mudam. A nova assinatura bloqueia o próximo ato; a cadeia afetada deve
registrar seu sucessor/correção própria. O contrato não apaga nem recalcula silenciosamente.
