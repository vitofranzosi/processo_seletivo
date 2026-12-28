# Implementation Plan: Central de captação

**Branch**: `claude/enrollment-monitoring-domain-65841f` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Uma leitura agregada, servida em JSON, e uma página que a consulta a cada 10 segundos. A página é o protótipo do usuário, sem a simulação.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. **Sem migration, tabela, permissão nem dependência.** Duas rotas novas e duas variáveis de ambiente.

As decisões de como estão em [research.md](research.md).

## Constitution Check

Só lê (I, II). Nega por padrão: desligada em produção e fechada no proxy (III). Nenhum dado pessoal sai, e o que é pequeno é somado (LGPD). As contas são as
que a gestão já faz (V).

## Project Structure

| Arquivo | O que é |
|---|---|
| `captacao/leitura.py` | o retrato agregado |
| `captacao/views.py`, `urls.py` | `/central/` e `/central/dados` |
| `captacao/templates/captacao/` | a página e o mapa |
| `captacao/static/captacao/` | folha, script e sons |
| `config/settings/` | `CENTRAL_DE_CAPTACAO` e `CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA` |
| `doc/implantacao-em-producao-ubuntu.md` | o endereço no nginx e as variáveis |
