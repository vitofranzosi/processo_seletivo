# Implementation Plan: A conferência da convocação com uma decisão

**Branch**: `claude/215-conferencia-da-convocacao` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

## Summary

A conferência da convocação passa a responder quem, vaga, por quê, prazo, onde e o que acontece, com um botão. O lugar da
publicação vira escolha na página e se reaproveita pela leitura do último ato do Edital sob a versão vigente. Muda a
apresentação, uma leitura nova e o texto do fundamento. Os comandos, a transação, as travas e as tabelas ficam.

## Technical Context

**Language/Version**: Python 3.13, Django, modelos do servidor.

**Storage**: PostgreSQL. **Sem migration.**

**Testing**: pytest contra PostgreSQL; Playwright para o que depende do navegador.

**Constraints**: CSP sem estilo nem script embutido; funciona sem script; a conferência não grava nada, nem na sessão.

**Scale/Scope**: três telas (conferência, tela da convocação e página de publicação), dois parciais, um módulo de leitura.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | a tela usa palavras correntes; as espécies e os códigos do domínio não mudam |
| II. Integridade normativa | a resposta só vale sob a versão que vigora, e o Edital prevalecerá quando disser o lugar; nada publicado muda |
| III. Segurança e auditoria | mesma porta e mesma base; a trilha ganha a origem do item; nenhum dado pessoal novo em sessão ou endereço |
| IV. Regras explícitas | o derivado aparece antes do ato, com a origem; o lugar nunca é suposto sem ato anterior |
| V. Simplicidade | sem tabela, sem script, sem etapa nova no servidor |
| VI. Jornada demonstrável | cada história tem cenário na tela |

Sem violação a justificar. Reavaliado depois do desenho: o mesmo.

## Project Structure

```text
specs/215-conferencia-da-convocacao/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md, tasks.md
├── contracts/telas.md
└── checklists/requirements.md

backend/processo_seletivo/
├── convocacao/application/lugar.py            # novo: a resposta vigente
├── convocacao/application/{fluxo,publicar}.py # motivo, prazo, fundamento, trilha
├── convocacao/domain/{fundamento,prazo_apresentado,nomes}.py
├── interface/views.py                         # conferência, correção, resposta depois do ato
├── interface/templates/interface/
│   ├── convocacao_conferir.html               # reescrita
│   ├── _onde_sera_publicada.html, _quem_assina.html   # novos
│   ├── _correcao_da_convocacao.html, _publicacao_no_gesto.html
│   ├── convocacao.html, _resultado_da_comunicacao.html, publicacao_de_convocados.html
└── interface/static/interface/telas/{convocacao-conferir,convocacao}.css
    interface/static/interface/grupos/lugar-da-publicacao.css   # novo
```

`convocacao-conferir.css` também serve à agenda da Etapa (`167`): as regras que ela usa ficam.

## Entregas

Um PR, em quatro passos que deixam a suíte verde: a leitura e o texto; a página; depois do ato; correção e página da `149`.

## Riscos

| Risco | Contenção |
|---|---|
| A `211` mudar antes do merge | está integrada; nova integração antes do PR sair do rascunho |
| Escolha errada reaproveitada | lugar em destaque, botão que diz *publicar* ou *sem publicar* (D-002) |
| Regra que só o CSS aplica | a decisão é do servidor; o navegador prova a apresentação |
| Guardiões de botão, folha e vocabulário | ajustados na mesma tarefa, com o motivo |
