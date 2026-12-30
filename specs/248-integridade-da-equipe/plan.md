# Implementation Plan: Integridade da equipe

**Branch**: `claude/248-integridade-da-equipe` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

## Summary

Leituras novas sobre o que já está gravado, duas conferências antes de atos que tiravam trabalho sem avisar, e uma recusa na inclusão. Nenhuma tabela, migration, rota ou comando. As decisões estão em [research.md](research.md).

## Onde

| Peça | Arquivo |
|---|---|
| Contagem das paradas | `avaliacoes/application/selectors.py` (`resumo_da_etapa`, `avaliacoes_paradas`, `trabalho_do_membro`) |
| Pedido de redistribuir | `interface/andamento.py` |
| Quem pode avaliar, e quem não tem acesso | `interface/quem_faz_o_que.py`, `interface/responsaveis.py` |
| Situação de acesso | `comissoes/application/acesso.py` |
| Saída da conferência | `comissoes/application/comissao.py` |
| Conferências e recusa | `interface/views.py`, `interface/templates/interface/comissao_saida.html` |

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| Nada é excluído | Sair continua sendo inativar. Avaliação concluída não é tocada |
| Negar por padrão | A recusa de quem não tem conta é no servidor. Nenhum acesso novo |
| Auditoria | O fim da alocação à conferência ganha evento próprio, com a causa |
| Simplicidade | Reusa a retirada e a distribuição que existem |

## Riscos

- **Orçamento de consultas** da comissão, da alocação e do Centro: a situação de acesso é uma consulta por tela, e só quando há pessoa institucional.
- **Homologação com o seletor ligado** continua aceitando texto livre: a tela marca "sem conta institucional".
