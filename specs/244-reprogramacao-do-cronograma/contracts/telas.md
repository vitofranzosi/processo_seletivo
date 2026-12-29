# Contrato — as telas

O protótipo da [auditoria](../../../doc/auditoria-reprogramacao-do-cronograma-2026-12-29.md) é a referência visual. Onde ele diverge daqui, vale este arquivo.

## Conferência da importação

Um grupo, depois das decisões e antes do botão, só quando nada falta decidir:

> **Datas do Cronograma** — O documento traz 13 Eventos, de 01/12/2025 a 24/02/2026. **O período de inscrições já terminou.**
> ( ) É uma nova edição: reprogramar o Cronograma
> ( ) Manter as datas do documento

O botão continua "Importar para o rascunho" nas duas escolhas; a primeira opção diz que a tela seguinte pede a nova data.

## Reprogramar o Cronograma

Uma rota na composição. `GET` mostra; `POST` leva a ação no botão: calcular, recalcular tudo, gravar ou restaurar. Nenhuma ação além de gravar escreve no banco.

1. **Partida.** "Quando abrem as inscrições?", a data atual, o dia da semana e a dica (FR-14606). Suspeita: o aviso com as duas datas em choque e duas respostas, "A data está certa" ou "A data correta é ___" (FR-14608).
2. **Resumo** (UX-4151). "13 Eventos andam 455 dias para a frente, 65 semanas exatas: os dias da semana se mantêm. 1 pede conferência."
3. **Tabela.** Evento · data atual · nova data, editável, com dia da semana e hora · conferir. No estreito, cada linha vira um bloco.
4. **O que não muda sozinho** (FR-14616, FR-14617).
5. **Ações.** "Gravar estas datas no rascunho" e "Cancelar". Com ajuste à mão, também "Recalcular todas, inclusive as 3 que mudei".

Depois de gravar, volta ao Cronograma com: "Cronograma reprogramado. As inscrições abrem em 01/03/2027. Todas as datas continuam editáveis."

## Cronograma

- Botão "Reprogramar o Cronograma", junto da contagem de Eventos.
- Aviso de datas passadas: "Se este Edital é uma nova edição, reprograme todas de uma vez. O GPS não muda data sozinho."
- Escolha pendente (FR-14620): "Na importação, você escolheu reprogramar estas datas, e isso ainda não foi feito."

## Revisão (1B)

Um bloco próprio, fora das pendências que impedem:

> **O texto pode ainda falar da edição passada** — 2 trechos a conferir
> Apresentação: "…com ingresso em **fevereiro de 2026**, conforme o número…" · Corrigir · Já conferi

Os conferidos ficam recolhidos, com quem e quando. Uma linha diz que os arquivos anexos não são lidos.
