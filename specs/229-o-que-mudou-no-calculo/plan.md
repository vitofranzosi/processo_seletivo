# Implementation Plan: O que mudou no cálculo

**Branch**: `claude/229-o-que-mudou-no-calculo` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

## Summary

O formulário já levava o resumo do que foi conferido, e um resumo não diz o que era antes. Ele passa a levar também um retrato
compacto, assinado pelo servidor, com a posição e a nota de cada um e o fim da faixa prevista. Quando a assinatura não bate, a página
compara o retrato com o cálculo de agora.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. **Sem migration, dependência, rota ou script.** `django.core.signing`, já usado pela importação.

## Constitution Check

Nada normativo muda e nada se grava (II). A porta é a mesma, e só quem classifica leva o retrato (III). A causa sai de registro, e a
falta dele é dita (IV). Uma comparação pura para as três telas (V).

## Project Structure

| Arquivo | O que muda |
|---|---|
| `classificacao/domain/mudanca.py` | **novo**: a comparação entre duas leituras, pura |
| `interface/mudanca_do_calculo.py` | **novo**: o retrato, as causas e a frase do gesto |
| `interface/conducao_do_marco.py` | o retrato de cada lista, e o código da recusa no desfecho |
| `interface/views.py` | a conferência vira função, que a recusa também abre |
| `templates/interface/` | `_o_que_mudou` novo; `ordenacao`, `ordenacao_confirmar`, `marco_conferir` |

## Complexity Tracking

Nenhuma violação.
