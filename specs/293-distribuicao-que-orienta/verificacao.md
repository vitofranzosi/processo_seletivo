# Verificação: A distribuição que orienta

## PR 1

Medido em 01/01/2027, numa Etapa fictícia com 600 inscrições e 12 avaliadores, janela de 1280 × 900, servidor de desenvolvimento local.

| Com 380 avaliadas e 220 em avaliação | Antes | Depois |
|---|---:|---:|
| Altura | 5.009 px | 1.275 px |
| Palavras visíveis | 958 | 198 |
| Altura a 390 px de largura | 7.627 px | 2.514 px |
| A ação da vez, a partir do alto | 798 px, em branco, abaixo de dez números | 271 px |

| Nada distribuído | Antes | Depois |
|---|---:|---:|
| Altura | 4.344 px | 900 px |
| Palavras visíveis | 961 | 114 |

| Tarefa, a partir da tela | Antes | Depois |
|---|---:|---:|
| Achar a 412ª inscrição | 16 páginas | 3 gestos |
| Ver o que falta a um avaliador | 3 gestos, com o identificador exato | 1 clique |

Consultas: 35 com 3 ou com 25 inscrições, e 36 com busca. Sem rolagem lateral e sem erro de console nas duas larguras.

**Situações cobertas por teste:** ninguém designado; nada, parte e tudo distribuído; parte e tudo avaliado; concluída; Processo encerrado e cancelado; quem preside e avalia; quem saiu; três pareceres por inscrição; espera da Etapa anterior; ausência registrada; reavaliação por recurso; agenda em montagem; inscrições abertas; corte de um Perfil; vídeo não confirmado; impedida de consolidar. Em cada uma das que têm banco, a lista de atos e a ação destacada são comparadas com as do Centro.

## PR 2

| Tarefa | Antes | Depois |
|---|---:|---:|
| Distribuir 600 entre 12 ou 30 avaliadores | 14 ou 32 gestos | 2 |
| Passar 20 inscrições de um avaliador aos outros | 28 gestos, e 20 voltavam a quem as perdeu | 7, e nenhuma volta |
| Conferência para consolidar 380: altura até o botão | 24.158 px no total, com o botão no fim | 1.137 px |

**Os mesmos dados e as mesmas escolhas.** Um roteiro praticou os mesmos atos, pelas telas, no código da `main` e no desta branch, sobre cópias do mesmo banco, e comparou cada atribuição, impedimento e resultado. Deram iguais nos onze momentos:

- 600 inscrições entre 12 e entre 30 avaliadores; 20 retiradas de uma pessoa e divididas entre as outras; 15 retiradas e divididas entre todos;
- impedimento; redistribuição da impedida; distribuição manual de 20; consolidação de 40 pela seleção, e das 340 restantes.

**Os cenários pedidos**, cada um com teste:

| Cenário | Onde |
|---|---|
| Uma e duas avaliações por inscrição | `test_etapa_explicada.py`, `test_operacoes_da_distribuicao.py` |
| Agenda e bancas simultâneas | `test_distribuicao_por_sessao.py`, com as primeiras da sessão na ordem do horário |
| Avaliador que saiu da Etapa | os dois, no acompanhamento e na retirada |
| Avaliação iniciada e não concluída | a conferência da retirada diz quantas recomeçam |
| Impedimentos | a impedida não conta como quem pode receber de volta |
| Redistribuição parcial | só as retiradas, e as retiradas com inscrições novas no meio |
| Reavaliação por recurso | `test_etapa_explicada.py` |
| Seleção entre páginas e filtros | `test_jornada_da_selecao_entre_paginas.py`, no navegador |
| Mudança entre a conferência e a confirmação | `test_distribuicao.py` e `test_operacoes_da_distribuicao.py` |
| Processo encerrado | os dois |
| 600 inscrições, 12 ou 30 avaliadores | o roteiro acima |

**Não medido:** uso por pessoas do Cefor.
