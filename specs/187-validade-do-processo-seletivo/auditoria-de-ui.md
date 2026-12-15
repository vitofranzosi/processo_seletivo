# Auditoria de UI/UX — Validade do processo seletivo

**Data.** 15/12/2026.

**Método.** O roteiro do `quickstart.md`, percorrido no navegador do app sobre o servidor da própria
suíte (`live_server`), com o cenário da convocação da `019` publicado com a regra de 2 anos, uma
única vez, e o resultado definitivo do recorte da ampla concorrência.

**Quem.** A presidência da comissão (maria), em 1280 × 900 e em 375 × 812. Sem shell: o banco só foi
preparado pelo cenário dos testes.

## O que foi percorrido

| Passo | Tela | Resultado |
|---|---|---|
| 1 | "Minhas atividades" da presidência | a pendência *"Registrar início da validade: o resultado definitivo foi publicado, e convocar depende do registro"* aparece sozinha, com o link para a página (FR-8942) |
| 2 | Página da validade, início pendente | a regra (cláusula), "Início pendente", a prorrogação prevista e o formulário do início com o resultado sugerido e o motivo da sugestão |
| 3 | Registrar o início | confirmação *"Início da validade registrado. A validade vai até 15/12/2028."*, com início, término e limite potencial (15/12/2030) |
| 4 | Registrar a prorrogação | a conferência mostra o término vigente, a regra, o novo término, 0 → 1 e o aviso de ato irreversível. Confirmada, *"Prorrogação da validade nº 1 registrada e publicada"*, e a ação some, com a frase que diz por quê |
| 5 | Página do Edital (Centro) | coluna "Validade: Vigente até 15/12/2030 · Ver a validade", ao lado da situação administrativa, sem cartão novo (UX-1102) |
| 6 | Portal, página da seleção | *"Validade: até 15/12/2030 (prorrogada em 15/12/2026)"* logo abaixo da identificação, e *"Prorrogação da validade nº 1 — até 15/12/2030"* na lista de documentos |
| 7 | 375 px | sem rolagem horizontal (`scrollWidth` = 375); a lista "rótulo: valor" empilha |
| 8 | Console | nenhuma violação de CSP nem erro |

## Achados e correções

| Achado | Gravidade | Correção |
|---|---|---|
| **Dois níveis de rádio no fundamento do início.** As publicações num grupo e "usar o resultado escolhido acima / ato externo" noutro: a pessoa precisava marcar duas coisas para dizer uma | Alta | Um grupo só: cada resultado definitivo é uma opção, e o ato externo é a última |
| Os campos do ato externo apareciam sempre, inclusive quando o resultado sugerido estava marcado | Média | Divulgação progressiva por CSS (`form:has(#fundamento-externo:not(:checked))`). Sem suporte ao seletor, os campos aparecem e só são lidos com o ato externo escolhido |
| *"Vigente · 731 dias restantes"* logo depois do registro: contagem que não ajuda decisão nenhuma a dois anos do fim | Baixa | A contagem só aparece na faixa dos 60 dias (`proxima_do_fim`), em negrito |
| O formulário "Corrigir o início" aberto, em destaque, logo depois do registro, convidando a refazer o que acabou de ser feito | Média | Recolhido num `details` quando a validade está vigente. Aberto só quando o início está pendente |

## O que continua bom e foi mantido

- **O vocabulário.** "Validade do processo seletivo", "Início da validade", "Término da validade",
  "Registrar prorrogação". O registro nunca é chamado de homologação (UX-1104).
- **O estado administrativo e a validade em duas linhas**, na página da validade ("Edital 01/2026 —
  Publicado. A validade não muda a situação administrativa…") e no Centro (FR-8946).
- **A recusa com o porquê.** Depois da única prorrogação, a página diz que o Edital admite uma única
  vez, e não só esconde a ação.

## Não verificado no navegador

- **A composição da regra**, a etapa Conteúdo. O cenário da demonstração não tem Edital em
  elaboração. Ela é coberta por `tests/interface/test_compor_validade.py`: a prévia é a cláusula do
  documento, o round-trip, a recusa e a advertência.
- **A recusa com o caminho na tela da convocação** depois do término. Exigiria adiantar o relógio do
  servidor. Ela é coberta pela integração, e o link é montado por `_caminho_da_validade`.
- **A faixa da lista de Processos** (FR-8943), que não foi feita: ver `rastreabilidade.md`.

## Ampliação de 15/12 — as superfícies de gestão

Conferida no navegador sobre um servidor de teste com dois Editais: um com a regra de 2 anos, o início
registrado e o relógio a 30 dias do término, e outro publicado antes da 187, sem regra.

| Tela | O que se viu | Achado e destino |
|---|---|---|
| Lista de Processos, 1280 px | "Publicado · Validade termina em 15/12/2028", no destaque; o Edital sem regra sem frase. O seletor *Validade* entre as abas e a busca. Contraste do destaque: 6,3:1 | — |
| Lista, filtro *termina em até 60 dias* | "1 Processo com validade que termina em até 60 dias, na aba Em andamento, mostrando 1–1. Limpar o filtro de validade" (a aba entrou na frase depois da revisão de código); as abas contam com o filtro (Em andamento 1, Encerrados 0) | — |
| Lista, 375 px | Nada rola de lado (`scrollWidth` 375). A opção "termina em até 60 dias" saía cortada no seletor | **Corrigido:** a base do seletor passou a 15rem, e o botão desce de linha quando falta largura |
| Agenda, dia 15/12/2028 | "Término da validade — Edital 01/2026", com "Prazo derivado da validade do processo seletivo, e não Evento do cronograma" e o link para a página da validade; *Término da validade* entre as espécies do filtro | **Corrigido:** a legenda do rodapé dizia que todo marco é data do cronograma; agora nomeia a exceção |
| Relatório do Edital | A seção entre *Datas principais* e *Documentos oficiais*, em "rótulo: valor": regra, contagem, "Vigente até 15/12/2028 · faltam 30 dias", início com o fundamento, término original e vigente, prorrogação e limite potencial | — |
| Vitrine | "Validade: até 15/12/2028" no cartão do Edital com regra; nada no Edital sem regra | — |
