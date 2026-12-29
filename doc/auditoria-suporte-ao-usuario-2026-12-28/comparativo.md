# Anexo D — As mesmas perguntas, depois das specs 235 e 236

Repetido em 28/12/2026, no mesmo banco isolado da auditoria, com o código da
[`235`](../../specs/235-registro-do-que-se-perde/spec.md) (registro) e da
[`236`](../../specs/236-apoio-ao-atendimento/spec.md) (Apoio ao atendimento). Pessoas novas e fictícias repetiram os
gestos pelo portal; o servidor de correio era de mentira. Depois, cada pergunta foi feita como ela chega: procurando
na tela pelo nome, e-mail, protocolo ou código que viria na mensagem. Roteiros e saídas estão em
[`evidencias/`](evidencias/), e as telas, em [`capturas/depois/`](capturas/depois/).

## O resultado

| | Antes | Depois |
|---|---|---|
| Resolve pela tela | 8 | **24** |
| Em parte | 8 | **3** |
| Só com terminal | 4, e mais uma parte da pergunta 7 | **0** |
| Sem resposta | 8 | **2**, à espera de decisão institucional |

São 29 perguntas nos dois lados. "Resolve" quer dizer que quem atende consegue responder ao que foi perguntado; não quer dizer que o problema da pessoa deixou de existir.

**Do e-mail até a resposta são dois gestos**: procurar e abrir a pessoa. Antes, "não recebi o comprovante" pedia cinco
telas, e a resposta não estava na última.

**O que mudou de natureza.** Na auditoria, uma candidata fez onze gestos e seis recusas não deixaram marca. Agora a
página dela mostra cada uma, com hora, minuto, segundo e motivo ([captura](capturas/depois/d2-pessoa-que-tentou-antes-do-prazo.png)).

**A homologação independente, no mesmo dia, contou 19, 8 e 2**, com critério mais exigente e casos que este roteiro não tinha. Três das diferenças eram defeito e foram corrigidas: a convocada que já entregou tudo (pergunta 18), a causa do código que não chegou (1) e as duas contas da mesma pessoa (5 e 25). Continuam em parte, por escolha de
esperar o uso real: 14 (por que não há recurso aberto), 16 (quem registra o aceite), 17 e 20.

## Pergunta a pergunta

| # | Pergunta | Antes | Depois | O que a tela responde agora |
|---|---|---|---|---|
| 1 | Não estou recebendo o código | Só com terminal | **Resolve** | O servidor recusou, adiou ou aceitou, e quando. Se todos os e-mails são recusados e há prazo, o aviso vem no topo, com o telefone ([desktop](capturas/depois/d3-pessoa-que-nao-recebe-email.png), [celular](capturas/depois/m3-nao-recebe-email.png)) |
| 2 | Tento entrar e não consigo | Só com terminal | **Resolve** | Quantas vezes errou o código, se ele foi cancelado, e os pedidos barrados por limite |
| 3 | Digitei meu e-mail errado | Não há como | **Resolve** | Acha o endereço tentado e sugere o domínio provável ([captura](capturas/depois/d4-endereco-com-erro-de-digitacao.png)) |
| 4 | Perdi o acesso ao e-mail | Não há como | **Não há como** | A tela mostra o impedimento e o prazo. Trocar o e-mail depende do estudo de recuperação de acesso |
| 5 | Fiz a inscrição e ela não aparece | Resolve | **Resolve** | Sem escolher o Edital antes: começada e não enviada, até quando pode enviar e o que falta |
| 6 | Não recebi o comprovante | Em parte | **Resolve** | A confirmação não saiu, por quê, e o Gestor a reenvia ali mesmo |
| 7 | Deu erro na inscrição | Só com terminal ou não há como | **Resolve** | Separa falha do sistema de recusa por regra, com o motivo de cada uma |
| 8 | Tentei enviar antes do encerramento | Não há como | **Resolve** | O instante em que cada tentativa chegou, e o motivo |
| 9 | Não consegui anexar | Não há como | **Resolve** | Era imagem, passava do limite, não era PDF; com o tamanho e o documento |
| 10 | Enviei um documento e ele não aparece | Em parte | **Resolve** | Quando anexou, quando removeu e qual documento |
| 11 | Substituí: qual foi recebido? | Em parte | **Em parte** | As duas trocas, com hora e tamanho. O arquivo anterior continua sem existir |
| 12 | Não vejo minha classificação | Resolve | **Resolve** | O caminho para o percurso, a quem pode abri-lo |
| 13 | Minha classificação está errada | Resolve | **Resolve** | O mesmo percurso, com o motivo da posição |
| 14 | Não consigo recorrer | Em parte | **Resolve** | Se há prazo aberto, até quando e de quê; e a tentativa recusada |
| 15 | Não recebi minha convocação | Resolve | **Resolve** | O aviso que saiu ou não, o endereço, a hora e o motivo da recusa |
| 16 | Não aparece aceitar a vaga | Resolve, por explicação | **Resolve, por explicação** | Está convocada e até quando. A resposta sugerida aponta a página da inscrição |
| 17 | O requerimento não avança | Em parte | **Em parte** | Se foi enviado e quando. O rascunho do requerimento continua sem registro de instante |
| 18 | Entreguei e sigo com pendência | Resolve | **Resolve** | Cada documento da convocação, e o motivo que a comissão escreveu no devolvido |
| 19 | Minha tarefa não aparece | Em parte | **Resolve** | O que "Minhas atividades" mostra a ela, e quantas inscrições foram distribuídas em cada Etapa ([captura](capturas/depois/d6-equipe-sem-tarefa.png)) |
| 20 | Sou gestor e não consigo | Em parte | **Em parte** | Os papéis e vínculos, desde quando e quem os deu. A recusa em si, na gestão, não é registrada |
| 21 | Erro inesperado | Só com terminal | **Resolve** | O código de referência diz quando, o que se fazia e quem ([página de erro](capturas/depois/m5-pagina-de-erro.png), [consulta](capturas/depois/d5-codigo-de-referencia.png)). A causa técnica continua com a infraestrutura |
| 22 | Vários relatam o mesmo | Em parte | **Resolve** | Quantas outras pessoas tiveram falha ao fazer o mesmo, na mesma hora; e o aviso, na procura, quando os códigos deixam de sair |
| 23 | Recebi e-mail de seleção em que não me inscrevi | Não há como | **Resolve** | Se alguém pediu código com aquele endereço ou o usou numa conta |
| 24 | Nome ou CPF errado | Não há como | **Não há como** | Acha a pessoa e o prazo de cancelar. Corrigir depois do envio depende de regra institucional |
| 25 | Tenho duas contas | Não há como | **Resolve** | As duas contas e os e-mails de cada uma. Unir continua sendo ato da própria pessoa, no portal |
| 26 | Cancelei sem querer | Resolve, por explicação | **Resolve, por explicação** | Quando cancelou. É irreversível |
| 27 | Não recebi o aviso de cancelamento | Não há como | **Resolve** | Se a mensagem saiu, quando e para onde |
| 28 | Meu e-mail mudou | Só com terminal | **Resolve** | Os e-mails da conta, qual é o principal e quando trocou |
| 29 | O prazo mudou | Resolve | **Resolve** | O histórico público do Edital, sem mudança |

A 30ª, sobre o vídeo da verificação, continua fora: o recurso vem desligado.

## O que continua faltando

1. **Quem perdeu o e-mail** (4) e **quem tem nome ou CPF errado** (24). Dependem de a instituição dizer o que
   comprova a identidade e quem autoriza. A recuperação de acesso está em estudo próprio.
2. **O arquivo substituído** (11). Guardar cada versão é decisão de armazenamento e de dado pessoal.
3. **O rascunho do requerimento** (17) e **a recusa na gestão** (20). Registros que se somam sem mudar a tela.
4. **O que não chega ao GPS.** A página diz isso no fim da linha do tempo: a ausência não prova que a pessoa não tentou.

## O que as telas não mostram

CPF completo, código de acesso, nome de arquivo e texto digitado não aparecem em nenhuma delas; o teste
`test_nem_cpf_completo_nem_telefone_nem_nome_de_arquivo` cobra isso. O telefone só aparece quando a pessoa não consegue
entrar e há prazo correndo. Toda consulta vai à Trilha da unidade ([captura](capturas/depois/d9-trilha-com-as-consultas.png)).

## Limites desta repetição

- O correio real do Ifes, o nginx e o registro técnico de produção não entraram no teste.
- As pessoas fictícias entraram no mesmo minuto: os horários iguais nas capturas vêm do roteiro.
- Quem repetiu as perguntas foi quem construiu a tela. Falta o uso por quem responde ao e-mail.
