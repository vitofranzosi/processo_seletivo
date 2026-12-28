# Implementation Plan: O link da TV, criado pela tela

**Branch**: `claude/234-link-da-tv` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Uma tabela de TVs na app `captacao`, a tela em que o Gestor cria, troca e retira links, e a entrada da TV conferida nessa tabela. A chave por arquivo sai, com a configuração dela.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Uma migration: `captacao/0002`. Sem dependência nova. **Uma variável de ambiente a menos** (`CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO`).

As decisões de como estão em [research.md](research.md).

## Constitution Check

Nada é excluído: retirar marca a linha (II). Nega por padrão: sem link em vigor, conferido no banco a cada consulta, nenhuma TV entra, e a leitura sem alcance volta vazia (III). O segredo não é
guardado, só o resumo (III). Trilha em criar, trocar e retirar (III). Um mecanismo no lugar de dois (V).

## Project Structure

| Arquivo | O que é |
|---|---|
| `captacao/models.py`, `migrations/0002` | `Televisao` |
| `captacao/televisoes.py` | criar, gerar outro, retirar, e a última consulta |
| `captacao/views_das_televisoes.py`, `templates/captacao/televisoes.html` | a tela |
| `captacao/acesso.py` | a TV reconhecida pela tabela |
| `captacao/leitura.py`, `views.py` | sem o parâmetro `unidade`; sem alcance, nada |
| `interface/identidade.py` | a permissão do Gestor |
| `interface/views.py`, `trilha_da_unidade.py`, `auditoria/selectors.py` | a trilha da unidade |
| `config/settings/`, `.env.example`, manual | sem a chave por arquivo |
