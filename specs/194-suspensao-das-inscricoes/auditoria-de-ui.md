# Auditoria de UI/UX — Suspensão e retomada das inscrições (T067)

*17/12/2026, no navegador do app, sobre o banco de demonstração `ps_194_demo` (`seed_demo`, Edital
01/2026 com inscrições abertas), servido pela worktree da implementação. A 1280 × 900 e a 375 × 812.
As identidades entraram pelo seletor da demonstração: `gustavo.gestor` (Gestor) e `ana.elaboradora`
(só Elaborador). A jornada automatizada equivalente é `tests/navegador/test_jornada_da_suspensao.py`,
que sobe um Chromium de verdade. Os incrementos A e B tiveram, cada um, a sua passada no navegador
(registrada no `tasks.md`); esta cobre o que o incremento C acrescentou e repassa o ciclo inteiro.*

## Passos

1. **Centro do Edital, 1280 px** (`gustavo.gestor`, Edital já suspenso pela nº 2). A linha das inscrições
   diz "Inscrições suspensas desde 17/12/2026 · 0 enviadas". O cartão "Interromper o Edital" abre com a
   frase "A suspensão das inscrições é reversível; encerrar e cancelar são atos de fim de ciclo,
   irreversíveis", e as três ações com as marcas "REVERSÍVEL" e "IRREVERSÍVEL" (UX-1400).
2. **Retomar, 375 px.** "O que a retomada faz" vem antes do primeiro campo, com o término que volta a
   valer ("06/01/2027, às 09:43") e "Nenhuma data muda pela retomada" (FR-9615, UX-1401); "Quem será
   avisado" diz que ninguém tem rascunho. `scrollWidth` igual a `clientWidth` (375). A prévia veio na
   mesma página, e o botão "Publicar a retomada" ficou abaixo de "Ver a prévia", na mesma coluna
   (UX-1405).
3. **Mudar o motivo depois da prévia.** O botão "Publicar a retomada" desabilitou e a frase "O motivo ou
   a autoridade mudaram depois da prévia…" apareceu (UX-1402). Pedida a prévia de novo, o botão voltou.
4. **Publicar a retomada.** De volta ao Centro, com "Inscrições retomadas. Retomada das inscrições nº 2
   publicada. Ver na página pública", e a linha "Inscrições abertas até 06/01/2027 às 09:43".
5. **Suspender, 1280 px, pelo cartão.** Um CPF válido no motivo: a lista dos problemas, com
   `role="alert"`, diz "parece haver um CPF (***.982.247-**)", com o CPF mascarado, e o botão de publicar
   fica desabilitado (FR-9684). Com um motivo válido, publicada a nº 3, e o Centro com "Inscrições
   suspensas. Suspensão das inscrições nº 3 publicada".
6. **Vitrine, 1280 px, sem sessão.** O Edital no grupo "Em andamento", com a marca "SUSPENSA" em texto.
   Pelo estilo computado, a marca é azul (`rgb(29, 79, 145)` sobre `rgb(232, 240, 251)`), e não o cinza
   de "Encerrada" (`rgb(85, 85, 85)`) nem o vermelho de "Cancelado" (UX-1403).
7. **Página pública, 375 px, sem sessão.** "Inscrições suspensas desde 17/12/2026. Veja o documento.",
   com o link para a nº 3; "Próximo, em 21/01/2027 (a confirmar)"; três "a confirmar" no total; "Edital e
   documentos" com os seis atos em ordem, o mais recente no topo. Sem rolagem horizontal. O PDF da nº 3,
   lido por `fetch`, respondeu 200, `application/pdf`, 68 kB.
8. **Orientação do comunicado** (`ana.elaboradora`, só Elaborador). "Um comunicado não interrompe as
   inscrições. Quem as suspende é o Gestor do Edital.", sem link, porque ela não alcança o ato (FR-9690).
   A variante com link, para quem acumula Gestor e Elaborador, está presa por
   `test_a_orientacao_do_comunicado_aponta_a_suspensao`: no seletor da demonstração, o Gestor não
   elabora comunicado.
9. **Console.** Nenhuma violação de CSP em nenhuma das páginas; o único erro foi um 404 de um endereço
   digitado errado por quem auditava.

## Achados

| # | Gravidade | Onde | Achado | Correção |
|---|---|---|---|---|
| 1 | Média | PDF público da suspensão e da retomada | O nome do arquivo ia com acento (`Suspensão-das-inscrições-3.pdf`), cru no `Content-Disposition`, que não é UTF-8: cada navegador o decifrava de um jeito. Os vizinhos usam ASCII (`Prorrogacao-da-validade-N.pdf`) | `Suspensao-das-inscricoes-N.pdf` e `Retomada-das-inscricoes-N.pdf`; preso em `test_suspensao_publica.py` |
| 2 | Baixa | campo do motivo com problema | A lista dos problemas tinha `role="alert"`, mas o campo não apontava para ela: o leitor de tela, voltando ao campo, não ouvia o porquê | `aria-invalid="true"` e `aria-describedby` com a lista; preso em `test_o_motivo_com_problema_fica_marcado_para_o_leitor_de_tela` |
| 3 | Baixa | término passado com as inscrições suspensas | A recusa dizia "publique antes uma Retificação", mas não dava o caminho (achado ao implementar a T058, antes desta passada) | link "Elaborar uma Retificação do período", só para quem elabora (FR-9612); preso em `test_com_o_termino_passado_a_tela_manda_retificar` |

Nenhum de gravidade alta.

## Melhorias da revisão antes do PR (17/12)

Feitas depois da auditoria, por decisão do usuário, e conferidas no mesmo banco de demonstração:

| # | Onde | O que mudou |
|---|---|---|
| 4 | Centro do Edital | Com a suspensão aberta, "Retomar as inscrições" saiu do cartão recolhido "Interromper o Edital" — cujo nome dizia o contrário — e ficou entre as ações do Edital e como link ao lado da linha "Inscrições suspensas desde…". O cartão ficou com encerrar e cancelar (FR-9656, revista) |
| 5 | PDF público da suspensão e da retomada | `inline`, como o Edital e as Retificações da mesma lista: "Veja o documento" abre, e não baixa |
| 6 | Cabeçalho da seleção, vitrine, rascunho fechado e inscrição enviada | A hora da suspensão: "desde 17/12/2026 às 10h38." — quem tentou enviar no dia sabe se chegou antes (FR-9650 e FR-9631, revistas) |
| 7 | Quem será avisado, na suspensão | O total primeiro ("1 pessoa receberá um e-mail: 1 com rascunho e 1 com inscrição enviada."), e "Quem tem os dois recebe um só" quando há sobreposição: a soma dos grupos contava duas vezes |
| 8 | Prévia em PDF | "Prévia em PDF (abre em nova aba)" |
| 9 | Documento da retomada | O instante da retomada passou para o começo da frase ("A partir de …, fica retomado…"): no fim, depois de "suspenso pela Suspensão nº N", ele se lia como a data da suspensão — achado nesta passada, com a suspensão nº 3 às 10h38 e a retomada às 11h22 |
| 10 | Documento e tela da retomada, e tela da suspensão, antes da abertura | Diziam "fica retomado o recebimento" e "o recebimento para/volta assim que você publicar" sobre um período que não abriu: a candidata seria recusada até o início publicado. Agora dizem que o período ainda não abriu e quando o recebimento começa (achado na revisão de código dos commits de UI) |
| 11 | Lista "Edital e documentos" | A suspensão e a retomada abrem, como o Edital e as Retificações; antes baixavam pela lista e abriam pelo cabeçalho |
| 12 | Ações do Edital | "Retomar as inscrições" sem a marca "reversível", que só contrasta no cartão "Interromper o Edital" |

## O que continua bom

- A página única, com o alcance antes do primeiro campo e o retorno no Centro, nas duas larguras.
- A marca "Suspensa" sempre em palavra, com cor própria.
- A página pública não diz "abertas" nem conta dias com o recebimento parado, e põe o resto do
  Cronograma "a confirmar" sem esconder a data publicada.
- A suspensão e a retomada pareadas pelo número, em "Edital e documentos".

## O que não foi verificado

- **O cronômetro da SC-3405** com uma pessoa que nunca suspendeu inscrições: o percurso foi feito por
  automação e por quem implementou, e não mede o tempo de quem aprende. Fica para a validação humana.
- **A área da candidata no navegador.** O código de acesso sai por e-mail, e o painel derruba a sessão
  do portal quando se navega por endereço; o rascunho guardado, a lista e a inscrição enviada estão
  presos em `tests/portal/test_suspensao_candidato.py`.
- **O término passado e a Retificação citada no banco de demonstração.** Montá-los pede uma Retificação
  publicada; estão presos em `tests/integration/suspensao/test_casos_longos.py` e na tela por
  `test_com_o_termino_passado_a_tela_manda_retificar`.
- **Leitor de tela real.** A estrutura (rótulos, `role=alert`, `aria-invalid`) foi conferida pelo DOM, e
  não com NVDA ou VoiceOver.
- **O veraPDF** sobre os dois documentos: só no job `pdfa` do CI, que não roda nesta máquina sem
  Docker; localmente, a conferência estrutural de `test_conformidade_pdfa.py` e os treze exemplares
  gravados pelo lote.
