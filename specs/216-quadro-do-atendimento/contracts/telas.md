# Contrato das telas (216)

Os números são os do cenário dos 100. O [protótipo](../../../doc/auditoria-nao-atendimento-em-lote-2026-12-23/prototipo.html)
mostra a disposição; onde ele e este texto divergirem, vale este.

## 1. O quadro

Em "Acompanhar e conferir", antes do aviso de pendência, da página pública e do aviso dos convocados.

> **Atendimento à convocação**
> 100 pessoas convocadas, cada uma em um só grupo.

| Grupo | Título | Frase |
|---|---|---|
| `individual` | Decidir uma a uma | enviaram algo, ou pedem a decisão da comissão |
| `sem_envio` | Sem nenhum envio | cabem no registro em lote |
| `em_curso` | Prazo em curso | ainda podem enviar · *3 com trabalho da comissão* |
| `nao_iniciado` | Prazo não iniciado | a convocação ainda não foi comunicada |
| `decidida` | Decididas | já têm desfecho |

- O aberto se diz por `aria-current`, e não só pela cor.
- **Passos**, abaixo dos grupos, só os que têm alguém: *Conferir documentos 81 · Pronta para o desfecho 1 · Decidir o caso 2 ·
  Registrar a renúncia 1*. Na vista por passo: *"Conferir documentos, no recorte inteiro: 86 pessoas, de dois grupos."*
- **Contagem**: *"15 de 84 pessoas, pelo filtro. Limpar"*. Sem filtro: *"84 pessoas, na ordem em que foram convocadas"*.
- **Filtro ignorado**: *"O filtro por documento não vale mais: nenhuma pessoa deste grupo tem esse documento na lista."*
- **Vazio**: *"Ninguém neste filtro. Limpar"* e *"Ninguém nesta situação agora."*

### A matriz

Colunas: Candidato, uma por documento, Requerimento de Matrícula, Próximo passo. No cabeçalho, *"15 sem enviar"* e *"11
pendentes"*, os dois com link; sem falta, *"todos enviaram"*.

| Sinal | Marca | Palavra |
|---|---|---|
| `nao_enviado` | × vermelho, círculo tracejado | Não enviado |
| `pendente` | ! amarelo, quadrado | Pendente |
| `comecado` | … amarelo, tracejado | Só começado |
| `enviado` · `reenviado` · `aproveitado` | ↑ · ↻ · ⤷ azul | Enviado · Reenviado · Da inscrição |
| `conforme` | ✓ verde, cheio | Conforme |
| `facultativo` | ○ cinza | Facultativo |
| `a_verificar` | ? cinza | A verificar |
| `nao_se_aplica` | — cinza | Não se aplica |
| `nao_exigido` | — cinza, sem contorno | Não exigido |
| `sem_registro` | — cinza | Lista incompleta |

A marca é decorativa para o leitor de tela; a palavra é lida. A legenda traz só os sinais presentes.

### O que falta

Colunas: Candidato, Entrega (*"8 de 10"*), O que falta ou está pendente, Próximo passo. Os dois primeiros nomes à vista e *"e
mais 4"* recolhido. O Requerimento é um dos itens.

### Sem nenhum envio

> **15 pessoas não enviaram nada** do que foi pedido, e o prazo delas venceu.
> Botão: **Conferir o não atendimento das 15** · *Abre a conferência. Nada é gravado neste clique.*

O botão e a frase só para quem conduz. Tabela compacta: Nº, Candidato, Documentos, Requerimento.

### A ação de cada linha

| Passo | Quem pratica lê | Os demais leem |
|---|---|---|
| `conferir` | Conferir 5 → documentos | o passo, sem link recusado |
| `pronta` | Registrar desfecho → página da pessoa | Ver |
| `decidir` | Decidir → página da pessoa, com *entrega incompleta* ou *documentação desconforme* abaixo | Ver |
| `renuncia` | Registrar a renúncia → página da pessoa | Ver |
| demais | Ver | Ver |

## 2. A página da pessoa

1. *"← Voltar às 81 pessoas a conferir documentos"* e *"Pessoa 3 de 81"*, com anterior e próxima.
2. Nome, protocolo, Edital, Perfil, marco e lista.
3. **Próximo passo**, com a frase e a ação de hoje.
4. Resultado do ato, recusa e conferência do texto, quando houver, **antes** do passo.
5. Os itens pedidos: item, situação, motivo da pendência; e o caminho para conferir os documentos.
6. Os fatos: espécie, comunicação, página pública, vencimento, correção, desfecho, fundamento recolhido.
7. Os atos: o desfecho, aberto quando é o passo; depois, os excepcionais. Mesmos formulários e textos.

Depois do ato: *"Próxima: ‹nome›"* e *"Voltar à relação"*. Na última: *"Não há outra pessoa nesta relação."*

## 3. A conferência do lote

> **Registrar o não atendimento de 15 pessoas**
> Edital, Perfil, marco e lista. Confira e confirme: nada foi gravado até aqui.

| Resumo | Igual para todas | Variando |
|---|---|---|
| Quem entra | *15 pessoas. Não enviaram nada nesta convocação.* | — |
| Prazo | *Venceu em 22/01/2027, às 11h15. Mensagens enviadas em 23/12/2026, às 11h15.* | *Prazos diferentes: de 20 a 22/01/2027. O de cada pessoa está na lista.* |
| O que foi pedido | *5 documentos e o Requerimento.* Ver quais | *5 documentos e o Requerimento a todas; a 4, também outros.* |
| Quem fica de fora | *85 pessoas. 84 enviaram algo e se decidem uma a uma; 1 está com o prazo não iniciado.* | — |

**A lista**: Nº, Candidato (link), Documentos (*"0 de 5"*), Requerimento; Vencimento e Envio só quando variam. Havendo quem só
começou o Requerimento: *"2 pessoas começaram o Requerimento e não o enviaram. Rascunho não é envio, e elas continuam no
lote."*

**O painel**, nesta ordem:

1. **O que cada pessoa vai ler**: o texto composto e, recolhido, *Acrescentar uma frase (opcional)*, com *Atualizar o texto*.
2. **Ao confirmar · IRREVERSÍVEL**: cada pessoa recebe um desfecho, com o seu nome como autor; as 15 deixam de ocupar vaga, e as
   vagas voltam à fila; a apuração seguinte sai no mesmo ato, se nada mais mudou; ninguém é convocado, e nenhum e-mail sai.
3. **O aviso**: *O GPS só sabe do que foi enviado por ele. Se o Edital também recebe documentos em papel ou por outro canal,
   confira essas entregas antes de registrar.*
4. **Registrar o não atendimento das 15** e **Cancelar**.

*"Nenhum e-mail sai"* vale enquanto o desfecho não tiver aviso. Quando a `213` ou a `156` o criar, a frase muda com ele.

## 4. A razão da vaga

| Situação | Frase |
|---|---|
| até três, todas correndo | *há 2 pessoas chamadas para esta vaga, com prazo em curso: ‹nomes›* (a de hoje) |
| até três, com vencidas | *há 2 pessoas chamadas para esta vaga: ‹nome›, com prazo em curso; ‹nome›, com prazo vencido e sem desfecho* |
| mais de três | *há 85 pessoas chamadas para esta vaga: 1 com prazo em curso e 84 com prazo vencido e sem desfecho* |

O prazo não iniciado conta à parte: *"1 ainda não comunicada"*. Na convocação, na ocupação e no Centro, com o link *"Ver no
quadro"* para quem o alcança.
