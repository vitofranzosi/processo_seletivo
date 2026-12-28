# Quickstart: Central de captação (232)

## Ver em desenvolvimento

Com o servidor no ar, abra `/central/`. Sem seleção aberta, a tela diz isso. Envie uma inscrição pelo portal e veja o número subir em até 10 segundos.

## O endereço da televisão

| Endereço | O que mostra |
|---|---|
| `/central/` | todas as seleções abertas ou suspensas |
| `/central/?editais=28/2026,58/2026` | só estas |
| `/central/?rodizio&editais=28/2026,58/2026` | só estas, passando de tela a cada 15 segundos |
| `/central/?rodizio&unidade=cefor` | só as da unidade |

- **Escolha os editais.** O GPS não distingue seleção de estudantes de seleção de bolsistas ou tutores: sem escolha, entram todas.
- **Diga a unidade** quando mais de uma usar o GPS: cada uma pode ter o seu Edital 28/2026.
- **O som** começa desligado, e o navegador só o libera depois de um clique.
- Para ligar sozinha, abra o navegador da televisão em modo quiosque com o terceiro endereço.

## Ligar em produção

1. Obtenha as três respostas da spec: a meta é oficial (P-1), a procura pode ficar à vista durante as inscrições (P-2) e o encarregado de dados aceita os
   municípios (P-3).
2. **Antes da chave**, instale no nginx os blocos `location ^~ /central/` e `location ^~ /static/captacao/` (manual de implantação, §14), com a rede das
   televisões. Num servidor já configurado eles não existem, e sem o primeiro a página fica aberta à internet.
3. Ponha `CENTRAL_DE_CAPTACAO=true` e, se for o caso, `CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA`. Reinicie.
4. De fora da rede, confira que `/central/` é recusada.

## O que confirmar antes

- **A origem dos dois sons**, que vieram no protótipo sem indicação de licença.
- **Os limites municipais**, creditados ao IBGE por meio do projeto `geodata-br`.
