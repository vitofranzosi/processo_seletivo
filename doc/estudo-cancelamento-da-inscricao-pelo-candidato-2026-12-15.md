# Estudo e auditoria: cancelamento da inscrição pelo candidato durante o período de inscrições

**Data:** 2026-12-15 · **Conferido contra:** `main` em `27cc145c`

**Natureza:** análise e auditoria. O estudo não decide produto, não especifica e não autoriza
implementação. As decisões estão reunidas no §9 e cabem ao usuário.

**Pergunta:** o que acontece se o candidato puder cancelar a própria inscrição enviada enquanto o
período de inscrições está aberto? Por exemplo, quem se inscreveu no Perfil errado e quer refazer
a inscrição no Perfil certo. E como seria um fluxo seguro para isso, com confirmação explícita
antes de cancelar?

| Seção | Conteúdo |
|---|---|
| §0 | Resumo |
| §1 | Como é hoje (auditado) |
| §2 | Base normativa: Constituição, specs, decisões anteriores e Editais reais |
| §3 | Alternativas de modelagem e recomendação |
| §4 | Auditoria de impacto, consumidor a consumidor |
| §5 | Riscos e ameaças |
| §6 | Fluxo seguro proposto para o candidato |
| §7 | Regras de domínio propostas |
| §8 | Specs que precisam de emenda |
| §9 | Decisões do usuário |
| §10 | Incremento em fatias |
| §11 | Cenários de aceitação |

## 0. Resumo

1. **A Constituição permite o cancelamento, desde que seja um ato.** A Constituição diz:
   *"Cancelamento DEVE ser ato de domínio, nunca exclusão, preservando motivo, responsável, data e
   hora, ato correspondente […] e histórico"* (`constitution.md:292-293`). Quem proíbe são as specs:
   FR-027 e FR-054 da `009`, FR-075 da `010` e os Out of Scope da `010`, `012`, `148` e `181`. Mudar
   a regra é, portanto, uma emenda de spec, e não uma violação de princípio.
2. **O assunto já foi decidido e ficou parado.** O estudo de 17/11 sobre CPF coincidente registrou
   a decisão P-11 (*"Substituir a própria inscrição dentro do prazo — Sim, como incremento próprio"*)
   e o incremento I5. Nenhum dos dois virou spec. Enquanto isso não acontece, o único caminho de
   quem errou o Perfil é criar uma segunda conta, e é isso que alimenta os casos de CPF coincidente
   da `182`. **Cancelar dentro do prazo elimina a causa honesta de duplicidade.**
3. **Editais reais já preveem a troca.** O 14/2026, o 173 e o 89/2026 dizem que *"será considerada
   apenas a última inscrição"*. Os editais técnicos do Ifes (19/2026 e 46/2026) dizem *"cancelar e
   fazer nova inscrição"*. Hoje o GPS recusa a segunda inscrição nesses editais, o que contradiz o
   próprio texto deles (`doc/achado-edital-89-2026-bolsista-no-catalogo.md:95`).
4. **Recomendação: criar um terceiro estado, `CANCELADA`, registrado por um ato append-only.** A
   transição seria só `SUBMETIDA → CANCELADA`, aceita pelo gatilho em forma exata, no mesmo molde da
   reabertura da Avaliação (`avaliacoes/0004`). A unicidade por identidade, Edital e Perfil passaria
   a ser parcial (vale fora da cancelada), para permitir nova inscrição no mesmo Perfil. A
   alternativa de manter `SUBMETIDA` e anotar o cancelamento em outra tabela foi descartada: cerca
   de 40 consumidores contariam a inscrição cancelada como válida (§4).
5. **O momento do cancelamento resolve a maior parte do impacto.** Todo ato que fecha o universo de
   inscritos já é recusado enquanto o período está aberto: congelar a relação do sorteio, distribuir
   aos avaliadores e publicar a relação de inscrições, todos via `recusa_por_inscricoes_em_curso`.
   Se o cancelamento só valer com o período aberto, ele não alcança nenhum ato publicado ou
   congelado.
6. **Três pontos quebram e precisam de trabalho dedicado:**
   - O portal trata qualquer inscrição não `SUBMETIDA` como rascunho editável (`portal/views.py:2055`
     e outros pontos). A cancelada voltaria a ser editável.
   - Os painéis da gestão contam como rascunho tudo que não é `SUBMETIDA` (`interface/visao_geral.py:478`).
   - Um caso de CPF coincidente que perde uma das contas continua pendente e **bloqueia todos os
     atos do Edital** (`coincidencias/application/participacao.py:83`, `exigir_estavel`).
7. **O maior risco é de segurança, não de dados.** Quem invadir o e-mail do candidato poderia
   cancelar a inscrição dele perto do fim do prazo, e a perda seria irreversível. O portal não tem
   reautenticação (step-up) nem limite de idade de sessão. O fluxo proposto exige **código novo
   enviado por e-mail no momento do cancelamento**, duas confirmações explícitas e aviso posterior a
   todos os e-mails da conta (§6).

## 1. Como é hoje (auditado)

**Estados.** `Inscricao.Status` tem só `RASCUNHO` e `SUBMETIDA` (`inscricoes/models.py:24-26`; o
comentário diz *"Dois estados e nada mais (FR-027)"*). Não existe descarte de rascunho: o rascunho
abandonado permanece no banco.

**Por que a inscrição enviada não muda.** Há três camadas independentes:

| Camada | Onde | O que faz |
|---|---|---|
| Modelo | `Inscricao.save()`, `models.py:126-149` | `TypeError` se a linha já está `SUBMETIDA` |
| Banco | gatilho `inscricao_enviada_imutavel`, `inscricoes/migrations/0007` | `BEFORE UPDATE OR DELETE … WHEN (OLD.status='SUBMETIDA')`; vale também para `QuerySet.update()` e `psql` |
| Comando | `_rascunho_travado`, `inscricoes/application/rascunho.py:436-457` | recusa com `submission_is_final` |

Os documentos da inscrição enviada têm gatilho próprio (`documento_da_enviada_imutavel`, também na
`0007`). `ValorDeFato` e `ItemDaListaExigida` são append-only e constam de `TABELAS_APPEND_ONLY`.
Treze modelos de outros apps apontam para `Inscricao` com `PROTECT`, então nunca se apaga uma
inscrição fisicamente. O motivo das três camadas está no parecer A-03
(`doc/parecer-a03-imutabilidade-2026-11-01.md`): antes do gatilho, era possível *"devolver a
enviada a RASCUNHO"* por SQL.

**Restrições de banco.**

- `uq_inscricao_identidade_edital_perfil` vale em qualquer estado (FR-028 da `009`, FR-062 da
  `010`). Esta é a trava que impede refazer a inscrição no mesmo Perfil.
- `ck_inscricao_submetida_completa` exige que a `SUBMETIDA` tenha `submitted_at`, `versao_aceita`,
  `declaracoes_aceitas_em` e `protocolo`.
- `ck_inscricao_submetida_com_cpf`.
- `uq_inscricao_protocolo`.

**Teto.** `maxInscricoesPorCandidato` conta só as inscrições `SUBMETIDA` da mesma identidade no
Edital (`submissao.py:342-405`). Quando o teto é atingido, o envio recusa com
`registration_limit_reached`, e a página da seleção para de oferecer outra vaga (`portal/views.py:646-652`).
Com `coincidentCpfRule`, o teto deixa de ser conferido no envio.

**Protocolo.** O formato é `INS-<ano>-<8 caracteres aleatórios>`. O número é opaco e não é
sequencial (`inscricoes/domain/protocolo.py:8-28`). Cancelar não deixa buraco em nenhuma
numeração. A classificação não usa `submitted_at` em lugar nenhum, então cancelar e reenviar não
muda posição.

**Portal.**

- O candidato entra por código enviado ao e-mail: validade de 10 minutos, 5 tentativas, limites de
  pedidos por endereço e por origem (`identidade/application/desafio.py:38-53`).
- **Não há reautenticação, e o portal não tem limite de idade de sessão.** Só a gestão tem
  (`config/settings/base.py:259-279`).
- A titularidade responde 404 para quem não é titular (`inscricoes/domain/titularidade.py`).
- O portal já tem um precedente de confirmação em duas etapas: remover e-mail, em que o GET mostra
  a pergunta e o POST executa (`portal/views.py:1887-1937`, `conta_remover.html`).

**Auditoria.** `record_event` grava em `RegistroAuditoria`, que é append-only em três camadas. As
operações do candidato registradas hoje são CRIAR, ANEXAR, REMOVER, SUBMETER e CONFIRMAR_POR_EMAIL.

**Mensagens.** A confirmação do envio (`181`) sai depois do commit. Toda situação nova de e-mail
exige revisar a FR-084 da `010`, e o guardião `backend/tests/test_situacoes_de_mensagem.py` falha
se surgir um remetente fora da lista.

## 2. Base normativa

### 2.1 Constituição (`.specify/memory/constitution.md`)

| Linha | Princípio | Efeito sobre o cancelamento |
|---|---|---|
| 115 | "Cancelamento" é conceito distinto | Merece entidade e ciclo de vida próprios |
| 120-121 | Registro auditável não é excluído fisicamente | A inscrição cancelada permanece, com comprovante |
| 155-159 | Cancelamento exige autorização específica | Só a titular, por permissão nomeada, com verificação de escopo |
| 171-174 | Auditoria com ator, estados anterior e posterior e motivo | Evento `CANCELAR` na trilha |
| 186-189 | Estados e transições explícitos, sem flag booleana | Estado `CANCELADA`, e não `cancelada=True` |
| 271-272 | Inscrições em mais de um Perfil, *"salvo restrição expressa do Edital"* | O Edital pode limitar; trocar de Perfil precisa caber nesse limite |
| 292-293 | Cancelamento é ato, nunca exclusão | Ato append-only com motivo, ator e instante |
| 316-317 | Operação irreversível exige *"confirmação e consequências inequívocas"* | Confirmação obrigatória (§6) |

### 2.2 Specs que proíbem hoje

- `009`: FR-027 (*"NÃO DEVE retornar a rascunho"*), FR-054 (*"nem cancelar"*), `data-model.md:161`
  (*"não há cancelamento, não há terceiro estado"*) e Out of Scope (`spec.md:794`).
- `010`: FR-075, FR-062 (unicidade *"em qualquer estado"*) e Out of Scope (`spec.md:943`).
- `012`: D-006 (*"Não há desistência, cancelamento nem retirada em lugar nenhum do sistema"*). Diz
  também que a feature que criar a retirada responde pelo efeito sobre atribuições e avaliações.
- `148` (`spec.md:626`) e `181` (`spec.md:68`): cancelamento fora do escopo.
- `182`: UX-1044 proíbe chamar de "cancelada" a inscrição *substituída*. O cancelamento proposto
  aqui é outro conceito, um ato da titular, e os termos não podem se misturar (§7, C-12).

### 2.3 Decisões anteriores

O estudo `doc/estudo-identidade-do-candidato-e-cpf-coincidente-2026-11-17.md` registra:

- §0, item 7: *"a inscrição enviada não se corrige nem se substitui, e a única saída de quem errou é
  outra conta. Fechar essa porta é um incremento próprio (§15, I5)"*.
- §14, P-11: *"Substituir a própria inscrição dentro do prazo — Sim, como incremento próprio"*.
- §15, I5: *"Reenvio pela mesma conta, com a anterior sem efeito pela regra"*.
- §12, ameaça 5: aplicar "o último a enviar vence" **entre contas** dá a um terceiro uma alavanca
  para derrubar o titular. **Dentro da mesma conta, essa ameaça não existe.**

A `182` implementou só a substituição entre contas, decidida pela comissão. O I5 nunca ganhou spec.
Este estudo é a proposta concreta para ele. Há uma diferença: aqui o cancelamento é explícito, e não
uma "substituição implícita pelo reenvio" (§3 explica por quê).

### 2.4 Editais reais

| Edital | Cláusula | Situação no GPS hoje |
|---|---|---|
| 14/2026, item 7.8 | "somente 1 inscrição… em caso de duplicidade… será considerado apenas o último envio" | Teto 1; o GPS recusa a segunda |
| 173, item 5.7 | "será considerada apenas a última inscrição" | Sem teto |
| 89/2026, item 3.11 | "será considerada válida apenas a última inscrição" | O GPS recusa a segunda (achado registrado) |
| 58/2026, item 4.2 | "apenas um dos cursos" | Teto; trocar de curso é impossível |
| Ifes 19/2026 e 46/2026, item 3.4 | "cancelar e fazer nova inscrição… vale a última… dentro do prazo; depois, não se altera" | Exatamente o fluxo proposto |
| 28/2026, 77/2026 | Silentes; "desistência" só na matrícula | — |

Fora do Ifes, o Sisu vale a última confirmação, o IFSC só a última, o IFB bloqueia a segunda e o
Cebraspe cancela a excedente (estudo de 17/11, §3.2).

**Conclusão:** a prática institucional é *"dentro do prazo, pode refazer; depois, não"*. O GPS hoje
é mais rígido que os próprios editais que publica.

## 3. Alternativas de modelagem

| | Alternativa | A favor | Contra | Veredito |
|---|---|---|---|---|
| **A** | **Estado `CANCELADA` + ato append-only `CancelamentoDaInscricao`.** O gatilho aceita só a transição exata `SUBMETIDA→CANCELADA`, e a unicidade fica parcial | Quem filtra `status=SUBMETIDA` (incluindo a porta `aferir`) exclui a cancelada sem mudança; estado explícito (Constituição 186-189); permite refazer no mesmo Perfil | Exige migration de gatilho, CHECK e unicidade; precisa corrigir os pontos que leem "não `SUBMETIDA`" como rascunho | **Recomendada** |
| B | Manter `SUBMETIDA` e registrar o cancelamento em tabela à parte | Não mexe no gatilho da inscrição | Cerca de 40 consumidores contariam a cancelada (§4); a unicidade não pode ser parcial por dado de outra tabela; o mesmo Perfil fica bloqueado para sempre | Descartada |
| C | Substituição pelo reenvio (I5 literal): a nova inscrição deixa a anterior "sem efeito" | Um passo a menos para quem troca | Não cobre quem só quer desistir; no mesmo Perfil esbarra na unicidade do mesmo jeito; o efeito fica implícito e confunde com a "substituída" da `182`; depende de regra "vale a última" no Edital | Descartada como mecanismo; vira atalho de UX sobre A (§6.5) |
| D | Devolver a enviada a `RASCUNHO` | Reaproveita o rascunho e os documentos | Desfaz o ato que o comprovante prova; é exatamente o que o parecer A-03 fechou; o protocolo já está nas mãos do candidato | Descartada |

**Precedentes de A no próprio repositório:**

- **A reabertura da Avaliação concluída.** O gatilho exige a forma exata campo a campo
  (`avaliacoes/migrations/0004_imutabilidade_da_concluida.py:9`, `0005:10`).
- **A desistência na convocação.** É registro de desfecho, e não reescrita (`portal/desfecho.py:59`).

## 4. Auditoria de impacto

O levantamento cobriu 31 arquivos que filtram `Status.SUBMETIDA` e todos os leitores de `Inscricao`
fora do app. Com a alternativa A, cada consumidor cai em uma de quatro classes:

- **✓ sozinho:** filtra `=SUBMETIDA` e passa a excluir a cancelada sem mudança, como desejado.
- **✗ corrigir:** trata "não `SUBMETIDA`" como rascunho e erra com o terceiro estado.
- **◐ decidir:** a exclusão automática pode não ser o desejado.
- **— fora:** só roda depois do período, que é quando o cancelamento já não é possível.

### 4.1 A porta central

`coincidencias/application/participacao.py` (`aferir`, linhas 106-121) se descreve como *"porta
única para todo ato que publica ou concede vantagem"* e filtra `status=SUBMETIDA`. Passam por ela:

- a publicação de resultado;
- o sorteio (prévia e relação);
- a distribuição e a avaliação;
- a classificação;
- a consolidação, a ocorrência e a prontidão dos resultados;
- a interposição de recurso;
- a convocação e a ocupação.

**Todos ficam ✓ sozinhos com a alternativa A.** Com a alternativa B, todos exigiriam mudança.

### 4.2 Tabela de consumidores

| Consumidor | Quando roda | Classe | Impacto e ação |
|---|---|---|---|
| `portal/views.py:2055` (`inscricao`), `:3536` (`revisao`), `_perfil_da_vitrine:907`, `_convite_da_situacao:867`, `acompanhamento:2238`, `recorrer:2382`, `comprovante:3791,3820` | durante | **✗** | A cancelada cairia no fluxo de rascunho editável. Ramo próprio: tela "cancelada em…", sem edição |
| `inscricoes/models.py:147` (`save`), gatilhos da `0007` | sempre | **✗** | Testam só `SUBMETIDA`, então a cancelada ficaria mutável. Passam a cobrir `CANCELADA` |
| `uq_inscricao_identidade_edital_perfil`, `ck_inscricao_submetida_completa` | sempre | **✗** | Unicidade parcial (`WHERE status <> 'CANCELADA'`); o CHECK passa a aceitar `CANCELADA` com os mesmos campos obrigatórios |
| `interface/visao_geral.py:478` | durante | **✗** | **A cancelada seria contada como rascunho.** Terceira coluna |
| `inscricoes/application/consulta.py:132-142,230-233` (lista da gestão) | durante | **✗** | A cancelada não aparece em nenhuma seção. Nova seção "Canceladas pela candidata ou candidato" |
| `interface/supervisao.py:331` | durante | **✗** | Agrupa por status, e o estado novo some sem aviso |
| `interface/acoes.py:116`, `interface/andamento.py:2099` | durante | ✓ / ◐ | "Recebidas (N)" passa a excluir canceladas. Decidir se exibe "N recebidas · M canceladas" (§9, Q7) |
| `interface/relatorio_do_edital.py:548` e consolidado (PDF numerado) | durante | ◐ | Um relatório emitido antes do cancelamento diverge do emitido depois. Rotular o instante do recorte e contar as canceladas à parte |
| `identidade/application/credenciais.py:55` (`cpf_congelado`) | durante | ◐ | Se todas forem canceladas, o CPF descongelaria. Recomendado: **continua congelado**, porque o CPF consta de comprovante emitido (o motivo do FR-008). Incluir `CANCELADA` no filtro |
| `submissao.py:342-405` (teto), `portal/views.py:648` | durante | ✓ | A cancelada libera a vaga do teto. É o que viabiliza "trocar de curso" no 58/2026 |
| `coincidencias/application/casos.py:41` (abertura do caso) | durante | ✓ | O universo novo já exclui a cancelada |
| `coincidencias/participacao.aferir` → `exigir_estavel` | depois | **✗ grave** | Um caso com uma só identidade restante continua pendente e **bloqueia todos os atos do Edital**. Ver §5, R2 |
| `coincidencias/domain/efeitos.py` (decisão) | durante ou depois | ◐ | Se a inscrição "posterior" for cancelada, a anterior deveria voltar a ser efetiva. Decisões são append-only, então isso exige decisão sucessora (a assinatura do universo já invalida a anterior) |
| `coincidencias/avisos`, `evidencias`, `instrucao`, `selectors` | durante | ◐ | Solicitações de evidência e avisos já enviados não se desfazem. O caso dissolvido os encerra (C-9) |
| `verificacao/application/disponibilidade.py:168` | **pode ser durante** | ✓ | A janela do vídeo não depende do período, mas o filtro já recusa a cancelada. Vídeo já enviado permanece como registro |
| `resultados/prontidao.participacao_detalhada` → agendamento (167), aviso do passo (066) | depois, sem trava de período explícita | ✓ | Passa pela porta |
| `divulgacao/application/inscricoes.py:198` (`_enviadas`, relação da `148`) | depois (travado em `:403`) | ✓ / ◐ | Exclui a cancelada da relação pública. Decidir se a relação menciona canceladas (§9, Q6) |
| `divulgacao/definitivas_da_etapa.py:54` | depois | ✓ | — |
| `sorteios/relacao.py:97` (congelamento) | depois (travado) | — | Recusa com período aberto. Ver R3 sobre período reaberto |
| `sorteios/previa.py:45,512` | durante | ✓ | Só exibição |
| `avaliacoes/distribuicao.py:211,546` | depois (travado) | — | `_exigir_conjunto_fechado` |
| `avaliacoes/mesa.py:121`, `impedimento.py:40` | qualquer momento | ◐ | Leem sem filtrar estado. O impedimento declarado sobre inscrição cancelada vira inócuo, mas deve ser tratado como "sem objeto" |
| `publicacoes/application/retificacoes.py:419` | durante ou depois | ✓ | Conta afetadas; a cancelada não é afetada |
| classificação, ocupação, convocação, recursos, requerimentos | depois | — | Pela porta |
| `seed_demo.py:1239,1410`, `treinamento/retrato.py:43` | sintético | ◐ | Cenário novo; o retrato passa a ver a tabela do ato |
| `duvidas` (assistente) | — | ◐ | A FAQ deve responder "posso cancelar?" com a regra geral (decisão Q2, §9.1) |

### 4.3 O que o recorte "só durante o período" garante

Os atos que fecham o universo de inscritos já recusam com o período aberto:

- congelar a relação do sorteio (`sorteios/relacao.py:97`);
- distribuir aos avaliadores (`avaliacoes/distribuicao.py`);
- publicar a relação de inscrições (`divulgacao/application/inscricoes.py:403`).

Todos passam por `recusa_por_inscricoes_em_curso` (`avaliacoes/domain/conjunto.py:68`). **Com a
mesma condição, `recebe_inscricoes`, governando o cancelamento**, nenhum ato publicado ou congelado
é alcançado no caso normal. A exceção é o período reaberto por Retificação (R3).

## 5. Riscos e ameaças

| # | Risco | Gravidade | Mitigação |
|---|---|---|---|
| R1 | **Tomada de conta.** Quem controla o e-mail ou uma sessão esquecida aberta cancela a inscrição da vítima no último dia. A perda é irreversível depois do prazo | Alta | Código novo por e-mail com finalidade própria (`CANCELAR_INSCRICAO`), vinculado à inscrição e válido só para ela; duas confirmações; aviso a **todos** os e-mails da conta; comprovante de cancelamento. A sessão sozinha nunca basta (C-6) |
| R2 | **Caso de CPF órfão.** O caso continua existindo com uma só identidade e bloqueia, pela porta, todos os atos do Edital | Alta (trava o certame) | Caso com menos de duas identidades no universo vigente deriva estado novo, `DISSOLVIDO`, e não gera pendência. Emenda à FR-8416 da `182` (C-9) |
| R3 | **Período reaberto por Retificação depois de atos congelados.** Uma relação de sorteio já congelada ou uma atribuição já feita apontariam para inscrição cancelada | Média | Trava defensiva: recusar o cancelamento se a inscrição já constar de ato que fecha o universo (relação congelada, publicação da `148`, atribuição, avaliação) (C-4) |
| R4 | **Arrependimento.** Quem cancela por engano perde a inscrição; se o prazo acabou, não há volta | Média | Confirmação com consequências inequívocas, prazo exibido, e "fazer nova inscrição" oferecido logo depois. Desfazer **não** existe: o remédio é nova inscrição dentro do prazo (C-5) |
| R5 | **Corrida com o fim do prazo.** A tela abre às 23:58 e a confirmação chega às 00:01 | Baixa | O instante do servidor decide, revalidado dentro da transação. A tela mostra o fim do prazo no fuso institucional (FR-074a da `010`) |
| R6 | **Corrida com outra inscrição.** Cancelar a A enquanto envia a B no limite do teto | Baixa | O mesmo advisory lock do par identidade-Edital do envio (`_travar_o_par`) serializa as duas operações |
| R7 | **Ciclo de cancelar e reinscrever** para gerar ruído ou poluir números | Baixa | Cada ciclo exige código novo e documentos de novo. Limite opcional por Edital (§9, Q9) |
| R8 | **Comprovante do envio contradito.** O PDF/A do envio é congelado e continua dizendo "enviada" | Média | Não reescrever esse PDF (AGENTS.md: mexer ali muda o comprovante de quem já se inscreveu). Emitir **comprovante de cancelamento** próprio e marcar a tela da inscrição (C-11) |
| R9 | **LGPD.** Documentos de uma inscrição cancelada continuam armazenados | Média | Preservação, como na `182` (FR-8442): a eliminação segue a política institucional ainda aberta (PC-003 da `010`). Registrar como pendência, sem expurgo nesta feature. Motivo do cancelamento opcional e por lista fechada, sem texto livre (minimização) |
| R10 | **Edital publicado antes da feature.** Mudar a regra no meio do certame | Média | Proposta original: só para Edital que declare o direito. **Decisão Q2 (§9.1): vale para todos; risco aceito** |

## 6. Fluxo seguro proposto (portal)

### 6.1 Onde aparece

- Em **Minhas inscrições** e na conferência da inscrição enviada, aparece o link "Cancelar esta
  inscrição". Ele tem aparência secundária de perigo, nunca de ação principal.
- O link só aparece quando o cancelamento é admissível: período aberto,
  inscrição `SUBMETIDA` da titular, sem ato que feche o universo.
- Fora disso, a conferência diz por que não é possível ("O prazo para cancelar terminou em
  dd/mm/aaaa às hh:mm").

### 6.2 Passo 1: consequências (GET, sem efeito)

A tela "Cancelar a inscrição INS-2026-XXXXXXXX" mostra:

- **O que será cancelado:** seleção, Perfil, modalidade, protocolo e data e hora do envio.
- **O que acontece:**
  - a inscrição deixa de valer para esta seleção;
  - os documentos enviados ficam guardados como registro, mas **não** passam para uma nova
    inscrição;
  - **o cancelamento não pode ser desfeito**.
- **Para refazer:** "Você pode fazer uma nova inscrição, neste ou em outro Perfil, até dd/mm/aaaa às
  hh:mm. Depois desse horário, não será possível se inscrever de novo."
- **Motivo (opcional):** lista fechada com "Escolhi o Perfil errado", "Preciso corrigir dados",
  "Desisti de participar" e "Prefiro não informar".
- **Botões:** "Continuar para confirmar", que envia o código, e "Voltar sem cancelar", que é o
  botão principal visual.

### 6.3 Passo 2: código e confirmação final (POST com efeito)

1. "Continuar" envia um código para o e-mail da inscrição (`Inscricao.email`). O código tem
   finalidade `CANCELAR_INSCRICAO`, vale só para esta inscrição e expira em 10 minutos, com 5
   tentativas, como o desafio de entrada.
2. A tela de confirmação final pede:
   - o código recebido;
   - marcar a caixa *"Entendo que esta inscrição deixará de valer e que o cancelamento não pode
     ser desfeito"*;
   - clicar no botão de perigo **"Cancelar minha inscrição"**, com rótulo explícito e nunca só
     "Confirmar".
3. Sem o código correto, sem a caixa ou fora do prazo, nada acontece. A mensagem diz o motivo.

### 6.4 No servidor (uma transação)

1. CSRF (já global) e chave de idempotência `cancelamento-{id}-{revision}` (`shared/idempotency.reserve`).
2. Travas na mesma ordem do envio: Processo `FOR SHARE`, advisory lock do par, Edital `FOR SHARE`
   e inscrição `FOR UPDATE`.
3. Revalidação no instante do servidor:
   - titularidade (404 se não for a titular);
   - status `SUBMETIDA`;
   - `recebe_inscricoes` verdadeiro;
   - nenhum ato que feche o universo;
   - código válido e não consumido.
4. Gravação do ato `CancelamentoDaInscricao` (append-only), depois a transição `SUBMETIDA→CANCELADA`
   e o evento `CANCELAR` na trilha, com estado anterior e posterior.
5. Atualização do caso de CPF coincidente, se houver: recálculo do universo, com dissolução quando
   restar menos de duas identidades.
6. **Depois do commit:**
   - e-mail de aviso ao endereço da inscrição **e a todos os e-mails da conta**: "Sua inscrição X
     foi cancelada em … Se não foi você, procure a comissão em …";
   - geração do comprovante de cancelamento.

### 6.5 Depois

- A tela de resultado diz: "Inscrição cancelada em dd/mm/aaaa às hh:mm."
- Oferece o comprovante de cancelamento (PDF) e o botão **"Fazer nova inscrição"**, que leva às
  vagas da seleção com o prazo em destaque.
- O comprovante do envio continua disponível, marcado "cancelada".
- **Atalho de UX (alternativa C sobre A):** na página da seleção, quem tem inscrição enviada e tenta
  outro Perfil quando o teto não permite vê "Para se inscrever neste Perfil, cancele antes a
  inscrição INS-…". O link leva ao passo 1. Isso substitui a recusa seca de hoje e responde à
  cláusula "vale a última" dos editais 14, 173 e 89.

## 7. Regras de domínio propostas

As regras abaixo são candidatas à spec. Os rótulos `C-n` são deste estudo e não são identificadores
de spec.

- **C-1:** a inscrição ganha o estado `CANCELADA`, alcançável só a partir de `SUBMETIDA`, e
  terminal.
- **C-2 (retirada pela decisão Q2, §9.1):** o direito é norma do Edital. O campo novo (nome a definir, por exemplo
  `registrationCancellation`) é retificável, aparece no PDF como cláusula e é lido pela FAQ do
  assistente. Sem o campo, não há cancelamento.
- **C-3:** a janela é a de `recebe_inscricoes`: Edital publicado, período aberto e não cancelado.
- **C-4:** recusa se a inscrição já constar de ato que fecha o universo (relação de sorteio
  congelada, publicação de inscrições, atribuição ou avaliação).
- **C-5:** não existe desfazer. O remédio é nova inscrição dentro do prazo.
- **C-6:** só a titular cancela, e só com código de finalidade própria emitido para aquela inscrição.
  A sessão não basta.
- **C-7:** o ato `CancelamentoDaInscricao` é append-only e um por inscrição. Guarda a inscrição, a
  identidade, o instante, a versão vigente, o motivo por lista fechada e a referência ao desafio. O
  gatilho da inscrição só aceita a transição se o ato existir e se nenhum outro campo mudar.
- **C-8:** a cancelada não conta para o teto e libera o Perfil para nova inscrição. A unicidade passa
  a ser parcial.
- **C-9:** um caso de CPF coincidente com menos de duas identidades no universo vigente fica
  `DISSOLVIDO` e não gera pendência. A decisão anterior perde validade pela assinatura, como já
  acontece hoje.
- **C-10:** o CPF continua congelado se houver inscrição enviada ou cancelada.
- **C-11:** o comprovante do envio não é reescrito. O comprovante de cancelamento é documento próprio,
  em PDF/A, e entra no lote do job `pdfa` como décimo tipo.
- **C-12:** terminologia. "Cancelada" (ato da titular), "substituída por envio posterior" (`182`,
  decisão da comissão) e "sem efeito" (`182`) são três coisas distintas e não se misturam em tela nem
  em relatório.
- **C-13:** situação nova de mensagem: aviso de cancelamento. Exige emenda à FR-084 da `010` e ao
  guardião `test_situacoes_de_mensagem.py`.

## 8. Specs que precisam de emenda

| Spec | Requisito | Emenda |
|---|---|---|
| `009` | FR-027, FR-054, `data-model.md:161`, Out of Scope | Admitir o terceiro estado e o cancelamento pela titular dentro do prazo |
| `010` | FR-075, FR-062, FR-084, Out of Scope | Cancelamento no portal; unicidade fora da cancelada; nova situação de mensagem |
| `012` | D-006 | Registrar que o cancelamento só ocorre antes da distribuição, pela trava de período, e que não há efeito sobre atribuição |
| `015` | FR-063 a FR-066 (teto) | A cancelada não conta |
| `148`, `181` | Fora do escopo | Remover a frase "não existe no sistema" |
| `182` | FR-8416 (ciclo de vida), FR-8415 | Estado `DISSOLVIDO`; cancelamento também invalida a prévia |

Lembrete do AGENTS.md: `tests/test_citacoes_de_requisito.py` falha se uma citação `FR-`, `D-` ou
`UX-` não existir em nenhuma spec. As emendas precisam criar os identificadores antes de o código
citá-los.

## 9. Decisões do usuário

| # | Pergunta | Recomendação |
|---|---|---|
| Q1 | Permitir o cancelamento pela candidata ou candidato? (reabre o P-11/I5) | **Sim**, alternativa A |
| Q2 | O direito depende de declaração no Edital ou vale para todos os Editais novos? | **Declarado no Edital**, ligado por padrão no assistente de criação, e nunca retroativo sem Retificação |
| Q3 | Janela: só durante o período de inscrições? | **Sim.** Depois do fim, desistência é outro assunto (convocação) |
| Q4 | Exigir código novo por e-mail no momento do cancelamento? | **Sim** (R1) |
| Q5 | Pedir motivo? | **Opcional, por lista fechada**, sem texto livre |
| Q6 | A relação pública de inscrições (`148`) menciona canceladas? | **Não.** Elas aparecem só na gestão e no relatório de execução |
| Q7 | Os painéis da gestão mostram "N recebidas · M canceladas"? | **Sim.** A comissão precisa ver o movimento |
| Q8 | Emitir comprovante de cancelamento em PDF/A? | **Sim** (R8) |
| Q9 | Limite de cancelamentos por pessoa e Edital? | **Sem limite fixo** na primeira versão; medir |
| Q10 | A nova inscrição aproveita dados e documentos da cancelada? | **Dados pessoais sim**, porque já vêm da identidade. **Documentos não** na primeira versão: reaproveitar documento de inscrição cancelada exige regra de validade por versão, como o `documentos_reaproveitaveis` da `182` |
| Q11 | A comissão também pode cancelar? | **Fora deste incremento.** É ato institucional, com outra autorização e outra motivação |

### 9.1 Decisões registradas em 2026-12-15

O usuário decidiu as questões abaixo.

| # | Decisão | Efeito sobre o estudo |
|---|---|---|
| Q1 | **Permitir**, com a alternativa A | Reabre o P-11/I5 do estudo de 17/11 |
| Q2 | **Vale para todos os Editais**, sem campo normativo e inclusive para os já publicados com período aberto. Contrária à recomendação | **C-2 sai.** A F5 se reduz a FAQ do assistente e texto de ajuda, sem contrato, assistente de criação, importação ou cláusula no PDF. O **R10 fica aceito como risco residual**: um Edital publicado cujo texto proíba alterar a inscrição depois do envio passa a ter uma regra no sistema que o texto não diz. A comissão precisa conferir os Editais em curso quando a feature entrar em produção |
| Q3 | **Só durante o período de inscrições** | C-3 |
| Q4 | **Código novo por e-mail**, além das duas confirmações | C-6 e §6.3 |
| Q6, Q7 | **Canceladas só na gestão**: a relação pública não as menciona; os painéis mostram "N recebidas · M canceladas" | §4.2 |
| Q10 | **Documentos não são reaproveitados** na nova inscrição | §6.2 |

As demais seguem a recomendação do §9 até decisão em contrário:

- Q5: motivo opcional, por lista fechada.
- Q8: comprovante de cancelamento em PDF/A.
- Q9: sem limite de cancelamentos.
- Q11: a comissão não cancela neste incremento.

**Com isso, nenhuma decisão bloqueia a abertura da spec.**

## 10. Incremento em fatias

| Fatia | Conteúdo | Depende de |
|---|---|---|
| F1. Domínio e banco | Estado `CANCELADA`; ato append-only (entra em `TABELAS_APPEND_ONLY`, e o `M` do AGENTS.md sobe para 84); gatilho com a transição exata; CHECK; unicidade parcial; `save()`; `cpf_congelado`; comando `cancelar_inscricao` com as travas | Q1 |
| F2. Coincidências | Estado `DISSOLVIDO`; recálculo no cancelamento; prévia invalidada | F1 |
| F3. Portal | Telas do §6; finalidade `CANCELAR_INSCRICAO` no `DesafioDeAcesso`; aviso por e-mail; comprovante de cancelamento; ramos "cancelada" nos pontos ✗ do §4.2 | F1 |
| F4. Gestão | Lista com terceira seção; `visao_geral`, `supervisao`, `acoes`, `andamento`; relatório de execução e consolidado com recorte rotulado | F1 |
| F5. Ajuda | FAQ do assistente e textos de ajuda do portal. Pela decisão Q2 (§9.1), não há campo normativo, assistente de criação, importação nem cláusula no PDF | — |
| F6. Apoio | `seed_demo`, cenário de treinamento, nota das Novidades (seguir `doc/curadoria-das-novidades.md`) | F3 |

Os testes que precisam existir:

- o gatilho recusa qualquer outra mudança na cancelada e na enviada (PostgreSQL, transacional);
- concorrência entre o cancelamento e o envio de outro Perfil no limite do teto;
- corrida com o fim do prazo;
- idempotência do POST;
- titularidade com resposta 404;
- o caso de CPF dissolvido não bloqueia `exigir_estavel`.

## 11. Cenários de aceitação

1. **Perfil errado.** A candidata envia no Perfil A, cancela com código e confirmação, e envia no
   Perfil B dentro do prazo. A gestão vê A cancelada e B recebida. O sorteio e a relação consideram
   só B.
2. **Mesmo Perfil.** O candidato cancela e reenvia no mesmo Perfil. Recebe um protocolo novo, e o
   banco aceita porque a unicidade ignora a cancelada.
3. **Teto 1 ("apenas um curso").** Com A enviada, B aparece com o convite para cancelar A. Depois de
   cancelar A, B pode ser enviada.
4. **Sem código.** Uma sessão aberta sem acesso ao e-mail não consegue cancelar.
5. **Prazo.** A confirmação que chega um segundo depois do fim é recusada com a hora do fim, e a
   inscrição continua enviada.
6. **Duplo clique.** Dois POSTs geram um só ato e um só e-mail.
7. **Terceiro.** Outra conta que conheça o id da inscrição recebe 404, e nenhum ato é gravado.
8. **Aviso.** Todos os e-mails da conta recebem o aviso de cancelamento com o canal da comissão.
9. **CPF coincidente.** Das duas contas com o mesmo CPF, uma cancela. O caso fica `DISSOLVIDO` e os
   atos do Edital não ficam pendentes.
10. **Período reaberto.** Com a relação do sorteio já congelada, uma Retificação estende o período, e
    o cancelamento da inscrição que consta da relação é recusado com o motivo.
11. **Período encerrado.** O link não aparece, e um POST montado à mão é recusado. Pela decisão Q2,
    não existe "Edital sem o direito".
12. **Imutabilidade.** `UPDATE` em qualquer coluna da cancelada, ou de volta a `SUBMETIDA`, é recusado
    pelo gatilho.
13. **Comprovantes.** O PDF do envio continua idêntico ao emitido. O comprovante de cancelamento
    passa no veraPDF.

## Anexo: fontes principais

- Código:
  - `inscricoes/models.py`
  - `inscricoes/migrations/0007_imutabilidade_da_enviada.py`
  - `inscricoes/application/submissao.py`, `rascunho.py` e `consulta.py`
  - `inscricoes/domain/periodo.py` e `protocolo.py`
  - `coincidencias/application/participacao.py` e `casos.py`
  - `coincidencias/domain/estados.py` e `efeitos.py`
  - `avaliacoes/domain/conjunto.py`
  - `sorteios/application/relacao.py`
  - `divulgacao/application/inscricoes.py`
  - `portal/views.py`
  - `interface/visao_geral.py`
  - `identidade/application/credenciais.py`
  - `verificacao/application/disponibilidade.py`
- Documentos:
  - `.specify/memory/constitution.md`
  - specs `009`, `010`, `012`, `015`, `148`, `181` e `182`
  - `doc/parecer-a03-imutabilidade-2026-11-01.md`
  - `doc/estudo-identidade-do-candidato-e-cpf-coincidente-2026-11-17.md`
  - `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md`
  - `doc/achado-edital-89-2026-bolsista-no-catalogo.md`
- Editais: `backend/tests/importacao/arquivos/e14.json`, `e173.json`, `e28.json`, `e76.json` e
  `e77.json`.
