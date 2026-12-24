# Auditoria de ponta a ponta — a etapa de formalização

*24/12/2026, sobre a `main` em `2e4eab76a`. Nada do produto foi alterado. Os PRs abertos no dia (728, 729 e 730)
não tocam a formalização nem a planilha de matrícula.*

Tudo o que está marcado **comprovado** foi visto no sistema em execução. **Hipótese** é o que não pude testar.
**Preferência** é escolha de desenho.

---

## 1. Sumário executivo

**O GPS permite que a comissão conclua e encaminhe os candidatos e os documentos de maneira organizada, segura,
intuitiva e rastreável?**

**Em parte. Segura e rastreável, sim. Organizada e intuitiva, só na primeira entrega e só para os documentos.**

| Critério | Resposta | Por quê |
|---|---|---|
| Segura | **Sim** | Só a pessoa designada abre os arquivos. Presidência, Gestor, auditor e membros da comissão são recusados. Arquivo ausente ou adulterado não sai |
| Rastreável | **Sim** | Cada visualização, download, recusa, designação e definição fica na trilha |
| Organizada | **Em parte** | O pacote traz a versão certa de cada arquivo, mas mistura os cursos e não traz o Requerimento de Matrícula |
| Intuitiva | **Em parte** | A primeira entrega leva 3 cliques. Da segunda em diante, a tela não separa quem é novo nem mostra quem saiu |

### Os três problemas que mais importam

1. **Quem desiste depois da entrega some da tela do setor, sem aviso.** O setor já baixou os documentos e pode
   matricular a pessoa. O GPS sabe disso: ele obriga a comissão a marcar "o setor precisa ser avisado", e não avisa.
2. **O Requerimento de Matrícula sai por outra porta, com outro papel, e nenhuma tela diz isso.** Quem formaliza
   vê os documentos e não vê o Requerimento, nem fica sabendo que ele existe.
3. **As duas portas entregam pessoas diferentes.** No mesmo curso, o pacote de documentos tinha **2** pessoas e a
   planilha, **4**: ela incluiu uma pessoa com documento pendente e outra sem aceite.

### O que fazer primeiro

Um ajuste pequeno sobre a `117`, sem tabela nova: mostrar quem deixou de ser apto, separar "a exportar" de "já
exportadas" e corrigir três informações erradas da tela (itens R1, R3, R4, R6 e R7 da seção 11). O problema 2 e o
3 dependem de decisões suas, listadas na seção 12.

---

## 2. Como a formalização funciona hoje

No GPS, formalizar é **disponibilizar ao setor os documentos de quem foi aceito**. O GPS termina aí. A matrícula, a
bolsa ou o contrato acontecem fora dele, e a tela diz isso. Foi decisão sua, na `117` (D-002, D-003 e D-021).

| Situação | De onde vem | Quem afirma |
|---|---|---|
| **Apta para formalização** | aceite ou regularização registrado pela comissão | o GPS |
| **Disponibilizada** | a pessoa entrou num pacote gerado | o GPS |
| **Matriculada, contratada, com bolsa** | sistema do setor | nunca o GPS |

### O que está pronto e o que falta

| Capacidade | Estado |
|---|---|
| Definir os documentos que vão ao setor, com motivo e histórico | Implementado (`117`) |
| Designar pessoas, por Edital e por Perfil; revogar | Implementado; pela presidência desde 12/11 |
| Visualizar e baixar um a um; pacote por pessoa, por seleção ou de todos | Implementado (`117`) |
| Conferir a integridade antes do download; pacote parcial explicado | Implementado (`117`) |
| Mostrar a etapa no Centro, em Minhas atividades e na tela de encerrar | Implementado (`153`, `196`) |
| Requerimento de Matrícula para o setor | **Parcial**: só na planilha (`031`), com o papel Exportador |
| Avisar quem deixou de ser apto depois da entrega | **Previsto e adiado** na `117`, "se o setor relatar caso real" |
| Registrar conclusão ou impedimento; devolver à comissão | **Fora do escopo**, por decisão |
| Avisar a pessoa designada por e-mail | **Fora do escopo** (FR-3707) |
| Planilha só com quem foi aceito | **Em estudo** desde 23/12, à espera de validação |

---

## 3. Responsabilidades e permissões

| Pergunta | Resposta | Evidência |
|---|---|---|
| Quando a responsabilidade é definida? | A qualquer momento depois de publicar o Edital. O GPS só cobra quando há alguém apto | [atividades da presidência](auditoria-formalizacao-2026-12-24/capturas/20-pres-atividades-com-aptas.jpg) |
| Onde? | No Edital, em "Documentos para a formalização"; ou em Acessos, para quem administra acessos | [tela](auditoria-formalizacao-2026-12-24/capturas/22-definicao-vazia.jpg) |
| Quem pode definir ou trocar? | A presidência do Processo e o administrador de acessos. O Gestor define os documentos, mas não designa | matriz abaixo |
| A presidência consegue delegar? | **Sim**, mas só a quem já tem o papel Formalização, que só o administrador de acessos concede | testado |
| Precisa ser da comissão? | **Não.** Precisa ter o papel na unidade do Edital, mesmo que trabalhe em outro setor | testado |
| Mais de uma pessoa? | **Sim**, inclusive uma por Perfil | testado |
| Dá para substituir depois de começar? | **Sim**: revogar e designar, cada ato com o seu motivo. O acesso cai na ação seguinte | testado |
| Dependência desnecessária? | Sem ninguém com o papel, a presidência para e precisa pedir por fora do GPS | lido no código; não vi na tela |
| Há aviso ao designado? | **Não.** Nenhum e-mail saiu nas três designações do teste. A pessoa descobre se entrar no GPS | caixa de saída vazia |

A separação entre comissão e setor está **bem resolvida**: cada lado tem o seu acesso, e designar não dá à
presidência acesso aos pacotes. O que falta é a comunicação entre os dois.

### Quem alcança o quê (respostas do servidor)

| Quem | Página do setor | Arquivo | Pacote | Definir | Planilha do Requerimento |
|---|---|---|---|---|---|
| Pessoa designada | sim | sim | sim | não | **não** |
| Papel Formalização, sem designação | não (404) | não (404) | não (404) | não | não |
| Presidência | não (403) | não (403) | não (403) | sim | não |
| Gestor | não | não | não | sim | não |
| Auditor | não | não | não | só leitura | não |
| Exportador de matrículas | não | não | não | não | **sim, de todos os Editais da unidade** |
| Administrador de acessos | não | não | não | não; designa | não |
| Membro da comissão | não | não | não | não | não |
| Sem login | vai para a entrada | idem | idem | idem | idem |

O papel Exportador merece atenção: a planilha tem CPF, filiação, endereço, cor e renda, e o papel vale para **todos
os Editais da unidade**, sem designação. Os documentos, menos sensíveis em conjunto, exigem designação por Edital.

---

## 4. A jornada de ponta a ponta

**O cenário.** Edital fictício SIM77/2026, com dois cursos técnicos, 11 inscritos e 8 convocados, mais uma chamada
posterior. As telas foram percorridas com navegador, com um login por papel. Os candidatos fictícios e parte das
entregas foram criados pelos comandos do próprio sistema.

| Pessoa | O que aconteceu | Chega ao setor? |
|---|---|---|
| Alice | Tudo conforme, aceita; **desistiu depois da entrega** | Sim, e depois some |
| Bernardo | Histórico recusado, reenviado pelo portal, aceito | Sim, com a 2ª versão |
| Cecília | Comprovante pendente | Não |
| Davi | Documentos conformes, **sem Requerimento**: o aceite é bloqueado. Enviou depois e foi aceito | Só no fim |
| Estela | Desistiu | Não |
| Fernando | Chamado na vaga de Estela, depois da primeira entrega | Sim, na segunda leva |
| Heitor e Isadora (cotista) | Aceitos no outro curso | Sim |
| João | Indeferido | Não |

| Passo | Quem | Telas | Como foi |
|---|---|---|---|
| Conferir documentos e registrar o aceite | Presidência | Documentos; página da pessoa | O GPS exige abrir a versão nova antes de aprovar. Claro |
| Definir documentos e designar | Presidência | 1 tela, 2 formulários, 2 motivos | Funciona. Nada avisa que o Requerimento não vai junto |
| Encontrar o trabalho | Setor | Processos Seletivos → Minhas atividades | A entrada institucional cai na lista de Processos, e não na atividade |
| Consultar | Setor | Edital | Uma aba nova por arquivo |
| Baixar o pacote | Setor | Edital → verificação | 3 cliques. Sem confirmação depois |
| Obter o Requerimento | **Outra pessoa** | Processo → Edital → Exportar para matrícula | Uma planilha por curso |
| Acompanhar | Presidência | Centro, fase Conclusão | "Pessoas disponibilizadas: 3 de 4" |
| Ser informado | Candidato | Portal | "Vaga aceita. Este registro não é matrícula, bolsa nem contrato" |

**Alguém que nunca viu o Edital conseguiria trabalhar sozinho?** Baixar os documentos, sim. Terminar a
formalização, não: nada diz que há um Requerimento, com quem está, quem é a presidência, nem o campus do curso.

---

## 5. Capacidades existentes e ausentes

| O setor consegue | Hoje |
|---|---|
| Identificar Edital e curso | Sim. O campus não aparece |
| Identificar a convocação de origem | **Não.** Todos aparecem como "Chamada 1", inclusive Fernando, chamado depois. O número conta as chamadas *daquela pessoa* |
| Separar aptos de pendentes | Só vê aptos, o que está certo. Os demais não aparecem nem em número |
| Separar novos de já exportados | Só lendo pessoa por pessoa |
| Saber quem deixou de ser apto | **Não** |
| Acompanhar o progresso | Só pela presidência, no Centro |
| Registrar conclusão ou impedimento | Não, por decisão |
| Falar com a comissão | Não. A tela diz "avise a presidência", sem dizer quem é |

### Outros vínculos

Testei com o Edital fictício de docentes. A tela serve a bolsistas, estagiários e profissionais: fala em "pessoa
apta" e nunca em aluno. O que supõe matrícula é a planilha, que fica restrita a Editais com Requerimento.

### Efeitos sobre o resto

- **Vagas:** exportar não muda nada. A desistência depois do aceite reabre a vaga, e a próxima pessoa pode ser chamada.
- **Encerramento:** o GPS avisa quantas pessoas ainda não foram exportadas e deixa encerrar. O setor continua
  exportando depois. A tela do setor não diz que o Edital foi encerrado.
- **Histórico:** nada se apaga.

---

## 6. Consulta e exportação dos documentos

### O que baixei e abri

Os arquivos estão em [exemplos](auditoria-formalizacao-2026-12-24/exemplos/).

| Verificação | Resultado |
|---|---|
| Versão correta depois da pendência | **Certo.** O pacote trouxe a 2ª versão do histórico de Bernardo. A 1ª não aparece |
| Nome original do candidato ("IMG_4432 (1).pdf") | **Certo.** Vira `historico.pdf` |
| Documento não apresentado | **Certo.** Aparece na relação como "não apresentado" |
| Documento da inscrição, nunca conferido | **Certo.** A tela e a relação avisam |
| Ordem das pastas | **Ruim.** Seguem o protocolo, que é aleatório |
| Separação por curso | **Não há** |
| Arquivo solto diz de quem é | **Não.** `historico.pdf` só faz sentido dentro da pasta. No download avulso, o nome traz só o protocolo |
| Dois pacotes no mesmo minuto | Saem com **o mesmo nome** |
| Relação dos documentos | Existe, mas mistura o que serve ao trabalho com SHA-256 e identificadores técnicos |
| Requerimento de Matrícula | **Não vem** |

*Hipótese:* a relação usa vírgula como separador, e o Excel em português costuma abrir esse formato numa coluna só.
Não testei no Excel.

### A planilha do Requerimento

- **Um convocado sem Requerimento trava a planilha do curso inteiro.** Com Davi pendente, nada saiu.
- **Quando Davi enviou, a planilha saiu com 4 pessoas**: Alice e Bernardo, aceitos, mais Cecília, com documento
  pendente, e Davi, ainda sem decisão. A tela não avisa.
- O nome do arquivo traz a hora errada: `1047` para um arquivo das 07:47, porque usa o horário UTC.
- No segundo curso ela foi recusada pela sigla da cota do cenário ("PPP" em vez de "PPI"). É limitação do meu
  cenário, e não defeito.

---

## 7. Resultados dos testes

| Caso | Resultado | |
|---|---|---|
| Toda a documentação aprovada | Pacote completo | ✓ |
| Pendência documental | Não chega ao setor | ✓ |
| Documento substituído | Só a versão conferida | ✓ |
| Requerimento não enviado | O aceite é bloqueado, com o motivo | ✓ |
| Convocação posterior | Chega, mas misturada aos já exportados | ⚠ |
| Formalização parcial | O Centro mostra 3 de 4 | ✓ |
| Sem responsável | A presidência recebe "Designar quem recebe os documentos" | ✓ |
| Sem documentos definidos | O setor vê as pessoas e a explicação | ✓ |
| Substituição do responsável | Acesso cai na hora. O substituto lê "Nenhum pacote foi gerado" ao lado de "Última exportação: por Renata" | ✗ |
| Dois responsáveis, um por curso | Caio recebe a atividade de uma pessoa que é de Bia. Ele abre e não há nada a fazer | ✗ |
| Documento acrescentado depois da entrega | Aparece na pessoa, e nada diz que falta baixá-lo | ✗ |
| Desistência depois da entrega | A pessoa some do setor | ✗ |
| Acesso sem autorização, por endereço e por envio forjado | Recusado nos sete papéis sem designação e sem login | ✓ |
| Arquivo ausente ou adulterado | A pessoa fica fora do pacote, com o motivo | ✓ |
| Mudança entre conferir e baixar | Download recusado, com explicação | ✓ |
| Edital encerrado com entrega pendente | Avisa e permite; o setor continua | ✓ |
| Exportar sem marcar ninguém | Leva a uma página de erro à parte, em vez de avisar no lugar | ⚠ |

A suíte automatizada do módulo passou: 235 testes. Ela cobre o que não repeti na tela: conferência vencida aos 15
minutos, limite de 400 MB, duas exportações ao mesmo tempo, pessoa suspensa e outra unidade.

**Não verificado:** o tempo de um pacote grande no servidor real, a entrada pela conta institucional real e o uso por
um servidor do Registro Acadêmico. Os três continuam pendentes desde a `117`.

---

## 8. Diagnóstico de UI/UX

| Interface | O que funciona | Problema observado |
|---|---|---|
| Definir documentos | Avisos de minimização claros | Tudo desmarcado, dois formulários, dois motivos. Não cita o Requerimento |
| Designar | Só oferece quem pode | Trocar alguém são dois atos. Sem ninguém com o papel, não há a quem clicar |
| Passagem da comissão | O Centro mostra documentos, pessoas e contagem | Diz "Conclusão: ainda não começou" com 4 pessoas esperando e uma ação sua |
| Entrada do setor | A atividade diz Edital e quantas pessoas | Cai em Processos Seletivos. A lista de Editais não diz se há trabalho |
| Lista de pessoas | Clara com 4 pessoas | **Um cartão por pessoa: 40 pessoas dão 16.246 px**, e o botão de baixar fica no fim |
| Consulta | Visualizar vem antes de baixar | Uma aba por arquivo. A comissão já tem leitor ao lado; o setor, não |
| Download | Diz antes o que vai sair | Depois de baixar, nada muda na tela. A pessoa segue "Ainda não exportada" até recarregar |
| Conclusão | — | A atividade desaparece ao baixar, sem fecho |
| Acompanhamento | Contagem no Centro | A comissão só sabe quem já foi exportado lendo o histórico de pacotes; quem falta, só em número |

**Textos a corrigir** (comprovados): "Peça a designação a quem administra os acessos", que ficou velho quando a
presidência passou a designar; "ainda não foi designado", dito a quem teve a designação revogada; "1 pessoas" e "1 de 1
pessoas incluídas"; "Chamada 1" para todos.

O celular funciona, sem rolagem lateral.

---

## 9. Evidências visuais

**Sistema atual:** [capturas](auditoria-formalizacao-2026-12-24/capturas/). As principais:

- [Setor, primeira entrega](auditoria-formalizacao-2026-12-24/capturas/28-setor-edital.jpg)
- [Setor depois da desistência de Alice](auditoria-formalizacao-2026-12-24/capturas/54-setor-depois-da-desistencia.jpg)
- [A comissão marca que "o setor precisa ser avisado"](auditoria-formalizacao-2026-12-24/capturas/53-desistencia-conferir.jpg)
- [O substituto e o histórico contraditório](auditoria-formalizacao-2026-12-24/capturas/58-caio-logistica.jpg)
- [A atividade que não é de Caio](auditoria-formalizacao-2026-12-24/capturas/60-caio-atividade-que-nao-e-dele.jpg)
- [A planilha com 4 linhas](auditoria-formalizacao-2026-12-24/capturas/42-matriculas-previa.jpg)
- [Pacote parcial](auditoria-formalizacao-2026-12-24/capturas/64-verificacao-parcial.jpg)
- [Encerrar com entrega pendente](auditoria-formalizacao-2026-12-24/capturas/80-encerrar-com-pendentes.jpg)

---

## 10. Protótipos

**Nada aqui está implementado.** As telas usam as folhas de estilo reais e o quadro que a comissão já usa desde a
`216`, para não criar um padrão novo. Os protótipos respeitam duas regras da `117`: a lista nasce desmarcada, e
nenhum texto diz "entregue" ou "matriculado".

### Segunda leva: uma pessoa nova e uma que saiu

![Hoje e proposta, segunda leva](auditoria-formalizacao-2026-12-24/comparativos/C2-segunda-leva.jpg)

### Primeira exportação

![Hoje e proposta, primeira exportação](auditoria-formalizacao-2026-12-24/comparativos/C1-primeira-exportacao.jpg)

### Entrada do setor

![Hoje e proposta, Minhas atividades](auditoria-formalizacao-2026-12-24/comparativos/C3-minhas-atividades.jpg)

### Presidência

![Hoje e proposta, definir e designar](auditoria-formalizacao-2026-12-24/comparativos/C4-presidencia.jpg)

### Página da pessoa e pacote

![Protótipo da página da pessoa](auditoria-formalizacao-2026-12-24/prototipos/P2-pessoa-1280.jpg)

![Pacote real e proposto](auditoria-formalizacao-2026-12-24/prototipos/P5-pacote-1280.jpg)

No [celular](auditoria-formalizacao-2026-12-24/comparativos/C5-celular.jpg), a captura de hoje tem 2 pessoas e a
proposta, 4.

### Comparação

| | Hoje | Proposta |
|---|---|---|
| Baixar a primeira leva | 3 cliques, 3 telas | 3 cliques, 3 telas: **sem ganho** |
| Baixar só quem é novo | 4 cliques, e procurar pessoa por pessoa | 3 cliques, sem procurar |
| Saber quem saiu depois | Impossível | Na abertura da tela |
| Altura com 40 pessoas | 16.246 px | 3.695 px |
| Posição do botão de baixar, com 40 | depois de 15.500 px | acima da lista |
| Ler os 5 documentos de alguém | 5 abas novas | 1 página |
| Definir e designar | 2 gravações, 2 motivos | 1 gravação, 1 motivo |
| Obter o Requerimento | Outro papel, outra tela, uma planilha por curso | Junto com os documentos, se você decidir |

*As medidas de 40 pessoas foram feitas repetindo as linhas reais na tela.*

---

## 11. Recomendações

### Correções funcionais

| | O quê | Impacto | Esforço | Base |
|---|---|---|---|---|
| **R1** | Mostrar ao setor quem deixou de ser apto depois de exportado, na tela e em Minhas atividades. Os dados já existem | **Alto** | Médio | Comprovado |
| **R2** | Planilha só com quem foi aceito, dizendo quantos ficaram de fora | **Alto** | Pequeno | Comprovado; depende de decisão |
| **R3** | A atividade do setor conta só os Perfis da pessoa | Médio | Pequeno | Comprovado |
| **R4** | O histórico não nega pacote que existe: "há pacotes com pessoas de outros Perfis" | Médio | Pequeno | Comprovado |
| **R5** | Avisar que um documento foi acrescentado depois da entrega. Revê a decisão da `153` de contar qualquer versão | Médio | Médio | Comprovado; depende de decisão |
| **R6** | Hora local no nome da planilha; textos da seção 8 | Baixo | Mínimo | Comprovado |

### Melhorias de usabilidade

| | O quê | Impacto | Esforço | Base |
|---|---|---|---|---|
| **R7** | Lista do setor no formato do quadro: a exportar, já exportadas, deixaram de ser aptas | **Alto** | Médio | Comprovado |
| **R8** | Confirmação depois de baixar, com volta à lista atualizada | Médio | Pequeno | Comprovado |
| **R9** | Página da pessoa com o leitor ao lado, o mesmo da conferência | Médio | Médio | Comprovado |
| **R10** | Contagem na lista de Editais, e entrada direto em Minhas atividades quando houver trabalho | Médio | Pequeno | Comprovado |

### Simplificação operacional

| | O quê | Impacto | Esforço | Base |
|---|---|---|---|---|
| **R11** | Pacote por Perfil e nome, arquivos que se identificam, relação separada da conferência técnica. Revê a FR-3712 e a FR-3687 | **Alto** | Pequeno | Comprovado; o formato final convém validar com o setor |
| **R12** | Definir e designar num gesto só, com atalho para marcar os documentos da convocação | Médio | Médio | O esforço é comprovado; a forma é preferência |

### Interface e textos

| | O quê | Impacto | Esforço | Base |
|---|---|---|---|---|
| **R13** | "Convocada em ‹data›" no lugar de "Chamada 1"; mostrar campus, presidência e link do Edital | Médio | Pequeno | Comprovado |
| **R14** | Dizer ao setor que o Edital foi encerrado; corrigir "Conclusão: ainda não começou" | Baixo | Pequeno | Comprovado |
| **R15** | Enquanto o Requerimento sair por outra porta, dizer isso nas duas telas | Médio | Mínimo | Comprovado |

### Evoluções que pedem nova especificação

| | O quê | Impacto | Esforço | O que revê |
|---|---|---|---|---|
| **E1** | O setor designado recebe o Requerimento, se a presidência incluir | **Alto** | Grande | FR-3673 e FR-3687 da `117`; FR-400 da `029`. **Aprovada em 24/12** |
| **E2** | O setor avisa a comissão de um impedimento, com motivo | Médio | Grande | D-002 e D-021 da `117` |
| **E3** | E-mail a quem foi designado e quando chega gente nova | Médio | Médio | FR-3707 da `117` |
| **E4** | Documentos diferentes por setor no mesmo Edital | Baixo | Grande | D-014; só com caso real |

### O que não recomendo

- **Registrar "matrícula efetivada" no GPS.** Duplicaria o sistema acadêmico e envelheceria.
- **Tramitação com etapas e despachos.** Um aviso de impedimento resolve o caso real.
- **Enviar documentos por e-mail.** Perderia o controle de acesso e a trilha, que são o ponto forte de hoje.

---

## 12. Decisões suas

1. **O Requerimento vai para o setor da formalização (E1)?** **Decidido por você em 24/12/2026: sim, incluir.** A
   presidência escolhe incluí-lo, como faz com os documentos. Até a mudança chegar, a R15 resolve o silêncio.
2. **A planilha passa a ter só quem foi aceito (R2)?** Recomendo que sim. Antes, confirme com quem a usa se alguém
   exporta sem registrar o aceite, e se o sistema acadêmico aceita importar em mais de uma vez.
3. **O setor pode devolver um impedimento à comissão (E2)?** Sugiro perguntar primeiro ao Registro Acadêmico com
   que frequência isso acontece.

### O que a decisão 1 obriga a especificar

| Regra de hoje | O que diz | O que precisa mudar |
|---|---|---|
| FR-3673 e FR-3687 da `117` | O Requerimento não aparece na página, no pacote nem na relação do setor | Exceção, quando a presidência o incluir |
| FR-400 da `029` | Só lê o Requerimento quem tem a consulta de inscrições, dentro da inscrição | Segunda porta: a pessoa designada, só dos aptos e só dos Perfis dela |

A FR-404 da `029` não muda: ela veda planilha e arquivo de importação, e um PDF para leitura não é nenhum dos dois.

O GPS **não tem** hoje um documento do Requerimento: há só a tela e a planilha. O pacote precisará de um PDF novo.

Três perguntas ficam para a especificação:

1. **O setor recebe todos os campos?** O Requerimento tem cor ou raça, necessidade específica e renda. Sugiro
   enviar tudo, se o Registro Acadêmico confirmar que usa esses dados; senão, deixá-los de fora.
2. **O que acontece se a pessoa atualizar o Requerimento depois de exportado?** Sugiro que ela volte para
   "a exportar", dizendo o motivo.
3. **A planilha continua?** Sugiro que sim, com o papel Exportador, porque serve à importação em lote.

**Ordem sugerida:** uma entrega com R1, R3, R4, R6, R7, R8, R13 e R15; depois R11, validado com o setor; R2 assim que
você decidir; e E1 numa especificação própria.

---

*Roteiros usados: [roteiro](auditoria-formalizacao-2026-12-24/roteiro/). Eles dependem de caminhos temporários desta
sessão e servem de registro, e não de ferramenta pronta.*
