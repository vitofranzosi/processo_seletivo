# Decisões e provas da 292

## D-001 — Um comando próprio, e não o de hoje repetido

Chamar `convocar_titulares` uma vez por lista geraria uma publicação por lista. Dentro de uma transação externa, o envio das mensagens correria com a trava do Processo presa, o que a `050` proíbe. O comando novo reserva uma chave, percorre as listas com `verificar_titulares` e `convocar_em_sequencia`, publica uma vez e só então envia. As regras continuam nas funções que já as têm.

## D-002 — Tudo ou nada

Classificar e definir vagas gravam lista por lista; convocar produz uma publicação oficial e mensagens que não voltam. A `050` (FR-864) já não deixa o ato de uma lista gravar metade. O que não entra é dito antes, na conferência.

## D-003 — A conferência assina o que mostra

Hoje a assinatura sob a trava cobre as pessoas, a apuração, a versão e a forma, e o prazo só é comparado antes dela. Aqui as duas conferências acontecem dentro do comando. A `277` ensinou que a mesma quantidade com outra pessoa precisa ser acusada.

## D-004 — A equivalência, medida

Em cópias do mesmo banco, com os mesmos certames fictícios. "Separado" chama o comando de hoje uma vez por lista; "conjunto" monta o ato com as funções existentes. A comparação é campo a campo, por pessoa.

| Certame | Comunicação | Convocações | Publicações | Consultas | Tempo |
|---|---|---|---|---|---|
| 44 inscrições, 3 listas | Mensagem | 16 e 16, iguais | 3 → 1 | 1.441 → 1.114 | 3,3 s → 2,6 s |
| O mesmo, 2 mensagens falham | Mensagem | 16 e 16, iguais; 14 publicadas nos dois | 3 → 1 | 1.367 → 1.039 | 2,7 s → 2,2 s |
| 44 inscrições, 3 listas | Publicação no GPS | 16 e 16, iguais; 16 avisos nos dois | 3 → 1 | 877 → 542 | 2,4 s → 1,9 s |
| 900 inscrições, 9 listas | Mensagem | 70 e 70, iguais | 9 → 1 | 5.359 → 4.258 | 7,8 s → 5,9 s |

Campos comparados: lista, inscrição, espécie, vencimento, número da chamada, explicação, apuração, ordem, corte, versão, autor, documentos pedidos e resultado da comunicação; e, por lista, quem fica a chamar e a conta das vagas. A confirmação repetida devolveu o primeiro resultado, sem gravar nada.

No certame de 900, a trava do Processo ficou 2,8 s no ato conjunto, e compor as prévias levou 1,5 s.

**Limites da prova.** O correio era o de desenvolvimento, sem demora de rede. Não foram medidos: 300 titulares de verdade, sorteio, publicação fora do GPS, pessoa em duas listas e recurso interposto. Estão nos testes que a implementação terá de trazer.

## D-005 — Os testes que a implementação terá de trazer

Uma lista e várias; dois cursos e polos no mesmo Edital; recurso aberto e recurso interposto; nota e sorteio; uma pessoa trocada com a mesma quantidade; duas mensagens que falham e o reenvio só delas; duplo clique e duas pessoas confirmando juntas; lista com pendência; pessoa em duas listas; os três meios de comunicar; 300 e 900 inscrições; e a comparação com o caminho lista a lista, como teste permanente.

## D-006 — O que não se faz

Motor de fluxo, permissão nova, tabela nova, rascunho de convocação, suplentes em conjunto.
