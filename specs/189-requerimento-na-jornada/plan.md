# Plano de implementação — o Requerimento de Matrícula dentro da jornada

**Branch** `claude/189-requerimento-na-jornada` · **Data** 2026-12-15 · **Spec** [spec.md](spec.md)

## Resumo

Três frentes, todas sobre código que já existe: o portal passa a saber de onde a pessoa veio e para
onde ela volta (História 1); a atualização do Requerimento enviado vira um ato só, que nunca deixa
rascunho no lugar do enviado (História 2); a escrita do Requerimento *na inscrição* fecha com a
inscrição (História 3). Nenhuma migration, nenhuma rota nova, nenhum componente visual novo.

## Contexto técnico

- **Linguagem**: Python 3.13, Django 5.2; templates Django; JavaScript sem build no portal.
- **Banco**: PostgreSQL; gatilho de imutabilidade do enviado (`requerimentos/0002`) e as restrições
  parciais de raiz e de sucessor.
- **Testes**: pytest + pytest-django; Playwright (grupo `navegador`) para as jornadas.
- **Restrições**: CSP sem `unsafe-inline` (estilo só na folha); guardiões de vocabulário, de
  masculino genérico, de classe com regra na folha e de citação de requisito.
- **Escala**: telas do candidato; nenhuma consulta nova por linha de lista.

## Conferência com a Constituição

| Princípio | Como esta feature o atende |
|---|---|
| I — Linguagem ubíqua | rótulos do domínio: *Requerimento de Matrícula*, *inscrição*, *convocação*; nada de "matrícula efetivada" |
| II — Imutabilidade | o enviado nunca é alterado; o sucessor nasce enviado; o legado não é tocado |
| III — Auditoria | o envio da atualização registra a trilha de sucessão (a mesma de hoje) |
| IV — Regra no domínio | a disponibilidade é decidida nos comandos e lida pela tela (FR-9127) |
| V — Simplicidade | sem migration, sem rascunho de atualização, sem `?next=`, sem componente novo |
| VI — Jornada completa | jornada da vitrine ao comprovante em navegador, permanente na suíte (FR-9130) |

Nenhuma violação a justificar.

## Estrutura

```text
specs/189-requerimento-na-jornada/
├── spec.md · research.md · plan.md · data-model.md · quickstart.md · tasks.md
├── rastreabilidade.md      # requisito → mudança → teste (validação)
├── validacao.md            # relatório final, AS-IS × TO-BE
└── checklists/requirements.md

backend/processo_seletivo/
├── requerimentos/
│   ├── domain/disponibilidade.py        # inscrição encerrada e Processo final no "na inscrição"
│   ├── application/preencher.py         # enviar_atualizacao; atualizar sai; conferência comum
│   ├── application/selectors.py         # frases do encerramento, do enviado e do legado
│   └── management/commands/diagnosticar_atualizacoes_nao_enviadas.py
└── portal/
    ├── requerimento_na_jornada.py       # o destino de volta (D-007)
    ├── views.py                         # requerimento, inscricao, revisao, inscrição enviada
    ├── templates/portal/requerimento.html, _cartao_do_requerimento.html, revisao.html,
    │   inscricao_enviada.html, _mensagens.html
    └── static/portal/portal.css         # sem regra nova além do necessário

backend/tests/
├── integration/requerimentos/test_atualizacao_atomica.py, test_disponibilidade_na_inscricao.py,
│   test_diagnostico_de_atualizacoes.py
├── interface/test_requerimento_na_jornada.py
└── navegador/test_jornada_do_requerimento.py
```

## Fases

1. **Domínio e comandos** — disponibilidade (D-002), `enviar_atualizacao` (D-001), saída de
   `atualizar`, diagnóstico (D-006). Testes de integração primeiro, contra PostgreSQL.
2. **Portal** — destino (D-007), redirecionamentos (D-003, D-005), página do Requerimento, cartão,
   revisão (D-008), inscrição enviada, mensagens de sucesso, aceite. Testes de tela afirmando o
   `Location` de cada ato.
3. **Jornadas em navegador** — inscrição da vitrine ao comprovante (três larguras) e convocação com
   atualização.
4. **Specs revistas** — acréscimos na `029`, na `118` e na `177`, com a redação anterior preservada.
5. **Validação** — `make lint check test-pg`, capturas AS-IS × TO-BE pelo roteiro da auditoria,
   rastreabilidade e relatório.

## Riscos

| Risco | Mitigação |
|---|---|
| Orçamento de consulta da *Sua inscrição* e da revisão | o cartão usa o vigente já lido; medir com os guardiões existentes |
| Testes que dependiam de `atualizar` | reescritos sobre `enviar_atualizacao`, com a mesma intenção |
| Guardiões de texto (vocabulário, masculino genérico, classe sem regra) | rodar os três antes da suíte |
| A âncora esconder a mensagem | mensagem dentro do cartão (D-003), verificada a 375 px no navegador |
