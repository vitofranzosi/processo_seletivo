# Quickstart: Central de captação (232)

## Quem vê

- **Pessoas**: o item "Central de captação" do menu da gestão, para quem tem o papel **Captação** ou **Gestor**. Cada uma vê a unidade em que está. O papel se
  concede em "Acessos da unidade".
- **TVs**: um link próprio para cada aparelho, que o Gestor cria pela tela. Não use o login de ninguém numa TV.

## Ver em desenvolvimento

Entre na gestão pelo seletor com o papel Captação e abra "Central de captação". Sem seleção aberta, a tela diz isso. Envie uma inscrição pelo portal e veja o
número subir em até 10 segundos.

## O link da TV

Na central, o Gestor escolhe *"Mostrar numa TV"*, dá um nome ao aparelho, marca os Editais e o rodízio e copia o link. Os passos estão no
[quickstart da `234`](../234-link-da-tv/quickstart.md).

- **Escolha os Editais.** O GPS não distingue seleção de estudantes de seleção de bolsistas ou tutores: sem escolha, entram todas.
- **O som** começa desligado, e o navegador só o libera depois de um clique.
- Para ligar sozinha, abra o navegador da TV em modo quiosque com esse link.

## Ligar em produção

1. Obtenha a resposta que falta na spec: o encarregado de dados aceita os municípios (P-3). A meta de 4 por vaga (P-1) está decidida, e a procura não
   fica à vista de candidatos (P-2): ponha a televisão só em lugar de acesso restrito à equipe.
2. No nginx, acrescente o bloco `location ^~ /static/captacao/` (manual de implantação, §14). Sem ele, a página abre sem desenho.
3. Ponha `CENTRAL_DE_CAPTACAO=true` e, se for o caso, `CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA`. Reinicie.
4. Conceda o papel Captação a quem for acompanhar. O link das TVs, quem cria é o Gestor, pela tela.

## O que confirmar antes

- **A origem dos dois sons**, que vieram no protótipo sem indicação de licença.
- **Os limites municipais**, creditados ao IBGE por meio do projeto `geodata-br`.
