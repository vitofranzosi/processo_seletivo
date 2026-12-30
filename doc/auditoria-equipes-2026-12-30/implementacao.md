# Equipe do Processo: o que foi entregue, e como se compara com o protótipo

30/12/2026. Medido na aplicação real, com entrada institucional simulada e dados fictícios: 42 pessoas, dois Editais, dez Etapas. Quem recebeu trabalho **não tinha papel nenhum**: entrou só pela comissão (249).

## Os números

| Jornada | Antes | Protótipo | Agora |
|---|---|---|---|
| Montar três pessoas em três Etapas | 13 cliques, 6 páginas | 5 | **6, numa página** |
| Pôr 19 pessoas nas três Etapas, com lista colada | 26 (20 pessoas, cinco Etapas) | 21 | **5** |
| Alterar a presidência | 6 cliques | 3 | **3** |
| Trocar um avaliador com quatro avaliações pendentes | 14 cliques, 8 páginas | 3 | **4** |
| Equipe a 375 px | sem lista compacta | 7.300 px com 26 pessoas | **3.403 px com 42** |

O clique a mais na troca é escolher a operação: o painel da pessoa mostra primeiro as três opções, e só abre a escolhida. O sexto clique da primeira linha é escolher quem preside. O protótipo marcava a primeira pessoa sozinho, e isso saiu por decisão. Na segunda linha as medidas não são do mesmo caso: a de antes punha pessoas diferentes em cada Etapa; a de agora põe todas nas mesmas, e ajusta na tabela.

## Quem designa

| Passo | Tela |
|---|---|
| Procura, escolhe várias, marca quem preside e as Etapas | [02](implementacao/02-montar-tres.png) |
| Cola uma lista; quem não pode entrar fica de fora, com o motivo | [01](implementacao/01-adicionar-por-lista.png) |
| Vê o que falta e ajusta na tabela | [03](implementacao/03-equipe-de-42.png) |
| Mudança por salvar, contada e com desfazer | [04](implementacao/04-mudancas-por-salvar.png) |
| Abre a pessoa e escolhe entre três opções | [16](implementacao/16-opcoes-da-pessoa.png) |
| Substitui, lendo antes o que acontece | [05](implementacao/05-substituir.png), [06](implementacao/06-substituida.png) |
| Altera a presidência sem tirar ninguém | [08](implementacao/08-presidencia.png) |
| Lê por responsabilidade | [09](implementacao/09-responsabilidades.png) |
| Reaproveita a equipe de outro Processo, com revisão | [10](implementacao/10-reaproveitar.png) |
| No celular | [11](implementacao/11-celular.png), [12](implementacao/12-celular-busca.png) |

## Quem recebe

- Olívia Castro, sem papel, assumiu as atribuições de Hugo. Ao entrar, viu "Avaliar 4 inscrições" em Minhas atividades ([07](implementacao/07-quem-recebe.png)).
- Hugo perdeu a página do Processo na ação seguinte (404). As duas avaliações que tinha concluído continuam valendo.
- André Paiva, só na comissão do PS-2026-020, viu só esse Processo. Os outros dois responderam 404.
- A administração de acessos suspendeu André só na unidade ([13](implementacao/13-acesso-da-pessoa.png), [14](implementacao/14-suspender-na-unidade.png)). A sessão dele estava aberta, e a ação seguinte já o levou a "Sem acesso" ([15](implementacao/15-quem-foi-suspenso.png)). A página da equipe passou a dizer isso, e quem reverte.

## O que mudou em relação ao protótipo

| Refinamento pedido | Como ficou |
|---|---|
| Presidência escolhida | Ninguém vem marcado, nem no reaproveitamento |
| Quatro operações distintas | O painel da pessoa mostra substituir, alterar a presidência e remover, e abre só a escolhida; a tabela é para a atuação |
| Células editáveis | Caixa sempre visível, linha e coluna em destaque, setas do teclado, cabeçalho e nomes fixos |
| Mudança por salvar | Contorno e ponto na célula, contagem, desfazer, e o aviso do navegador ao sair, trocar de Edital ou de vista |
| Homônimos | O e-mail aparece junto do nome em toda lista, escolha e conferência |
| Prontidão | Conta só quem tem conta e não está suspenso, e aponta a inscrição que ninguém pode avaliar, por impedimento |
| Formalização | A gestora não vê mais um botão que não pode usar; lê quem pode |

A tela real mostrou o que o protótipo escondia: com dez Etapas vazias, dez pendências iguais empurravam a tabela para fora da tela. Viraram uma linha por Edital.

## Os testes

- `test_equipe_do_processo.py`: 63 casos da página, inclusive os das duas telas substituídas e um para cada defeito achado na revisão de código.
- `test_jornada_da_equipe.py`: quatro jornadas em navegador, contando os cliques, com o teclado, o celular e a política de conteúdo.
- `test_acesso_pela_designacao.py`: 23 casos, com a varredura das rotas da gestão.
- `test_integridade_da_equipe.py`: a conferência de saída e a avaliação parada, agora nesta página.

## O que não foi provado

- A equipe do Cefor ainda não usou a página.
- A entrada foi com o provedor de homologação, e não com o diretório do Ifes.
- Leitor de tela: só a marcação foi conferida, e não o uso.
