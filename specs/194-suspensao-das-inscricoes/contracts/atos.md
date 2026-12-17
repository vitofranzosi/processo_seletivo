# Contratos: os atos da suspensão e da retomada

Funções de aplicação em `inscricoes/application/suspensao.py`. Todas passam por `comando_de_suspensao`
(T-006): chave, transação, trava do Processo, autorização, estado e idempotência, nessa ordem. Os erros são
`DomainError(codigo, mensagem, status)`, como no resto do GPS.

## Recusas comuns

| Código | Status | Quando | Frase (resumo) |
|---|---|---|---|
| `not_found` | 404 | chave desligada; Edital fora do escopo; Edital inexistente | "Recurso não encontrado." (FR-9681, FR-9692) |
| `forbidden` | 403 | dentro do escopo, sem `inscricoes:suspender` | a quem pedir, na forma canônica da `033` (FR-9680) |
| `edital_nao_publicado` | 409 | Edital fora de `PUBLICADO` (cancelado, encerrado, em elaboração) | "Este Edital [foi cancelado em dd/mm/aaaa \| está encerrado \| não foi publicado]." (FR-9676) |
| `previa_desatualizada` | 409 | a assinatura da prévia não confere | "Algo mudou desde a prévia: [o que mudou]. Veja a prévia de novo." (FR-9679) |
| `motivo_invalido` | 422 | motivo fora de 10 a 1.000 caracteres | o limite, junto do campo (FR-9603) |
| `motivo_com_cpf` | 422 | CPF válido no motivo | a detecção da `192`, com o trecho mascarado (FR-9684) |
| `conflict` | 409 | o banco recusou (unicidade, gatilho) depois das conferências | "Outro ato foi publicado ao mesmo tempo. Recarregue a página." (FR-9671) |

## previa_da_suspensao(ator, edital_id, *, motivo, autoridade_id) → Previa

Sem efeito. Compõe o PDF marcado "PRÉVIA" e devolve: número que o ato receberá, alcance (rascunhos,
inscrições enviadas, avisos que sairão ou "nenhum aviso sairá" com a chave de avisos desligada), o período
publicado e a assinatura (T-008). Recusas: as comuns, mais `nada_a_suspender` (abaixo).

## suspender(ator, edital_id, *, motivo, autoridade_id, assinatura, idempotency_key) → SuspensaoDasInscricoes

| Pré-condição | Recusa |
|---|---|
| Edital `PUBLICADO`, Processo não final | as comuns |
| Período `aberto` ou `futuro` pela régua, com a suspensão aberta relida sob a trava | `nada_a_suspender` (409): "Não há inscrições a suspender: [o período terminou em dd/mm/aaaa \| o Edital não recebe inscrições pelo GPS \| o período foi cancelado]." (FR-9673) |
| Nenhuma suspensão aberta | `ja_suspensas` (409): "As inscrições deste Edital já estão suspensas desde dd/mm/aaaa." (FR-9602) |
| Assinatura confere | `previa_desatualizada` |

**Efeito**, numa transação: grava a suspensão com `desde = agora`, número `max + 1`, autoridade e unidade
congeladas, documento composto; cria os avisos (rascunhos e inscrições enviadas, T-010); registra a trilha
(T-019). A partir do commit, `recebe_inscricoes` é falso para o Edital.

**Idempotência**: a mesma chave devolve o mesmo ato, sem segundo aviso.

## previa_da_retomada(ator, edital_id, *, motivo, autoridade_id) → Previa

Como a da suspensão, com o término que volta a valer, a Retificação citada (se houver) e o alcance dos
avisos (só rascunhos).

## retomar(ator, edital_id, *, motivo, autoridade_id, assinatura, idempotency_key) → RetomadaDasInscricoes

| Pré-condição | Recusa |
|---|---|
| Edital `PUBLICADO`, Processo não final | as comuns (FR-9676) |
| Há suspensão aberta | `nao_ha_suspensao` (409): "As inscrições deste Edital não estão suspensas." |
| O término vigente não passou | `termino_publicado_passou` (409): "O término publicado (dd/mm/aaaa) já passou. Para retomar com novo término, publique antes uma Retificação do período de inscrições." (FR-9612) |
| Assinatura confere | `previa_desatualizada` |

**Efeito**, numa transação: grava a retomada ligada à suspensão aberta, com `termino_que_vale` e
`retificacao_citada` (T-014), documento composto, avisos aos rascunhos e trilha. A partir do commit, o
período volta ao que a régua diria sem suspensão.

## Leituras

| Função | Devolve | Quem usa |
|---|---|---|
| `suspensao_aberta(edital_id)` | `Suspensao \| None` | toda leitura de um Edital (T-004) |
| `suspensoes_abertas(edital_ids)` | `dict` | listas (vitrine, supervisão, visão geral, andamento) |
| `documentos_publicos(edital)` | suspensões e retomadas, mais recente primeiro, com número, data, título e endereço do PDF | "Edital e documentos" (FR-9640) |
| `historico(edital)` | pares suspensão–retomada com autoria, motivo, alcance e documentos | página do Edital na gestão (FR-9658) |
| `admite_cancelamento(status, periodo)` | `bool` | cancelamento da titular (T-013) |

## Rotas

| Rota | Método | Quem | O quê |
|---|---|---|---|
| `/gestao/editais/<uuid>/inscricoes/suspender` | GET, POST | Gestor no escopo; chave ligada | a página de escrever, conferir e publicar a suspensão (UX-1402) |
| `/gestao/editais/<uuid>/inscricoes/retomar` | GET, POST | idem | a da retomada |
| `/gestao/editais/<uuid>/inscricoes/previa.pdf` | POST | idem | o PDF da prévia, composto na hora; por POST para o motivo não ir no endereço |
| portal `<uuid:edital_id>/suspensoes/<int:numero>/documento.pdf` | GET | público | os bytes gravados na suspensão nº N, no molde de `comunicado-documento` (`portal/urls.py:276-279`) |
| portal `<uuid:edital_id>/retomadas/<int:numero>/documento.pdf` | GET | público | os da retomada nº N |

As rotas públicas não passam pela chave (FR-9693). As da gestão entram no inventário da `033`.
