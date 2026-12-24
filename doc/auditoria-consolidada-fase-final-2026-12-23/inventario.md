# Inventário das entregas da fase final

*De 23/12/2026. "Na `main`" quer dizer mergeado em `c092aff5`. "Vi" quer dizer que percorri na tela; "teste", que me
apoio na suíte. Uma spec pronta sem código está sempre em "Falta".*

## 1. O que está na `main`

| Frente | Problema que motivou | Em 11/11 | O que mudou | Entregas | Conferido | Falta | Depende de ou se cruza com |
|---|---|---|---|---|---|---|---|
| **Saber o que fazer** | A presidência entrava numa lista de comissões sem nenhum ato | Minhas Etapas | Minhas atividades de todos os papéis, "Aguardando outros responsáveis", "Quem faz o quê", o que vem depois de cada ato | `160` (#511), `196` (#639 a #641), `161` (#660), `198` (#653, #661), `200` (#664) | Vi | — | Centro do Edital (`136`, anterior a 11/11) |
| **Conferir antes do irreversível** | Corte e chamada individual num clique | Só o lote e a ordem tinham conferência | Conferência no corte e na chamada; só os desfechos que cabem | `152` (#489, #502, #520) | Vi | O desfecho sem o nome (AC-02) | `215` |
| **Convocar e publicar** | A relação de convocados saía fora do GPS | Não existia | Relação publicada no mesmo gesto, com documento; conferência com uma decisão | `149` (#470, #503), `159` (#504, #712), `215` (#714) | Vi por mensagem; por publicação, teste | Aviso a quem é convocado por publicação | PRs 722 e 723 |
| **Vaga sem quem a ocupe** | A cota vazia só oferecia um ato que o GPS recusava | "Pedir a faixa seguinte", recusado | Declarar a vaga não preenchida; limite da reserva; vaga acrescida com cotas; grupos de prioridade | `155` (#495), `162` (#537), `184` (#596), `204` (#705) | Vi a primeira; o resto, teste | Reversão por saldo e passagem entre cotas (`158`, só spec) | Decisão sua |
| **Entrega de documentos** | Enviar um arquivo apagava a escolha do outro | Um botão por documento | Envio único, aviso de arquivo repetido, um nome só para o reenviado | `150` (#496, #509, #516), `154` (#497, #514) | Vi | Confirmação ilegível (AC-01) | `174`, que trouxe o defeito |
| **Conferência de documentos** | Abrir outra aba, voltar, registrar, recarregar | Página recarregada a cada item | Arquivo ao lado, sem recarregar, aviso oferecido na hora | `157` (#494) | Vi | Ordem das pessoas (AC-05) | `149` |
| **Não atendimento e aceite** | O lote alcançava quem tinha entregado tudo; o aceite ignorava o Requerimento | Um clique para todos os vencidos | Só quem nada enviou, com conferência; aceite exige o Requerimento | `211` (#710, #717) | Vi o lote; o aceite, teste | Rever registro errado (`212`, só spec) | PR 719 |
| **Página do convocado** | Jargão, e alerta para quem já cumpriu | "Você foi convocado!" em toda situação | O que fazer, onde está, desfecho em frase simples | `156` (#525, #529, #533), `214` A (#711) | Vi | E-mail do desfecho (`156`) | PR 721 |
| **Renúncia** | Desistir era por e-mail ou telefone, sem prova | Não existia no portal | Portal com código, protocolo e recibo; vale para o curso; desistência depois do aceite | `208` (#694 a #697, #713) | Vi | **Desligada em produção** até cinco respostas institucionais | Procuradoria e pós-graduação |
| **Requerimento e matrícula** | O Requerimento ficava à parte da convocação | Tela separada | Requerimento na jornada | `189` (#606) | Vi | Cenário de treinamento (AC-11); quem entra na planilha está em estudo | `211` |
| **Setor da formalização** | A entrega ao setor não aparecia em lugar nenhum | Fora da jornada; designar exigia outro acesso | Na jornada, e a presidência designa | `153` (#486), `117` (#501) | Vi | O vínculo formalizado segue fora do GPS, por decisão | — |
| **Encerramento e validade** | O encerramento dizia "nenhuma pendência" | Só o que impedia | Lista o que fica em aberto; validade com início e prorrogação | #637, `187` (#604) | Vi o primeiro; a validade, teste | Suplente não lê até quando vale (AC-14) | — |
| **Comunicação** | Avisos desligados; e-mails sem moldura | Convocação e pendência | Avisos ligados, moldura comum, comunicados do Edital | #539, #570, `192` (#622), `195` (#630) | Vi os e-mails; comunicados, teste | Lembrete do prazo (`213`, só spec) | PR 723 |
| **Resultados** | Recurso ambíguo; resultado de Etapa sem publicação própria | — | Publicação das inscrições e do resultado da Etapa; recurso em duas respostas | `148` (#469, #507), `185` (#598), `209` (#704) | Vi a publicação de um resultado vazio; o resto, teste | — | — |
| **Visual e nomes** | Metade da largura sem uso; vários nomes para o mesmo ato | — | Padrões comuns em toda a gestão; um nome para cada ato | `172` (#564), `175` (#565), #679 | Vi | Confirmações com cores diferentes (AC-09) | Todas |

## 2. O que está em PR aberto

| PR | O que traz | CI em 23/12 | Observação |
|---|---|---|---|
| [719](https://github.com/vitofranzosi/processo_seletivo/pull/719) e [720](https://github.com/vitofranzosi/processo_seletivo/pull/720) | `216`: quadro do atendimento, página de cada pessoa e conferência do lote em página própria | Verde | Resolve a escala. O corpo do PR mede 100 convocados: de cerca de 65 mil para 4.269 px |
| [721](https://github.com/vitofranzosi/processo_seletivo/pull/721) | `214` A2: o título da página é a ação da pessoa | Verde | Base da pilha |
| [722](https://github.com/vitofranzosi/processo_seletivo/pull/722) | `214` C: a comissão diz como a pessoa atende | **Vermelha** | Quebra o teste "um botão que cabe na tela", da `215` |
| [723](https://github.com/vitofranzosi/processo_seletivo/pull/723) | `214` B: e-mail a quem é convocado por publicação | **Vermelha** | A mesma falha |
| [724](https://github.com/vitofranzosi/processo_seletivo/pull/724) | `217` 1/3: o Edital declara onde publica e como se atende | **Vermelha** | A mesma, mais os modelos sem resposta, que o 726 corrige |
| [725](https://github.com/vitofranzosi/processo_seletivo/pull/725) | `217` 2/3: registrar o que chegou no balcão | **Vermelha** | Modelos sem resposta |
| [726](https://github.com/vitofranzosi/processo_seletivo/pull/726) | `217` 3/3: os seis modelos e dois cenários | **Vermelha** | Só a falha da `215`. Mergear é aprovar a revisão de domínio |

**O conflito.** Simulei a fusão do 719 com o topo da pilha, sem tocar nas branches: 8 arquivos em conflito, entre eles
a tela da convocação, a conferência do texto, o andamento e as views.

## 3. O que só está especificado ou decidido em parte

| Assunto | Estado | O que falta |
|---|---|---|
| E-mail do desfecho (`156`) | Especificado, com decisões suas de 11/11 | Rever com a `208` e a `211`, e implementar |
| Lembrete antes do prazo (`213`) | Só spec | Sete respostas suas |
| Rever não atendimento registrado por engano (`212`) | Só spec | Cinco respostas suas |
| Passagem entre cotas (`158`) | Só spec | Oito respostas suas |
| Reversão da vaga por saldo (`155`) | Decisão aberta | Escolha sua |
| Planilha da entrega e prorrogação coletiva | No roadmap documental | Spec |
| Quem entra na planilha de matrícula | Estudo de 23/12 | Validação sua |
