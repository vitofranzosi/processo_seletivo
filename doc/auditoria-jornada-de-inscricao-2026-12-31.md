# Auditoria: o GPS consegue medir a jornada de inscrição?

*31/12/2026, sobre a `main` em `8c62e58cc`. Só diagnóstico: nenhuma linha do produto mudou.*

> **Depois desta auditoria:** a proposta foi aprovada no mesmo dia e virou a [spec 266](../specs/266-jornada-de-inscricao/spec.md). Três coisas mudaram em relação às seções 5 a 7: o prazo caiu de 60 para 30 dias sem movimento, a gravação passou de dois para quatro pontos do portal, e a tela conta jornadas, e não pessoas. Vale a spec.

## 1. Resposta

**Hoje, não.** O GPS conta bem a partir da inscrição aberta. Quem clica em "Inscrever-se nesta vaga" e para antes disso não aparece em número nenhum.

Numa prova com 26 pessoas fictícias, pelas telas reais:

| | Quantas enviaram, de cada 100 |
|---|---:|
| O que de fato aconteceu, desde o clique | 38 (10 de 26) |
| O que se calcula hoje, desde a inscrição aberta | 59 (10 de 17) |

As 9 jornadas que faltam são as que pararam no e-mail, no código e em "Seus dados". A proporção é do roteiro, e não uma estimativa do Ifes: a prova mostra que o número de hoje sai maior que o real, e não quanto.

**Recomendação:** gravar uma linha por jornada, em dois pontos do portal, **antes do primeiro processo seletivo em produção**. A tela pode vir depois; o clique que não se grava não volta.

**Falta decidir antes de construir** (seção 9): a `024` recusou medir funil e pediu decisão própria, e o encarregado de dados precisa opinar.

## 2. A jornada, passo a passo

| Passo | O que fica gravado hoje | Diz a vaga? | Por quanto tempo |
|---|---|---|---|
| Abriu a página do Edital | nada, por decisão da `024` | — | — |
| Clicou em "Inscrever-se" | o destino, só na sessão do navegador | sim | 14 dias |
| Informou o e-mail | o pedido de código | **não** | 60 dias, se nunca entrou; 1 ano, se entrou |
| Recebeu o código | se o servidor de correio aceitou | não | igual |
| Errou o código | quantas vezes | não | igual |
| Confirmou o código | o instante, e a conta criada | não | igual; a conta fica |
| Teve "Seus dados" recusado | **nada** | — | — |
| Completou "Seus dados" | a data e os campos, na trilha | não | permanente |
| Abriu a inscrição | a inscrição, com a hora | sim | permanente |
| Preencheu, anexou | cada gravação e cada arquivo, na trilha | sim | permanente |
| Teve telefone ou município recusado | **nada** | — | — |
| Teve arquivo ou envio recusado | a tentativa, com o motivo | sim | 1 ano |
| Enviou, cancelou, refez | cada ato, com a hora | sim | permanente |

Onde está no código: [o clique](../backend/processo_seletivo/portal/views.py#L2436), [o pedido de código](../backend/processo_seletivo/portal/views.py#L1166), ["Seus dados"](../backend/processo_seletivo/portal/views.py#L2016), [a abertura da inscrição](../backend/processo_seletivo/inscricoes/application/rascunho.py#L175), [as tentativas recusadas](../backend/processo_seletivo/apoio/models.py#L32), [o prazo dos pedidos](../backend/processo_seletivo/identidade/application/desafio.py#L458).

**O que falta não é registro, é ligação.** O GPS sabe que alguém pediu um código e sabe quem abriu inscrição, mas não guarda para qual vaga era o código.

**Há um clique que quase ninguém nota.** Depois de completar "Seus dados", a pessoa volta à página da vaga e precisa clicar em "Inscrever-se" de novo. Foi decisão consciente (abrir inscrição é ato registrado, e não pode acontecer sozinho). Hoje não se sabe quantas param ali.

## 3. O que dá para medir

**Já dá, com o que existe:**
- enviadas sobre abertas, por Edital e perfil (o [Relatório do Edital](../backend/processo_seletivo/interface/relatorio_do_edital.py#L1976) já mostra os dois números, sem a taxa);
- onde parou quem abriu: não preencheu, falta documento, pronta sem envio;
- tempo entre abrir e enviar;
- quem parou e voltou, pela maior pausa entre dois atos da mesma inscrição;
- cancelamento e reinscrição.

**Dá para reconstruir em parte:**
- pedidos de código e códigos usados, do GPS inteiro, sem separar por Edital;
- cliques por vaga no log do nginx, na instalação descrita no manual. Conta cliques, e não pessoas, e a homologação em Docker não tem esse log.

**Perde-se de vez:**
- para qual vaga foi cada código, assim que a sessão vence;
- quem clicou e fechou, depois de 14 dias;
- as recusas em "Seus dados", no telefone e no município.

## 4. A prova

26 pessoas, cada uma no próprio navegador, num banco criado e apagado pelo teste. Pararam em cada etapa, erraram e-mail e código, tiveram CPF e telefone recusados, voltaram dias depois em outro aparelho, cancelaram, refizeram. Uma entrou e nunca escolheu vaga; as outras 25 somam 26 jornadas.

| Etapa | Aconteceu | Mede-se hoje | Com a proposta |
|---|---:|---:|---:|
| Clicaram | 26 | sem dado | 27 |
| Informaram o e-mail | 23 | sem dado | 23 |
| Confirmaram o código | 21 | sem dado | 21 |
| Completaram "Seus dados" | 18 | sem dado | 18 |
| Abriram a inscrição | 17 | 17 | 17 |
| Enviaram | 10 | 10 | 10 |

- **O 27 é o erro conhecido.** Uma pessoa clicou no celular, fechou antes do e-mail e recomeçou no computador. Sem e-mail não há como saber que é a mesma, e não vale a pena rastrear aparelho para descobrir.
- **Três cliques da mesma pessoa contaram um.** Quem trocou de aparelho depois do e-mail também contou uma vez, assim como quem cancelou e refez.
- **Três recusas não deixaram rastro:** e-mail malformado, CPF inválido e telefone inválido.
- **O tempo apaga.** Passados 70 dias da limpeza normal, os 23 e-mails viraram 21. Com o fechamento da seção 6, continuaram 23.
- **O custo é pequeno:** gravar levou 0,35 ms na mediana. Com a tabela travada de propósito, a gravação desistiu em 0,17 s e a inscrição seguiria sem ela.

Não medi com volume real nem com muita gente ao mesmo tempo. O roteiro e o resultado estão em [prova/](auditoria-jornada-de-inscricao-2026-12-31/prova/LEIA-ME.md).

## 5. As definições

- **Jornada:** uma pessoa numa vaga. Quem escolhe dois perfis tem duas.
- **Pessoa:** a conta, quando há; antes dela, o e-mail do pedido de código; antes dele, a sessão do navegador. Cada nível se junta ao seguinte quando ele aparece.
- **Conclusão:** jornadas com envio sobre jornadas com clique. A cancelada continua contando como enviada, e o cancelamento aparece à parte.
- **Não concluída:** só depois que as inscrições fecham. Antes disso, a pessoa "está" na etapa.
- **Parou e voltou:** ficou mais de 12 horas sem nenhum ato na inscrição e depois praticou outro. As 12 horas são proposta minha.
- **Já autenticada, com cadastro completo:** o clique já abre a inscrição, e ela conta em todas as etapas anteriores.
- **Tempo:** a mediana entre abrir e enviar. O tempo desde o clique não se guarda depois do fechamento.

**Cuidado com número pequeno.** Com 100 jornadas por Edital, uma diferença de até 13 pontos entre dois Editais pode ser acaso. Com 1.000, até 4. A tela mostra sempre o total junto da taxa.

## 6. A menor evolução

| Caminho | O que responde | Por que sim ou não |
|---|---|---|
| A. Só mostrar o que já existe | da inscrição aberta ao envio | não custa registro, e esconde justamente a parte que se quer ver |
| B. Contar cliques por dia | quantos cliques | não separa pessoa de clique, nem diz onde parou |
| **C. Uma linha por jornada** | **a pergunta inteira** | **uma tabela e dois pontos de gravação** |
| D. Ferramenta de analytics | navegação completa | manda dado de candidato a terceiro, e nada aqui precisa disso |

**Recomendo a C.** A linha guarda a vaga, a hora do clique, a conta (se já houver) e qual pedido de código veio daquele clique. O resto se lê das tabelas que já existem.

1. **No clique:** cria a linha, uma por vaga em cada sessão.
2. **No pedido de código:** anota qual foi.
3. **No "Sair":** a sessão esquece, para a próxima pessoa do mesmo computador começar do zero.
4. **Na limpeza diária, antes dos 60 dias:** sai da tabela tudo o que liga a alguém. Fica só o Edital, o perfil, o dia e a etapa em que parou quem não abriu inscrição. Quem abriu já está contado pela própria inscrição.

A gravação fica fora do ato, com espera máxima de 0,1 s, e uma falha nela nunca chega à pessoa. É o padrão que o registro de tentativas já usa, acrescido do limite de espera, que hoje ele não tem.

**Junto, porque são poucas linhas:** registrar a recusa em "Seus dados", no telefone e no município, dizendo só o campo. Serve também ao Apoio ao atendimento.

**Fica de fora:** visita à página, aparelho, origem do clique, painel novo, alerta e mensagem a quem parou. Aparelho e origem podem entrar depois, se uma decisão depender deles.

Limites: duas pessoas no mesmo navegador, sem "Sair" entre elas, contam como uma até a segunda informar o e-mail; e um robô que preencha o formulário conta como jornada, contido só pelo limite de envios do nginx.

## 7. Onde mostrar

No **Relatório do Edital**, logo depois de "Procura". A página existe, já é restrita à gestão e à presidência, e é lida quando se avalia o Edital. Nenhum menu novo.

![A seção com as inscrições encerradas](auditoria-jornada-de-inscricao-2026-12-31/prototipo/inscricoes-encerradas-1280.png)

Com as inscrições abertas, a frase e a coluna mudam: ninguém é chamado de desistente antes do prazo.

![A seção com as inscrições abertas](auditoria-jornada-de-inscricao-2026-12-31/prototipo/inscricoes-abertas-1280.png)

Os números de antes da inscrição são fictícios. No celular, as barras somem e a tabela fica.

Segue a regra atual do relatório: perfil com menos de 5 inscrições não se detalha. A soma de vários Editais, que serve ao argumento institucional, cabe depois no relatório consolidado que já existe.

## 8. Ifes Ads

Os dois funis se encaixam sem sobreposição. O Ifes Ads mede enviado, aberto e clicado; o GPS só o avisa quando a inscrição é enviada. O trecho do meio é exatamente o que esta proposta mede.

- **Quem vem por conta própria** entra na medição do GPS do mesmo jeito, porque ela começa no clique dentro do GPS.
- **Separar campanha de procura espontânea** só é possível depois do envio, e só no Ifes Ads, que liga pelo CPF ou pelo e-mail.
- **Não recomendo mandar ao Ifes Ads quem parou no caminho.** Seria dado pessoal de quem não se inscreveu, para outra finalidade.

## 9. O que precisa de decisão

| | Decisão | De quem | Minha recomendação |
|---|---|---|---|
| D-1 | Medir a partir do clique. A `024` (D-008) recusou funil "nesta feature" e pediu decisão própria; a auditoria de 12/10 deixou a questão aberta (Q1) | sua | sim, só do clique em diante; páginas visitadas continuam sem registro |
| D-2 | Ligar o pedido de código à vaga por até 60 dias, e dizer isso no aviso de privacidade | encarregado de dados | pedir com este relatório; sem o sim, fica o caminho A |
| D-3 | Usar a trilha para medir pausas. A `022` deixou esse uso em aberto | sua | sim, só somado, nunca por pessoa |
| D-4 | Gravar antes do primeiro processo em produção | sua | sim; a tela pode esperar |
