# Implementation Plan: O requerimento assinado entra na recuperação de acesso

**Branch**: `claude/240-requerimento-assinado` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md)

## Summary

O formulário do pedido ganha um arquivo, a página de quem aprova ganha o link, e uma rota o entrega conferido e com registro na trilha. O resto já existe.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Sem dependência, papel, permissão, chave ou rotina nova. Uma migration, `identidade/0011`, só de acréscimo.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **II. Imutabilidade** | O arquivo não se troca nem se apaga; nenhum ato do certame muda |
| **III. Segurança e dados** | Área privada, permissão e escopo antes do byte, trilha de cada abertura, nome do arquivo descartado |
| **IV. Regras no domínio** | O comando exige ou recusa o arquivo; a página só pergunta |
| **V. Simplicidade** | Três colunas e uma rota; reaproveita a regra de PDF, a guarda e a entrega |

Refeita depois do desenho: sem violação.

## Project Structure

| Onde | O quê | Decisão |
|---|---|---|
| `identidade/models.py`, `migrations/0011` | arquivo, tamanho, resumo e duas restrições | D-001, D-002 |
| `identidade/application/recuperacao.py` | receber no pedido, exigir na aprovação, entregar com trilha | D-002, D-003 |
| `apoio/recuperacao.py`, `apoio/urls.py` | o campo do formulário e a rota do arquivo | D-004 |
| `apoio/recuperar.html`, `_recuperacoes_anteriores.html` | o campo, o link e o que comparar | D-005 |
| `interface/views.py` | os nomes dos atos na trilha | |
| `diagnostico/sondas/documentos.py`, `implantacao/sbin/ps-conferir-documentos` | mais uma origem na amostra e na conferência da restauração | |

## Riscos

| Risco | Resposta |
|---|---|
| Anexarem cópia de documento como se fosse o requerimento | A página e o procedimento dizem que não; quem aprova vê o arquivo e encerra o pedido |
| O arquivo ficar no disco sem registro, se a gravação falhar | O comando o apaga ao desfazer; o inventário de arquivos acusa o que escapar |
