# Implementation Plan: Todo e-mail do GPS deixa rastro

**Branch**: `claude/239-rastro-de-todo-email` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md) · **Matriz**: [contracts/matriz.md](contracts/matriz.md)

## Summary

Três envios passam pela porta que já existe, a fila ganha um evento na trilha, a confirmação nasce antes da transação, e o Apoio mostra o que já está guardado. A guarda que existe fica mais estrita.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Sem dependência nem tabela nova. Uma migration, `apoio/0003`, que só nomeia três tipos.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **II. Imutabilidade** | A fila append-only não muda; o evento novo só se acrescenta à trilha |
| **III. Segurança e dados** | Sem segredo e sem corpo no registro; o convite não aparece a quem atende candidato; a sala sai do texto; a equipe só se lê na própria unidade |
| **V. Simplicidade** | Nenhuma tabela, tela, rotina, papel ou chave |
| **IV. Regras no domínio** | A regra é da suíte: envio sem registro não entra |

Refeita depois do desenho: sem violação.

## Project Structure

| Onde | O quê | Decisão |
|---|---|---|
| `apoio/domain/nomes.py`, `migrations/0003` | três tipos, os que não são de candidato e o que cada mensagem leva | D-001 |
| `apoio/application/envios.py` | o registro que nasce antes, e o que se desiste | D-003 |
| `identidade/application/mensagem.py`, `captacao/`, `coincidencias/application/notificacoes.py` | passam pela porta | D-001 |
| `avisos/application/despacho.py`, `selectors.py`, `domain/nomes.py` | o evento da queda e a leitura dele | D-002 |
| `inscricoes/application/confirmacao.py`, `mensagem.py` | o registro antes da transação | D-003 |
| `apoio/application/mensagens.py`, `acesso.py`, `equipe.py`, dois templates | o texto, a frase, a queda e as mensagens da equipe | D-004 |
| `tests/test_situacoes_de_mensagem.py` | a guarda | D-005 |

## Riscos

| Risco | Resposta |
|---|---|
| O PR #770 mexe nos mesmos remetentes | A guarda acusa o que ficar fora da porta quando os dois se juntarem |
| O evento da queda falhar e esconder a queda | Vai ao log, e o comando continua saindo com erro, que é o alerta |
| Página da pessoa mais lenta | Uma consulta a mais, só com aviso sem tentativa; o orçamento da `236` confere |
