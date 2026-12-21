# Contrato: o bloco "Quem faz o quê neste Edital"

**Onde**: `interface/_quem_faz_o_que.html`, incluído em `centro_do_edital.html` depois da primeira
dobra e antes de "Onde cada lista está" (FR-6900). Só chega ao HTML quando `centro.ve_a_matriz`
(FR-6901); para os demais, nem a composição roda (FR-6924).

## O título (UX-720)

`<details class="qf-bloco">`, fechado. O `<summary>`:

> Quem faz o quê neste Edital · ‹N› frente(s) com trabalho · ‹M› sem ninguém

"‹M› sem ninguém" só quando M > 0; "‹N› frente(s) com trabalho" só quando N > 0.

## O alto do bloco

1. A presidência (FR-6912): "Preside a comissão: ‹nome›" (ou "você"); sem presidência, **"Comissão sem
   presidência"**, com o sinal de "sem ninguém" e a frase do Gestor (R-4 da revisão).
2. Processo encerrado ou cancelado: uma frase, uma vez — a comissão não pratica mais nada; a
   formalização continua.
3. A nota do Gestor (FR-6911), uma vez.

## Cada frente (FR-6903, FR-6904)

Na ordem do mapa, só as que têm linha ou base: `<section>` com o sinal e o nome da fase e a palavra do
andamento, como no mapa (UX-722). Depois, numa linha só, as demais: "Sem trabalho em aberto e sem base
designada: ‹fases›."

### As linhas de trabalho (FR-6905, UX-721)

Uma por providência da fase, na ordem do Centro:

- o título do ato (o mesmo do Centro), e o lugar;
- *Pendente*/*Obsoleto*: "Quem pode: ‹nome› (‹bases›); …" — ou **"Sem ninguém"**, com a base que falta
  e, para quem pode criá-la, o link para a tela (FR-6909); na condução, sem presidência, a frase do
  Gestor;
- *Aguarda*: a razão e, com data, "até ‹dd/mm/aaaa› (‹origem›)" (FR-6910);
- *Impedido*: a razão e "Quem resolve: ‹papel›", quando a derivação o diz (FR-6910).

### As bases designadas

- **Avaliação** e **Vagas** (FR-6913): cada Etapa da versão vigente que mora na fase, com "‹nome›
  (alocação à Etapa) · ‹N› pendentes | nada pendente"; sem alocação, **"Sem ninguém alocado"** e o link
  da Alocação por Etapa.
- **Convocação** (FR-6914, R-008): as alocações à conferência com os Perfis; sem alocação, "ninguém
  alocado à conferência; a presidência confere", sem contar.
- **Conclusão** (FR-6915, R-008): as designações vigentes com os Perfis; sem designação, "Ninguém
  designado para receber", que conta só com a providência de designar.

## A nota de cobertura (FR-6920)

Uma frase à vista e um `<details>` com o que fica fora e onde está.

## O que nunca aparece

"atrasad", "seu prazo", "prazo da comissão", "parado", "há N dias" (FR-6917, FR-6918); identificador
interno (UX-724); botão que pratique ato (FR-6922).
