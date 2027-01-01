# Feature Specification: O que falta aparece no iPhone

**Feature Branch**: `claude/283-o-que-falta-aparece-no-iphone`

**Created**: 2027-01-01

**Status**: defeitos achados no percurso da inscrição pelo Safari do simulador de iPhone, que o usuário pediu em 01/01/2027. Correções pequenas, sem mudar regra nenhuma.

> **Faixa de identificadores.** Abre em **FR-18800**, **SC-11800** e **UX-7300**.

## Por que esta feature existe

1. **O botão que não fazia nada.** Faltando marcar uma opção obrigatória, como o grupo ou a concorrência, o Safari barra o envio e mostra o aviso ao lado da opção, sem rolar a página. Com a opção fora da tela, a pessoa tocava em "Revisar inscrição" e nada acontecia. O Chrome rola sozinho, e por isso a suíte nunca viu.
2. **A página que rolava para o lado.** Com a página ampliada a 200% no iPhone, o nome da terceira etapa saía da tela e levava a página inteira junto. Na página da seleção, um e-mail comprido fazia o mesmo.

## User Scenarios

1. **Given** uma opção obrigatória em branco, **When** a pessoa toca em "Revisar inscrição", **Then** a página vai até a opção e o aviso aparece ao lado dela.
2. **Given** um campo de texto em branco antes da opção, **Then** o campo vem primeiro, como já vinha.
3. **Given** a página ampliada a 200%, **Then** ela só rola para cima e para baixo.

## Requirements

- **FR-18800**: Barrado o envio por uma opção obrigatória fora da tela, a página MUST trazer a primeira que falta para a tela. O aviso MUST continuar a ser o do navegador.
- **UX-7300**: Da página da seleção à revisão, a página MUST NOT rolar para o lado num celular comum com ampliação de 200%.
- **UX-7301**: Nessa largura, o indicador de etapas MUST mostrar o nome da etapa atual. O das outras MUST continuar para quem usa leitor de tela.

## Success Criteria

- **SC-11800**: No Safari do iPhone, nenhum toque em "Revisar inscrição" fica sem resposta visível.

## Fora do escopo

O toque na parte de baixo de um botão encostado na barra do Safari, com o teclado aberto, vai para a barra, e não para o botão. É do próprio navegador, e a parte de cima do botão responde.
