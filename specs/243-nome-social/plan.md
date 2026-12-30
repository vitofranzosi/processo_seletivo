# Implementation Plan: Nome social, da inscrição à matrícula

**Branch**: `claude/nome-social-243` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Auditoria**: [auditoria.md](auditoria.md)

## Summary

`nome` vira coluna calculada: o social, ou o civil. Tudo o que lê o nome continua igual e mostra o certo. O trabalho fica nas exceções: quem precisa do civil, e o que já saiu com um nome.

## Technical Context

Python 3.13, Django 5.2 (`GeneratedField`), PostgreSQL. Sem dependência, papel, permissão, chave nem rotina nova.

| Migration | O quê |
|---|---|
| `identidade/0012` | `nome_civil`, `nome_social` e `nome` na conta; o histórico, append-only |
| `inscricoes/0014` | os mesmos três na inscrição, e o gatilho da enviada, que admite só a cópia |
| `sorteios/0004`, `agendamento/0003` | o nome publicado, na linha do participante e do horário |

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **II. Imutabilidade** | O que se declarou no envio não muda; o que se publicou não muda. O gatilho compara a linha inteira |
| **III. Segurança e dados** | O civil é a exceção, em lista fechada e verificada; a trilha não diz nome nenhum |
| **IV. Regras no domínio** | Quem calcula o nome é o banco, e a tela não escolhe |
| **V. Simplicidade** | Nenhuma tela nova; uma tabela, a do histórico |

## Project Structure

| Onde | O quê |
|---|---|
| `shared/nome_social.py` | as três colunas, e as duas linhas de quem tem dois nomes |
| `identidade/application/nome_social.py` | informar, mudar, retirar, e que nome valia numa data |
| `portal/views.py`, `meus_dados.html`, `nome-social.js` | o campo, e o responsável de quem é menor |
| `sorteios/`, `agendamento/` | o nome publicado |
| `interface/` | o nome civil a quem confere |
| `formalizacao/`, `matriculas/`, `requerimentos/` | os dois nomes ao setor |

## Riscos

| Risco | Resposta |
|---|---|
| O Django ignora em silêncio a gravação numa coluna calculada | O construtor, o `update` e `gravar_dados` recusam `nome` |
| Uma tela mostrar o civil | O teste abre toda rota que o cenário alcança, com quatro papéis e no portal |
| Um módulo novo ler o civil | Lista fechada em `tests/unit/identidade/test_quem_le_o_nome_civil.py` |
| Uma inscrição nascer enquanto o nome muda | As duas travam a conta |
