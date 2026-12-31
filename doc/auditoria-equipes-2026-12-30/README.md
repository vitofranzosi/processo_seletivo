# Auditoria: composição e gestão das equipes de um Processo Seletivo

30/12/2026, sobre a `main` em `ca30400b`. Este arquivo é a primeira rodada, só investigação e protótipo.

> **Depois dela, em 30/12, o usuário separou o trabalho em três frentes:**
> 1. **Correções**: especificadas e implementadas na [`248`](https://github.com/vitofranzosi/processo_seletivo/tree/main/specs/248-integridade-da-equipe).
> 2. **Página "Equipe do Processo"**: direção aprovada, com [segunda rodada do protótipo](rodada-2.md) à espera de validação. A alternativa C foi dispensada.
> 3. **Acesso pela designação**: [proposta](proposta-acesso-pela-designacao.md), à espera de aprovação específica.

**Abra o protótipo:** [prototipo.html](prototipo.html) (um arquivo, dados fictícios, sem servidor).

## Resposta curta

**Hoje o administrador não consegue montar a equipe sem entender a arquitetura de permissões.** Ele pode terminar tudo, ver "3 Etapas com equipe", e ninguém da equipe conseguir entrar no GPS.

A recomendação é a **alternativa B**: uma página "Equipe do Processo", no lugar das telas Comissão e Alocação por Etapa. Ela começa pela correção de cinco defeitos, que valem por si e podem sair antes.

| Pergunta | Hoje | Na B |
|---|---|---|
| Quem está trabalhando? | Comissão, em cartões: 4.736 px de altura com 42 pessoas | primeira linha da página |
| Quem faz o quê? | bloco fechado no meio do Centro, um Edital por vez | a lista principal, todos os Editais |
| O que falta? | nenhum lugar responde por inteiro, e um deles responde errado | "Falta resolver", com quem resolve |

## 1. Como funciona hoje

### Quem atribui quem

| Atribuição | Quem pode | Onde | Alcance | Depende de |
|---|---|---|---|---|
| Acesso à unidade ("Integrante da unidade") e papéis (Publicador, Julgador de recursos, Formalização…) | Administrador de acessos | Acessos | unidade inteira | a pessoa ter entrado uma vez |
| Presidência e membros | Gestor, ou quem preside | Comissão | **o Processo**, com todos os Editais | nada, nem o acesso |
| Avaliador de Etapa | Gestor, ou quem preside | Alocação por Etapa | uma Etapa de um Edital | Edital **publicado** e comissão com presidência |
| Conferente dos documentos da convocação | Gestor, ou quem preside | rodapé de Alocação por Etapa | Edital, ou um Perfil | Edital que pede documento na convocação |
| Inscrições de cada avaliador | Gestor, ou quem preside | Distribuição da Etapa | inscrição | alocação à Etapa |
| Quem recebe a formalização | Quem preside, ou Administrador de acessos. **O Gestor não** | Documentos para a formalização, ou Acessos | Edital, com Perfis opcionais | a pessoa ter o papel Formalização |

São **cinco telas e três competências diferentes**. Não existe um "Administrador da Unidade" que faça tudo: o Gestor monta a comissão, o Administrador de acessos abre a porta.

### O que já funciona bem, e deve ficar

- A matriz pessoa × Etapa, com cabeçalho e nomes fixos, é boa para alocar muita gente.
- A inclusão em lote confere a lista inteira antes de gravar.
- O sistema recusa deixar a comissão sem presidência quando há Etapa alocada, e diz o que fazer.
- "Minhas atividades" resolve a outra ponta: com acesso, o avaliador vê "Avaliar 4 inscrições" e o botão.
- "Quem faz o quê" (161) já sabe ler todas as bases. A B reaproveita essa leitura.

## 2. Problemas

### Graves

| # | O que acontece | Evidência |
|---|---|---|
| **G1** | **Quem entra na comissão pode não conseguir entrar no GPS, e nenhuma tela da equipe avisa.** Marta foi posta na presidência e André entre os membros. Os dois entraram com a conta institucional e leram "Sem acesso vigente". Falta o papel "Integrante da unidade", dado em outra tela, por outra pessoa. Enquanto isso, o Centro dizia "Quem pode: Marta Azevedo (presidência)". No seletor de demonstração isso não aparece. | [tela](capturas/atual/30-minhas-andre.png) |
| **G2** | **Remover um avaliador deixa o trabalho dele parado, e o Centro aponta a pessoa errada.** Rui saiu com 4 avaliações pendentes: um clique, sem confirmação nem aviso. O Centro passou a dizer que quem pode concluí-las é André, que tem zero. A Distribuição conta "0 sem avaliador". Só uma lista chamada "Atribuições órfãs", no meio dela, revela o caso. | [removido](capturas/atual/51-removido.png), [distribuição](capturas/atual/52-distribuicao-orfas.png) |
| **G3** | **O conselho para consertar o G2 não funciona.** A tela diz "Devolva a alocação". Rui foi incluído e alocado de novo: voltou com 0 atribuições, e as 6 continuaram órfãs. A lista ainda mistura as 2 já concluídas. | [tela](capturas/atual/53-rui-readicionado-orfas.png) |
| **G4** | **Quem é digitado pelo nome vira um membro que nunca entra, idêntico ao verdadeiro.** Há um aviso na conferência, mas depois ficam dois "André Paiva" iguais na comissão, na matriz e na conferência. No teste, o alocado às três Etapas foi o falso. | [comissão](capturas/atual/14-comissao-montada.png), [matriz](capturas/atual/15-alocacoes-3etapas.png) |
| **G5** | **Quem sai da comissão continua listado como conferente dos documentos.** A pessoa perde o acesso, mas a tela diz que há alguém conferindo. A remoção desfaz as alocações às Etapas e esquece esta. | [tela](capturas/atual/55-conferencia-fantasma.png) |

### Médios

| # | O que acontece |
|---|---|
| M1 | **Não é evidente por onde começar.** Num Processo sem comissão, "Minhas atividades" pede para constituí-la. A página do Processo diz "Nenhuma ação sua". O Centro diz que quem resolve é "quem conduz a seleção", à própria gestora, a quem o cabeçalho diz "Você conduz a seleção". |
| M2 | **Não se acha pessoa pelo nome** ao montar a comissão; só pelo e-mail exato. Na tela de Acessos, a busca por nome existe. |
| M3 | Ao cancelar a conferência, o que foi digitado se perde. |
| M4 | Filtrar a matriz com marcações não salvas descarta as marcações, sem aviso. |
| M5 | O número de avaliações por inscrição que o Edital pede não aparece na alocação. Uma pessoa só numa Etapa que exige duas conta como "Etapa com equipe". |
| M6 | A conferência dos documentos fica no fim da página de Alocação por Etapa, abaixo de 42 linhas. |
| M7 | A seção "Quem faz o quê" fica fechada, a 1.777 px do topo, e repete "(alocação à Etapa · nada pendente)" a cada nome. |
| M8 | Ninguém é avisado de que foi incluído, alocado ou retirado. |

### Leves

Incluir em lote e alocar à conferência não dão mensagem de sucesso. Os textos usam "identificador institucional", "órfãs" e "base". O filtro por avaliador na Distribuição exige o identificador exato, que nenhuma tela mostra. No celular, a comissão de 42 tem 10.067 px.

### Regras, à parte

Não são defeito de tela, e o protótipo não as muda.

- **R1.** Integrar a comissão não dá acesso à unidade. Foi decidido na `106`, e é a causa do G1.
- **R2.** A alocação só existe depois de o Edital ser publicado. As pessoas podem entrar antes; as funções, não.
- **R3.** O avaliador é alocado à Etapa inteira, e não a um curso. Num Edital com vários Perfis, a "banca de Pedagogia" não existe no GPS, e a Distribuição não filtra por Perfil.
- **R4.** O texto da comissão gravado para quem nunca entrou não se liga à conta depois; é preciso incluir de novo.

## 3. Simulações

| Pedido | Como foi feito | Resultado |
|---|---|---|
| Processo simples, equipe pequena | do zero, como gestora | G1, G4, M1 a M3 |
| Várias Etapas e bancas distintas | 2 Editais, 10 Etapas | matriz com 1.446 px de largura numa janela de 1.280; rola de lado |
| Múltiplos cursos ou perfis | lido no código aqui; montado na tela na [segunda rodada](rodada-2.md) | R3, confirmada |
| Equipe numerosa | 42 pessoas | páginas abrem em menos de 0,1 s; o problema é achar, não esperar |
| Mais de uma função | Caio e Clara em duas Etapas; julgadora levada até a conferência de inclusão | aceito, sem nenhum sinal. Se avaliar, a julgadora fica impedida de julgar recurso contra aquele resultado, e só descobre lá |
| Substituição no meio | Rui, com 4 pendentes e 2 concluídas | G2, G3, G5 |
| Equipe incompleta | 2 Etapas sem ninguém | a matriz mostra; o Processo, não |
| Documental e formalização | presidência designou Rita; Rita entrou | funciona; o Gestor só lê, e a tela diz quem designa |
| A outra ponta | André, Rui, Marta e Rita | boa, depois de resolvido o acesso |

### Custo de cada operação

"Hoje" foi medido na tela real; as propostas, no protótipo. Partem da tela da comissão ou da equipe.

| Operação | Hoje | B | C |
|---|---|---|---|
| Presidência + 2 avaliadores em 3 Etapas | 13 cliques, em 2 telas e 2 conferências (contados no roteiro da tela) | 11 cliques, 1 página e o formulário | — |
| Dar acesso às pessoas | +5 cliques e 2 campos **por pessoa**, por outra pessoa. Com 42: 210 cliques | igual, com o pedido pronto | nenhum, se a regra mudar |
| Repetir a equipe do ano anterior | não existe | 3 cliques | 5 cliques |
| Trocar quem está no meio da avaliação, por alguém da comissão | 14 cliques, passando por comissão, alocação, retirada e distribuição | 4 cliques | usa a B |

Na montagem simples, o ganho em cliques é pequeno. **O ganho grande está na substituição, no reaproveitamento e em não errar em silêncio.**

## 4. Alternativas

| | A. Refinar | B. Página da equipe | C. Montagem guiada |
|---|---|---|---|
| O que é | as mesmas telas, com avisos, conferência ao remover e situação de cada pessoa | uma página com duas leituras, por responsabilidade e por pessoa | quatro passos no primeiro dia |
| Resolve | G1 (avisa), G2 a G5, M3, M5 | tudo da A, e M1, M2, M6 e M7 | tudo da B, e G1 na raiz |
| Não resolve | continua espalhado; trocar alguém segue manual | o acesso ainda depende de outra pessoa | serve uma vez; depois é a B que trabalha |
| Regra nova | nenhuma | a busca por nome (decisão 2) | R1 e R2 mudam; e-mail novo |
| Tamanho | pequeno | médio | grande, porque inclui a B |

| Hoje | B |
|---|---|
| ![Comissão hoje](capturas/atual/14-comissao-montada.png) | ![Equipe na B](capturas/prototipo/b-cheio.png) |
| ![Sem equipe hoje](capturas/atual/03-comissao-vazia.png) | ![Sem equipe na B](capturas/prototipo/b-vazio.png) |
| ![Gerir membro](capturas/atual/50-gerir-membro.png) | ![Substituir na B](capturas/prototipo/b-substituir.png) |

Larguras: [1920](capturas/prototipo/1920-b.png), [768](capturas/prototipo/768-b.png), [375](capturas/prototipo/375-b.png). Nenhuma tela do protótipo transborda nessas larguras.

### O que o pedido supunha, e as evidências corrigiram

- **"3 de 5 designados".** O GPS não tem meta de pessoas por Etapa, e a `011` proíbe criá-la. O que o Edital publica é quantas avaliações cada inscrição recebe. A B usa esse número: "Falta 1 pessoa: o Edital pede 2 avaliações por inscrição". "Completa" quer dizer que o mínimo existe, e não que a carga está bem dividida.
- **Uma visão consolidada nova.** Ela já existe, em "Quem faz o quê", mas mora no Edital, só lê e fica escondida. A equipe é do Processo, e é lá que a página deve estar. O bloco do Centro pode virar uma linha com link.
- **Reaproveitar a equipe inteira.** Só as pessoas e as funções de mesmo nome devem vir. A designação da formalização dá acesso a documento pessoal e deve ser refeita a cada Edital.
- **Uma tela para tudo.** Os papéis da unidade aparecem só para leitura, porque valem para todos os Processos.

## 5. Recomendação

1. **Corrigir já G2 a G5 e avisar o G1** (o essencial da A). São defeitos e não dependem de escolher desenho.
2. **Fazer a B**, com "Trazer de outro Processo" como última parte.
3. **Não fazer a C.** O que ela tem de melhor é a mudança de regra da decisão 1, que cabe na B. O passo a passo repetiria a página para um uso só.

**Pode esperar:** e-mail de designação (M8), banca por curso (R3), alocar antes de publicar (R2).

### Impacto técnico e riscos da B

- **Nenhuma tabela nova.** Comissão, alocação, conferência, designação e atribuição já existem. A leitura parte de `interface/responsaveis.py`.
- **Comandos:** substituir junta quatro atos que existem (incluir, alocar, retirar atribuição, distribuir), numa transação só. É a parte mais delicada: precisa respeitar impedimento, exposição a pareceres (165) e conflito de agenda (179), e dizer o que não passou.
- **A remoção** passa a desfazer também a alocação à conferência.
- **Avaliações paradas:** a contagem de cobertura considera a atribuição de quem saiu. Mudar isso mexe no Centro, em Minhas atividades, na Supervisão e na Distribuição. O aviso pode ser somado sem mudar a contagem.
- **Endereços:** `/comissao` e `/alocacoes` têm links em várias telas e no andamento; devem levar à página nova. A matriz fica como modo "alocar muitos de uma vez".
- **Testes que vão reagir:** orçamento de consultas da comissão e das atividades, guardiões de vocabulário, de folha estática e do inventário de negativas, e os da `161`.

## 6. Decisões suas

1. **Integrar a comissão deve bastar para entrar no GPS?** Recomendo **sim**. "Integrante da unidade" não dá permissão nenhuma, e quem preside ou gere já decide quem integra. O custo: a administração de acessos deixa de ser um segundo filtro, e a suspensão da pessoa continua sendo o corte. Se for não, a B mostra quem falta e prepara o pedido, como no protótipo.
2. **Quem monta a comissão pode buscar pessoas pelo nome?** Recomendo **sim**, com as travas da tela de Acessos (3 letras, 10 resultados, só nome e e-mail). A `011` proibia enquanto não houvesse diretório, e a `107` reservou a busca a quem concede acesso.
3. **Seguir com a B?** O protótipo existe para isso. Vale mostrar a duas ou três pessoas da equipe com as quatro tarefas da tela inicial dele.

## 7. Limites desta auditoria

- Quem percorreu as telas fui eu; nenhuma pessoa da equipe foi observada. "Em poucos segundos" ainda precisa de teste.
- O protótipo simula as regras em JavaScript. Impedimento e agenda aparecem só como texto.
- O login usou o provedor de homologação, com pessoas fictícias. Os passos se repetem com [roteiros/](roteiros/), num banco descartável (os caminhos dentro deles são os desta sessão, e pedem ajuste).
