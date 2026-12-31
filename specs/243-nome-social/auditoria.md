# Auditoria: por onde o nome passa, e quem precisa do civil

**Data**: 2026-12-29 · leitura do código em `d47e0665`. Nada foi alterado naquele dia; o que a implementação mudou está nas decisões da [spec](spec.md).

## O que a norma pede

| Fonte | Regra | Consequência para o GPS |
|---|---|---|
| Decreto 8.727/2016, art. 3º | Campo em destaque, com o civil para fins administrativos internos | O campo, e o civil fora da vista do público |
| Art. 5º | O civil ao lado do social só quando estritamente necessário | A lista fechada da FR-14503 |
| Art. 6º | Pedido a qualquer tempo | Vale depois do envio da inscrição |
| Resolução CS 70/2020, art. 4º | Menor pede por meio do representante legal | Declaração com o nome dele |
| Art. 5º, caput | Todo formulário de aluno e de candidato | "Seus dados", que é de onde a inscrição lê |
| Art. 5º, §§ 1º e 2º | Só o Registro Acadêmico tem os dois; outros, com justificativa | O setor vê os dois; a conferência precisa da L-3 |
| Art. 6º | Diplomas e históricos trazem os dois | Fora do GPS |

## Onde o nome está hoje

Cerca de **cem leituras diretas** do nome da inscrição, em 17 aplicações, metade delas na interface da gestão. O nome nasce na conta (`CandidateIdentity.nome`), é copiado para a inscrição ao abri-la e congela no envio.

| Superfície | Quem vê | De onde lê | Muda como | O civil é preciso? |
|---|---|---|---|---|
| Lista de inscritos (`148`) | público | conteúdo gravado no ato | na composição | não |
| Resultado (`017`) | público | conteúdo gravado | na composição | não |
| Convocados (`149`) | público | conteúdo gravado | na composição | não |
| Agenda da Etapa (`167`) | público e convocados | documento gravado; **a página relê a inscrição** | na composição e na página | não |
| Relação do sorteio (`021`) | público, transmissão | **recomposta da inscrição, e coberta pelo resumo** | exige saber o nome na data | não |
| Convite por comissão, painéis da captação | equipe e convidados | só agregados | nada | não |
| E-mails da convocação, de resultado, de agenda, de pendência e lembrete | a pessoa | inscrição, no envio | um ponto por família | não |
| Portal: painel, acompanhamento, "O que já sabemos" | a pessoa | inscrição e conta | leitura única | não |
| "Seus dados", revisão, comprovantes | a pessoa | conta e inscrição | os dois nomes | **sim**: é como ela confere o que declarou |
| Requerimento em PDF (`221`, `242`) | setor, responsável | inscrição | os dois nomes | **sim**: vai ao Registro Acadêmico |
| Conferência de documento, na inscrição e na convocação | comissão | inscrição | os dois nomes | **sim**: o documento traz o civil |
| Coincidência de CPF (`182`) | quem decide o caso | inscrição | os dois nomes | **sim**: compara com o documento |
| Listagens da gestão, quadro da convocação, ordem, corte | gestão e presidência | inscrição | leitura única | não |
| Mesa de avaliação, agenda da banca, verificação por vídeo | avaliador e banca | inscrição | leitura única | não: a banca trata a pessoa pelo nome social |
| Apoio ao atendimento (`236`) | Apoio e Gestor | inscrição | leitura única | não: CPF e protocolo identificam |
| Pacote do setor: pastas | setor | inscrição | leitura única | não |
| Pacote do setor: relação e página da pessoa | setor | inscrição | os dois nomes | **sim** |
| Planilha de matrícula (`031`) | exportador | conta | civil na coluna, social no relatório | **sim**: não há coluna para o outro |
| Relatório consolidado e de encerramento | gestão | agregados e protocolos | conferir na implementação | não |
| ifes-ads (`210`) | serviço externo | não envia nome | nada | não |
| Trilha e logs | auditoria | sem nome | nada | não |

## Os quatro pontos difíceis

1. **A relação do sorteio e a página da agenda releem a inscrição.** Trocar o nome depois de publicadas mudaria o publicado e quebraria a conferência do resumo. É preciso saber que nome valia na data: por isso o histórico na conta.
2. **A inscrição enviada é imutável, por gatilho.** O nome social não cabe nela. Fica na conta, e quem lê o nome passa por um lugar só.
3. **A conta não é chave estrangeira da inscrição** (`010`). A leitura é pelo identificador da pessoa, e as listagens precisam trazê-la em lote para não custar uma consulta por linha.
4. **A busca por nome da gestão é direta no banco.** Achar pelo civil, para quem não o vê, revelaria que ele existe.

## O que a auditoria não cobriu

- A leitura foi do código. Nenhuma tela foi percorrida com nome social, porque ele não existe.
- Os 70 templates da gestão que imprimem nome não foram abertos um a um. Na implementação, deixou de ser preciso: `nome` já é o social, e um teste abre todas as telas que o cenário alcança procurando o civil.
