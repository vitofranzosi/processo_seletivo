# Implementation Plan: O registro do que hoje se perde

**Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md) · **Tarefas**: [tasks.md](tasks.md)

## Summary

Um app novo, `apoio`, com duas tabelas que têm prazo: `TentativaNaoConcluida` e `EnvioDeMensagem`. O portal observa os atos do candidato; os remetentes síncronos passam por uma função que registra e envia; o log ganha a correlação de toda
requisição; a página de erro interno ganha código e horário. A tela é a spec seguinte e mora no mesmo app.

## Constitution Check

- **II, IV**: nenhum ato muda. O registro é posterior ao desfazimento e nunca altera resposta.
- **III**: minimização conferida por teste; prazo e descarte; dossiê em [dados-pessoais.md](dados-pessoais.md).
- **V**: duas tabelas, sem fila, sem serviço, sem dependência nova.
- **VI**: trabalho quase todo interno, que desbloqueia o Apoio ao atendimento; a página de erro já muda para o candidato.

## Estrutura

| Onde | O quê |
|---|---|
| `shared/requisicao.py` | a correlação, o instante de chegada e o código de referência da requisição em curso |
| `shared/api/middleware.py`, `shared/observability.py` | publicam a correlação e a põem em toda linha do log |
| `shared/erro_interno.py`, `shared/templates/500.html`, `config/urls.py` | a página de erro interno |
| `apoio/models.py`, `apoio/application/` | as duas tabelas, `tentativas`, `envios` e `retencao` |
| `portal/views.py`, `portal/cancelamento.py`, `portal/renuncia.py` | os atos observados |
| `identidade/application/`, `inscricoes/application/`, `convocacao/application/comunicar.py`, `avisos/application/despacho.py` | remetentes, limpeza e eventos |

Migrations: `apoio/0001`, as duas tabelas; `avisos/0012`, a coluna do identificador da mensagem.

## Dependência

`apoio` é importado pelo portal e pelos remetentes; e importa só `shared`, `identidade.models` (para o prazo) e `avisos.domain` (para classificar a resposta do correio). Nenhum domínio lê os registros para decidir coisa alguma, e um teste guarda isso.
