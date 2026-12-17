# Auditoria de UI/UX — Comunicados do Edital (T057)

*16/12/2026, no navegador do app, sobre o banco de demonstração `ps_192_demo` (`seed_demo`, Edital
01/2026 com inscrições abertas), servido pela worktree da implementação. A 1280 × 900 e a 375 × 812.
As identidades entraram pelo seletor da demonstração: `carla.publicadora` (Elaborador e Publicador),
`paulo.publicador` (só Publicador) e `carlos.gestor` (Gestor). A jornada automatizada equivalente é
`tests/navegador/test_jornada_do_comunicado.py`.*

## Passos

1. **Centro do Edital, 1280 px** (`carla.publicadora`). O cartão "Documentos publicados" ganhou o link
   "Comunicados do Edital" e o botão secundário "Novo comunicado". No cartão vizinho, "Avisos aos
   candidatos — e-mail sobre um resultado ou chamada" e "Comunicados do Edital — informação na página
   pública", lado a lado (UX-1211). A linha "Conteúdo imutável" não cita o comunicado.
2. **Novo comunicado.** A página abre com o subtítulo da UX-1202, a orientação em quatro linhas — com a
   frase "O GPS não tem ato de suspensão" como fato, sem botão — e "Qual é o caminho de cada alteração"
   recolhido. A Retificação é link, porque a identidade a elabora.
3. **Título, texto e autoridade; "Guardar e ver a prévia".** O texto teve dois parágrafos, dois itens com
   "•", uma URL curta, uma URL longa e um e-mail. A prévia veio na mesma página: "Comunicado nº 1 —
   Edital 01/2026", o texto com os itens e os links, a frase do caráter informativo, local, data e
   autoridade, o item como sai em "Edital e documentos" e a URL longa em "Endereços sem link no PDF".
   O PDF da prévia (lido por `fetch`, porque o painel não exibe PDF embutido) respondeu 200 com
   `Cache-Control: no-store` e dois `/Link` — a URL curta e o e-mail.
4. **Mudar o texto depois da prévia.** O botão "Publicar o comunicado" desabilitou e a frase "O texto
   mudou depois da prévia" apareceu; desfeita a mudança, o botão voltou.
5. **Declaração e publicação.** De volta ao Centro, com "Comunicado nº 1 publicado. Ver na página
   pública". A situação do Edital, a frase das inscrições e o mapa das fases ficaram iguais.
6. **Página pública a 375 px, sem sessão.** "Edital e documentos" com o Comunicado nº 1 no topo; a página
   do comunicado com parágrafos, lista e links com o endereço visível, `rel="noopener noreferrer"`, e
   `scrollWidth` igual a `clientWidth` (375) — sem rolagem horizontal. A URL longa quebra.
7. **Tornar sem efeito, "Só tornar sem efeito".** Motivo primeiro; a prévia do texto gerado e o bloco de
   publicar na mesma página; publicado o nº 2. A listagem mostra o nº 1 com "Sem efeito (nº 2)" em
   texto e o nº 2 com "—", lido como "Publicado".
8. **CPF e caractere.** Um CPF válido no texto e "≥" no título: os dois avisos apontam o campo e a
   linha, o CPF mascarado (`***.982.247-**`), e o telefone "(27) 99999-0000" não é apontado. O bloco de
   publicar diz que será recusado, e o botão fica desabilitado.
9. **Só Publicador** (`paulo.publicador`) no mesmo rascunho: título e texto em leitura, "Só quem elabora
   comunicados altera o texto.", a autoridade escolhível, a prévia já montada e o bloco de publicar.
10. **Gestor** (`carlos.gestor`): o cartão mostra só os publicados, com links para a página pública, e
    "Todos os comunicados (2), na página pública"; nenhum "Novo comunicado" nem linha de rascunhos; a
    página dos comunicados da gestão responde 403.

## Achados

| # | Gravidade | Onde | Achado | Correção |
|---|---|---|---|---|
| 1 | Alta | página do rascunho, sem efeito | O `required` da declaração barrava o "Guardar e ver a prévia", que está no mesmo formulário: com script, a prévia não saía até marcar a declaração (achado pela jornada automatizada) | `formnovalidate` nos botões de prévia e de "Continuar" |
| 2 | Média | tornar sem efeito | O rádio ficava numa linha e o rótulo na seguinte | `.caminhos-do-sem-efeito .opcao` em flex |
| 3 | Baixa | listagem, 1280 px | A data quebrava no meio ("16/12/202 6"), e o "Nº" também | `.sem-quebra` na data e nos cabeçalhos curtos |
| 4 | Baixa | bloco de publicar com aviso | "A publicação será recusada enquanto houver:" juntava as frases com ".;" | os avisos em lista |
| 5 | Baixa | quem só publica | Os avisos eram links para `#titulo` e `#texto`, que não existem no modo de leitura | link só para quem elabora |

Nenhum de gravidade alta ficou aberto.

## O que continua bom

- A página única: escrever, conferir e publicar sem navegar, com o retorno no Centro.
- A orientação curta, com o caminho formal recolhido e a frase da suspensão como fato.
- A marca "Sem efeito" sempre em texto, na lista pública, na gestão e no cartão.
- A página pública legível no celular, com os endereços que quebram.
- Nenhuma violação de CSP no console (jornada automatizada e páginas visitadas).

## O que não foi verificado

- **O cronômetro da SC-3201** com uma pessoa que nunca publicou comunicado: o percurso foi feito por
  automação e por quem implementou, e não mede o tempo de quem aprende.
- **Leitor de tela real.** A estrutura (rótulos, `role=alert`, `aria-live` do contador) foi conferida
  pelo DOM, e não com NVDA ou VoiceOver.
- **O veraPDF** sobre o documento do comunicado: só no job `pdfa` do CI; localmente, a conferência
  estrutural de `test_conformidade_pdfa.py`.
- **O Processo encerrado pela interface** (cenário 4, item 3): coberto pelos testes de integração e de
  interface, e não percorrido no banco de demonstração.
