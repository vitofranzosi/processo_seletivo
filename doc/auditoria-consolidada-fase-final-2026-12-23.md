# Auditoria consolidada da fase final do certame

*De 23/12/2026, sobre a `main` em `c092aff5`. Durante a auditoria, nenhum código do sistema mudou. Depois dela, no
mesmo dia e a seu pedido, seis achados foram corrigidos nesta branch, ainda sem merge: AC-01, AC-02, AC-05, AC-07,
AC-12 e AC-13. O texto descreve as telas de antes.*

**Para ver as telas:** [relatório visual navegável](auditoria-consolidada-fase-final-2026-12-23/relatorio-visual.html)
(arquivo único, abre em qualquer navegador).

| Entregável | Onde |
|---|---|
| Relatório executivo e matriz de evolução | este arquivo |
| Inventário das entregas | [inventario.md](auditoria-consolidada-fase-final-2026-12-23/inventario.md) |
| Mapa da jornada | [mapa-da-jornada.md](auditoria-consolidada-fase-final-2026-12-23/mapa-da-jornada.md) |
| Relatório visual, antes e depois | [relatorio-visual.html](auditoria-consolidada-fase-final-2026-12-23/relatorio-visual.html) |
| Matriz de cenários | [matriz-de-cenarios.md](auditoria-consolidada-fase-final-2026-12-23/matriz-de-cenarios.md) |
| Roadmap residual | [roadmap-residual.md](auditoria-consolidada-fase-final-2026-12-23/roadmap-residual.md) |

## 1. Resposta à sua pergunta

**Sim, o GPS está mais simples de operar, mais coerente e mais maduro na fase final do que em 11/11.** A diferença
aparece na execução, e não só nas specs: quem conduz sabe o que lhe cabe, confere antes de cada ato irreversível e
não encerra um Edital achando que não há nada em aberto.

**Ainda não está pronto para um certame real sem acompanhamento.** Quatro pontos impedem, e os dois primeiros são
pequenos:

1. A confirmação do envio de documentos está **ilegível** no portal, em qualquer tela (AC-01).
2. A última conferência antes de aceitar ou indeferir **não diz o nome da pessoa** (AC-02).
3. O modelo de chamada pública **não funciona com entrega presencial**, que é o que ele manda fazer (AC-03).
4. As duas frentes abertas na tela da convocação conflitam entre si, e cinco dos sete PRs estão com a CI vermelha
   (AC-04).

### O que dá para considerar concluído

- **Saber o que fazer.** Minhas atividades, Centro do Edital e "Próximo nesta lista" contam a mesma história.
- **Convocar.** Uma conferência só, com quem, vaga, motivo, prazo, publicação e consequência.
- **Conferir documentos.** O arquivo abre ao lado, a página não recarrega, e o aviso ao candidato sai dali mesmo.
- **Não atendimento em lote.** Só alcança quem nada enviou, e passa por conferência.
- **Entregar ao setor da formalização.** Definir, designar e exportar estão na jornada, sem atalho de ambiente.
- **Encerrar.** A tela lista o que continua em aberto e com quem está.

### O que ainda precisa evoluir antes da produção

- As quatro pendências acima.
- **Comunicação.** Nada avisa antes de o prazo acabar, nem depois do desfecho.
- **Escala.** Com 100 convocados, a tela da convocação passa de 40 mil pixels. O PR 719 resolve, e não entrou.
- **Renúncia pelo portal.** Pronta, e desligada em produção até as respostas institucionais.
- **Validação com pessoas.** Ninguém da comissão, nenhum candidato e nenhum leitor de tela passou por isto.

## 2. Como foi verificado

- **Duas versões rodando ao mesmo tempo.** A anterior é a `main` de 11/11 (`1b467b4f`), a mesma que o
  [estudo da jornada final](estudo-jornada-final-2026-11-11/index.html) auditou. A atual é a de hoje. São 249 PRs
  mergeados entre as duas.
- **Os mesmos dados.** Cada versão recebeu os cenários de treinamento num banco próprio. O certame principal foi o
  C09: 6 inscritos, 4 vagas, uma cota sem concorrente.
- **O certame inteiro pela interface**, nas duas: corte, habilitação, apuração, convocação, envio, pendência,
  correção, aceite, desistência, nova chamada, prazo vencido, formalização e encerramento. Nove papéis e cinco
  candidatos, com os códigos lidos de uma caixa de e-mail local.
- **Matrícula** no Edital 51 da demonstração, porque nenhum cenário de treinamento pede o Requerimento.
- **Testes:** 2.139 casos da fase final e das jornadas de navegador passaram, 2 pulados e 1 falha esperada. A CI da
  `main` está verde.

**O que não verifiquei:** correio real (Gmail, Outlook), leitor de tela, uso por pessoas da comissão e as telas dos
PRs abertos. Destes, li a descrição, o conflito e a CI. A tela com 100 convocados vem de duas auditorias anteriores.
Rodei como superusuário do banco: os privilégios de produção só foram conferidos pela suíte.

## 3. Matriz de evolução

| Dimensão | Em 11/11 | Hoje | Evolução comprovada | Pendências | Classificação |
|---|---|---|---|---|---|
| **Operação da comissão** | A presidência entrava numa lista de comissões, sem nenhum ato. O avaliador rolava 4.155 px | Entra em Minhas atividades, com 35 atos, prazo e botão. O avaliador vê 3 linhas | Trabalho visível na entrada, para todo papel. Quem está impedido lê quem resolve | Centro 24% mais longo; ordem trocada na conferência | **Evolução significativa** |
| **Convocação** | Chamar um suplente era um clique, e o e-mail saía. O cartão oferecia sempre 7 desfechos | Conferência com aviso de prazo curto. Só 3 ou 4 desfechos, e o motivo dos outros | A conferência dos titulares caiu de 2.233 para 1.139 px. A relação sai publicada no mesmo ato | Desfecho sem o nome; escala com 100 | **Evolução significativa** |
| **Jornada documental** | Enviar um arquivo apagava a escolha do outro. Conferir exigia outra aba | Um botão envia todos. O arquivo abre ao lado, com aviso de arquivo repetido | De 5 gestos para 3 no envio de dois documentos (4, para quem já conhecia a armadilha) | Confirmação ilegível; entrega presencial | **Evolução moderada** |
| **Experiência do candidato** | Fundamento em jargão; "Você foi convocado!" mesmo com tudo enviado; sem como desistir | Um bloco diz o que fazer, e outro, onde a pessoa está. Renúncia com código e protocolo | Quem já cumpriu lê "Nada a fazer agora". O desfecho tem frase simples | Depois do aceite, só "consulte o Edital"; "Convocação aberta" com prazo vencido | **Evolução significativa** |
| **Matrícula** | Requerimento à parte da convocação; aceite sem ele travava a planilha da turma | Requerimento na mesma página; aceite recusado sem ele | O bloqueio está coberto por teste. A designação do setor passou à presidência | Tela da planilha igual; sem cenário de treinamento | **Evolução moderada** |
| **Comunicação** | E-mail só na convocação e na pendência | Igual, mais o recibo da renúncia, a relação pública de convocados e os comunicados | Moldura institucional em todos. Avisos ligados por padrão | Sem lembrete e sem e-mail do desfecho | **Evolução insuficiente** |
| **Encerramento** | "Nenhuma pendência registrada no GPS", com vaga aberta e 2 aptas sem encaminhamento | Lista 5 providências, com quem resolve cada uma | O gestor decide sabendo o que fica | Lista de cota vazia custa 5 atos; "Concluída" com ato pendente | **Evolução significativa** |
| **Consistência visual** | Conteúdo em pouco mais da metade da largura; cada tela com o seu arranjo | Padrões comuns em toda a gestão, texto na largura | Nenhuma rolagem lateral a 390 px, nas duas versões | Três jeitos de confirmar; colisão de classe no portal | **Evolução moderada** |

Nenhuma dimensão regrediu. Há **duas regressões pontuais**: a confirmação do envio (AC-01) e a ordem das pessoas na
conferência (AC-05).

## 4. Achados na versão atual

| # | Gravidade | O que acontece | Prova |
|---|---|---|---|
| **AC-01** | **Alta, regressão** | Enviados os documentos, a caixa verde escreve a lista dos recebidos letra por letra, numa coluna de 54 px, com 2.048 px de altura. A pessoa não vê o que foi recebido e precisa rolar duas telas para reencontrar a página | De 375 a 1920 px, no C09 e no C11. **Corrigido em 23/12, sem merge** |
| **AC-02** | **Alta** | Aceitar, indeferir e registrar renúncia passam por "Conferir o texto", que diz *"será mostrado a 1 pessoa"* e **não diz quem**. Também não mostra o prazo em curso nem o efeito na vaga | C09 e C11. **Corrigido em 23/12, sem merge** |
| **AC-03** | **Alta** | No Edital derivado do modelo de chamada pública, quem entrega em papel não pode ser aceito e cai no lote do não atendimento. Quem só envia pelo portal, sem comparecer, é aceito | Reproduzido hoje na `main` |
| **AC-04** | **Alta** | O PR 719 e a pilha 721 a 726 conflitam em 8 arquivos. De 722 a 726, a CI está vermelha: a pergunta nova da 214 empurra o botão de convocar para fora da tela, contra a 215 | Fusão simulada e registros da CI |
| **AC-05** | Média, regressão | Os cartões da convocação seguem a classificação. A conferência ainda segue o protocolo: Alice é a primeira na tela e "Pessoa 3 de 4" nos documentos | C09. **Corrigido em 23/12, sem merge** |
| **AC-06** | Média | O candidato aceito lê *"Consulte o Edital publicado para saber o que vem depois"* e não recebe e-mail. Quem teve indeferimento ou não atendimento também não | C09, caixa de e-mail |
| **AC-07** | Média | Vencido o prazo, "Minhas inscrições" ainda diz "Convocação aberta". O roadmap punha a correção no PR 719, e ela não está lá | C09, Davi. **Corrigido em 23/12, sem merge** |
| **AC-08** | Média | Uma lista de cota sem ninguém custa 5 atos de dois papéis: classificar, definir o corte, apurar, publicar e declarar a vaga não preenchida | C09, lista PPP |
| **AC-09** | Média | Atos irreversíveis confirmam com cores diferentes. Convocar, cortar e classificar: vermelho. Aceitar, indeferir, registrar não atendimento e encerrar: verde | Cor medida no navegador |
| **AC-10** | Média | O Centro do Edital cresceu de 21% a 32%, com meia coluna em branco. A fase aberta continua sendo Classificação quando o ato urgente é de Convocação | Seis cenários |
| **AC-11** | Média | Nenhum cenário de treinamento tem Requerimento de Matrícula. A equipe não treina esse fim | Catálogo C01 a C23 |
| **AC-12** | Baixa | "Registrar a renúncia à vaga" vem explicado como *"Chama, com prazo, quem a apuração indicou"* | C09, Centro. **Corrigido em 23/12, sem merge** |
| **AC-13** | Baixa | Depois do corte, a mesma tela diz "Próximo nesta lista: Distribuir 6" e "Próxima providência: Nenhuma nesta tela" | C09. **Corrigido em 23/12, sem merge** |
| **AC-14** | Baixa | Encerrado o Edital, o suplente lê "Aguardando chamada", sem saber que encerrou nem até quando pode ser chamado | C09, Estela |
| **AC-15** | Baixa | "Sequência de convocação" abre a tela de ocupação de todo Perfil com cotas, antes de haver vaga a repartir | C09 |

**A causa do AC-01.** Duas entregas usam a mesma classe de estilo. A `121` criou `.confirmacao-do-envio` para a
convocação, em 05/11. A `174` a redefiniu para o vídeo da autodeclaração, em 15/11, como grade de duas colunas
([portal.css:1654](../backend/processo_seletivo/portal/static/portal/portal.css)). O defeito está na `main` há 38
dias e também nos PRs abertos. A suíte não o viu porque confere o texto, e não a forma. Procurei outras colisões do
mesmo tipo nas folhas comuns: não há nenhuma com esse efeito.

## 5. Onde duas boas entregas se atrapalham

| Situação | Entregas | Efeito |
|---|---|---|
| Classe de estilo compartilhada | `121` e `174` | Confirmação ilegível (AC-01) |
| Ordem dos cartões mudou, a navegação não | `149` e `143` | Duas numerações para a mesma pessoa (AC-05) |
| Conferência redesenhada só para convocar | `215` e `125` | Convocar diz tudo; aceitar não diz o nome (AC-02) |
| Mais uma pergunta na conferência | `214` e `215` | O botão sai da tela, ainda em PR (AC-04) |
| Cada entrega acrescentou um bloco ao Centro | `161`, `192`, `198` | Página 24% mais longa (AC-10) |

O padrão se repete: cada entrega foi verificada sozinha, e ninguém percorreu o conjunto. Vale repetir esta jornada
curta sempre que duas frentes mexerem na mesma tela.

## 6. Os 25 achados de 11/11, hoje

| Situação | Quantos | Quais |
|---|---|---|
| Resolvidos | 14 | 01, 03, 04, 05, 06, 08, 10, 11, 18, 19, 20, 22, 23, 24 |
| Em parte | 7 | 02 (declara a vaga não preenchida; a reversão por saldo espera decisão), 07 (página melhor, sem e-mail), 09 (o aviso é oferecido na hora, e segue um segundo gesto), 12 (o atestado ainda fala em "ambiente" numa seleção de professor), 14 (AC-05), 17 (renúncia desligada em produção), 25 (AC-12) |
| Abertos | 4 | 13 (ocupada antes de convocar), 15 (avaliação "concluída" com Etapa por distribuir), 16 (AC-08), 21 (altura no celular) |

## 7. O que não precisa mudar

Funcionou bem nas duas versões ou melhorou, e não vejo razão para mexer:

- a mesma guarda contra convocar texto diferente do conferido;
- a recusa de "conforme" para arquivo que ninguém abriu;
- a queda do correio: a convocação fica de pé, o prazo não começa, e a tela oferece o reenvio;
- a emissão automática da apuração seguinte depois do desfecho;
- os limites de acesso, iguais nas duas versões, com o conferente vendo só o que confere;
- a renúncia em dois tempos, com código, protocolo, comprovante e recibo.
