# Feature Specification: Força-tarefa de pendências

**Created**: 2026-12-26

**Status**: Implementada em 26/12/2026, sem merge; a destinação da vaga (`155`) saiu da entrega. Escopo autorizado pelo usuário em 26/12/2026, com delegação das decisões
simples, técnicas e de interface, e com a ressalva dele: **cuidado com over-engineering**.

**Input**: o [levantamento de 26/12](../../doc/levantamento-de-pendencias-2026-12-26.md). *"Chegar ao
final sem nenhuma pendência conhecida que possa ser resolvida autonomamente, mantendo a qualidade, a
consistência e a segurança do sistema."*

> **Uma spec só, de propósito.** São acertos pequenos, sem conceito novo. O que já tinha spec continua
> nela e cita os requisitos dela; aqui ficam só os que não tinham. Faixa: **FR-12700** e **SC-6300**.

## Regras desta spec

- A menor mudança que resolve. Sem tabela, papel, configuração ou tela nova que o item não exija.
- Regra de negócio não muda para encerrar item. O que muda regra vai para o usuário, em
  [`decisoes-para-o-usuario.md`](decisoes-para-o-usuario.md).
- Aviso, e não recusa, quando o Edital pode querer exatamente aquilo.

## Requirements

### Frente A — Operação

- **FR-12700**: O candidato que baixa o próprio documento MUST receber a mesma resposta tratada da gestão quando o arquivo não está no disco ou não confere, e nunca um erro interno.
- **FR-12701**: O erro interno MUST ter página própria, sem depender do banco nem da sessão, e a verificação periódica do servidor MUST alertar quando houver respostas 5xx.
- **FR-12702**: "Documentação do Sistema" MUST ir no pacote de implantação, e a ausência da pasta MUST responder que a página não existe.
- **FR-12703**: Um comando MUST listar arquivos sem registro e registros sem arquivo, sem apagar nada.
- **FR-12704**: O arquivo de candidato MUST ser gravado fisicamente antes da confirmação no banco, e nascer sem leitura para outros usuários do servidor.
- **FR-12705**: A conferência antes de subir em produção MUST listar todas as faltas de configuração de uma vez.
- **FR-12706**: O diagnóstico MUST acusar a confirmação de inscrição por e-mail que falhou, e a verificação completa, que inclui a fonte pública do sorteio, MUST rodar sozinha uma vez por dia.
- **FR-12707**: O manual de implantação MUST trazer o cadastro das autoridades antes da primeira publicação e o limite de requisições no nginx, e o servidor de aplicação MUST ter versão travada no arquivo de dependências.
- **FR-12708**: O comando padrão de teste MUST rodar contra PostgreSQL, e um guardião MUST recusar identificador de requisito novo definido em duas specs.

### Frente B — Composição e Revisão do Edital

- **FR-12715**: A Revisão MUST avisar, sem impedir: a verificação restrita a uma modalidade cujo indeferimento não tem efeito; a Etapa de que nenhum ato depende; e a Etapa eliminatória com nota mínima zero.
- **FR-12716**: No marco por sorteio, o cartão MUST NOT oferecer critério de desempate nem combinação de notas, salvo quando já preenchidos, para que se possam retirar.
- **FR-12717**: A falta no método do sorteio MUST ser dita inteira, e não uma por tentativa.
- **FR-12718**: O critério de desempate MUST oferecer só os fatos do próprio Perfil, e escolher "Nenhuma" para a ampla concorrência MUST NOT gerar aviso que contradiga a Revisão.
- **FR-12719**: A ajuda da Mesa, na Etapa pontuada, MUST dizer que o parecer não defere nem indefere; e o "Como preencher" da Classificação MUST dizer o que o sistema faz no empate quando a faixa para no alvo.

### Frente C — Cronograma

A US2 e a US3 da `144`, com os requisitos de lá, e:

- **FR-12725**: O tipo do Evento MUST oferecer sugestões, sem deixar de aceitar texto livre.

### Frente D — Retificação

- **FR-12730**: A publicação das inscrições MUST divergir só quando a participação de alguma inscrição muda, e não porque a versão do Edital mudou.
- **FR-12731**: Havendo Retificação publicada de vigência futura, a tela MUST dizer, antes de compor, sobre qual conteúdo se está compondo e que a vigência imediata será recusada.
- **FR-12732**: A Retificação MUST recusar a troca de campo estrutural pela substituição do objeto inteiro, com a razão que já dá quando o campo é endereçado sozinho.

Mais a FR-8631 da `184`: retificar a sequência de convocação, sem alcançar posição consumida.

### Frente E — Convocação

A US2 da `152`; o que falta da `156` (contato, prévia em duas camadas e e-mail do desfecho); as T060 e
T061 da `208`; a T039 da `214`; e:

- **FR-12740**: O cartão da convocação MUST mostrar a data do primeiro envio quando houve reenvio, na gestão e no portal.

### Frente F — Portal

- **FR-12750**: O portal MUST NOT apresentar como passo do candidato a Etapa de que nenhum ato depende.
- **FR-12751**: O cronograma público MUST dizer "aguardando publicação" no Evento de publicação cujo ato ainda não existe, quando o Evento está ligado à Etapa.
- **FR-12752**: A página da seleção MUST NOT chamar de completo o documento que não contém todas as Retificações em vigor, ou que já traz uma que ainda não vigora. MUST listar as que faltam nele, e dizer a partir de quando vale a que ele antecipa.
- **FR-12753**: Encerrado o Edital, o suplente MUST ler que ele encerrou e até quando ainda pode ser chamado, quando há validade; e, encerrado também o Processo, que não há mais novas chamadas.
- **FR-12754**: A página do resultado MUST dizer que não cabe recurso quando o Edital o nega; e o cartão da vitrine MUST mostrar a unidade como publicada.
- **FR-12755**: O comprovante e os documentos de divulgação MUST imprimir a letra que a fonte embutida tem, sem trocá-la por interrogação.

### Frente G — Telas da gestão

- **FR-12760**: O Centro do Edital MUST abrir na fase da primeira ação de "O que fazer agora", e usar a coluna que hoje fica em branco. *Revista pela FR-16602 da `262` em 31/12/2026:* sem escolha, nenhuma fase vem aberta, e a coluna é de "Precisa fazer outra coisa?".
- **FR-12761**: A "Sequência de convocação" MUST abrir a tela da ocupação só quando já registrada; sem registro, vem depois das listas, com o caminho para transcrevê-la.
- **FR-12762**: O filtro de concorrência MUST oferecer só as modalidades do Perfil escolhido.
- **FR-12763**: O corte MUST ficar obsoleto quando alguém eliminado antes do marco é reabilitado depois dele, como a decisão 008 da `014` já diz.
- **FR-12764**: A tela da comissão MUST dizer se o identificador digitado é de pessoa conhecida, e incluí-la pelo identificador que o acesso confere. *(Emendada em 26/12: a primeira redação pedia também a mesma regra de vigência ao cadastrar e ao encerrar autoridade. A diferença é de propósito na `060`: o fim retroativo negaria ato já praticado, e o início costuma ser verdade.)*
- **FR-12765**: As telas MUST continuar legíveis e operáveis no alto contraste do sistema operacional.
- **FR-12766**: O vermelho da confirmação MUST significar uma coisa só: o ato retira, cancela ou encerra. O ato que faz o certame avançar confirma na cor comum, e continua dizendo o que não se desfaz.

### Frente H — A verificação antes da análise (decisão 30, 26/12)

- **FR-12767**: Quem uma Etapa restrita a Modalidades e eliminatória alcança MUST esperar o resultado dela para participar das Etapas seguintes, desde o começo, e não só depois do primeiro resultado. A Etapa que não pode habilitar continua sem reter ninguém.
- **FR-12768**: Enquanto alguém da lista ainda não tem resultado nessa verificação, a vaga reservada MUST NOT ir à ampla: o comando recusa a apuração que cederia vaga, haja ou não corte emitido, dizendo quantos esperam. A ordem que lê a Etapa seguinte, e a relação do sorteio que tem Etapa de habilitação, também MUST NOT sair sem eles: o comando as recusa. O Centro não dá por feita a Etapa seguinte, nem oferece essa ordem ou a apuração da lista que cederia a vaga; o que já foi apurado e chamado segue. Quem espera outra Etapa, já foi eliminado ou ficou fora do corte não conta, e a reversão declarada no Edital não muda em mais nada. *Revista pela FR-16900 da `265` em 31/12/2026:* a reversão pelo saldo passou a esperar também quem falta avaliar, quem avança e a Etapa seguinte.

### Onda 2

O incremento 2 da `179`; o MVP da `123`; e a segunda entrega da `155`, que foi feita, **não entrou**
aqui e se concluiu em 27/12 (ver [`tasks.md`](tasks.md)); e:

- **FR-12770**: O treinamento MUST ter um cenário com Requerimento de Matrícula, da convocação ao setor.

## Success Criteria

- **SC-6300**: A suíte inteira passa contra PostgreSQL, e nenhum caso existente é enfraquecido para passar.
- **SC-6301**: Cada requisito desta spec tem teste ou verificação registrada em [`tasks.md`](tasks.md).

## Fora, e por quê

- **Aceito numa lista e indeferido noutra**: a `223` recusa a segunda chamada, e não há acervo em produção. Sem caso novo, a spec proposta não se justifica.
- **Sondas do assistente e do ifes-ads**: os dois estão desligados por padrão.
- **Teto de versões no reenvio**: recusaria quem precisa reenviar; o limite de requisições basta.
- **Guardião de data em UTC**: o caso foi corrigido, e um detector geral daria mais alarme falso que proteção.
