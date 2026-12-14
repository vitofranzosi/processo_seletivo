# Contrato: os atos

Todos percorrem `comando_de_comissao` (gestão da comissão do Processo, escopo, trava do Processo,
idempotência pela chave). Recusa é `DomainError(codigo, frase, status)`; nada é gravado na recusa.

## ocupacao.application.sequencia

### `previa_da_transcricao(edital, perfil_id, texto, at=None)` → dict
Lê uma linha por posição (códigos das Modalidades deste Perfil com linha no quadro, ou `AMPLA`).
Devolve `posicoes`, `rotulos`, `codigosAceitos`, `erros` (linha, código), `vigente`, `consumidas`.

### `transcrever_sequencia(actor, processo_id, edital_id, perfil_id, texto, regra_de_fim, fundamento, convocacao_externa=False, reversao="", substitui_id=None, motivo="", idempotency_key, correlation_id)`
| Código | Status | Quando |
|---|---|---|
| `acrescimo_sem_cadastro_de_reserva` | 409 | Perfil sem reserva publicada |
| `sequencia_sem_modalidade` | 409 | Perfil sem linha de Modalidade (vale a `097`) |
| `sequencia_vazia` | 422 | nenhuma posição |
| `posicao_fora_do_quadro` | 422 | código que não é linha do quadro deste Perfil (diz a linha e os aceitos) |
| `regra_de_fim_obrigatoria` | 422 | sem regra de fim |
| `fundamento_obrigatorio` | 422 | sem o item do Edital |
| `reversao_invalida` | 422 | espécie fora das da `016` |
| `reversao_ja_publicada` | 409 | o Perfil publicado já declara reversão |
| `sequencia_vigente_existente` | 409 | já há vigente e não se citou qual substitui |
| `substituicao_altera_consumidas` | 409 | a nova muda o recorte de posição consumida |
| `motivo_obrigatorio` | 422 | substituição sem motivo |

### `registrar_historia(actor, processo_id, edital_id, perfil_id, fundamento, ...)`
`historia_sem_declaracao` (409) quando a sequência vigente não declarou convocação externa;
`historia_ja_registrada` (409).

## ocupacao.application.acrescimo_do_perfil

### `previa_do_acrescimo_no_perfil(edital, perfil_id, marco_id, quantidade, chamadas_do_perfil, fato_em=None, at=None)`
Devolve `vagas` (posição, recorte, rótulo, pessoa alcançada ou `None`, reversão declarada),
`porRecorte`, `conflitos` (pessoa, recorte novo, recorte da chamada, `pendente|confirmada`),
`emissao` (recortes com outra causa de obsolescência), `recusa` (código ou `None`) e `assinatura`.

### `acrescentar_vagas_no_perfil(..., quantidade, origem, fundamento, referencia, fato_em, chamadas_do_perfil, leitura_confirmada, ...)`
Recusas da `097` (`origem_obrigatoria`, `fundamento_obrigatorio`, `quantidade_invalida`,
`leitura_do_recorte_mudou`, `ordem_nao_vigente`, `sem_quadro_publicado`) e as novas:

| Código | Status | Quando |
|---|---|---|
| `sequencia_ausente` | 409 | Perfil com Modalidade sem sequência vigente (CA-15) |
| `sequencia_esgotada` | 409 | regra `ENCERRA` e posições insuficientes (diz quantas restam) |
| `prevalencia_pendente` | 409 | conflito D-007 (diz quem e onde) |
| `historia_externa_pendente` | 409 | convocação externa declarada, história não registrada, acréscimo sem `fato_em` |
| `historia_ja_registrada` | 409 | `fato_em` depois de registrada a história |
| `fato_no_futuro` | 422 | `fato_em` depois de hoje |

Declarado: `{lote, quantidade, recortes: [{listaId, quantidade, posicoes, apuracaoSeguinte, apuracaoPendente}]}`.

### `previa_do_desfazimento_do_lote` / `desfazer_lote(..., lote, quantidade, motivo, pessoas_chamadas, chamadas_do_perfil, ...)`
`desfazimento_alem_do_acrescimo`, `desfazimento_com_pessoas_chamadas` (recorte a recorte, nomeado),
`prevalencia_pendente`, `motivo_obrigatorio`, `acrescimo_inexistente` (404).

## convocacao.application.externa

### `registrar_chamada_externa(actor, processo_id, edital_id, perfil_id, marco_id, lista_id, inscricao_id, fundamento, ato_em, documento, vencimento=None, ...)`
Todas as recusas de `convocar`, e:

| Código | Status | Quando |
|---|---|---|
| `documento_obrigatorio` | 422 | sem documento comprobatório |
| `data_do_ato_obrigatoria` | 422 | sem data do ato |
| `ato_no_futuro` | 422 | data do ato depois do registro |
| `ato_antes_da_publicacao` | 422 | data anterior à primeira publicação do Edital |
| `vencimento_anterior_ao_ato` | 422 | vencimento antes da data do ato |
| `chamada_em_outro_recorte` | 409 | a pessoa tem chamada pendente ou atendida noutro recorte do Perfil |

Grava a `Convocacao`, o `RegistroDeChamadaExterna` e a `ComunicacaoEmitida` (`ENVIADA`, `enviado_em`
= data do ato, referência = documento). Não envia mensagem.

### `chamadas_do_perfil(edital, perfil_id, marco_id)` (selector)
`{chave_da_inscricao: [(lista_id, "pendente"|"confirmada")]}` — a pergunta da D-007.
