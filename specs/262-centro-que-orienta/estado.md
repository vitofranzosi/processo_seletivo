# Estado da 262

**Implementada em 31/12/2026 e mergeada no mesmo dia (#833); nenhuma migration, permissão, rota ou consulta nova.** A página do Edital lista cada ação uma vez, ao lado das outras operações, e só abre uma fase quando a pessoa a escolhe.

Medido no sistema, antes e depois:

| Cenário | Palavras | Altura a 1280 | Altura a 390 |
|---|---|---|---|
| Papel único, 2 ações | 826 → 575 | 3.106 → 2.409 | 6.293 → 4.483 |
| Vários papéis, 6 ações (Cefor) | 990 → 531 | 3.630 → 2.389 | 7.192 → 4.590 |
| Sem ação | 507 → 327 | 2.273 → 1.534 | 4.171 → 2.656 |
| 24 vagas, 96 listas, 45 ações | 14.185 → 1.149 | 39.432 → 4.238 | 62.445 → 7.830 |

- **Celular.** O botão das ações está na primeira tela, a 362 pixels no caso do Cefor. A primeira ação em si continua a cerca de 1.600, porque o mapa vem antes dela.
- **Destinos e contagens.** Em 30 Editais com seis identidades, nenhum destino se perdeu, e o número de ações do topo, do mapa e do cartão é o mesmo em todas as páginas.
- **Desempenho.** As mesmas consultas de antes: 110 no C18 e 846 no Edital de 24 vagas. A página ficou 40% mais leve no grande.

Telas em [capturas/](capturas/), com dados fictícios. O Edital de 24 vagas foi montado num banco descartável, com 63 inscrições em seis cursos e quatro polos.

**Achado, não tratado aqui.** As 846 consultas do Edital grande já existiam, e vêm da derivação do andamento, que lê cada vaga e cada lista à parte. A página responde em cerca de 0,8 segundo; com mais vagas, cresce na mesma proporção.

Novidades e Visão do Sistema descrevem a 262 desde 31/12/2026. Falta o uso pela equipe do Cefor.
