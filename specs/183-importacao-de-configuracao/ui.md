# UI/UX — 183 Importação da configuração do Edital por arquivo

Proposta de fluxo e de layout **antes** da implementação (encaminhamento de 10/12, §16.7). Tudo
reusa a moldura da composição (`interface/compor_base.html`), os cartões, os avisos e os botões da
gestão (`interface/static/interface/gestao/*.css`). Nada de estilo nem script no template, por causa
da CSP (`shared/politica_de_conteudo.py`). A disclosure é `<details>`, que dispensa script.

## Fluxo

```text
Composição › Identificação (rascunho vazio)
  └─ cartão "Como começar este Edital"
       ├─ compor do zero ............ segue no formulário da própria etapa
       ├─ partir de um Edital anterior → tela da 023 (inalterada)
       └─ partir de um arquivo ........ → Importar
Importar (GET)                          escolher o arquivo · link para a orientação
  └─ POST arquivo → Conferência ─┬─ não pode importar → outro arquivo
                                 ├─ faltam decisões → responder → POST → Conferência
                                 └─ pronto → "Importar para o rascunho" → POST confirmar
                                                ├─ ok → Identificação?salvo=importacao (painel aberto)
                                                └─ obsoleta/conflito → aviso + conferir de novo
Composição (qualquer etapa) — painel "Da importação" (recolhido) enquanto não publicado
Gestão › Arquivo de configuração — orientação e downloads (skill, esquema, exemplo)
```

## Rotas

| Rota | Nome | Método | Quem |
|---|---|---|---|
| `gestao/editais/<id>/importar` | `interface:importar` | GET, POST | `edital:elaborar`, Edital elegível (FR-8500); senão 404 |
| `gestao/editais/<id>/importar/confirmar` | `interface:importar-confirmar` | POST | idem |
| `gestao/editais/<id>/importacao/conferir-item` | `interface:importacao-conferir-item` | POST | `edital:elaborar`, Edital em elaboração |
| `gestao/arquivo-de-configuracao/` | `interface:arquivo-de-configuracao` | GET | toda identidade da gestão |
| `gestao/arquivo-de-configuracao/<arquivo>` | `interface:arquivo-de-configuracao-baixar` | GET | idem; lista literal de arquivos |

## 1. Identificação com rascunho vazio (UX-1050)

Substitui o cartão "Este Edital está vazio" da `023` por um cartão com três pontos de partida. O
texto e a ação da `023` continuam iguais; só ganham dois vizinhos.

```text
┌ Como começar este Edital ────────────────────────────────────────────┐
│ Escolha um ponto de partida. Em todos, você confere e completa tudo   │
│ nas etapas antes de submeter.                                         │
│                                                                       │
│ • Compor do zero — preencha as etapas a partir desta.                 │
│ • Partir de um Edital anterior — reaproveite a configuração de um     │
│   Edital publicado e atualize o que mudou.   [Partir de um Edital…]   │
│ • Partir de um arquivo de configuração — importe o que um arquivo     │
│   traz do edital em PDF; você confere antes.  [Partir de um arquivo]  │
│   Como obter o arquivo                                                │
└───────────────────────────────────────────────────────────────────────┘
```

## 2. Importar (UX-1051)

```text
Partir de um arquivo de configuração                       ← Voltar à composição
┌───────────────────────────────────────────────────────────────────────┐
│ O arquivo traz o que o edital diz: Perfis, vagas, cronograma, etapas,  │
│ barema, documentos e o texto. Antes de gravar, o GPS mostra o que vai  │
│ entrar e pede o que o edital não decidiu.                              │
│                                                                        │
│ Arquivo de configuração (.json, até 1 MiB)                             │
│ [ Escolher arquivo ] nenhum arquivo escolhido                          │
│                                                                        │
│ [Conferir o arquivo]                                                   │
│                                                                        │
│ Ainda não tem o arquivo? Veja como obtê-lo a partir do PDF do edital.  │
└───────────────────────────────────────────────────────────────────────┘
```

O nome do arquivo escolhido é o que o navegador mostra no próprio controle. Erro de envio (arquivo
grande, ausente) volta a esta tela com `_erros.html`.

## 3. Conferência (UX-1052 a UX-1054)

Uma coluna, na largura da composição. A primeira coisa é a situação. Os grupos ficam recolhidos,
exceto impedimentos e decisões.

```text
Conferir a importação — Edital 29/2026
┌ ● Faltam 23 decisões para importar ──────────────────────── (status) ┐
│ O arquivo é válido. Algumas informações o edital não diz, e o Edital  │
│ precisa delas: decida abaixo.                                         │
└───────────────────────────────────────────────────────────────────────┘
Arquivo         edital-28-2026.json · formato gps.edital.configuracao/1
Produzido por   skill-gps-edital 1.0.0 (declarado no arquivo)
Edital de origem 28/2026 — Pós em Informática na Educação (23 páginas)
⚠ O arquivo é do Edital 28/2026; este é o 29/2026. A identificação deste Edital não muda.

O que entra no rascunho
  7 Perfis · 280 vagas imediatas · 14 Modalidades · 21 linhas do quadro
  18 Eventos · 3 Etapas · 0 critérios · 10 documentos · 14 seções
  ▸ ver a lista                                     (details)

Decisões (23)                                       (aberto)
  Horas que o edital não diz
    Estas horas entram no Edital como se você as digitasse no Cronograma:
    saem no documento publicado, e o período de inscrições abre e fecha por elas.
    Mesma hora para todos os inícios sem resposta [__:__]
    Mesma hora para todos os términos sem resposta [__:__]
    ▸ ver os 17 Eventos (details, aberto se algum sem resposta)
      07/04/2027 · Inscrições — início [__:__] término 23:59 (do edital)
        «07/04/2025 a 06/05/2026» — p. 16, Anexo I      ☐ não importar este Evento
  Cadastro de reserva que o edital não declara
    Para todos sem resposta [— escolha —]
    Polo Bom Jesus do Norte [— escolha —]  «…até 15 suplentes…» p. 9
  [Aplicar as decisões e conferir de novo]

▸ Não entra (3)                    documento condicional, Regra sem data…
▸ Calculado pelo GPS (8)           códigos de Perfil, numeração retirada
▸ Escrito por quem fez o arquivo (27)   pendências da extração, com página
▸ O que ainda faltará compor (20 impedem a submissão)   pendências do GPS por etapa

┌───────────────────────────────────────────────────────────────────────┐
│ Responda às decisões para poder importar.                             │
│ [Escolher outro arquivo]                                              │
└───────────────────────────────────────────────────────────────────────┘
```

Pronto para importar, o rodapé vira:

```text
│ Nada foi gravado ainda. Ao importar, o rascunho deste Edital recebe o │
│ que está acima, e a importação fica registrada na trilha.             │
│ [Importar para o rascunho]   Escolher outro arquivo                    │
```

**Não pode importar** (UX-1058): o cartão de situação diz "Este arquivo não pode ser importado", e
os impedimentos vêm logo abaixo, abertos, cada um com a referência e o nome legível. Não há
decisões nem botão de importar, só "Escolher outro arquivo".

**Listas longas** (UX-1054): os grupos usam listas, e não tabelas. Cada item é uma linha de texto,
com a origem em letra menor. Nenhum grupo passa da largura da coluna.

## 4. Depois de importar (UX-1055, UX-1056)

Na Identificação, o aviso `role=status` diz:

> "Configuração importada: 7 Perfis, 18 Eventos, 3 Etapas, 10 documentos e 14 seções. Confira cada
> etapa; o que ficou para você está no painel *Da importação*."

O painel abre expandido nesta visita.

## 5. Painel "Da importação" (FR-8547 a FR-8550)

Em `compor_base.html`, abaixo dos avisos de origem e acima da etapa, para quem pode ler o rascunho e
enquanto o Edital não for publicado.

```text
▸ Da importação — edital-28-2026.json, em 10/12/2026 · 24 itens a conferir      (details)
  Este Edital partiu de um arquivo de configuração. A origem diz onde estava
  cada informação no dia da importação; o valor pode ter mudado depois.
  ▸ Escrito por quem fez o arquivo (27)
      [divergência na fonte] O Anexo I traz o início das inscrições em 2025…
        p. 16, Anexo I · [Marcar como conferida]
      [fora do escopo] O item 8.4 define o desempate…  ✓ conferida por poc.elaborador em 11/12
  ▸ Não entrou (3)                              com o mesmo botão
  ▸ Decidido na importação (23)
  ▸ Calculado pelo GPS (8)
  ▸ Onde está no edital (52)
      Perfil Polo Piúma — p. 4, Quadro 2 · «POLO PIÚMA | 28 | 2 | 10 | 40»
      Documento Laudo médico — removido depois da importação
```

Sem permissão de elaborar, ou fora da elaboração, o painel é só leitura, sem botões.

## 6. Orientação: "Arquivo de configuração do Edital" (FR-8555)

Página da gestão, em linguagem simples, sem "JSON" no corpo além do nome do formato:

1. O que é o arquivo, e por que conferir.
2. Como obter com a *skill* do GPS (passo a passo: baixar → abrir na ferramenta de IA que você usa
   → enviar o PDF → pedir o arquivo → salvar).
3. Sem IA: outro sistema ou à mão, com o esquema e o exemplo.
4. Como importar.
5. Se der erro: as mensagens mais comuns e o que fazer.
6. Limites: PDF digitalizado (leitura visual, sujeita a erro de transcrição), horas, condições,
   Classificação fora.
7. Downloads: a *skill* (.zip), o esquema e um exemplo.

## Estados (UX-1058)

| Estado | Onde | Texto principal | Saída |
|---|---|---|---|
| Elegível | Identificação | cartão "Como começar este Edital" | os três pontos de partida |
| Não elegível | rotas da importação | 404 da composição | — |
| Sem arquivo | Importar | "Escolha o arquivo de configuração." | o mesmo formulário |
| Arquivo inválido | Conferência | "Este arquivo não pode ser importado", com a lista da camada de leitura | outro arquivo |
| Arquivo incompatível | Conferência | idem, com a recusa do domínio | outro arquivo |
| Válido com pendências | Conferência | "Pronto para importar", com pendências recolhidas | importar |
| Com decisões | Conferência | "Faltam N decisões para importar" | aplicar e conferir de novo |
| Confirmação obsoleta | Conferência | "O rascunho mudou desde a conferência (ou ela expirou). Confira de novo." | conferir de novo |
| Conflito de concorrência | Composição | "Este rascunho já tem conteúdo; a importação só parte de um rascunho vazio." | ir à composição |
| Concluída | Identificação | o aviso do §4 | painel aberto |
| Falha inesperada | Conferência | "Não foi possível importar. Nada foi gravado." | conferir de novo |

## Acessibilidade e responsividade (UX-1057)

- **Situação**: um parágrafo com `role="status"`, em texto ("Faltam 23 decisões"), nunca só cor.
- **Formulário**: cada controle de decisão tem `<label>` com o nome do objeto e o campo.
- **Grupos**: em `fieldset`/`legend`.
- **Origem**: a página como texto ("p. 16"), não só ícone.
- **375 px**: uma coluna; listas com quebra de linha; nenhum `white-space: nowrap` em botão dentro
  de `fieldset` (memória do projeto: `fieldset` cresce até o conteúdo mínimo).
- **Folha**: `interface/static/interface/telas/importacao.css`, pelo bloco `estilo_da_pagina`. Toda
  classe nova ganha regra (guardião `test_acessibilidade`).
