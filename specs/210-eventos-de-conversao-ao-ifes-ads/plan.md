# Implementation Plan: Envio dos eventos de conversão ao ifes-ads

**Branch**: `210-eventos-de-conversao-ao-ifes-ads` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

## Summary

Uma app nova, `integracao_ifes_ads`, com um comando periódico que funciona assim:

- Lê sem trava os atos já gravados (versões publicadas e atos de encerramento ou cancelamento do edital,
  inscrições enviadas, cancelamentos, convocações originais e desfechos).
- Registra cada um como evento, com `id_evento` determinístico.
- Entrega os eventos ao ifes-ads pelo contrato v1, aprovado e congelado com a H17.

O desenho é o do despacho de avisos da `066`, com uma diferença: a tentativa interrompida volta à fila, porque
o ifes-ads ignora eventos repetidos. Nenhum ato do GPS muda (FR-11400).

Tentativas, resultados, liberações e alertas ficam em seis tabelas append-only, sem conteúdo e sem dado pessoal.
O conteúdo é montado no momento de cada tentativa e descartado. O CPF e os e-mails só existem na memória da
execução. A chave nasce desligada. O segredo é lido de arquivo, e o alerta vai pelo `ps-alerta` já instalado.

## Technical Context

**Language/Version**: Python 3.13, Django (monólito do repositório)

**Primary Dependencies**: as existentes. O HTTP usa `urllib.request` (D-008) e a assinatura usa `hmac` e
`hashlib` da biblioteca padrão. Nenhuma dependência nova.

**Storage**: PostgreSQL. Seis tabelas append-only (gatilho, privilégio ausente e ORM) e uma trava consultiva
global.

**Testing**: pytest contra PostgreSQL (`make test-pg`):
- um servidor HTTP local falso que segue o contrato v1 e responde cada código da tabela de respostas;
- testes transacionais para a trava global e para as tentativas órfãs;
- o guardião de travas da suíte, que confere que o despacho não trava as tabelas de origem.

**Target Platform**: servidor Linux de produção, com timer systemd a cada minuto (§21.4 do guia de implantação).

**Performance Goals**:
- 95% dos eventos entregues em até 3 minutos (SC-5201);
- 3 dias de acúmulo escoados em até 1 hora (SC-5202), com 200 eventos por execução, D-009.

**Constraints**:
- zero chamadas de rede no caminho de um ato (FR-11400);
- tempo limite de 5 s por tentativa;
- execução de no máximo ~45 s;
- nada de dado pessoal em tabela ou log desta feature (FR-11420).

**Scale/Scope**: algumas dezenas de milhares de eventos por ano. Picos no fim do período de inscrições.

## Constitution Check

| Princípio | Como a feature cumpre |
|---|---|
| Publicação é ato imutável; nada é excluído | Só lê os atos; as tabelas novas são append-only, com estado derivado e sem `UPDATE` |
| Negar por padrão | Chave desligada por padrão; sem chave, URL, arquivo e marco, nada é enviado (FR-11421, FR-11422). Não há rota nova, porque o GPS só chama e não é chamado |
| LGPD: necessidade, finalidade e minimização (III) | CPF e e-mails só no evento de inscrição; nada de modalidade nem de motivo declarado; indeferimento e reclassificação agrupados; avaliação na spec, com o encarregado e a política institucional (FR-11426, FR-11427) |
| Logs sem conteúdo sensível (III) | Logs e registros com identificadores, tipos, classes e quantidades; teste com valores-sentinela (SC-5203) |
| Auditoria de operação sensível (III) | A liberação de eventos é ato append-only com quem, quando, motivo e critério (FR-11425). O envio em si não é ato do certame e não entra na trilha de auditoria normativa |
| Regras no backend (IV) | Classificação, prazo e escada de tentativas no domínio da app, com teste por regra |
| Rastreabilidade (V) | Matriz FR→teste no `tasks.md`; citações verificadas pela suíte |

Sem violação. A emenda da FR-11416 (prazo contado da primeira tentativa, D-006) foi feita na spec, datada.

## Project Structure

```text
backend/processo_seletivo/
├── integracao_ifes_ads/                        # app nova (D-013)
│   ├── apps.py
│   ├── models.py                               # 6 append-only (data-model.md)
│   ├── migrations/0001_initial.py              # tabelas + gatilho rejeitar_mutacao_da_conversao()
│   ├── domain/
│   │   ├── nomes.py                            # tipos, origens, resultados, classes (D-007)
│   │   ├── estado.py                           # estado derivado e prazo (D-006)
│   │   ├── identidade.py                       # NAMESPACE_CONVERSOES, id_evento (D-005)
│   │   └── desfecho.py                         # espécie → resultado/motivo do contrato (FR-11411)
│   ├── application/
│   │   ├── descoberta.py                       # antijunções por origem (D-002, D-003)
│   │   ├── conteudo.py                         # monta o corpo do contrato, sem gravar (D-004)
│   │   ├── envio.py                            # a execução: trava, órfãs, seleção, tentativa, alertas
│   │   ├── situacao.py                         # FR-11424
│   │   └── liberacao.py                        # FR-11425
│   ├── infrastructure/cliente.py                # urllib + HMAC + classificação da resposta (D-008)
│   └── management/commands/
│       ├── enviar_eventos_ao_ifes_ads.py
│       ├── situacao_dos_eventos_ao_ifes_ads.py
│       └── liberar_eventos_ao_ifes_ads.py
├── seguranca/papeis.py                          # TABELAS_APPEND_ONLY + 6
backend/config/settings/base.py                  # IFES_ADS_CONVERSOES_* (D-011) + INSTALLED_APPS
backend/config/settings/production.py            # exigências quando ligada (D-011)
backend/tests/integration/integracao_ifes_ads/   # servidor falso do contrato, ponta a ponta local
backend/tests/test_integracao_ifes_ads_e_ponta.py # guardião: nenhuma app a importa
doc/implantacao-em-producao-ubuntu.md            # §16 (configuração) e §21.4 (ps-ifes-ads.timer)
```

**Structure Decision**: a app tem a forma da `avisos`, a vizinha mais parecida. Nada é editado nas apps de
origem (`processos`, `publicacoes`, `inscricoes`, `convocacao`, `identidade`). Elas só são importadas para
leitura, dentro de `application/descoberta.py` e `application/conteudo.py`. **Nenhuma app importa a
`integracao_ifes_ads`**: ela é ponta, como `matriculas`, e `tests/test_integracao_ifes_ads_e_ponta.py` prende
essa direção (D-013).

## Fases

1. **Domínio e banco**:
   - modelos, migration com gatilhos e `TABELAS_APPEND_ONLY`;
   - `nomes`, `estado`, `identidade` e `desfecho`, com testes de unidade (escada de intervalos, prazo, estado
     derivado, UUIDv5 estável, tabela de desfechos).
2. **Descoberta e conteúdo**:
   - as seis antijunções de D-003 com o marco;
   - a montagem de cada tipo pelo contrato;
   - testes que comparam o corpo com os exemplos de `contracts/ifes-ads-eventos.md` (FR-11408, FR-11409,
     FR-11410) e a lista de e-mails (ordem, repetição, limite de 10, identidade sem credencial).
3. **Cliente e execução**:
   - assinatura e classificação contra o servidor falso, um teste por linha da tabela de respostas;
   - a execução completa: trava, órfãs, teto de quantidade e de tempo, ordem, alertas e código de saída;
   - testes de isolamento: os atos cobertos são praticados com o destino fora do ar, com o mesmo tempo
     (SC-5200).
4. **Operação**:
   - comandos de situação e de liberação;
   - `SinalDeAlerta`;
   - settings e exigências de produção;
   - teste com valores-sentinela em tabelas e logs (SC-5203).
5. **Implantação e homologação**:
   - seções do guia (variáveis, timer `ps-ifes-ads`, procedimento de troca do segredo, NTP);
   - quickstart;
   - homologação de ponta a ponta com a H17 no CEF-GPS (SC-5204).

## Verificação

`cd backend && make lint check test-pg`, rodando só as suítes da feature durante a implementação. A suíte
completa fica com o CI. O teste de citações cobre os identificadores novos.
