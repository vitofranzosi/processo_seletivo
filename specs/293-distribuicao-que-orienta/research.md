# Decisões: A distribuição que orienta

Dois diagnósticos, de 01/01/2027, percorreram a tela com 23 e com 600 inscrições. Estudos e protótipos ficaram fora do repositório.

## D-001 — A derivação do Centro

`andamento.situacoes_da_etapa` já decide o que a Etapa pede, e a tela não a usava: o Centro dizia "Designar avaliadores" e a tela oferecia "Propor distribuição". Uma segunda regra na tela divergiria na primeira mudança. O leitor do Centro passa a aceitar **uma** Etapa, com o panorama que a tela já leu, e por isso não custa o Centro inteiro (370 a 870 ms, contra 70 a 100 ms da tela).

## D-002 — Três números

As duas faixas contavam a mesma população por dois ângulos, e quase todas as contagens eram zero. "Avaliada" é a inscrição com todas as avaliações previstas concluídas. A consolidada por ocorrência não foi avaliada nem está pendente, e aparece à parte.

## D-003 — Sem medir desempenho

O estudo propunha nomear quem tem o dobro da média. O usuário recusou: é uma regra arbitrária, e a tabela em ordem já mostra onde o trabalho está.

## D-004 — A regra da divisão

A menor carga projetada iguala o total recebido. Para redistribuir por atraso, igualar o que falta talvez sirva melhor, mas são critérios diferentes de justiça entre avaliadores. A pergunta à instituição: "ao redistribuir, a divisão deve igualar o total de cada avaliador ou o que ainda falta a cada um?"

## D-005 — A marca depois da retirada

Quem perde inscrições fica com o menor total e, marcado, as recebe de volta. Desmarcar sempre excluiria a pessoa, em silêncio, de inscrições novas. Restringir a proposta às retiradas mudaria o comando. Ficou a regra que se lê dos dados: sem marca só quando tudo o que falta saiu dela; nos outros casos, aviso e escolha.

## D-006 — O botão depois

É o princípio da `270`. O protótipo punha o botão antes das tabelas ao distribuir e ao retirar, e o usuário apontou a contradição.

## D-007 — A seleção à vista

A seleção que atravessa páginas é poderosa e fácil de esquecer. Por isso a barra diz quantas estão fora da página, e mostra quais são.

## D-008 — A Equipe

Trocar uma pessoa por outra, com tudo o que falta, já se faz em cinco gestos na Equipe (`250`). Um segundo caminho seria a mesma operação com duas conferências.

## D-009 — Consolidar

A palavra está no Centro, nas mensagens e no treinamento. Trocá-la é assunto de todas as telas.

## Achados da implementação

- **A inscrição sem avaliador que já tem resultado** (a ausência registrada) contava como "falta distribuir", no Centro e na tela: a conta era estimada pelo menor de dois totais. Passou a ser lida do banco, para os dois.
- **A proposta ainda a inclui.** `propor_rodizio` distribui toda inscrição com vaga, também a que já tem resultado. Mudar isso é mudar o comando (FR-20030), e fica registrado.

- **Retirar passa a usar a mesma seleção** de distribuir e consolidar. Havia uma segunda relação de caixas no fim da página, uma por avaliação. Onde há mais de um avaliador por inscrição, a tela pergunta de quem retirar. A rota continua aceitando a avaliação avulsa, que é como as paradas chegam.
- **Retirar avaliações avulsas de pessoas diferentes**, com mais de um avaliador por inscrição, passou de um envio a um por pessoa. A rota continua aceitando o conjunto misto.
- **De quem saiu, só a retirada mais recente conta**, e só de quem ainda pode receber: não a de quem já a tem de volta, está impedido, já a concluiu ou conheceu o parecer alheio.
- **Sem marca só quando os outros preenchem as vagas.** Com duas avaliações por inscrição, desmarcar quem as perdeu podia deixar a proposta vazia.
- **Só o ato praticado sobre a seleção a encerra.** Confirmar a distribuição automática ou retirar as paradas não mexe nela. Num lote em que parte foi recusada, a seleção termina, e a mensagem diz quais ficaram.
- **A inscrição cancelada continua na relação da seleção**, com o aviso: é ela que faz o envio inteiro ser recusado.
- **A aba guarda identificadores**, e não nomes. "Ver selecionadas" pergunta os nomes ao servidor.
- **`propor_rodizio` devolve também os pares** que já calculava, para a conferência dizer quantas voltam. Nada muda no que se propõe ou se grava.
- **A mensagem do lote dizia o motivo sem dizer de quem**, na consolidação e na ocorrência: o modelo lia um campo que não existia. Corrigido junto.

## Requisitos revistos

- `079`, FR-1785 e FR-1786: os lugares da Etapa saem da faixa do alto e vão para "Precisa fazer outra coisa?"; as ações mudam de lugar, e não de alcance.
- `012`, FR-014: o que falta continua antes do detalhe, agora como situação e três números.
- `013` e `165`: as contagens por prontidão continuam, como opções do filtro da lista.
- `081`, FR-1828: "Consolidar as prontas" vira a ação principal quando é ela que o Centro indica. Nos outros casos, continua secundária. A marca "irreversível" continua nos dois.
- `225`, FR-12766, e `082`, FR-1844: na conferência da consolidação, "Não há desfazer" passa a vir depois do alcance, logo antes do botão (D-006).
- `013`, FR-018: todas as inscrições continuam na conferência; as que não cabem à vista ficam recolhidas.
