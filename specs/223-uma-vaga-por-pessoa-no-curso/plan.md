# Implementation Plan: Uma vaga por pessoa no curso

**Branch**: `claude/vigorous-feynman-1d77f9` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary

Um módulo novo lê, para um recorte, quem tem convocação em aberto ou aceite por outra lista do Perfil. O contexto do recorte o
carrega uma vez, e dele saem a recusa da chamada, a parada do gesto dos titulares e o que a tela mostra. O registro do desfecho
usa a mesma leitura para recusar o segundo aceite.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2. **Dependencies**: nenhuma nova. **Storage**: PostgreSQL, **sem migration**.

**Testing**: pytest contra PostgreSQL, com casos de aceite e de chamada simultâneos em conexões separadas.

**Constraints**: número fixo de consultas por recorte; nenhuma apuração reescrita; CSP sem estilo nem script embutido.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *convocação*, *aceite*, *lista* e *precedência* com o sentido que já têm; "impedida" descreve a situação na fila e não vira estado gravado |
| II. Integridade normativa | nada gravado muda (FR-12520); a lista em que a pessoa fica não é decidida pelo sistema (FR-12504) |
| III. Segurança e auditoria | a recusa roda sob a trava do Processo, depois da autorização; passar à frente continua na trilha |
| IV. Regras explícitas | a regra mora no comando, e a tela lê a mesma; atos simultâneos têm teste em conexões separadas |
| V. Rastreabilidade e simplicidade | cada requisito tem teste na [rastreabilidade](rastreabilidade.md); a cópia da regra na chamada externa sai |
| VI. Completude da jornada | quem conduz lê o motivo e chama a pessoa seguinte sem sair da tela |

## Project Structure

| Arquivo | O que muda |
|---|---|
| `convocacao/application/noutra_lista.py` | **novo**: a leitura, as frases e as duas recusas |
| `convocacao/application/selectors.py` | `contexto_do_recorte` ganha `noutraLista` |
| `convocacao/application/convocar.py` | a recusa nos dois caminhos que gravam; a frase da precedência |
| `convocacao/application/externa.py` | perde a cópia da regra |
| `convocacao/application/desfechar.py` | `registrar` recusa o segundo aceite |
| `convocacao/domain/desfechos_cabiveis.py` | o predicado do segundo aceite |
| `convocacao/domain/alcance.py`, `application/fluxo.py` | a razão nova da parada |
| `interface/views.py`, `conducao_da_convocacao.py`, `convocacao.html` | a fila, o seletor, a nota e o índice |

## Complexity Tracking

Nenhuma violação.
