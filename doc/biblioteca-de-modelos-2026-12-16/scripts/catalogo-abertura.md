# Catálogo da biblioteca inicial de Modelos de Edital

*16/12/2026 · versão 1.0.0 · gerado por `scripts/gerar_catalogo.py` a partir de
`scripts/catalogo.py` e das evidências de construção e de validação. Não edite à mão.*

Este catálogo apresenta os oito modelos construídos a partir de editais reais do Cefor/Ifes, para
avaliação de quem responde pelo produto. Cada modelo existe em três formas:

- **arquivo-modelo** (`modelos/<modelo>.json`): o arquivo de configuração do contrato oficial da
  importação (`gps.edital.configuracao/1`). Serve em qualquer instalação do GPS, pelo ponto de
  partida "Partir de um arquivo de configuração";
- **Modelo de Edital na biblioteca** de um banco local (`ps_modelos`): o registro nativo da `188`,
  que aponta a versão publicada de um Edital-base e aparece em "Modelos de Edital";
- **esta ficha**, com o edital de referência, as decisões, o que se revê e o que o modelo não faz.

## Como ler a situação de cada modelo

| Situação | O que quer dizer |
|---|---|
| Validado com limitações documentadas | Foi construído, publicado e aplicado sem recusa, e o que ele não representa do edital de referência está listado na ficha. Pode ser usado; as limitações não mudam quem é selecionado, ou ficam por conta de quem conduz. |
| Aguardando revisão de domínio | Foi construído e aplicado sem recusa, mas depende de uma decisão que o edital não escreve e que muda quem é convocado. A ficha diz qual. Use só depois de alguém do domínio a conferir. |

Nenhum modelo ficou "validado" sem ressalva, e isso é resultado, e não cautela: todo edital de
referência tem ao menos um documento com condição, que a inscrição do GPS não admite, e todo
cronograma vem sem hora. As famílias que o GPS não suporta estão no fim.

## O que é igual em todos os modelos

- **As datas são de referência.** São as do edital de origem, deslocadas um número inteiro de anos
  (52 ou 104 semanas), para o cronograma ficar no futuro e conservar os dias da semana e os
  intervalos. Todas se reveem, e o GPS lista cada uma no Edital derivado.
- **A hora que o edital não diz é o dia inteiro** (00h00 a 23h59). O cronograma do Cefor quase nunca
  traz hora, e o GPS exige uma.
- **Vagas, cursos, polos, funções, valores, contatos e textos são os do edital de referência.** O
  modelo não os troca por nomes genéricos: quem o usa vê um edital de verdade e o adapta. O GPS os
  lista como "itens a revisar".
- **O texto das seções carrega as remissões do original** ("conforme o item 5.4", "Anexo I"). O GPS
  renumera os itens e não tem aqueles anexos, e avisa de cada remissão sem destino. São as
  advertências mais numerosas de todo modelo, e são revisão de texto, e não defeito de estrutura.
- **Nenhum dado de candidato, inscrição, avaliação ou resultado** do edital de origem entra.
