# Contrato: as telas (198)

Os textos entre aspas são os da interface. ‹…› é dado da tela.

## 1. O bloco "Em seguida" (incremento A)

Logo abaixo da mensagem de sucesso, só depois de um ato que deu certo, com as classes do bloco da `139`
(UX-1700).

```text
✓ ‹Frase do que foi gravado: o ato e o objeto.›             ← existente ou nova (FR-10001)
Em seguida, neste Edital: ‹ato› — ‹onde› (sua);              ← link, se é da pessoa
  ‹ato› — ‹onde› (‹quem publica resultado›);
  ‹ato› — ‹onde› (aguarda até ‹dd/mm/aaaa›).                 ← no máximo três (FR-10003)
  E mais ‹N› no Centro.                                      ← só se sobrar
Voltar ao Centro de Controle do Edital · Voltar a ‹lista›   ← a lista, quando a tela é de uma
```

Sem nada em aberto: *"Nada mais em aberto neste Edital."* — ou *"… sobre ‹a frente›"*, quando há
recorte (FR-10004). A volta continua.

**Cadeia da Retificação** (FR-10014): o "Em seguida" é o passo seguinte da Retificação, na frase que o
Centro já usa: *"Retificação ‹situação›: aguarda ‹papel›"*, ou *"o próximo ato é seu: ‹ato›"*, com
link.

**Série** (FR-10028): o "próximo" é o da própria tela ("Próximo a conferir", "Próxima inscrição"), e a
volta ao Centro vem ao lado.

## 2. A publicação do resultado da Etapa (FR-10011)

- Trilha: *Processos Seletivos › ‹código› › Edital ‹N/AAAA› › Publicar o resultado de ‹Etapa›*.
- "Entenda o ato", recolhido, como nas outras publicações.
- Depois de publicar: *"Resultado ‹preliminar|definitivo› de ‹Etapa› publicado."* e o link *"Ver na
  página pública"* para o documento; depois o bloco da seção 1, recortado.

## 3. As trilhas das telas da Etapa (FR-10012)

*Processos Seletivos › ‹código› › Edital ‹N/AAAA› › ‹Etapa› › ‹tela›*, em Distribuição, Ocorrência,
Impedimentos, Conclusões, Resultados e Encaminhar ao vivo. "Alocação por Etapa" continua na página do
Processo.

## 4. O cartão "Precisa fazer outra coisa?" (incremento B)

Dentro da coluna de "O que fazer agora", depois dela; empilha no estreito (UX-1701).

```text
Precisa fazer outra coisa?
  Corrigir o Edital ou mudar uma data                       ← link para a Retificação
    por Retificação: homologada e publicada antes de valer
  Informar os candidatos
    Comunicado do Edital — na página pública                ← só com a chave ligada
    Aviso aos candidatos — e-mail sobre um resultado ou chamada
  Ver as inscrições recebidas (‹N›)
  Suspender as inscrições                                   ← ou "Retomar as inscrições"
    reversível: a retomada é publicada como a suspensão

  Encerrar ou cancelar o Edital                             ← por último, peso fraco (UX-1702)
    a tela de cada um mostra antes o que ainda está em aberto
```

**Quem não pode** (`Q-OP-1` — só a quem conduz): a linha em texto, sem link:
*"Corrigir o Edital ou mudar uma data — quem elabora Retificações propõe; depois, homologação e
publicação."* Nenhuma linha nomeia permissão (FR-10020).

**O que nunca aparece** (FR-10018): a ação que não existe para o Edital (inscrições antes da
publicação), a de chave desligada (comunicado, suspensão), a incompatível com o estado (retificar o
encerrado, suspender sem período aberto), e a que a `104` desabilita com motivo. Desde 21/12, também o aviso aos candidatos sem resultado publicado nem chamada comunicada por publicação. "Retomar as inscrições" é a exceção ao lugar só: continua também ao lado do estado das inscrições (FR-10023).

**Sem nenhuma linha**, o cartão não aparece (FR-10022).

**"Avisos aos candidatos", a página de destino do aviso** (segunda decisão de 21/12, FR-10017):
além dos resultados publicados, a quem conduz:

```text
Chamadas publicadas
  ‹Perfil› · ‹marco› · lista «‹lista›»: avisar pela convocação do marco  ← à seção do aviso
  (com o envio desligado: "envio de avisos desabilitado nesta instalação", sem link)
A prévia do aviso, e a lista das publicações já avisadas, ficam na convocação.
```

Com chamada e sem resultado, "Resultados publicados" não aparece, e com ele o "Nenhum resultado foi
publicado neste Edital ainda".

## 5. Minhas atividades (FR-10024)

A nota de cobertura: *"As ações que você decide fazer, sem que o certame as exija, ficam em «Precisa
fazer outra coisa?», no Centro de Controle de cada Edital."* (só depois de B).
