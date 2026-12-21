# Data Model: Quem faz o quê

**Nenhuma tabela, nenhuma migration, nenhuma coluna.** Tudo aqui é estrutura de leitura, montada a
cada requisição e descartada com ela.

## O que se lê (as bases)

As tabelas e os predicados estão no [research](research.md), R-003: `MembroComissao`, `AlocacaoEtapa`,
`AlocacaoAConferencia`, `DesignacaoParaFormalizacao` (com `RevogacaoDaDesignacao`), `Vinculo` (com
`RevogacaoDeVinculo`) e a pessoa (`auth_user.is_active`, que a suspensão da `107` desliga). A contagem
da Mesa lê `Atribuicao` e `Avaliacao` (R-005).

## O resolvedor (`interface/responsaveis.py`)

- **`Pessoa`** — `subject` (o `identity_subject` ou o `username`) e `nome` legível (o rótulo do membro,
  o nome da pessoa institucional, ou o `subject` da demonstração). Nunca `pessoa-<uuid>` na tela
  (UX-724).
- **`Quem`** — uma `Pessoa` e as `bases` dela para um papel, em texto (R-007), juntas quando são várias
  ("presidência; alocação à conferência").
- **`Bases`** — o que `ler(edital)` devolve: `presidentes`, `alocados` (por Etapa), `conferencia`
  (pessoa e Perfil), `designacoes` (pessoa e Perfis), `por_papel` (as pessoas de cada papel da
  unidade). `quem_pratica(responsavel, etapa_id=, perfil_id=)` devolve `[Quem]`, vazio quando a base
  não tem ninguém, ou `None` quando o papel não nomeia base.

## O dado novo da derivação (`interface/andamento.py`)

- **`EtapaDoEdital`** — `id`, `nome` e `participantes` (`frozenset` de ids, ou `None` quando o panorama
  não foi lido). `Andamento.etapas` lista as Etapas da versão vigente, na ordem do conteúdo (R-004).

## A composição (`interface/quem_faz_o_que.py`)

- **`Bloco`** — `presidencia` (`[Quem]`), `processo_ativo`, `frentes` (`[Frente]`), `sem_frente` (os
  nomes das fases sem trabalho e sem base, numa linha só, FR-6904), `nota_do_gestor`; e, derivados,
  `frentes_com_trabalho` e `sem_ninguem` (as contagens do título, UX-720).
- **`Frente`** — a `Macrofase` do Centro, as `linhas` e as bases designadas da fase: `etapas`
  (`[EtapaNaFrente]`), `conferencia` e `designacoes` (cada uma `[Quem]` com Perfis), com o "sem
  ninguém" de cada uma quando conta (R-009).
- **`Linha`** — o `ItemDeProvidencia` do Centro, `quem` (`[Quem]` ou `None`), `falta` (a frase da base
  que falta, FR-6909) e `url_da_base` (R-010).
- **`EtapaNaFrente`** — o nome, os alocados com as pendentes de cada um (`None` sem contagem), e se
  está sem ninguém.

Nenhuma delas tem estado nem transição: a próxima requisição as monta de novo.
