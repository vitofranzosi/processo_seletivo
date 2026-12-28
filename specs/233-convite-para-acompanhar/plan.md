# Implementation Plan: Convite para acompanhar as inscrições

**Branch**: `claude/233-convite-para-acompanhar` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Uma tabela de convites na app `captacao`, a tela de quem convida, a porta de quem foi convidado e uma terceira forma de a central reconhecer quem chega. O código é o da `010`, com
finalidade própria.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Duas migrations: `captacao/0001` (a tabela) e `identidade/0009` (a finalidade `ACOMPANHAR`). Sem dependência e sem variável de ambiente nova.

As decisões de como estão em [research.md](research.md).

## Constitution Check

Nada é excluído: retirar marca a linha (II). Nega por padrão: sem convite vigente, conferido no banco a cada consulta, nada sai (III). Trilha em convidar e retirar, sem dado pessoal.

## Project Structure

| Arquivo | O que é |
|---|---|
| `captacao/models.py` | `ConviteParaAcompanhar` |
| `captacao/convites.py` | quem convida, o que cada e-mail alcança e até quando |
| `captacao/mensagem.py` | o e-mail do convite |
| `captacao/views_dos_convites.py` | as telas de quem convida e de quem foi convidado |
| `captacao/acesso.py` | a soma da permissão, da presidência e do convite |
| `captacao/leitura.py`, `static/captacao/central.js` | a seleção encerrada, para quem a acompanha |
| `interface/acoes.py`, `centro_do_edital.py` | a linha no Centro do Edital |
