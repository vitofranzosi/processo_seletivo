# Implementation Plan: A classificação que se explica

**Branch**: `claude/228-classificacao-que-se-explica` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

## Summary

O motor já registra, por pessoa, cada critério oferecido e se ele separou. Uma função pura lê esse caminho e diz a razão entre
duas posições vizinhas. Um módulo de aplicação a alimenta com o cálculo de agora ou com a reprodução do ato, confere que a ordem é
a mesma e junta a procedência das notas. Um módulo da interface põe isso em frases, uma redação só para a lista e para o ato.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2. **Dependencies**: nenhuma nova. **Storage**: PostgreSQL, **sem migration**.

**Testing**: pytest contra PostgreSQL. A prova da razão não compara com o motor: refaz o desempate à mão, em populações sorteadas.

**Constraints**: consultas constantes; CSP sem script nem estilo na página; nenhuma mudança em publicação, portal ou documento.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *ordem*, *faixa*, *ocupação* e *convocação* com o sentido que já têm, ditas como quatro coisas |
| II. Integridade normativa | nada grava; o ato se explica pela versão que cita; a posição mostrada é a gravada (FR-13041) |
| III. Segurança e auditoria | a mesma porta; a data de nascimento que não desempatou deixa de aparecer na leitura comum (FR-13008) |
| IV. Regras explícitas | a frase sai do critério publicado; a previsão usa a função da simulação, e o corte continua recusando sozinho |
| V. Rastreabilidade e simplicidade | sem tabela, rota ou etapa nova; cada requisito na [rastreabilidade](rastreabilidade.md) |
| VI. Completude da jornada | a comissão confere e justifica pela interface |

## Project Structure

| Arquivo | O que muda |
|---|---|
| `classificacao/domain/explicacao.py` | **novo**: razão, comparação e conta, puras |
| `classificacao/application/explicacao.py` | **novo**: do cálculo, do ato, a procedência da nota e quem não chegou |
| `classificacao/application/selectors.py` | o que o ato mudou no que sucedeu; o nome nas divergências |
| `classificacao/application/corte.py` | as faixas emitidas sobre um ato |
| `interface/porque_da_ordem.py` | **novo**: frases, regras, faixa, números e alertas |
| `interface/conducao_do_marco.py` | os alertas e as faixas de cada lista no gesto |
| `interface/views.py` | contexto da lista, da conferência e do ato |
| `templates/interface/` | cinco parciais novos; `ordenacao`, `ordenacao_confirmar`, `marco_conferir`, `ato_ordenacao` |
| `static/interface/grupos/porque-da-ordem.css` | **nova** |

## Complexity Tracking

Nenhuma violação.
