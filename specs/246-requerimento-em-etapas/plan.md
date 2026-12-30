# Implementation Plan: O Requerimento de Matrícula em etapas

**Branch**: `claude/requerimento-em-etapas` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

## Summary

O formulário único vira uma página por parte, escolhida pelo servidor a partir do que está gravado. O comando que grava e o que envia continuam os da `029`, com duas perguntas novas de leitura: se o que chega já está gravado, e como ficaria sem gravar. Sem migration e sem dependência nova.

| Peça | Onde |
|---|---|
| Quais são as partes, o que falta em cada uma e como se leem | `portal/requerimento_em_partes.py` |
| A largura, a marca de opcional e a ordem dos campos | `portal/requerimento.py` |
| O que o envio exige, o que já está gravado e o que mudaria | `requerimentos/application/preencher.py` |
| As ações e os destinos | `portal/views.py` |
| Rede, sessão e outra janela | `portal/static/portal/salvar-sem-recarregar.js` |
| A atualização do enviado | `portal/static/portal/atualizar-requerimento.js` e a rota `requerimento/conferir-mudanca` |

As decisões estão em [research.md](research.md).

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| Publicação é ato imutável | O Requerimento enviado não muda. A atualização é outro, e o anterior continua legível |
| Nada é excluído | Nenhuma migration |
| Negar por padrão | A rota nova pede a sessão e a titularidade da inscrição, e só lê |
| Privacidade | Nada no navegador; na sessão, nenhum valor respondido |

## Riscos

- **Um campo novo do Requerimento** precisa entrar numa parte. Um teste compara os campos das páginas com os do formulário.
- **`:has()` na grade** pede navegador de 2023 em diante. Sem ele, a linha do país quebra em duas, e nada se perde.
