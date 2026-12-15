# Implementation Plan: Cancelamento da inscrição pela titular

**Branch**: `feat/187-cancelamento-da-inscricao` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

Terceiro estado da Inscrição, `CANCELADA`, alcançado só por ato append-only da titular, dentro do
período de inscrições, depois da tela de consequências, de um código de finalidade própria enviado
à credencial principal e da confirmação explícita. A unicidade por Perfil passa a ignorar a
cancelada, e o teto não a conta. Os consumidores que filtram `SUBMETIDA` a excluem sozinhos; os que
liam "não enviada" como rascunho ganham o ramo próprio. Aviso a todas as credenciais e comprovante
de cancelamento em PDF/A.

## Technical Context

**Language/Version**: Python 3.13, Django (monólito do repositório)
**Primary Dependencies**: as existentes; nenhuma nova
**Storage**: PostgreSQL — gatilhos condicionais, unicidade parcial, append-only por gatilho e
privilégio
**Testing**: pytest contra PostgreSQL (`make test-pg`); casos transacionais para gatilho e
concorrência
**Target Platform**: servidor Linux (produção); portal responsivo
**Constraints**: CSP sem `unsafe-inline` (estilo em arquivo); textos no fuso institucional; nada
excluído

## Constitution Check

| Princípio | Como a feature cumpre |
|---|---|
| Cancelamento é ato, nunca exclusão | Ato append-only; nenhuma linha removida |
| Estados explícitos | `CANCELADA` como estado, transição única aceita pelo banco |
| Negar por padrão, autorização específica | Só a titular, com código de finalidade própria; 404 para os demais |
| Auditoria | Evento `CANCELAR` com estados anterior e posterior |
| LGPD, minimização | Motivo de lista fechada; aviso sem CPF nem dado pessoal; nada novo guardado da origem além do resumo que o desafio já guarda |
| Confirmação de operação irreversível | Tela de consequências + código + declaração + botão explícito |
| Rastreabilidade | Emendas datadas nas specs afetadas; matriz de testes no `tasks.md` |

Sem violação.

## Project Structure

```text
backend/processo_seletivo/
├── inscricoes/
│   ├── models.py                        # Status.CANCELADA, CancelamentoDaInscricao, constraints
│   ├── migrations/0010_cancelamento.py  # esquema + gatilhos refeitos + append-only
│   ├── application/cancelamento.py      # admissibilidade, pedir código, cancelar
│   ├── application/mensagem.py          # + aviso de cancelamento (nona situação)
│   ├── application/consulta.py          # seção das canceladas na lista da gestão
│   ├── infrastructure/comprovante_pdf.py# + render_comprovante_de_cancelamento_pdf
│   └── templates/inscricoes/mensagem/cancelamento.{txt,html}
├── identidade/
│   ├── models.py                        # Finalidade.CANCELAR_INSCRICAO, alvo_id
│   ├── migrations/0006_cancelar_inscricao.py
│   ├── application/desafio.py           # alvo em solicitar/validar/estado_atual
│   └── application/mensagem.py          # texto do código conforme a finalidade
├── coincidencias/application/participacao.py, selectors.py  # caso dissolvido
├── identidade/application/credenciais.py # cpf_congelado com a cancelada
├── seguranca/papeis.py                   # TABELAS_APPEND_ONLY + 1
├── interface/visao_geral.py, supervisao.py, relatorio_do_edital.py
└── portal/
    ├── urls.py, views.py                 # 3 rotas novas + ramos "cancelada"
    └── templates/portal/cancelar*.html, cancelamento*.html
```

## Fases

1. **Domínio e banco** — estado, ato, migrations, gatilhos, unicidade, `save()`, `cpf_congelado`,
   comando `cancelar` com travas e revalidação.
2. **Desafio** — finalidade, alvo, texto do código.
3. **Portal** — consequências, código, confirmação, resultado, comprovante, ramos da cancelada,
   convite na página da seleção, ajuda.
4. **Efeitos** — caso dissolvido; gestão (lista, painéis, relatório).
5. **Mensagem e documento** — aviso (FR-084 revisada), comprovante PDF/A no lote da `178`.
6. **Emendas e rastreabilidade** — specs afetadas; AGENTS.md (total 84).
