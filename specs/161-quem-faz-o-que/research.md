# Research: Quem faz o quê

As decisões de produto estão na spec (D-001 a D-010 e as *Clarifications*). Aqui ficam as decisões
técnicas do plano, de 21/12/2026, sobre a `main` em `2ba04624`.

## R-001 — O resolvedor é uma leitura por Edital, fora do Centro

**Decision**: `interface/responsaveis.py`, com `ler(edital) -> Bases` e
`Bases.quem_pratica(responsavel, *, etapa_id=None, perfil_id=None) -> list[Quem]`. `responsavel` é o
papel que a derivação dá à providência (`andamento.CONDUZ`, `AVALIA`, `CONFERE`, `PUBLICA`, `JULGA`,
`RETIFICA`, `ACESSOS`, `SETOR`). Para um papel que não nomeia base (a Retificação em curso,
`RETIFICACAO`), a resposta é `None`: o bloco não diz "quem pode", e não diz "sem ninguém".

**Rationale**: a MA-2 vai perguntar, entre Editais, quem tem cada base, sem montar o Centro de cada
um. Com o papel da derivação como chave, o resolvedor serve a qualquer tela que leia providências, e
não conhece natureza nenhuma: a natureza nova que a derivação emitir com um papel conhecido já sai com
nomes (R-2 da revisão de 21/12).

**Alternatives considered**: (a) um método do `Centro` — prenderia a MA-2 à composição de cada Edital;
(b) uma leitura entre Editais já agora (`ler_varios`) — é a forma que a MA-2 vai precisar, mas
escrevê-la sem a tela que a usa seria adivinhar o recorte; as consultas são por `edital`, e virar
`edital__in` é a mudança da MA-2.

## R-002 — A composição é pura e parte do Centro composto

**Decision**: `quem_faz_o_que.compor(centro, bases, *, etapas, ator, alcance, url_das_alocacoes,
url_da_designacao)` recebe o `Centro` que `centro.compor` já montou. As linhas de cada frente são
`fase.providencias`, na ordem e com o título do Centro; a frente é a `Macrofase`, com o nome, a palavra
e o sinal do mapa.

**Rationale**: a FR-6905 exige que as linhas sejam as do Centro, sem rodar a derivação de novo, e o
SC-2290 mede 100% nos dois sentidos. Ler `fase.providencias` torna isso verdade por construção.

**Alternatives considered**: reagrupar `andamento.providencias` — seria a segunda classificação que a
D-003 recusa.

## R-003 — As bases, pelos predicados das telas

**Decision**:

| Base | Lida de | Conta se |
|---|---|---|
| presidência | `MembroComissao` do Processo | `ativo` e `funcao=PRESIDENTE` (o `_presidentes_ativos` da derivação) |
| alocação à Etapa | `AlocacaoEtapa` do Edital | `ativo`, membro ativo (`carga_por_avaliador`) |
| alocação à conferência | `AlocacaoAConferencia` do Edital | `ativo`, membro ativo; `perfil_id` nulo cobre todos (`base_da_conferencia`) |
| designação para a formalização | `designacoes_vigentes(edital=…)` | sem revogação, e a pessoa com o papel Formalização vigente na unidade (`pode_acessar`, FR-3667 da `117`) |
| papel na unidade | `acessos.vigentes()` no escopo do Processo | papel cujo catálogo concede a permissão que a tela exige (`resultado:publicar`, `recurso:julgar`, `acesso:gerir`, `retificacao:elaborar`), e a pessoa ativa |

**A pessoa suspensa**, nos papéis da unidade e na designação, não conta: suspensa, ela não tem ator
(FR-3139 da `107`), e o vínculo é lido com a pessoa ativa. **Na comissão** (presidência, alocações),
o resolvedor lê como a derivação lê hoje — vínculo ativo, sem olhar a suspensão. Revisto no code
review do #660: tirar o presidente suspenso só no resolvedor fazia o bloco dizer "Comissão sem
presidência" ao lado de um "O que fazer agora" que tratava a condução como da presidência. Que
nenhuma das duas leituras considere a suspensão é achado anterior à `161`, registrado à parte
(`doc/achado-comissao-suspensa-e-deriva-do-orcamento.md`, A-1); corrigi-lo é mudar as duas juntas.
A spec registra a decisão do usuário na D-011 e emendou a FR-6916 e a FR-6914.

**Rationale**: a FR-6916 manda ler os predicados de onde as telas os leem. O papel na unidade é lido
**pela permissão**, pelo catálogo (`acessos.catalogo()`), e não por uma lista de nomes de papel: um
papel novo que conceda `resultado:publicar` entra sozinho.

**Alternatives considered**: chamar o predicado de cada tela por pessoa — é o que as telas fazem para
um ator, e por linha custaria uma consulta por pessoa (FR-6923).

## R-004 — As Etapas da versão vigente, pela derivação

**Decision**: `Andamento.etapas`, uma lista de `EtapaDoEdital(id, nome, participantes)`, montada pelo
`_Leitor` a partir do que `_etapas_no_edital` já leu. `participantes` é o conjunto de inscrições que o
panorama da Etapa devolveu, ou `None` quando o panorama não foi lido (Etapa sem efeito no GPS,
inscrições em curso, participação recusada pelos casos de CPF). A Etapa governada vai para a frente
Vagas pela regra do Centro (`centro.etapas_governadas`).

**Rationale**: a FR-6913 pede cada Etapa da versão vigente, ainda sem trabalho, e a contagem da Mesa
precisa das participantes. A derivação já as leu; reler o conteúdo publicado custaria duas consultas,
e reler o panorama, várias por Etapa.

**Alternatives considered**: ler as Etapas do conteúdo no resolvedor — duplicaria `effective_version`.

## R-005 — "N pendentes": a conta da Mesa, numa agregação

**Decision**: `pendentes_por_membro_nas_etapas(*, edital, participantes_por_etapa)` em
`avaliacoes/application/selectors.py`, ao lado de `pendentes_por_membro`: Atribuição ativa de inscrição
que participa, menos a concluída, agrupada por (Etapa, membro), **numa consulta** com uma condição por
Etapa. A Etapa sem `participantes` lidos não leva número: o bloco diz os alocados sem "pendentes".

**Rationale**: é a conta que a FR-7328 da `171` declarou ser a da Mesa, e é a que a decisão de contagem
pela Mesa da `160` pede. Uma condição por Etapa mantém uma consulta só, como `carga_nas_etapas`.

**Alternatives considered**: `pendentes_por_membro` por Etapa — uma consulta por Etapa (FR-6923).

## R-006 — O custo e quem paga

**Decision**: o Centro monta o bloco só quando `centro.ve_a_matriz` (que é `alcance.consulta`: quem
conduz ou tem `auditoria:consultar`, FR-6901). As consultas acrescentadas são sete, fixas: membros da
comissão; alocações à Etapa; alocações à conferência; designações vigentes; vínculos vigentes da
unidade com os papéis que interessam; as pessoas institucionais citadas (nome e suspensão); as
pendências da Mesa — as duas últimas só quando há o que pedir (membro institucional; alocado em Etapa
com panorama). Quem designa (`_onde_designar`) só é lido quando a derivação cobra a designação. O
teste do orçamento conta com 1 e com 10 alocados, e com 1 e com 5 designações.

**Medido em 21/12/2026**: 5 consultas a mais no certame S1 e 6 no P1. A `main` media 55 e 67 no
orçamento do detalhe (`tests/performance/test_andamento_em_escala.py`), o sorteio já no teto de 55;
os tetos sobem para 72 e 88, a medição com a folga de ~20% que o arquivo usa. A `main` já tinha subido
de 44 e 56 (depois da `160`) para 55 e 67 sem origem investigada: o comentário do teste o diz, e a
deriva está registrada à parte (A-2 do mesmo achado). Depois do code review do #660 o custo do bloco
foi medido de novo: as mesmas 5 e 6, e o destino de quem designa passou a vir da providência de
designar, sem consulta.

**Rationale**: FR-6923, FR-6924, SC-2294.

## R-007 — A base em texto, sem flexão de gênero

**Decision**: as bases saem como substantivo: "presidência", "alocação à Etapa", "alocação à
conferência", "designação para a formalização", "papel Publicador na unidade". A FR-6908 dava os
exemplos no masculino ("alocado à Etapa"); o bloco não sabe o gênero de quem nomeia, e a forma
substantiva é a que "Minhas atividades" já usa ("pela alocação").

## R-008 — Onde a conferência e a designação aparecem sem trabalho

**Decision**: a base da conferência aparece na frente Convocação quando há alocação à conferência, ou
quando a frente tem a providência de conferir; a designação aparece na frente Conclusão quando há
designação vigente, ou quando há pessoa apta (o bloco "Disponibilizar ao setor" da `153`). Fora disso,
a frente não fala da base.

**Rationale**: o Edital que não pede documento na convocação não tem conferência; dizer "ninguém
alocado à conferência" ali seria inventar trabalho (o espírito da D-006).

## R-009 — "Sem ninguém": o que conta, uma vez

**Decision**: contam, cada um uma vez: a comissão sem presidência (FR-6912; Q-161-1); cada Etapa sem
alocação (FR-6913); a passagem com a providência de designar e nenhuma designação (FR-6915); e cada
linha *Pendente* ou *Obsoleto* cuja base não tem ninguém — exceto a de condução, que a presidência
já contou no alto, a de conferir, que a presidência cobre (D-008), e a de avaliar, que a Etapa já
contou. A linha da condução sem presidência continua dizendo "sem ninguém", e não conta de novo.

**Nos cenários, os papéis da unidade dizem "sem ninguém"**: o seletor declara o papel na sessão, e
nenhum vínculo é gravado (FR-6907). A publicação das inscrições, o resultado e o recurso contam, então,
em todo Edital da demonstração. É o que a spec decidiu, e a frase diz o que foi lido ("nenhum vínculo
de Publicador registrado na unidade"). A Etapa sem efeito no GPS sem alocação também conta: a FR-6913
manda contar "tenha ou não inscrição a avaliar agora". Com o Processo encerrado ou cancelado, nada da
comissão conta, e o bloco o diz uma vez; a formalização e os papéis da unidade continuam contando.

## R-010 — O link para criar a base

**Decision**: a Etapa sem alocação e a conferência levam a `interface:alocacoes` do Processo, só para
quem conduz (`alcance.conduz`, a porta da tela) — a linha de conferir sem ninguém e a base da
conferência sem alocado também; a designação leva ao destino da providência de designar, que a
derivação já resolveu com `_onde_designar` e só preenche para quem designa. A tela verifica (FR-6909,
FR-6922).
