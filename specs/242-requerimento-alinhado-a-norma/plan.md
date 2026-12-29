# Implementation Plan: O Requerimento de Matrícula alinhado à norma

**Branch**: `claude/matricula-legislacao-alinhamento-080a9d` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Fontes**: [research.md](research.md)

## Summary

Duas entregas. A primeira muda campos do Requerimento. A segunda faz o GPS responder sozinho à condição de um Documento Exigido, a partir do Requerimento, e reaproveita a lista, a conferência, o registro presencial e o bloqueio que já existem.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Sem dependência, papel, permissão, chave nem rotina nova. O conteúdo publicado não ganha degrau: a finalidade do documento já viaja nele.

Migrations, todas de acréscimo ou de restrição: `requerimentos/0006` (país, renda por pessoa, restrição do enviado), `requerimentos/0007` (responsável e emancipação) e uma em `editais` (o valor novo da finalidade).

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **II. Imutabilidade** | O enviado não se reescreve: a renda antiga fica no campo dela. A exigência sai da versão que a chamada citou |
| **III. Segurança e dados** | O PDF só sai ao titular e a quem já o lia; nada do responsável vai à trilha |
| **IV. Regras no domínio** | Idade, completude e exigência são funções puras; a tela só as mostra |
| **V. Simplicidade** | Nenhuma tabela, estado ou pergunta nova |

Refeita depois do desenho: sem violação.

## Project Structure

| Onde | O quê |
|---|---|
| `shared/idade.py` | a conta da idade, que hoje mora na renúncia e passa a ter dois leitores |
| `requerimentos/domain/nomes.py`, `paises.py`, `declaracao.py`, `rotulos.py` | listas, saneamento e rótulos |
| `requerimentos/domain/menoridade.py` | quem é menor, quem pode se dizer emancipado e o que falta |
| `requerimentos/application/preencher.py` | completude que depende da resposta; o que não se copia |
| `requerimentos/infrastructure/documento.py` | o responsável e o campo de assinatura |
| `editais/domain/documentos.py` | a finalidade nova e a coerência dela na publicação |
| `convocacao/domain/assinatura.py` | o que o documento é para cada pessoa |
| `convocacao/application/documentos.py` | a leitura única aplica o que o domínio respondeu |
| `convocacao/application/recebimento.py` | a marcação explícita da assinatura |
| `matriculas/domain/colunas.py`, `lacuna.py` | nacionalidade, renda e o aviso condicional |
| `portal/`, `interface/` | os campos, o PDF, a orientação e o que comparar |

## Riscos

| Risco | Resposta |
|---|---|
| Um leitor da lista da chamada que não passe pela leitura única | Varredura dos leitores de `ItemDaListaDaConvocacao`; teste do adulto e do menor em cada superfície |
| Recebimento "tudo entregue" registrar a assinatura sem ninguém olhar | Ela não entra no "tudo": tem marcação própria |
| Assinatura de uma versão superada | O que foi apresentado antes do último envio não conta |
