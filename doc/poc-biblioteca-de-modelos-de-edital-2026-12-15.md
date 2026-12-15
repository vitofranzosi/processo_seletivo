# Prova de conceito — Biblioteca de Modelos de Edital

*15/12/2026, sobre a `main` em `29278f4c`. Executa o §11 da
[auditoria](auditoria-biblioteca-de-modelos-de-edital-2026-12-15.md), com os ajustes do
encaminhamento do usuário do mesmo dia. **O código da prova não entra no produto nem no PR**: foi
um módulo de teste fora do controle de versão (`backend/tests/poc_188/`), rodado contra PostgreSQL
com `make test-pg DB_NAME=ps_188 PYTEST_WORKERS=0` e apagado depois.*

## Hipótese

Aplicar um modelo é `reaproveitar_edital` (`editais/application/reaproveitamento.py:281`) com duas
trocas, e nenhuma outra:

1. a versão é a **fixada** no modelo, e não a vigente (`:351`);
2. a origem pode ser de **outra Unidade** (`_origem_elegivel`, `:181`).

A prova fez as duas trocas por `monkeypatch`, sem alterar uma linha do produto.

## Cenários e resultado

**6 de 6 passaram**, em 10,5 s.

| # | Cenário | O que foi demonstrado | Resultado |
|---|---|---|---|
| 1 | Sorteio com Modalidade e Regra Normativa, desempate por Etapa e por fato, corte que governa Etapa, anexo vinculado a documento; base **retificada depois** de fixada; aplicação na Unidade `campus-a` | ver abaixo | ✅ |
| 2 | Barema de dois critérios ligados a documento, com duas Etapas; base publicada no Cefor e aplicada na Unidade `campus-b` | as duas Etapas, os dois critérios com as máximas, **cada critério aponta o documento do destino** | ✅ |
| 3 | Base com certame: 2 inscrições, alocação, comissão | o destino nasce com 0 inscrição, 0 alocação, 0 resultado e 0 sorteio | ✅ |
| 4 | Conferência prévia: aplicar dentro de transação desfeita (a técnica da `183`, `editais/application/importacao.py:241`) | prevê "aplicável" e lê as pendências. Depois: a revisão do destino igual, as contagens de trilha, de Perfis e de idempotência iguais, e o rascunho continua vazio | ✅ |
| 5 | Versão-base em esquema antigo (degrau 8, sem método de sorteio nem anexo) | a conferência diz aplicável, e a aplicação eleva e grava | ✅ |
| 6 | Regra vigente que endureceu: `validate_stages` passa a recusar a base | a conferência diz **inaplicável, com o motivo do domínio**, e a aplicação real é recusada inteira: o rascunho fica vazio, sem anexo órfão, sem Perfil | ✅ |

**O que o cenário 1 demonstrou:**

- **versão fixada**: o derivado traz o nome de antes da Retificação;
- **integridade**: Perfis, Eventos, Etapas, documentos e anexos chegam na mesma contagem da base. O
  marco chega com `POR_SORTEIO`, o excedente do corte (60) e os 2 critérios de desempate;
- **identidades**: nenhuma das identidades do mapa aparece no conteúdo do destino;
- **segregação**: o `institution_scope` do destino é o do destino;
- **anexo**: é artefato **novo**, em rascunho (`congelado_em` nulo), com o mesmo resumo SHA-256 da
  base;
- **base intacta**: o Edital de origem continua com a mesma situação;
- **rastreabilidade**: o evento de trilha nomeia a versão fixada;
- **idempotência**: a mesma chave devolve o mesmo Edital, sem linha nova;
- **independência**: alterar o derivado não alcança a versão-base, que continua byte a byte igual.

**Critérios ajustados como pediu o encaminhamento.** A integridade foi contada só sobre as coleções
elegíveis. O que o `023` descarta de propósito não foi tratado como falha: status do Evento,
extração do sorteio, campos sem tela e identificação do Edital.

## O que a prova mostrou além da hipótese

1. **A pendência `draw_method_invalid` no destino é o comportamento certo.** A extração do sorteio
   não viaja (`116`, FR-3715), e a publicação a cobra de novo. A tela do modelo precisa dizer isso
   **antes** de aplicar.
2. **As pendências do destino são as da `028` e as de sempre:**
   - `schedule_event_in_past` e `schedule_event_year_mismatch`;
   - `profile_cuts_without_call_form` e `stage_result_unreachable`;
   - `description_missing` e `section_universal_empty`.

   A conferência lê essas pendências de graça. **A orientação antecipada não precisa de regra nova
   de validação.**
3. **Cada aplicação copia os bytes dos anexos.** É a decisão D-007 do `023`: o artefato congelado
   não pode ser compartilhado com um rascunho. Com anexos de 2 a 5 MB e um modelo muito usado, o
   armazenamento cresce linearmente. Hoje não é problema; fica registrado.
4. **A trilha não distingue modelo de reaproveitamento** se o comando for reusado como está:
   `REAPROVEITAR_EDITAL` com a versão no `reason`. A implementação precisa de evento próprio, com o
   modelo no `detalhe`.
5. **O banner de origem** (`interface/templates/interface/compor_base.html:81-111`) nomeia o Edital
   de origem. Na aplicação entre Unidades ele deve nomear **o modelo**. Número e ano do Edital-base
   são públicos, mas um link para a página de gestão dele responderia 404 a quem é de outra
   Unidade.

## Segurança e segregação (3.2 do encaminhamento)

**[V] A versão consolidada inteira já é servida sem autenticação.**
- `ConsolidatedVersionView` (`publicacoes/api/public_views.py:137`) responde
  `/api/v1/public/versoes/<id>`, com `AllowAny` e sem autenticação (`:28-30`), e devolve `content`
  (`public_serializers.py:95-101`).
- Os artefatos congelados também são públicos: `ArtefatoPublicoView` (`public_views.py:44-71`), em
  `/api/v1/public/anexos/<id>`. O artefato não congelado responde 404.
- **Conclusão:** nenhum dado da versão-base é exposto pelo modelo além do que a API pública já
  expõe. Isso vale inclusive para a regra de CPF coincidente, com o e-mail e as instruções.

**[V] O que não está na versão e, portanto, não viaja:** inscrições, avaliações, resultados,
recursos, convocações, comissão, agenda, autoridade, formalização e trilha. Os cenários 1 e 3
provaram isso.

**[R] O que a implementação precisa garantir, com teste negativo:**

- usar um modelo exige `edital:elaborar` **no escopo do destino**, e nada do escopo da base;
- o modelo expõe ao elaborador **só** a versão-base e o resumo dela. Nenhum identificador de
  rascunho, Processo ou recurso da Unidade de origem que leve a uma página de gestão;
- a página de gestão do Edital-base continua respondendo 404 a quem é de outra Unidade, com ou sem
  modelo;
- disponibilizar um modelo exige a permissão de curadoria, e a curadoria **não** concede leitura
  operacional de Unidade nenhuma;
- só versão de Edital `PUBLICADO` ou `ENCERRADO` vira modelo. Edital cancelado é ato desfeito,
  pelo mesmo critério da D-008 do `023`.

## Economia de esforço

**Medido** nos conteúdos dos cenários, que são fixtures de teste, e não editais reais:

| Base | Valores que chegam prontos | Itens de contexto a revisar | Valores a redigitar | Decisões de Classificação e barema que não se repetem |
|---|---|---|---|---|
| Sorteio com cotas | 199 | 6: vagas de 1 Perfil, fundamento de 1 Modalidade, 1 seção, 1 anexo, 2 Eventos | ≈ 8 | 30 |
| Barema com duas Etapas | 168 | 2: vagas de 1 Perfil, 1 Evento | ≈ 3 | 28 |

**Estimado, e não medido:**
- Com a regra do PC-BM-8 (≥ 60% menos campos editados que compor do zero), as fixtures ficam acima
  de 95%.
- Os editais reais do [estudo de esforço](estudo-esforco-de-cadastro-2026-09-21.md) vão de ~116 a
  ~730 campos. As vagas, as datas e as seções crescem com o número de Perfis, de modo que um edital
  com 20 Perfis terá proporcionalmente mais contexto a revisar do que estas fixtures. **Não há
  medição em edital real nesta prova**, porque nenhum Edital real publicado existe no banco de
  teste. A sessão cronometrada com a equipe (pendente desde a `183`, SC-2968) é o lugar dessa medida.

**O que os números não dizem, e o encaminhamento pediu para não esquecer:** as 30 decisões de
Classificação de uma base com sorteio pesam mais que o número delas. Por exemplo:

- forma da ordem, operação, normalização e arredondamento;
- janela recursal e o método do sorteio, com nove campos;
- o corte: alvo, excedente, empate, Etapa governada e continuação;
- dois critérios de desempate com parâmetros.

É a parte em que a auditoria da importação disse que *"o erro é mais caro"*. A importação não a
traz, e o modelo traz.

**Risco residual medido:** com a orientação antecipada, as datas e o sorteio são acusados pelo GPS.
Vagas, texto, fundamento e anexo só pela lista de revisão. **Nenhuma validação acusa vaga errada.**

## Conclusão

**Sem impedimento material, sem risco de segurança novo, sem ampliação de escopo.** A hipótese da
Alternativa D se confirma.

A implementação precisa de:

- um parâmetro de versão no comando do `023` (ou a extração de um núcleo que o `023` e o modelo
  chamam);
- um evento de trilha próprio;
- a lista de revisão no painel da origem;
- o banner que nomeia o modelo.

**Autorizado pelo encaminhamento, segue o SDD da `188`.**
