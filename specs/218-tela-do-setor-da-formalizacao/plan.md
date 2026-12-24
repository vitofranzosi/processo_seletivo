# Implementation Plan: A tela do setor da formalização

**Branch**: `claude/218-tela-do-setor-4ee4f4` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary

A página do setor passa de uma pilha de cartões para o quadro da `216`, com quem falta exportar, quem já saiu e quem deixou de
ser apto. Cada pessoa ganha página própria, com o leitor ao lado. As atividades passam a contar por designação. Uma função nova
diz a situação de cada pessoa a partir dos registros que já existem; comandos, travas, tabelas e o pacote ficam como estão.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2, modelos do servidor.

**Primary Dependencies**: as de hoje. Nenhuma nova.

**Storage**: PostgreSQL. **Sem migration.**

**Testing**: pytest contra PostgreSQL; `node --test` para o script; Playwright para o leitor, a volta depois do download, a
altura e as larguras.

**Constraints**: CSP sem estilo nem script embutido; tudo funciona sem script; número fixo de consultas; nenhum nome em
endereço, cookie ou sessão.

**Scale/Scope**: referência de 45 aptas por Edital e cinco documentos.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *apta*, *disponibilizada* e *pacote* continuam com o sentido da `117`; *a exportar* é a causa da `153` |
| II. Integridade normativa | nada publicado nem gravado muda; a situação é lida, e não escrita |
| III. Segurança e auditoria | o predicado da `117` decide todas as portas, inclusive a da página da pessoa; o que está fora da designação não aparece nem em contagem; toda abertura continua na trilha; o cookie leva só um identificador opaco |
| IV. Regras explícitas | uma função só diz a situação; *todas do grupo* mostra na verificação quem alcança antes do pacote; o gesto único grava dois atos com autoria e evento próprios |
| V. Simplicidade | sem tabela, dependência nem alcance novo; os componentes são os da `216` e da `157` |
| VI. Jornada demonstrável | o [quickstart](quickstart.md) vai da definição à segunda leva |

Sem violação a justificar. **Reavaliado depois do desenho: o mesmo.**

## Project Structure

```text
backend/processo_seletivo/
├── formalizacao/application/
│   ├── situacao.py            # novo: as quatro situações, a razão da volta e quem deixou de ser apto
│   ├── disponibilizar.py      # novo: definir e designar numa transação
│   ├── passagem.py            # lê a situação; pendentes por Perfil
│   ├── conjunto.py            # convocada em, localidade
│   ├── definir.py             # localidade do Perfil; se o Edital pede o Requerimento
│   └── exportar.py            # só `frase_do_resultado` (o resto é da `220`)
├── interface/
│   ├── quadro_da_formalizacao.py   # novo: grupos, colunas, sinais, vizinhas e endereços
│   ├── views_formalizacao.py       # a página, a busca, a pessoa, a volta, o gesto único, a entrada
│   ├── andamento.py, centro.py, conceitos.py   # as providências por designação; a Conclusão em curso
│   ├── views.py, entrada_institucional.py      # o destino da entrada
│   ├── templates/interface/
│   │   ├── formalizacao_edital.html, formalizacao_lista.html, formalizacao_verificacao.html,
│   │   │   formalizacao_definicao.html, _formalizacao_historico.html
│   │   └── formalizacao_pessoa.html, _formalizacao_relacao.html, _formalizacao_saidas.html,
│   │       _formalizacao_requerimento.html, _formalizacao_confirmacao.html     # novos
│   └── static/interface/
│       ├── volta-do-pacote.js          # novo
│       └── telas/formalizacao.css
backend/tests/
├── unit/formalizacao/test_situacao.py, unit/interface/test_quadro_da_formalizacao.py
├── interface/test_quadro_do_setor.py, test_pagina_da_pessoa_do_setor.py, test_atividades_do_setor.py,
│   test_definir_e_designar.py
├── javascript/volta-do-pacote.test.js
├── performance/test_exportacao_de_formalizacao.py          # acréscimos
└── navegador/test_jornada_da_formalizacao.py               # revista
```

**Structure Decision**: *em que situação a pessoa está* é da aplicação da `formalizacao`, porque a passagem, a atividade e a
página precisam da mesma resposta. *Como se consulta e se desenha* é da interface, num módulo próprio, no molde da `216`.

## Entregas

Uma branch, em commits que se sustentam sozinhos, nesta ordem. A página da pessoa vem com a relação, porque é ela que recebe os
documentos que o cartão mostrava.

| Commit | O que entrega | Requisitos |
|---|---|---|
| 1 | a spec e os artefatos | — |
| 2 | a situação de cada pessoa, e a passagem por ela | A, FR-12256 |
| 3 | a relação, a página da pessoa, a volta do pacote, o contexto e os textos | B, C, D, G |
| 4 | as atividades, a lista de Editais, a entrada e a Conclusão | E, FR-12253 |
| 5 | o gesto único e o atalho | F |
| 6 | a verificação no navegador, a rastreabilidade e as specs revistas | — |

> **O que mudou na implementação (24/12/2026).** Os commits 3 a 5 saíram juntos: a página, as atividades e o gesto único mexem
> nas mesmas views, e separá-los deixaria estados intermediários que ninguém verificou. Os requisitos são os mesmos.

## Riscos

| Risco | Contenção |
|---|---|
| A atividade contar umas pessoas e a página mostrar outras | as duas leem `situacao.py`; teste por designação (SC-5925) |
| Vazar pessoa de outro Perfil pelo aviso, pelo histórico ou pela contagem | teste com duas designações em cada porta (SC-5921) |
| A `220` mexer em `exportar.py` ao mesmo tempo | aqui muda só uma função, que é desta spec |
| A `221` precisar da relação e da página | a matriz recebe colunas, e a página, seções: um item a mais não muda a forma |
| O cookie não chegar | a página da verificação diz como voltar; nada depende dele |

## Complexity Tracking

Nenhuma violação.
