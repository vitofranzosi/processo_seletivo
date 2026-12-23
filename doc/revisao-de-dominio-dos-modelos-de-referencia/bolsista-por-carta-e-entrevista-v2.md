# Revisão de domínio — modelo 8, versão 2: o recurso do marco

> **Status: proposta pelo agente em 22/12/2026, à espera da aprovação do usuário.** A aprovação é o
> merge do PR da spec `209`: sem ele, a versão 2 não chega ao catálogo. Esta revisão trata de **uma
> pergunta só** — o recurso —; as demais respostas do modelo são as do
> [registro da versão 1](bolsista-por-carta-e-entrevista.md), aprovado em 21/12/2026, e não foram
> reabertas.

| | |
|---|---|
| **Modelo** | `bolsista-por-carta-e-entrevista`, versão 2 |
| **Edital de referência** | Edital 47/2025 do Cefor/Ifes — bolsista de iniciação à extensão no PROEXT-PG |
| **Por que há versão nova** | a spec [`209`](../../specs/209-recurso-do-marco-em-duas-respostas/spec.md) (FR-11340): o marco que não diz se cabe recurso deixou de ser publicável, e a versão 1 trazia o marco calado. Versão lançada não se edita |
| **O que muda no arquivo** | a declaração de recurso do marco `ENTREVISTA-P01` — de ausente para "não cabe" — e o efeito esperado da verificação (`verificacao.perfis.P01.recurso`). Nada mais: as identidades, o texto, o Cronograma e os metadados são os da versão 1 |
| **Fontes** | [achado de 22/12](../achado-recurso-oferecido-no-silencio-do-marco.md), item 5 · [extração do 47/2025](../biblioteca-de-modelos-2026-12-16/extracoes/edital-047-2025.json), pendência "recursos" · [metadados](metadados/bolsista-por-carta-e-entrevista.json) |
| **Prévia do derivado** | [PDF](previas/previa-bolsista-por-carta-e-entrevista-v2.pdf) · [texto](previas/previa-bolsista-por-carta-e-entrevista-v2.txt) — 7 páginas, como a da versão 1, com as inscrições abrindo em 01/06/2027; a diferença é a seção 9, "Como recorrer?", que a versão 1 não tinha |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 22/12/2026 |
| **Quem aprova** | o usuário, no merge do PR da `209` |

---

## O que havia de errado na versão 1

O registro da versão 1 descreve o modelo como "sem fase de recurso", e o catálogo repete a frase na
finalidade. O arquivo dizia outra coisa: o marco vinha com a declaração de recurso **ausente**, e a
verificação do modelo conferia exatamente isso (`"recurso": null`).

Até a `209`, a ausência não queria dizer "sem recurso". Queria dizer "recurso sem prazo": todo Edital
derivado deste modelo oferecia "Recorrer de um resultado" na área do candidato, sem data, contra o
resultado preliminar, contra o definitivo e depois do encerramento — enquanto o documento não dizia
uma palavra sobre recurso. É o que o achado de 22/12/2026 mediu, e este modelo é o item 5 dele.

## A pergunta desta versão: M8-9 — Recurso **[expressa]**

> **Resposta recomendada:** **não cabe recurso pelo sistema** contra o resultado da Entrevista.

**A cláusula.** O Edital 47/2025 **não tem** cláusula de recurso. A extração registra, entre as
pendências: *"O edital não prevê fase de recursos nem prazo para recurso contra o resultado, nem
comissão nomeada (o item 7.7 cita apenas a 'comissão de avaliação deste Edital' para os casos
omissos, sem composição). Não há evento de recurso no cronograma. Decida se o Edital de destino terá
recurso."* O Cronograma do edital tem cinco linhas — publicação, inscrição, inscritos e convocação
para a entrevista, entrevistas, resultado final —, e nenhuma é de recurso.

**Por que a recomendação é "não cabe":**

1. **É o que o edital pratica.** Sem prazo, sem período no cronograma e com um "resultado final"
   único, o 47/2025 não oferece recurso. A outra resposta — "cabe, em N dias" — exigiria inventar o
   N e um resultado preliminar que o edital não tem.
2. **É o que a revisão da versão 1 já afirmava em prosa**, aprovada em 21/12: "sem fase de recurso".
   A versão 2 faz o arquivo dizer o que o registro dizia.
3. **É o precedente da mesma leva.** O modelo da chamada pública vem de um edital que também "não
   prevê recurso", e foi lançado com o marco declarando que não cabe.

**O que muda para quem lê o Edital derivado — e é o ponto a aprovar.** O 47/2025 **cala**; o derivado
da versão 2 **diz**. O documento ganha a seção "Como recorrer?", com a frase *"Não caberá recurso
contra o resultado de “Classificação pela entrevista”."*, que o edital de referência não escreve —
na prévia da versão 1 a seção nem existia. É a consequência de o
GPS não publicar mais marco que cala: entre dizer "cabe" sem prazo de origem e dizer "não cabe", a
segunda é a fiel. O candidato conserva as vias que a lei lhe dá fora do sistema, e a recusa da
interposição o encaminha à comissão.

**Se for outra resposta.** Se a instituição entender que a seleção de bolsista deve ter recurso, a
resposta é "cabe, em N dias corridos" — e ela pede, junto, o que o edital de referência não tem: o N,
e um resultado preliminar antes do final, com o período de recurso no Cronograma. São uma linha no
marco e outra na verificação, mais os dois Eventos; a mudança é versão nova deste modelo, antes do
merge.

**Para a Unidade que usa o modelo.** A resposta é do Edital derivado: quem elabora pode trocá-la no
cartão do marco, no passo Classificação, como qualquer campo que o modelo traz preenchido.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro**, com a pergunta, a cláusula — a falta dela — e a resposta recomendada.
- [x] **A resposta aplicada** ao `v2.json` e aos metadados, pelo roteiro
  `scripts/metadados_do_modelo_de_referencia.py`: a diferença para o `v1.json` é a declaração do
  marco e o efeito esperado do recurso.
- [x] **A prévia do documento** de um derivado da versão 2, guardada junto deste registro, com a
  frase do recurso.
- [x] **A entrada no catálogo**, com a versão 2 como atual e a 1 mantida, e a verificação da suíte
  verde com o arquivo final.
- [ ] **A aprovação do usuário**, no merge do PR da `209`.

Uma resposta **"fora"** encerra esta revisão sem a versão 2: o modelo sairia do catálogo, porque a
versão 1 não gera mais Edital publicável.
