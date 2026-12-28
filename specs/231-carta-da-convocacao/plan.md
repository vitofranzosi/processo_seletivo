# Implementation Plan: A carta da convocação

**Branch**: `claude/gps-convocation-communication-d9e587` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

## Summary

O texto do aviso da convocação publicada ganha a forma de carta, e a moldura comum aprende a desenhá-la. A mensagem individual ganha um terceiro
modelo. A página da convocação troca o começo por um painel, e a conferência passa a compor o aviso antes de ele existir.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. **Sem migration, dependência, permissão ou chave.** Uma rota nova, a da prévia, que não grava.

## Constitution Check

Nada normativo muda, e o que já foi gravado sai como nasceu (II). A prévia usa a porta do ato (III). A carta não afirma o que nenhum ato decidiu
(IV). Uma composição para o envio e a prévia (V).

## Project Structure

| Arquivo | O que muda |
|---|---|
| `avisos/domain/convocacao.py` | a carta: título, abertura, ressalva, despedida e assinatura |
| `convocacao/application/avisar.py` | a espécie, o primeiro nome e quem assina; a prévia |
| `shared/correio.py`, `templates/correio/` | a leitura da carta, `carta.html`, os estilos e a quebra do endereço longo |
| `convocacao/templates/convocacao/mensagem/carta.*` | **novos**: a carta por mensagem individual |
| `convocacao/domain/mensagem.py`, `application/comunicar.py` | a escolha do modelo pela espécie |
| `portal/` | `_carta_da_convocacao.html`, a folha e a condição do painel |
| `interface/`, `convocacao/application/fluxo.py` | o texto na conferência, e a prévia fiel |

## Complexity Tracking

Nenhuma violação.
