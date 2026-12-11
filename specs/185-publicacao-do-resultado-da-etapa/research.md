# Pesquisa técnica — Publicação do resultado da Etapa

## Convocação anterior à verificação

Usar a relação congelada do ato da agenda da Etapa como fonte da convocação. A agenda já
congela horários individualizados e produz documento. A divulgação da convocação deve apontar
para a Etapa e o ato de agenda vigente. A implementação deverá conferir que a relação pública
usa a projeção minimizada desta spec e expõe somente os dados de comparecimento aprovados.
Uma lista mantida à parte criaria duas fontes para o mesmo conjunto de convocados.

Referência: [publicação da agenda](../../backend/processo_seletivo/agendamento/application/publicar.py).

## Resultado próprio

Criar cadeia em `divulgacao` por Edital e Etapa, reutilizando os padrões de prévia assinada,
transação, idempotência, autoridade, trilha e PDF/A da publicação de inscrições. O
`PublicacaoResultado` atual cita um ato de ordenação e usa os eixos de um marco. Tornar essa
referência opcional misturaria duas identidades e mudaria garantias dos consumidores atuais.

Referências: [divulgação do marco](../../backend/processo_seletivo/divulgacao/application/publicar.py),
[publicação de inscrições](../../backend/processo_seletivo/divulgacao/application/inscricoes.py).

## Recurso da preliminar

Ampliar a resolução da origem pública do resultado por inscrição e Etapa. Quando a publicação
própria rege a Etapa, a preliminar da verificação ancora o recurso, inclusive antes de qualquer
marco classificatório. Aplicar as regras existentes de autorização do titular, tempestividade,
impedimento, julgamento, reavaliação e sucessão. Reusar a contagem a partir da divulgação efetiva
e preservar a janela já aberta quando sair um marco. Um segundo fluxo de julgamento duplicaria
estados e permitiria decisões concorrentes sobre o mesmo desfecho.

Em `recursos/application/interpor.py`, selecionar o resultado exato incluído na preliminar
para prazo e interposição. O seletor de resultados do portal hoje libera por Etapa e consulta
o resultado operacional vigente. Para publicação própria, a lista e o desfecho divulgado no
portal devem partir da linha congelada, enquanto a decisão do recurso aparece individualmente.
Reaproveitar `recursos_pendentes_da_etapa` e `reavaliacoes_pendentes` para aferir a definitiva.

## Definitiva e consumo

Resolver a definitiva vigente a partir da cadeia publicada. O ato dependente deve conferir se
a Etapa integra o alcance e o horizonte da operação, ler os desfechos congelados e citar a
publicação que consumiu. Uma sucessora afeta novas operações. Publicações e ordens anteriores
continuam reproduzíveis pelas referências originais. A dependência fica nos comandos de emissão
e convocação, com a mesma aferição disponível às telas. Uma trava global impediria recortes
cuja classificação independe da verificação.

Aplicar a guarda na emissão da ordem, na publicação de ordens já emitidas e na convocação
individual e em lote. A retirada condiciona a reserva. Quando a regra publicada prevê
eliminação, aferir também o efeito na ampla. Ao consumir uma definitiva sucessora, reavaliar
a vigência da base dos atos novos.

Referência: [cálculo da ordem](../../backend/processo_seletivo/classificacao/application/calculo.py).

## Concorrência e dados públicos

Conferir edição, publicação e atos dependentes sob a trava do Processo usada nos comandos
normativos. A prévia deve identificar a versão normativa, a fonte de convocação, os resultados
vigentes e o predecessor. Proteger os novos registros publicados com gatilho e ausência de
privilégio de atualização e exclusão. A projeção pública usa protocolo, Perfil e desfecho ou
orientação de comparecimento. O detalhe do recurso permanece sob autorização individual.
