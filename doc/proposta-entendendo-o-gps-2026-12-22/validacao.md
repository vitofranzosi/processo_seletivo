# Conferência do protótipo contra a implementação

*22/12/2026, `main` em `97c7b486`. Leitura de código e de template; nada foi executado contra um banco,
e nenhuma tela do GPS foi aberta para esta conferência.* Os caminhos são relativos a
`backend/processo_seletivo/`.

## Como foi feita

Dois levantamentos independentes, um dos papéis e outro do ciclo, cada um com arquivo e linha. Os
pontos que sustentam os diagramas foram relidos depois, direto no código: são os marcados com ✔. Os
demais vêm do levantamento e não foram relidos um a um.

## Papéis, vínculos e tarefas

| O protótipo diz | Onde o código confirma | |
|---|---|---|
| Dez papéis de operação, com estes nomes | `interface/identidade.py`, `PAPEIS` (linhas 31 a 172) | ✔ |
| A frase de cada papel | `interface/identidade.py`, `DESCRICOES` (179 a 201) | ✔ |
| Integrante, Administrador de acessos e Administrador institucional | `seguranca/acessos.py` (29 a 65) | ✔ |
| Presidir não é papel, e nenhum papel o concede | `comissoes/domain/autorizacao.py` (46 a 52) | ✔ |
| Conduzir: a permissão de gerir a comissão **ou** a presidência deste Processo | `comissoes/domain/autorizacao.py`, `pode_gerir_comissao` (81 a 97) | ✔ |
| Avaliar exige alocação à Etapa e inscrição atribuída | `avaliacoes/domain/autorizacao.py` (42 a 53); `comissoes/domain/autorizacao.py` (161 a 185) | |
| Conferir documentos: quem conduz, ou o membro alocado à conferência | `comissoes/domain/autorizacao.py`, `BASES_DA_CONFERENCIA` | ✔ |
| Formalização sem designação não abre nada | `formalizacao/domain/autorizacao.py` (77 a 100) | |
| Quem designa: a presidência ou quem administra os acessos | `interface/andamento.py`, `PAPEIS[ACESSOS]` | ✔ |
| Ninguém elabora, homologa e publica sozinho | `publicacoes/application/publish_edital.py` (882 a 887) | ✔ |
| Quem participou do resultado não julga | `recursos/domain/elegibilidade.py` (35 a 100) | |
| A condução só entra na lista do Gestor onde ninguém preside | `interface/atividades.py` (1414 a 1417) | ✔ |
| Ninguém concede o próprio papel; o motivo é obrigatório | `seguranca/application/acessos.py` (139 a 188) | |
| O candidato não é papel da gestão | `portal/identidade.py` (3 a 7) | |

## As oito fases e os nomes dos atos

| O protótipo diz | Onde o código confirma | |
|---|---|---|
| Oito fases, com estes nomes e estas perguntas, em três grupos | `interface/conceitos.py`, `FASES` e `GRUPOS` (46 a 70) | ✔ |
| "Classificar a lista", "Definir até onde se chama", "Definir quem ocupa cada vaga", e o termo do GPS de cada um | `interface/conceitos.py`, `CONCEITOS`; `doc/decisao-um-nome-para-cada-ato-2026-12-22.md` | ✔ |
| Limite e ocupação são da fase Vagas; conferência, da Convocação; recurso e instrução, de Resultado e recursos; a passagem ao setor, da Conclusão | `interface/centro.py` (42 a 75) | ✔ |
| Os estados do Edital: Em elaboração, Em revisão, Homologado, Publicado, Encerrado | `interface/views.py`, `ETAPAS` (4301 a 4307) | ✔ |
| Os nove passos da composição | `interface/views.py` (1357 a 1381) | ✔ |

## As frases dos atos

A seção "Os atos, um a um" não tem redação própria: `prototipo/atos.py` lê `CONCEITOS` e `JARGAO` de
`interface/conceitos.py` e grava o nome, o termo do GPS e as três frases de cada ato. O que é do
protótipo é o agrupamento, a fase e quem pratica.

| O protótipo diz | Onde o código confirma | |
|---|---|---|
| Relação, semente, sorteio e ordem são da fase Classificação; limite e ocupação, da fase Vagas | `interface/centro.py`, `_DO_TIPO` (37 a 46) | ✔ |
| Avaliar a Etapa é da fase Avaliação; conferir, da Convocação; recurso, de Resultado e recursos | `interface/centro.py`, `_DA_NATUREZA` (62 a 76) | ✔ |
| O "no GPS: …" só no jargão, e nunca quando repete o nome | `interface/conceitos.py`, `JARGAO` e `repete_o_termo` | ✔ |
| A comunicação da convocação inicia o prazo, por publicação ou por mensagem | `convocacao/domain/vocabulario_do_canal.py` (1 a 12) | ✔ |
| Congelar exige inscrições encerradas; a semente, relação já congelada | `sorteios/application/relacao.py` (89 a 107); `sorteio.py` (296 a 301) | |

## Os passos dos três diagramas

A citação de cada caixa está no comentário da linha dela, em `prototipo/raias.py`.

| Passo | Quem, no protótipo | Onde o código confirma | |
|---|---|---|---|
| Criar o Processo e o primeiro Edital | Gestor | `processos/application/commands.py` (16, 80) | |
| Compor; submeter para revisão | Elaborador | `editais/application/draft.py` (236); `publicacoes/application/publish_edital.py` (612) | |
| Homologar, ou devolver com motivo | Homologador | `publish_edital.py` (701, 762) | |
| Publicar o Edital; o Processo fica ativo | Publicador | `publish_edital.py` (853; 994 a 1021) | |
| Publicar as inscrições: devida depois do período, e nada espera por ela | Publicador | `interface/andamento.py`, `situacoes_da_publicacao_das_inscricoes` | ✔ |
| As três naturezas: recebidas, preliminar da análise, homologação | — | `divulgacao/models.py` (255 a 264) | ✔ |
| Distribuir, consolidar, classificar, limite, ocupação, convocar, desfecho | Quem conduz | os comandos passam por `comissoes/application/__init__.py`, `comando_de_comissao` | |
| Publicar a lista de convocados é de quem conduz, e não do Publicador | Quem conduz | `convocacao/application/publicar.py` (340) | ✔ |
| Divulgar o resultado | Publicador | `divulgacao/application/publicar.py` (`resultado:publicar`) | ✔ |
| Preliminar e definitivo são naturezas da divulgação | — | `divulgacao/models.py` (28 a 32) | ✔ |
| Admitir e decidir o recurso; as quatro decisões | Julgador | `recursos/application/admitir.py`, `julgar.py`; `templates/interface/recurso.html` (204 a 233) | ✔ |
| Instruir o recurso é de quem conduz | Quem conduz | `recursos/application/instruir.py` (225) | ✔ |
| O definitivo não é pré-requisito do limite, das vagas nem da convocação | — | `interface/conceitos.py`, `CONCEITOS[RESULTADO]` | ✔ |
| Os sete desfechos; aceite ocupa | — | `convocacao/models.py` (244 a 252) | ✔ |
| O GPS termina ao disponibilizar os documentos ao setor | — | `interface/conceitos.py`, `LIMITE_DA_PASSAGEM` | ✔ |
| Encerrar o Edital; o que impede | Gestor | `interface/atos.py` (124); `processos/application/pendencias_do_edital.py` (151 a 293) | |

## Os desenhos de Edital

| O protótipo diz | Onde o código confirma | |
|---|---|---|
| Os nomes dos modelos citados | `editais/referencia/catalogo.py` (119 a 350) | ✔ |
| A chamada pública por sorteio não tem Etapa | `editais/referencia/modelos/chamada-publica-por-sorteio/v1.json` (`stages` vazio) | ✔ |
| A Etapa termina com pontuação ou com decisão | `avaliacoes/domain/formas.py` (28, 29) | ✔ |
| A Etapa com decisão é sempre eliminatória | `templates/interface/compor_etapas.html` (56) | ✔ |
| Nenhum dos seis modelos tem duas Etapas pontuadas | leitura dos seis `v1.json`, pelo levantamento | |
| Recurso deferido depois do limite para a Etapa seguinte | Receita 5 da Documentação | |

## O que não foi confirmado

- **Nada foi visto em tela.** Os rótulos vêm de código e de template. A fase 2 deveria conferir as
  páginas num cenário de treinamento, como os tutoriais do Guia.
- **O candidato não registra o próprio aceite.** O desfecho é comando de quem conduz
  (`convocacao/application/desfechar.py`, 73), mas as rotas do portal não foram varridas uma a uma.
- **Não há ato de homologar o resultado final.** Não foi encontrado; a busca não foi exaustiva.
- **A fase do Exportador de matrículas.** O protótipo diz "depois das convocações"; não há linha no
  Centro que o ponha numa das oito fases.
- **O exemplo é fictício.** As posições de Ana, o recurso de Bruno e os números da convocação ilustram
  a regra, e não saíram de uma execução.

## Divergências achadas na Documentação atual

Registros, fora do escopo desta fase.

1. **Quatro fases na Documentação, oito no Centro** ("O ciclo de vida de um Edital").
2. **A tabela de papéis** de *Quem pode fazer o quê* não traz `comunicado:elaborar`,
   `comunicado:publicar` nem `inscricoes:suspender`, que estão em `interface/identidade.py`.
3. **"Instruir recurso exige dois papéis"**, na mesma página: a `197` deu tela própria à instrução, sem
   exigir o Julgador (`interface/instrucao_do_recurso.py`).
4. **Os nomes dos atos** da decisão de 22/12 chegaram às páginas de referência pelo #686, mas não
   aos dois trechos de *Início*: o ciclo ainda diz "Ordenar", "Cortar" e "Apurar vagas", e os cartões
   de conceitos, "Ato de ordenação". *(Corrigido em 22/12: a primeira versão desta linha dizia que os
   nomes não tinham chegado à referência, e isso estava errado.)*
