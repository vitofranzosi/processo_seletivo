# Contrato dos atos — Validade do processo seletivo

As recusas são `DomainError` (`shared/api/problems.py`), com `code`, `detail` e `status`. O `detail`
é a frase que a tela mostra.

## Gravar a regra (elaboração)

`editais/application/validade.py::atualizar_validade(*, actor, edital_id, revisao, regra)`

| Pré-condição | Recusa |
|---|---|
| Edital em elaboração e ator que elabora | as da composição (`invalid_state`, 404) |
| `revisao` igual à do Edital | `conflict` 409 |
| forma inválida (T-002) | `validade_invalida` 422, com o `campo` |

A mesma regra não grava nada. A gravação faz `compare_and_swap` e audita
`ALTERAR_VALIDADE_DO_PROCESSO_SELETIVO`, com antes e depois.

## Registrar o início da validade

`divulgacao/application/validade.py::registrar_inicio(*, actor, edital_id, fundamento, publicacao_id=None, ato_externo=None, motivo="", idempotency_key)`

**Ordem**: `comando_de_comissao` → Edital do Processo → conferências.

| Pré-condição | Código | Status |
|---|---|---|
| Edital cancelado | `invalid_state` | 409 |
| regra estruturada | `validade_nao_estruturada` | 409 |
| ao menos uma definitiva vigente | `sem_resultado_definitivo` | 409 |
| nenhum início vigente | `inicio_ja_registrado` | 409 |
| `PUBLICACAO`: a publicação é definitiva, vigente e deste Edital | `fundamento_invalido` | 422 |
| `ATO_EXTERNO`: identificação, referência e data presentes | `fundamento_invalido` | 422 |
| `ATO_EXTERNO`: data ≤ hoje e ≥ data da primeira definitiva | `data_do_fundamento_fora_do_intervalo` | 422 |

**Efeito**:

- grava o `InicioDaValidade` com a versão vigente e `data_do_inicio`;
- audita `REGISTRAR_INICIO_DA_VALIDADE`;
- devolve 201 com início e término.

## Corrigir o início

`corrigir_inicio(*, actor, edital_id, …mesmos campos…, motivo, idempotency_key)`

Valem as mesmas conferências de fundamento, e mais estas:

| Pré-condição | Código | Status |
|---|---|---|
| existe início vigente | `inicio_nao_registrado` | 409 |
| motivo não vazio | `motivo_obrigatorio` | 422 |
| nenhuma prorrogação | `validade_ja_prorrogada` | 409 |
| validade não expirada | `validade_expirada` | 409 |

**Efeito**: grava a sucessora e audita `CORRIGIR_INICIO_DA_VALIDADE`.

## Prorrogar a validade

`divulgacao/application/validade.py::prorrogar(*, actor, edital_id, autoridade_id, motivo, idempotency_key)`

| Pré-condição | Código | Status |
|---|---|---|
| Edital não cancelado | `invalid_state` | 409 |
| regra estruturada | `validade_nao_estruturada` | 409 |
| `extension != NONE` | `prorrogacao_nao_prevista` | 409 |
| início vigente | `inicio_da_validade_nao_registrado` | 409 |
| não expirada | `validade_expirada` | 409 |
| `ONCE` e n ≥ 1 | `prorrogacao_esgotada` | 409 |
| `UNSPECIFIED_TIMES` e n ≥ 1 | `prorrogacao_sem_definicao_institucional` | 409 |
| motivo não vazio | `motivo_obrigatorio` | 422 |
| autoridade vigente na data | as de `contexto_do_ato` | |

**Efeito**:

- `numero = n + 1`;
- `termino_novo = somar_meses(inicio, meses × (n + 2))`;
- o documento é composto e gravado na linha;
- audita `PRORROGAR_VALIDADE`;
- devolve 201.

**Idempotência**: a mesma chave devolve o ato gravado. Duas chaves concorrentes se serializam pela
trava do Processo; a segunda já vê `n + 1` e recebe a recusa da regra, ou grava a próxima, se a regra
a admite.

## Conferência de provimento

`exigir_validade_para_provimento(edital, *, instante, marco_id=None, lista_id=None, perfil_id=None)`,
chamada dentro do comando, depois da trava.

| Situação | Resultado |
|---|---|
| sem regra; Edital cancelado | passa (a barreira de estado é outra) |
| sem início, recorte sem definitiva | passa |
| sem início, recorte com definitiva | `inicio_da_validade_nao_registrado`, 409 |
| com início, `instante > fim` | `validade_expirada`, 409, com o término no `detail` |
| com início, `instante ≤ fim` | passa |

## Retificação da regra

Conferência `_recusar_mudanca_da_validade` (T-009). Os códigos são `validade_ja_iniciada`,
`validade_ja_prorrogada` e `validade_expirada`, todos com status 422, como a recusa da `185`.
