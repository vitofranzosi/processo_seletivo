# Achado: o Cronograma de um Edital cancelado continua dizendo "Acontecendo agora"

**Encontrado em**: 16/12/2026, na
[auditoria dos comunicados](auditoria-comunicados-2026-12-16.md) (§4.2, D2), contra a `main` em
`c10ce4bb`. Reproduzido pela interface num banco de demonstração descartável (`seed_demo`).

**Estado**: **registrado; correção pontual aprovada para investigação** pelo responsável pelo produto
em 16/12/2026, com prioridade alta, **sem esperar** a auditoria de suspensão e retomada. O documento
formal do cancelamento **não** faz parte desta correção: fica na
[auditoria de suspensão, retomada e cancelamento](prompt/auditoria-suspensao-retomada-e-cancelamento.md).

> **Não vira escopo por estar escrito aqui.** O que se registra é o que o sistema faz, medido, e o
> que uma correção teria de respeitar.

---

## O que se viu

1. Edital 01/2026 do `seed_demo`, publicado, com o período de inscrições aberto (16/12/2026 a
   05/01/2027), uma prova marcada para 20/01/2027 e o resultado final para 14/02/2027.
2. O Gestor cancela o Edital pela tela do ato (`/gestao/editais/<id>/atos/cancelar`), com motivo. A
   própria confirmação avisa: "o cancelamento põe fim ao recebimento agora".
3. Página pública da seleção (`/selecoes/<id>/`), logo depois:
   - marca **"EDITAL CANCELADO"** no cabeçalho;
   - frase **"Edital cancelado em 16/12/2026. Não recebe inscrições."**;
   - na seção **Cronograma**, o período de inscrições com a marca **"Acontecendo agora"**, e a prova
     e o resultado listados como datas por vir, sem marca nenhuma.

Captura: [`auditoria-comunicados-2026-12-16/edital-cancelado-cronograma-acontecendo-agora.jpg`](auditoria-comunicados-2026-12-16/edital-cancelado-cronograma-acontecendo-agora.jpg).

A mesma página diz duas coisas contrárias sobre o mesmo instante. Quem rola até o Cronograma lê que
as inscrições estão acontecendo.

## Por quê

`portal/views.py:selecao` monta as duas leituras com duas regras diferentes. Linhas da `main` em
`c10ce4bb`:

```python
contexto["cronograma"] = leitura.cronograma(versao.content, agora)          # :764
contexto["agora_e_proximo"] = (                                              # :768
    leitura.agora_e_proximo(versao.content, agora) if not contexto["encerra_o_edital"] else None
)
```

- **O cabeçalho "Agora e próximo" já foi pensado para o desfecho.** O comentário da linha 766 diz:
  "de um Edital que acabou não há próximo a anunciar".
- **O Cronograma não recebe o desfecho.** `leitura.cronograma` → `situacao_do_evento(evento,
  conteudo, agora)` (`portal/leitura.py:81-95`) só conhece o conteúdo publicado e o relógio. A
  situação "em_curso" vem das datas (`fase_publica_do_evento`) ou do status `CANCELADO` **do Evento**.
  Esse status é derivado depois da publicação e não é endereçável pela Retificação
  (`editais/domain/mutabilidade.py:473`).
- **O acompanhamento do candidato tem a mesma chamada** (`portal/views.py:2409`). Não foi conferido
  na tela.

**Inferência a conferir:** o mesmo vale para o Edital **encerrado** com Evento ainda futuro ou em
curso. É raro, porque o encerramento recusa período em curso com término
(`processos/application/pendencias_do_edital.py`), mas não é impossível com Evento sem término ou
posterior ao período.

## O que uma correção teria de respeitar

- **As datas publicadas não mudam.** O Cronograma é conteúdo normativo da versão consolidada. Nada se
  regrava, e o PDF continua dizendo o que disse (Constituição, Princípio II).
- **Separar a data prevista da situação efetiva.** A correção é de **leitura**: com o Edital em
  desfecho, nenhum Evento é dito "Acontecendo agora" nem é apresentado como o que vem a seguir. A data
  continua visível.
- **A forma de dizer é decisão de interface**, e há precedente: o Evento cancelado "é dito em texto,
  fora do nome riscado" (`_cronograma.html:31-34`, FR-766 da `047`). Opções, sem escolher:
  - (a) suprimir a marca de fase em todas as linhas, mantendo as datas;
  - (b) uma frase acima da lista: "Edital cancelado em dd/mm/aaaa. As datas abaixo são as publicadas
    e não se realizam.";
  - (c) as duas.
- **A mesma regra em todas as telas que leem `leitura.cronograma`**: página da seleção e
  acompanhamento. A Agenda da gestão (`101`) já tira o Edital cancelado (`interface/agenda.py:92`).
- **Sem acoplar à suspensão.** Quando a suspensão existir, ela será mais um desfecho ou estado que a
  mesma leitura consulta. A correção não deve presumir o desenho dela.

## Cobertura que falta

Não há teste que afirme a situação do Cronograma com o Edital cancelado.
`backend/tests/integration/portal/test_desfecho_publico.py` cobre a frase do desfecho, e não o
Cronograma. Uma correção pede o caso de regressão: cancelar no meio do período e afirmar que nenhuma
linha do Cronograma leva a marca "Acontecendo agora".
