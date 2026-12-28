# Implementation Plan: Central de captação

**Branch**: `claude/enrollment-monitoring-domain-65841f` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Uma leitura agregada, servida em JSON, e uma página que a consulta a cada 10 segundos. A página é o protótipo do usuário, sem a simulação.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. **Sem migration, tabela nem dependência.** Uma permissão, um papel, duas rotas e três variáveis de
ambiente.

As decisões de como estão em [research.md](research.md).

## Constitution Check

Só lê (I, II). Nega por padrão: desligada em produção, e sem permissão nem chave ninguém entra (III). Nenhum dado pessoal sai, e o que é pequeno é somado (LGPD). As contas são as
que a gestão já faz (V).

## Project Structure

| Arquivo | O que é |
|---|---|
| `captacao/leitura.py` | o retrato agregado |
| `captacao/acesso.py` | quem vê: a pessoa pela permissão, a televisão pela chave |
| `captacao/views.py`, `urls.py` | `/gestao/central-de-captacao/` e `dados` |
| `interface/identidade.py`, `navegacao.py` | a permissão, o papel Captação e o item do menu |
| `captacao/templates/captacao/` | a página e o mapa |
| `captacao/static/captacao/` | folha, script e sons |
| `config/settings/` | as três variáveis `CENTRAL_DE_CAPTACAO*` |
| `doc/implantacao-em-producao-ubuntu.md` | a chave, os estáticos no nginx e as variáveis |
