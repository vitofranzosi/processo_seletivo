# Implementation Plan: Lembretes e notificações da convocação

**Branch**: `worktree-agent-ad6716e6a74e7cfd3` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: a spec, a [pesquisa](research.md) e as respostas de 26/12/2026 às perguntas Q-LN-1 a Q-LN-6, pelas
recomendações escritas.

## Resumo

Duas origens novas na fila da `066`, e nenhuma tabela, temporizador, chave ou papel novo:

- **Lembrete.** `manage.py despachar_avisos`, que já roda a cada minuto, grava os lembretes devidos antes de
  escolher o que enviar. Quem ainda precisa agir sai de `respostas_das`, a leitura da `211`, relida sob a trava do
  aviso antes de cada tentativa.
- **Recebimento.** O ato que completa a entrega — o documento ou o Requerimento de Matrícula — grava o
  comprovante na própria transação, num ponto de salvamento.

O que se completa sobre o que já existia: a frase do prazo corrigido na mensagem individual (US4) e o que não
chegou no aviso da `134` (US5). O aviso do desfecho já é o da `156`, e não se refaz.

## Contexto técnico

Django e PostgreSQL. Código em `backend/processo_seletivo/avisos/`: `domain/lembrete.py` (o horário e o texto),
`domain/recebimento.py` (o texto), `application/lembretes.py` e `application/recebimentos.py`. Em `convocacao/` e
`requerimentos/`, só a chamada que registra o recebimento. Migration `avisos/0011`: as duas origens nos CHECKs e
um índice único parcial. As tabelas append-only continuam as mesmas, e o `M` do `provisionar_papeis` não muda.

## Verificação da Constituição

- **Publicação imutável, nada se exclui**: o texto do aviso sai congelado; o que envelhece se interrompe e outro
  nasce (D-003).
- **Negar por padrão**: ler e interromper têm a porta de quem gere a comissão, a mesma da pendência.
- **Rastreabilidade**: cada lembrete deixa um evento na trilha, com o despacho como autor e a regra por extenso.
- **Norma antes do código**: a FR-084 da `010` é revista primeiro, com a redação anterior preservada.

## Riscos e como se contêm

| Risco | Contenção |
|---|---|
| Dois lembretes do mesmo vencimento | índice único no banco, além da trava global do despacho |
| Chave ligada, ou primeira execução, disparando para o passado | o lembrete só nasce dentro da janela: das 9h do segundo dia antes até 12 horas antes do vencimento |
| Despacho sem requisição não sabe o endereço do portal | `ENDERECO_DO_PORTAL`, derivado do primeiro nome público de `DJANGO_ALLOWED_HOSTS`, sem variável nova (D-007) |
| Erro ao gerar os lembretes parar os outros avisos | o erro se isola por pessoa, o despacho segue, e o comando o leva ao registro da rotina (D-013) |

## Fora

Sessenta por minuto continua o limite: cem lembretes saem em dois minutos. Lembrete a rascunho (Q-LN-5) e a
ligação do aviso do desfecho em produção (Q-LN-7) não entram.
