# Implementation Plan: Apoio ao atendimento

**Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md) · **Tarefas**: [tasks.md](tasks.md)

## Summary

Quatro páginas na gestão — procurar, pessoa, endereço sem conta e equipe — e a do código de referência, todas de leitura, sobre os registros da `235`, a trilha e os avisos. Um reenvio, com permissão própria. Três ajustes em telas que já existem.

## Constitution Check

- **III**: permissão própria, escopo no filtro da consulta, registro de cada abertura, minimização.
- **IV**: nenhuma regra nova; as do portal são chamadas (decisão 006).
- **V**: sem dependência nova; um índice.
- **VI**: a jornada é a de quem responde ao e-mail do Edital, do começo ao fim, pela interface.

## Estrutura

| Onde | O quê |
|---|---|
| `apoio/application/procura.py` | a busca e o alcance |
| `apoio/application/acesso.py` | se a pessoa consegue entrar |
| `apoio/application/mensagens.py` | avisos e envios, num formato só |
| `apoio/application/linha.py` | a linha do tempo |
| `apoio/application/possibilidades.py` | o que pode fazer agora, e por que não |
| `apoio/application/pessoa.py`, `equipe.py`, `respostas.py` | o que cada página mostra |
| `apoio/domain/frases.py` | os motivos em palavras |
| `apoio/views.py`, `urls.py`, `templates/apoio/` | as páginas |

Migration: `auditoria`, o índice por ator e instante.
