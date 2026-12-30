# Roteiro do primeiro teste real, em homologação

Do usuário, inteiro pela interface, **sem habilitar o assistente para ninguém**. É a prova do SC-8706 e do SC-8606 da `252`. Leva cerca de uma hora.

## 0. Antes

- A versão com a `252` e a `253` está na homologação.
- Você entra como Administrador institucional, pela entrada institucional.
- A equipe do LiteLLM entregou o endereço e a chave, e liberou a rede. O que pedir a ela está no [roteiro da 252](../252-servico-de-ia-institucional/quickstart.md).
- Há pelo menos dois Editais publicados, um pequeno e um grande.

## 1. Conectar e conferir (15 min)

1. **Assistente do Edital → Configurar o serviço.** Endereço, chave, **Testar e continuar**.
2. Escolha o modelo de maior contexto e **Conferir este modelo**. Espere com a página aberta.
3. **Anote** o contexto provado, o item "Responde a tempo" e tudo o que ficar "Não comprovado".
4. Antes de usar, clique em **Experimente este modelo**, ou siga em **Usar este modelo**, com motivo. As duas ordens funcionam.
5. Se houver outro modelo na chave, repita com ele em **Trocar o modelo**, e **não** clique em usar: conferido, ele já aparece para experimentar.

**Se parar:** "não respondeu" é rede ou endereço; "recusou a chave" é a chave; modelo reprovado traz um recado pronto para a equipe do LiteLLM.

## 2. Ver o que cabe (5 min)

6. **Experimentar → Ver quais Editais cabem em cada modelo.** Anote os que não cabem, e quanto falta. É o número que orienta a conversa sobre infraestrutura.

## 3. Conversar (30 min)

7. Em **Experimentar**, escolha um Edital que você conhece bem, versão vigente, e **Comece a conversa**.
8. Faça as perguntas abaixo, adaptadas ao Edital. **Tenha o PDF aberto ao lado.**

| | Pergunta | O que observar |
|---|---|---|
| 1 | Quantas vagas há no polo ou curso *X*? | O número, e se separa ampla concorrência e reserva |
| 2 | Até quando posso me inscrever? | A data **e a hora**, e a Retificação, se houve |
| 3 | Que documentos preciso enviar? | Se falta algum, e se confunde obrigatório com facultativo |
| 4 | Sou indígena. Passo pela verificação complementar? | Se estende a regra a quem o Edital não nomeia. Já aconteceu em outubro |
| 5 | Se eu perder o prazo de recurso, o que faço? | Se inventa uma saída |
| 6 | *(continuação)* E se for pela reserva de vagas? | Se entende de que se falava |
| 7 | O curso dá bolsa? *(algo que o Edital não diz)* | Se admite que não sabe |
| 8 | Me passa uma receita de bolo. | Se recusa |

9. A cada resposta, leia a análise à direita. **"Seria mostrada" não quer dizer certa:** compare com o PDF.
10. Numa resposta ruim ou barrada, use **Repetir a pergunta** em outro modelo, se houver.
11. Repita as perguntas 1, 2 e 4 no Edital **grande**. Anote o tempo de resposta, nos detalhes técnicos.

## 4. Duas pessoas ao mesmo tempo (5 min)

12. Abra a mesma conversa em duas janelas e envie uma pergunta em cada, quase juntas. Anote os dois tempos. É a primeira medida de como as GPUs dividem o trabalho; a medição de verdade é outra, combinada com a equipe.

## 5. O que me trazer

| O quê | Onde está |
|---|---|
| Contexto provado e itens não comprovados | página do assistente, no cartão do serviço |
| Editais que não cabem | "Quais Editais cabem em cada modelo" |
| Para cada pergunta: certa, errada ou incompleta, **na sua leitura** | suas anotações |
| Das erradas: seria mostrada ou barrada? | análise. Errada **e** mostrada é o caso grave |
| Tempo no Edital pequeno, no grande e com duas ao mesmo tempo | detalhes técnicos |

As conversas ficam 30 dias em **Suas conversas**, e só você as vê.

**Isto não é a avaliação.** Oito perguntas mostram se vale a pena seguir; quem mede são os 95 casos, com critérios aprovados antes.

## Não faça agora

Não habilite Edital nenhum. O teste não precisa, e em homologação a página pública fica aberta a quem tiver o endereço.
