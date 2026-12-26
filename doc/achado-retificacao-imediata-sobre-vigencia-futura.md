# Achado — Com uma Retificação de vigência futura publicada, a tela não compõe Retificação imediata do mesmo campo

*Registrado em 16/12/2026, sobre a `main` em `572f3538`, durante a
[auditoria de suspensão, retomada e cancelamento](auditoria-suspensao-retomada-e-cancelamento-2026-12-16.md)
(`SUS-11`). **Reproduzido pela interface.** Nada foi corrigido. Os caminhos são relativos a
`backend/processo_seletivo/`.*

> **Situação em 26/12/2026** ([`225`](../specs/225-forca-tarefa-de-pendencias/spec.md), FR-12731): vale a
> opção **(b)** da decisão pendente. A base continua a ser a última versão publicada, e a tela passou a
> dizer isso antes de compor, com a data. A vigência **declarada** antes dela é recusada já ao criar; a não
> declarada continua a ser aceita, porque publicada depois daquela data ela vale, e a recusa da publicação
> diz a causa. O [I] do fim de *O que não se afirma* foi conferido por teste: quando as duas mudam campos
> diferentes, a imediata se publica. A escolha da base continua sendo do usuário.

> **Registro, e não escopo.** Governança é do usuário (`CLAUDE.md`). A auditoria da frente B não corrige
> isto. Ela só registra o efeito sobre a suspensão.

## O que acontece

1. Um Edital tem uma Retificação **publicada com vigência futura**, por exemplo uma prorrogação das
   inscrições que só passa a valer daqui a 15 dias.
2. Antes dessa data, a instituição precisa de uma Retificação **imediata** do mesmo campo. O caso típico é
   antecipar o término das inscrições.
3. A tela "Retificar" monta o formulário sobre a versão consolidada de `valid_from` mais recente, e não
   sobre a que está em vigor agora (`interface/views.py:5007-5012`, `_versao_vigente`, ordenada por
   `-valid_from`). O formulário mostra como **"vigente hoje"** o valor que só vai vigorar no futuro.
4. A Retificação é criada, submetida e homologada normalmente.
5. Na publicação, as precondições são conferidas contra o conteúdo **em vigor na vigência declarada**
   (`publicacoes/application/retificacoes.py:1492`, `_reject_stale_changes(_content_in_force(...))`). O
   valor "anterior" que a tela gravou não é o em vigor, e a publicação é recusada com 409:

   > O conteúdo anterior informado não corresponde ao vigente em: /schedule/id=…/endAt. Refaça a
   > Retificação sobre a versão consolidada atual.

   O texto está em `publicacoes/application/retificacoes.py:125-128`.

Refazer não adianta. A tela volta a partir da mesma versão futura, e nenhum caminho da interface compõe
sobre a versão em vigor.

## Reprodução (pela interface)

Banco `ps_suspensao_1216` (`seed_demo`), Edital 01/2026. O próprio `seed_demo` publica a "Retificação b",
com vigência em 31/12/2026, que leva o término das inscrições de 05/01/2027 para 15/01/2027. Os valores
foram conferidos no banco.

| Passo | Quem | Resultado |
|---|---|---|
| Retificar: término das inscrições → 16/12/2026 14:00 | `ana.elaboradora` | A prévia diz "Vigente hoje: 15/01/2027 13:59". A página pública diz 05/01/2027 |
| Submeter, homologar | `ana.elaboradora`, `bruno.homologador` | Aceitos |
| Publicar, sem vigência declarada | `carla.publicadora` | **409**, com a mensagem acima. Captura: [`05-retificacao-imediata-recusada-sobre-vigencia-futura.jpg`](auditoria-suspensao-2026-12-16/05-retificacao-imediata-recusada-sobre-vigencia-futura.jpg) |

A Retificação ficou homologada e presa. Depois, o cancelamento do Edital avisou que ela "não poderá ser
publicada" (captura `12-…`).

## Por que importa

- **Para a suspensão (frente B):** a única forma de interromper o recebimento de modo reversível que o GPS
  oferece hoje é antecipar o término por Retificação, e ela fica **indisponível** justamente depois de uma
  prorrogação publicada com antecedência. É o caso comum: prorroga-se antes do fim. Ver `SUS-11` e a
  resposta à pergunta 10 da auditoria.
- **Em geral:** qualquer correção imediata de um campo que uma Retificação futura também altera fica sem
  caminho pela interface. Isso se soma ao
  [achado do documento ligado](achado-documento-ligado-nao-contem-a-versao-vigente.md), cujo cenário 1
  ("vigência futura seguida de correção imediata") foi montado por ajudante de teste, com base na versão
  original, e não pela tela.

## O que não se afirma

- **Não se afirma que a recusa esteja errada.** A recusa protege a precondição: a Retificação foi composta
  sobre um valor que não é o que ela vai substituir. O ponto é a tela mostrar como vigente o que ainda não
  vigora, e não oferecer composição sobre o que está em vigor.
- **Não foi verificado** o que a tela faz quando as duas Retificações alteram campos diferentes. Pela
  leitura de `_reject_stale_changes`, que só confere os caminhos alterados, a publicação passaria [I].

## Decisão pendente

Qual é a versão-base certa para compor uma Retificação quando existe outra de vigência futura? As opções
são:

- **(a)** a em vigor, com a futura reaplicada depois, como a materialização já faz;
- **(b)** a futura, como hoje, recusando a vigência imediata e dizendo por quê **antes** do ciclo de três
  pessoas;
- **(c)** deixar quem compõe escolher.

A decisão é de governança e não cabe nesta auditoria.
