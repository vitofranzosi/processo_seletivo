# Implementation Plan: A base de CEP vem com o sistema

**Branch**: `claude/cep-que-vem-com-o-sistema` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

## Summary

A base de CEP vira um arquivo do repositório, lido por faixa a cada consulta. A tabela, os comandos, o temporizador e o roteiro saem. A porta do domínio não muda: troca-se só quem responde por ela.

As decisões estão em [research.md](research.md).

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| Nada é excluído | Só sai dado público de referência. O que cada pessoa declarou fica no requerimento dela |
| Negar por padrão | Nenhuma rota nova. A consulta de CEP continua pedindo sessão |
| Simplicidade | Menos dois modelos, dois comandos, um temporizador e um roteiro |

## Riscos

- **Entre a migration e a troca da versão, o código antigo procura a tabela que já saiu.** São os segundos do roteiro de implantação. Não há produção no ar; quando houver, vale a janela que o manual já pede.
- **A base envelhece.** A data dos dados aparece no diagnóstico.
- **O repositório cresce 13 MB**, e de novo a cada troca dos dados.
