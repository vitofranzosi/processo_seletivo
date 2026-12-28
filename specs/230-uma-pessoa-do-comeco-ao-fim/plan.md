# Implementation Plan: Uma pessoa, do começo ao fim

**Branch**: `claude/230-uma-pessoa-do-comeco-ao-fim` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

## Summary

Um módulo de leitura monta os passos a partir das funções que já respondem por cada fato, e escolhe a frase do alto. Uma rota de
consulta, um template e uma folha. Os nomes das páginas da classificação viram caminho até ela.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. **Sem migration, dependência ou script.**

## Constitution Check

Nada normativo muda, nada se grava (II). Mesma porta, com menos dado pessoal que a ficha (III). Cada frase sai de um ato ou registro
(IV, V). A comissão responde pela interface (VI).

## Project Structure

| Arquivo | O que muda |
|---|---|
| `interface/percurso.py` | **novo**: os passos, a frase do alto e por qual lista segue quem ficou fora |
| `interface/views.py`, `interface/urls.py` | a rota de consulta e a outra lista no corte |
| `classificacao/application/explicacao.py` | a situação nas faixas e o efeito do CPF viram públicos |
| `templates/interface/` | `percurso` e `_conta_da_nota` novos; nomes com caminho em `ordenacao`, `ato_ordenacao`, `corte`, `_nao_chegaram` |
| `static/interface/telas/percurso.css` | **nova** |

## Complexity Tracking

Nenhuma violação.
