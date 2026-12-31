# Decisões da 257

## D-001 — Origem nova, e não coluna nova

**Decisão.** `PAGINA` entra em `ORIGENS`, e a restrição do banco a aceita. **Por quê.** A `074` deixou a separação para quando a contagem precisasse dela (a
terceira decisão de lá). Uma coluna "pública" diria o mesmo com um segundo lugar para divergir. **Custo.** Uma migration que troca a restrição, sem tocar linha.

## D-002 — A origem é parâmetro obrigatório

**Decisão.** `enviar_pergunta` e `enviar_sugestao` recebem `origem` sem valor padrão. **Por quê.** O defeito era uma constante dentro da função comum às duas
telas: com um padrão, a próxima tela a herdaria em silêncio.

## D-003 — A exclusão do piloto nomeia o que alcança

**Decisão.** O filtro passa de "tudo menos o Experimentar" para "tela e avaliação". **Por quê.** Pelo filtro antigo, a origem nova entraria na exclusão, e
apagaria perguntas de candidatos por um prazo que não é o delas. **Consequência declarada.** Até a retenção própria existir (`RA-12`), nada exclui as trocas da
página pública. Isso só é aceitável porque ela não abre em produção, e a retenção continua requisito da abertura.

## D-004 — Uma coluna na troca, e não uma tabela de avaliações

**Decisão.** `esclareceu`, que aceita vazio. **Por quê.** É uma resposta por troca, e a última vale; não há histórico a guardar, nem instante, que seria um dado a
mais sobre a pessoa sem uso nenhum.

## D-005 — A troca é achada pela conversa da sessão, e pelo identificador

**Decisão.** A conversa vem da sessão, e o pedido traz o identificador da troca, e não a ordem dela. **Por quê.** A sessão é o que já impede forjar histórico
(`071`): sem ela, não há como marcar a resposta de outra pessoa. A ordem sozinha erraria com duas abas: "Nova conversa" numa delas troca a conversa da sessão, e a
resposta 2 da outra aba marcaria a resposta 2 da conversa nova. A recusa é silenciosa sem script, com a página de volta; com script, o painel diz que não registrou.

## D-006 — "Alterar" abre os dois botões, sem desfazer

**Decisão.** Um `<details>` com o Sim e o Não. **Por quê.** Funciona sem script e sem rota a mais, e quem abre e desiste não perde o que tinha dito. Um "Alterar" que
apagasse a avaliação a perderia.

## D-007 — Com script, só o trecho da avaliação é trocado

**Decisão.** O envio não passa pela espera do modelo nem troca a conversa inteira. **Por quê.** Trocar a conversa rola até o fim e leva o foco à última pergunta: quem
avalia a primeira resposta perderia o lugar. E avaliar durante a espera de outra pergunta apagaria a espera da tela.
