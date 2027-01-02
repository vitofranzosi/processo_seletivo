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

Com a lista aberta na página de um avaliador, a tela tem 3.896 px: a seleção e a retirada são do PR 2. Consultas: 35 com 3 ou com 25 inscrições, e 36 com busca. Sem rolagem lateral e sem erro de console nas duas larguras.

**Situações cobertas por teste:** ninguém designado; nada, parte e tudo distribuído; parte e tudo avaliado; concluída; Processo encerrado e cancelado; quem preside e avalia; quem saiu; três pareceres por inscrição; espera da Etapa anterior; ausência registrada; reavaliação por recurso; agenda em montagem; inscrições abertas; corte de um Perfil; vídeo não confirmado; impedida de consolidar. Em cada uma das que têm banco, a lista de atos e a ação destacada são comparadas com as do Centro.

**Não medido:** uso por pessoas do Cefor.
