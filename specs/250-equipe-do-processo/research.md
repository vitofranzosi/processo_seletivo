# Research: Equipe do Processo

## D-001 — Uma página no lugar de duas

Manter Comissão e Alocação e somar uma terceira tela multiplicaria os caminhos. A rota `interface:comissao` fica com o nome e muda de endereço; `/comissao` e `/alocacoes` levam a ela.

## D-002 — Nenhum comando novo de domínio

Incluir, alterar a função, alocar, retirar e distribuir já existem, com recusas, trilha e idempotência. O que é novo só os reúne numa transação: `equipe.compor`, `equipe.passar_presidencia` e `substituicao.substituir`. Cada passo leva uma chave derivada da chave do ato, e o envio repetido não refaz nada.

## D-003 — Na substituição, quem decide cada avaliação é a distribuição

Mover a Atribuição de uma pessoa para outra pularia impedimento, exposição a parecer (165) e conflito de agenda (179). Por isso as pendentes são retiradas e distribuídas pelo comando de sempre. A que ele recusar fica sem avaliador, e a tela diz qual e por quê. **As já começadas recomeçam**: a nota é de quem avaliou, e a conferência avisa antes.

## D-004 — Um Edital por vez na matriz

Dois Editais com cinco Etapas dão onze colunas. Com um por vez, cabe em 1.280 px, e o nome da pessoa diz se ela atua noutro Edital.

## D-005 — A rolagem é da moldura

A `057` proibia a rolagem interna porque, sem altura, ela soltava o cabeçalho. Com altura máxima, o cabeçalho e os nomes ficam presos nos dois eixos.

## D-006 — O painel vive no servidor

O que foi escolhido volta em cada envio, e o servidor redesenha. Com o htmx, troca só o painel; sem script, volta a página. Cada pessoa é reconferida a cada envio: o que o navegador manda é texto.

## D-007 — A prontidão não conta de novo

Presidência que conduz vem da `227`; avaliação parada, da `248`; quantas avaliações o Edital pede, do próprio Edital. A página não inventa meta de pessoas: aponta a Etapa que tem menos aptas do que as avaliações pedidas por inscrição. As Etapas de um Edital sem ninguém vêm numa linha só.

## D-008 — O que não foi construído

- **Presidência por Edital, banca por curso e função nova**: não estão na norma nem na amostra; a banca por curso é outra frente.
- **Localizar no diretório quem nunca entrou**: espera a TI (`249`).
- **Equipe-modelo salva à parte**: reaproveitar a de outro Processo resolve, sem mais um cadastro.
- **Rascunho da equipe**: a mudança por salvar é avisada, e não guardada.
