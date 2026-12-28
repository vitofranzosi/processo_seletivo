# Quickstart: Central de captação (232)

## Quem vê

- **Pessoas**: o item "Central de captação" do menu da gestão, para quem tem o papel **Captação** ou **Gestor**. Cada uma vê a unidade em que está. O papel se
  concede em "Acessos da unidade".
- **Televisões**: o endereço com a chave. Não use o login de ninguém numa televisão.

## Ver em desenvolvimento

Entre na gestão pelo seletor com o papel Captação e abra "Central de captação". Sem seleção aberta, a tela diz isso. Envie uma inscrição pelo portal e veja o
número subir em até 10 segundos.

## O endereço da televisão

`https://<DOMINIO>/gestao/central-de-captacao/?chave=<CHAVE>&rodizio&unidade=cefor`

| Parte | O que faz |
|---|---|
| `chave=…` | abre a central. Some da barra de endereço, mas salve o endereço **com** ela: é o que reabre depois de limpar o navegador |
| `rodizio` | passa de tela a cada 15 segundos |
| `unidade=cefor` | só as seleções da unidade. Sem ela, aparecem as de todas |
| `editais=28/2026,58/2026` | só estes |

- **Escolha os editais.** O GPS não distingue seleção de estudantes de seleção de bolsistas ou tutores: sem escolha, entram todas.
- **O som** começa desligado, e o navegador só o libera depois de um clique.
- Para ligar sozinha, abra o navegador da televisão em modo quiosque com esse endereço.

## Ligar em produção

1. Obtenha a resposta que falta na spec: o encarregado de dados aceita os municípios (P-3). A meta de 4 por vaga (P-1) está decidida, e a procura não
   fica à vista de candidatos (P-2): ponha a televisão só em lugar de acesso restrito à equipe.
2. No nginx, acrescente o bloco `location ^~ /static/captacao/` (manual de implantação, §14). Sem ele, a página abre sem desenho.
3. Só se houver televisão, grave a chave num arquivo e aponte-o em `CENTRAL_DE_CAPTACAO_CHAVE_ARQUIVO`:
   `openssl rand -hex 32 | sudo install -m 640 -o root -g processoseletivo /dev/stdin /etc/processoseletivo/central-de-captacao.chave`
4. Ponha `CENTRAL_DE_CAPTACAO=true` e, se for o caso, `CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA`. Reinicie.
5. Conceda o papel Captação a quem for acompanhar.

**Trocar a chave** não pede reinício: grave outra no arquivo. As televisões com a antiga param na consulta seguinte.

## O que confirmar antes

- **A origem dos dois sons**, que vieram no protótipo sem indicação de licença.
- **Os limites municipais**, creditados ao IBGE por meio do projeto `geodata-br`.
