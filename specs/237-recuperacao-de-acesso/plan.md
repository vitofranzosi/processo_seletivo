# Implementation Plan: Recuperação de acesso de quem perdeu o e-mail

**Branch**: `claude/recuperacao-de-acesso-2f591b` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md) · **Dados**: [data-model.md](data-model.md) · **Telas**: [contracts](contracts/telas-e-mensagens.md)

## Summary

Três partes, nesta ordem, cada uma com valor próprio:

| Parte | Histórias | Tamanho | O que é |
|---|---|---|---|
| **1. Prevenir e orientar** | US1 | Pequena | Textos e um convite em três telas do portal |
| **2. Fechar as portas do e-mail que saiu** | US2 | Pequena | Um filtro, um instante na conta e uma regra de endereço. Corrige um defeito de hoje |
| **3. Recuperar** | US3, US4 | **A maior, média** | Uma página da gestão, uma tabela, quatro atos e dois avisos. A entrada da titular é a que existe |

## Technical Context

**Language/Version**: Python 3.13, Django 5.2, sobre PostgreSQL. **Dependências novas**: nenhuma.
**Storage**: uma tabela e duas colunas. Três migrations de acréscimo; a de `apoio` só nomeia um tipo de mensagem.
**Testing**: pytest contra PostgreSQL; Playwright para a jornada.
**Performance**: uma leitura curta a mais no comprovante, na convocação, no cancelamento e na renúncia, que decidem pela sessão antes de ler a inscrição. O despacho ganha uma consulta por mensagem, limitada pelo teto por minuto.
**Constraints**: a política de conteúdo recusa estilo e script no template; toda classe citada precisa de regra na folha.
**Scale**: um punhado de casos por certame.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **III. Segurança e dados** | Duas permissões, escopo no servidor, dois autores garantidos no banco, 404 fora do alcance. Trilha sem endereço. Fecha uma brecha de acesso |
| **IV. Regras no domínio** | Quem pediu não aprova, uma por conta e um desfecho só: no banco e no ato, com a conta travada. A página diz, antes de aprovar, que todos os e-mails saem |
| **V. Simplicidade** | Reaproveita convite, retomada, página da pessoa, envio registrado e trilha. Nenhum papel, rotina, chave ou dependência |
| **VI. Jornada** | O caso inteiro se faz pelas telas de cada ator ([quickstart](quickstart.md)) |
| **II. Imutabilidade** | Endereços gravados na inscrição e nos avisos não mudam. Nenhum ato do certame é tocado |

Refeita depois do desenho: sem violação.

## Project Structure

| Onde | O quê | Decisão |
|---|---|---|
| `identidade/models.py`, `migrations/0010` | `RecuperacaoDeAcesso`; `sessoes_desde` | D-003, D-005 |
| `identidade/application/recuperacao.py` | `cabe`, `pedir`, `aprovar`, `encerrar`, `efetivar` | D-005 |
| `identidade/application/associacao.py` | o filtro, a recuperação aprovada e a releitura na confirmação | D-001, D-002 |
| `identidade/application/credenciais.py` | `remover` encerra as sessões | D-003 |
| `identidade/application/endereco.py` | a regra do endereço que ainda é da conta | D-004 |
| `identidade/application/mensagem.py`, modelos de e-mail | o aviso novo e o texto da recuperação | D-008 |
| `portal/identidade.py`, `portal/views.py`, seis templates | sessão, efetivação, convite e orientações | D-002, D-003 |
| `inscricoes/application/confirmacao.py`, `coincidencias/application/avisos.py` | leem o principal | D-004 |
| `avisos/models.py`, `migrations/0013`, `application/despacho.py`, `selectors.py` | `endereco_usado` | D-004 |
| `apoio/recuperacao.py`, `urls.py`, dois templates, `domain/`, `mensagens.py`, `acesso.py` | a página, o link, os nomes | D-007 |
| `interface/identidade.py`, `interface/views.py` | as permissões e os rótulos da trilha | D-006 |

## Riscos

| Risco | Resposta |
|---|---|
| O convite aberto antes de a recuperação ser encerrada ou refeita | A confirmação relê a regra pelo par conta e e-mail (D-002), com teste próprio |
| O convite aberto noutro aparelho antes da efetivação | A sessão nasce com o instante da prova, e não o de agora (D-003), com teste próprio |
| Um remetente novo lê `inscricao.email` | O guardião da D-004 |
| Sessão encerrada virar página não encontrada | Tratada em `portal/identidade.py`, com teste (D-003) |
| O PR #768 mudar na homologação | A lista do fim do [research.md](research.md), reconferida na primeira tarefa |
| Outra branch criar `identidade/0010`, `avisos/0013` ou `apoio/0002` | Renumerar antes do PR |

## Complexity Tracking

| O que se acrescenta | Por que é preciso | O mais simples, e por que não basta |
|---|---|---|
| Uma tabela | Guarda o pedido entre a primeira e a segunda pessoa, e até a titular entrar | Só a trilha: teria de ser relida para decidir quem entra, e não impede dois pedidos |
| Duas permissões | Pedir e aprovar são atos diferentes de consultar | Usar a de consulta daria a quem só lê o começo do caminho para a conta |
| `sessoes_desde` | Uma sessão aberta pelo e-mail perdido dura duas semanas | Não encerrar deixa o golpista ou o antigo colega dentro |
| `endereco_usado` | O registro do aviso diria que a mensagem foi ao e-mail errado | Não enviar perderia o aviso de quem só trocou de e-mail |
