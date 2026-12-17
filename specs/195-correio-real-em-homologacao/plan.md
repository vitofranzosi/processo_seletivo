# Implementation Plan: Envio real de e-mail na homologação, com cópia no coletor

**Branch**: `feat/correio-real-em-homologacao` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md), [research.md](research.md) e o
[estudo](../../doc/estudo-envio-real-de-email-2026-12-17.md).

## Summary

Um mecanismo de envio do Django, `processo_seletivo.shared.correio_de_homologacao.EmailBackend`,
compõe dois backends SMTP do próprio Django: o coletor, que recebe toda mensagem, e o real, que lê
os `EMAIL_*` e recebe a mensagem cujos destinatários estão todos na lista. O compose passa a usá-lo e
deixa de sobrescrever os `EMAIL_*`; a produção o recusa. Nenhuma migration, nenhuma tela, nenhuma
situação de mensagem nova.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2

**Primary Dependencies**: `django.core.mail` (backends SMTP e base); nenhuma dependência nova

**Storage**: nenhum

**Testing**: pytest; backends de registro sem rede no unitário, e o servidor simulado da `066`
(`tests/fixtures/correio.py`) no despacho

**Target Platform**: homologação (CEF-GPS, `compose.yaml`) e desenvolvimento; produção só pela
recusa

**Constraints**: o resultado do servidor real precisa chegar intacto à classificação da `066`
(`avisos/domain/resposta.py`) e à contagem da convocação

**Scale/Scope**: um módulo, três settings, uma recusa em produção, o compose

## Constitution Check

*GATE: avaliado depois da implementação, porque a spec formaliza uma entrega já feita (D-001 a
D-005), e reavaliado depois da revisão de código.*

| Princípio | Atendimento | Resultado |
|---|---|---|
| I. Linguagem e domínio | Nenhum termo do domínio muda; "coletor" e "lista de permitidos" são de infraestrutura. | Aprovado |
| II. Imutabilidade e temporalidade | Nenhum dado normativo nem documento é tocado. | Aprovado |
| III. Segurança, dados e auditoria | A produção recusa o mecanismo (FR-9733); a lista impede envio a estranhos (D-002); o log não leva endereço (FR-9711); a senha fica no `.env`, fora do Git. | Aprovado |
| IV. Regras e consistência | O resultado do envio real é o do servidor (FR-9710), e a abertura falha onde a produção falha (FR-9720). | Aprovado |
| V. Qualidade e simplicidade | Composição de dois backends do Django, sem dependência nova; configuração recusada na subida, com o nome da variável. | Aprovado |
| VI. Jornada demonstrável | Pedir o código de acesso com um endereço da lista e com um fora dela, e ver as duas caixas. | Aprovado |

## Desenho

### 1. A decisão por mensagem (FR-9700 a FR-9703, FR-9710 a FR-9712)

`send_messages` percorre as mensagens. Destinatários todos permitidos: copia ao coletor em melhor
esforço, e envia ao real, devolvendo a contagem do real e deixando a exceção dele subir. Senão,
envia ao coletor. `permitido()` compara o endereço extraído por `parseaddr`, em minúsculas, com
cada item da lista: igualdade para endereço, sufixo para `@domínio`.

### 2. A conexão (FR-9720 a FR-9723)

`open()` abre o coletor; com lista, abre também o real, e se ele falhar fecha o coletor e deixa a
exceção subir — no `despachar` da `066`, isso é `ConexaoNaoAbriu` (T-001). `close()` fecha os dois.
Sem `open()`, cada backend SMTP abre e fecha a própria sessão no envio, como o `EmailMessage.send()`
já faz em produção. O coletor é construído com usuário e senha vazios e sem TLS (T-002).

### 3. A configuração (FR-9730 a FR-9733)

`base.py` lê as três variáveis e, quando `EMAIL_BACKEND` é o correio de homologação, recusa o
coletor ausente e a lista sem `EMAIL_HOST`. `production.py` recusa o mecanismo. O backend repete as
duas conferências, para quem o constrói com settings sobrepostas (T-003). O `compose.yaml` define o
mecanismo e o coletor, e não define mais nenhum `EMAIL_*`.

### 4. Documentação (FR-9740, FR-9741)

O `.env.example` e a §5 do estudo; o quickstart desta spec traz a ordem segura de atualização.

## Project Structure

### Documentation (this feature)

```text
specs/195-correio-real-em-homologacao/
├── spec.md
├── plan.md
├── research.md
├── quickstart.md
├── tasks.md
├── rastreabilidade.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
compose.yaml                                        # mecanismo e coletor; sem EMAIL_*
backend/.env.example                                # CORREIO_REAL_PERMITIDOS
backend/config/settings/base.py                     # CORREIO_* e recusas na subida
backend/config/settings/production.py               # recusa o correio de homologação
backend/processo_seletivo/shared/correio_de_homologacao.py
backend/tests/unit/test_correio_de_homologacao.py
backend/tests/integration/avisos/test_despacho_falhas.py
backend/tests/test_compose_do_correio.py
backend/tests/test_configuracao_producao.py
```

## Complexity Tracking

Nenhuma violação a justificar.
