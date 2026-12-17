# Contratos: as telas e as frases

Telas sobre o design system migrado (`172`, `175`), no padrão das telas de conferir da gestão e do
comunicado da `192` (uma página só para escrever, conferir e publicar). Estilo e script em arquivo, nunca
no template (CSP).

## 1. Centro do Edital: o cartão "Interromper o Edital"

Hoje: `<summary>Encerrar ou cancelar o Edital` (`interface/templates/interface/centro_do_edital.html:383-392`),
itens de `interface/acoes.py:287` (`TERMINAIS`).

```text
▸ Interromper o Edital
  Suspender as inscrições          reversível
    Para o recebimento agora; os rascunhos ficam guardados e nenhuma data muda.
  Encerrar o Edital                irreversível
  Cancelar o Edital                irreversível
```

- Com suspensão aberta, **"Retomar as inscrições" sai do cartão** (FR-9656, revista em 17/12): fica
  entre as ações do Edital e como link ao lado da linha "Inscrições suspensas desde…" do Centro, e o
  cartão fica com encerrar e cancelar. O link ao lado da linha só aparece quando retomar é possível; com
  o término passado, a ação na lista diz o porquê, desabilitada.
- Só o Gestor vê o cartão (como hoje). Com a chave desligada, as linhas de suspender e retomar não
  aparecem; as outras ficam (FR-9692).
- Sem período a suspender (FR-9673), a linha aparece **sem** link, com o motivo em texto: "Não há
  inscrições a suspender: o período terminou em dd/mm/aaaa." Não há botão morto.

## 2. Suspender as inscrições

Rota `…/inscricoes/suspender`. Uma página, três blocos.

```text
Suspender as inscrições — Edital nº 28/2026

O que a suspensão faz
  • O recebimento de inscrições para assim que você publicar.
  • Os rascunhos ficam guardados, só para leitura. As inscrições enviadas continuam enviadas,
    e as titulares podem cancelá-las.
  • Nenhuma data do Cronograma muda. As inscrições voltam pela retomada.

Quem será avisado
  12 pessoas com rascunho e 85 com inscrição enviada receberão um e-mail.
  [com a chave de avisos desligada: "Neste ambiente, nenhum aviso será enviado."]

Motivo *                       (aparece no documento público; não escreva nome nem CPF de ninguém)
  [ textarea, 10 a 1.000 caracteres                                                 ]
Autoridade responsável *       [ include _escolha_da_autoridade.html ]

[ Ver a prévia ]

── depois da prévia ──
  Prévia: Suspensão das inscrições nº 1 — Edital nº 28/2026   [ Abrir o PDF (PRÉVIA) ]
  Ao publicar:
    • as inscrições param em dd/mm/aaaa, às hh:mm (o instante da publicação);
    • o documento fica em "Edital e documentos", e não pode ser apagado;
    • os avisos saem para 97 pessoas.
  [ Publicar a suspensão ]
```

- Motivo mudado depois da prévia desabilita "Publicar a suspensão" até nova prévia (UX-1402).
- Os avisos de motivo (tamanho, CPF) ficam em lista ligada ao campo, com o foco movido para ela.
- Depois de publicar: volta ao Centro com "Inscrições suspensas. Suspensão nº 1 publicada." e o link para
  a página pública.

## 3. Retomar as inscrições

Rota `…/inscricoes/retomar`. Igual à 2, com:

```text
O que a retomada faz
  • O recebimento volta assim que você publicar, até o término publicado: dd/mm/aaaa, às hh:mm.
  • Nenhuma data muda pela retomada. [se houver: "O término vale pela Retificação nº 2, de dd/mm/aaaa,
    que o documento cita."]

Quem será avisado
  12 pessoas com rascunho receberão um e-mail.
```

- Com o término passado (FR-9612), a página não oferece o formulário: mostra a frase da recusa e, para
  quem alcança a Retificação, o link "Elaborar uma Retificação do período".

## 4. Página pública da seleção

| Situação | Cabeçalho e cartão da vitrine | Marca | "Faltam N dias" |
|---|---|---|---|
| Suspensa | "Inscrições suspensas desde dd/mm/aaaa às hhhmm. Veja o documento." (link para a suspensão nº N) | Suspensa | não |
| Suspensa antes da abertura | "Inscrições suspensas antes da abertura, prevista para dd/mm/aaaa. Veja o documento." | Suspensa | não |
| Término passou com a suspensão aberta (`QE-2`) | "Inscrições suspensas em dd/mm/aaaa e encerradas no término publicado, dd/mm/aaaa, sem retomada." | Encerrada | não |
| Retomada | a frase de hoje ("Inscrições abertas até …") | a de hoje | sim, se aberto |
| Edital cancelado durante a suspensão | a frase do cancelado (o desfecho vence, FR-9676) | Cancelado | não |

**Cronograma** (FR-9651): o Evento do período leva a marca "Suspenso desde dd/mm/aaaa"; os Eventos
posteriores ao período levam "a confirmar" ao lado da data publicada. Nenhum "Acontecendo agora" no
período. A frase do Edital cancelado não aparece.

**Edital e documentos** (FR-9640): "Suspensão das inscrições nº 1 — dd/mm/aaaa" e "Retomada das
inscrições nº 1 — dd/mm/aaaa", entre os demais atos, mais recente primeiro, cada um com o PDF.

## 5. Área do candidato

| Onde | Frase |
|---|---|
| Rascunho, suspensas | "As inscrições estão suspensas desde dd/mm/aaaa às hhhmm. Seu rascunho fica guardado; se as inscrições forem retomadas, você poderá continuar." (FR-9631) |
| Rascunho, Edital cancelado | "O Edital foi cancelado em dd/mm/aaaa. Esta inscrição não foi enviada." (FR-9632) |
| Rascunho, período encerrado | a frase de hoje (FR-9632) |
| Requerimento do rascunho | as mesmas três; "As inscrições terminaram" só no terceiro caso |
| Inscrição enviada, suspensas | "As inscrições estão suspensas desde dd/mm/aaaa às hhhmm. Sua inscrição continua enviada. Se quiser desistir, você pode cancelá-la." com a ação de cancelar da `190` (FR-9634, FR-9655) |

## 6. Elaboração de comunicado (`192`)

A linha de `comunicado_rascunho.html:52` passa a:

- com a capacidade de suspender: "Um comunicado não interrompe as inscrições. Para interrompê-las, use
  [Suspender as inscrições]." (link);
- sem ela: "Um comunicado não interrompe as inscrições. Quem as suspende é o Gestor do Edital." (texto).

(FR-9690, US7, T-016.)

## 7. Avisos

| Ato | Para quem | Assunto | Corpo (resumo) |
|---|---|---|---|
| Suspensão | rascunho | "Inscrições suspensas — Edital nº 28/2026" | as inscrições estão suspensas desde dd/mm; o rascunho fica guardado; se forem retomadas, você poderá continuar; o documento e a página |
| Suspensão | inscrição enviada | idem | as inscrições estão suspensas; a sua continua enviada; se quiser desistir, pode cancelá-la na área do candidato; o documento e a página |
| Retomada | rascunho | "Inscrições retomadas — Edital nº 28/2026" | as inscrições voltaram a ser recebidas até dd/mm/aaaa; seu rascunho está esperando; o documento e a página |

Nenhum aviso leva o motivo nem dado de outra pessoa (FR-9648).

## 8. Acessibilidade e celular

- "Suspensa" é palavra; a marca não reusa a cor de "Encerrada" nem a de "Cancelado" (UX-1403).
- Uma coluna a 375 px, botões empilhados com o principal primeiro (UX-1405).
- Os três blocos da página de suspender são seções com título; a prévia é anunciada numa região viva
  educada.
