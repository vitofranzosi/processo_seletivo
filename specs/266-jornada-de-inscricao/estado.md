# Estado da 266

**Implementada em 31/12/2026, em PR próprio, sem merge.** Uma app nova (`jornada_de_inscricao`), uma migration e duas tabelas, nenhuma append-only. Ligada fora de produção; **em produção nasce desligada, à espera do encarregado de dados** ([dados-pessoais.md](dados-pessoais.md)).

## A prova pelas telas

As 26 pessoas da auditoria, agora com a medição do produto (`prova/prova_da_jornada.py`):

| | Clique | E-mail | Código | Dados | Abriu | Enviou |
|---|---:|---:|---:|---:|---:|---:|
| O roteiro | 26 | 23 | 21 | 18 | 17 | 10 |
| O GPS | 27 | 23 | 21 | 18 | 17 | 10 |
| Depois de fechar tudo | 27 | 23 | 21 | 18 | 17 | 10 |

A jornada a mais é de quem fechou o celular antes do e-mail e recomeçou no computador.

## O custo, medido em 31/12/2026

Num computador de desenvolvimento, com o servidor e os clientes no mesmo processo (`prova/prova_de_volume.py`):

| | Medida |
|---|---|
| O primeiro clique, uma pessoa por vez | cerca de 5 ms a mais |
| O primeiro clique, oito pessoas juntas | cerca de 20 a 30 ms a mais, e 400 de 400 gravados |
| O clique com a tabela travada | menos de 1 segundo, e a pessoa segue |
| O clique durante a limpeza | até 0,15 segundo, nenhum perdido |
| Ler 20 mil jornadas | 0,4 segundo |
| Fechar 6 mil jornadas | 0,6 segundo |

O clique só paga isso uma vez por vaga: os seguintes não leem o Edital. **Não medido:** o servidor de produção, com o gunicorn e a rede de verdade.

## A conferência

Uma revisão independente do código achou onze pontos com os testes verdes, nove deles reproduzidos; dez foram corrigidos, e o do período reaberto depois do fechamento ficou declarado na spec. A suíte inteira rodou antes dessas correções, com seis falhas que também acontecem na `main` sem esta mudança: um teste com o ano de 2026 escrito à mão, rodado com o UTC já em 2027. Sobre o código final, quem roda a suíte inteira é o CI do PR.

## O que falta

1. A resposta do encarregado, e ligar em produção **antes** de abrir as inscrições do primeiro Edital.
2. Reduzir ou confirmar os 30 dias com o que o primeiro Edital mostrar.
3. O Edital com menos de cinco inscrições enviadas não mostra a jornada, pela regra da `100`, mantida nesta entrega. O [estudo](../../doc/estudo-jornada-em-edital-com-poucas-inscricoes-2026-12-31.md) propõe como mudar.
4. Novidades e Visão do Sistema, depois do merge.
