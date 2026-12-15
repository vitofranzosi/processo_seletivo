# Roteiro de testes manuais — Cancelamento da inscrição (187)

Para conferir a feature no ambiente local (compose) ou em homologação. Cada cenário diz quem entra,
o que fazer e o que tem de acontecer. Os requisitos entre parênteses são os da [spec](spec.md).

## Preparação

1. Ambiente de pé com as migrações da `187` aplicadas (`docker compose restart app` refaz a subida;
   o terminal deve mostrar `84 de 84 tabelas append-only`).
2. Demonstração populada (`docker compose exec app python manage.py seed_demo`), se o banco estiver
   vazio.
3. Pessoas e inscrições do roteiro:

   ```bash
   docker compose exec app python manage.py shell -c "exec(open('scripts/semear_cancelamento.py').read())"
   ```

   O script usa o primeiro Edital que recebe inscrições — no `seed_demo`, o **01/2026**, Perfil
   **Técnico de Laboratório**, com limite de **uma** inscrição por pessoa — e imprime os protocolos.
   Rodar de novo não duplica nada.

| E-mail | Situação deixada | Para |
|---|---|---|
| `ana.cancelamento@exemplo.test` | enviada | caminho feliz e nova inscrição no mesmo Perfil |
| `bruno.cancelamento@exemplo.test` | enviada | limite de inscrições: cancelar e se inscrever no outro Perfil |
| `carla.cancelamento@exemplo.test` (+ `carla.trabalho@exemplo.test`) | enviada | código só na principal, aviso nas duas |
| `daniel.cancelamento@exemplo.test` | **cancelada** | ver o resultado sem fazer o fluxo |
| `eva.cancelamento@exemplo.test` | enviada | recusas |
| `ana@exemplo.test` (do `seed_demo`) | enviada em Edital encerrado | fora do prazo |

**Entrar no portal**: <http://localhost:8000/selecoes/>, "Entrar", o e-mail da tabela; o código chega em
<http://localhost:8025>. Os e-mails do cancelamento (código e aviso) também chegam lá.

---

## Cenário 1 — Caminho feliz (Ana)

1. Entre como Ana. Em **Minhas inscrições**, clique no **título** do cartão do Edital 01/2026 (o
   botão "Acompanhar" leva ao acompanhamento; de lá, "Ver o que enviei" chega à mesma tela).
2. **Confira na tela "Minha inscrição"** (FR-8928, FR-8930):
   - o link **"Cancelar esta inscrição"**, em vermelho e com contorno, abaixo dos botões principais;
   - o bloco recolhido "Escolheu o perfil errado ou precisa corrigir algum dado?", que explica quem
     pode cancelar, até quando, o que acontece e como refazer.
3. Clique em "Cancelar esta inscrição". **Na tela de consequências** (FR-8911, UX-1100):
   - aparecem o protocolo, a data de envio e o prazo final das inscrições;
   - a lista diz que a inscrição deixa de valer, que os documentos não passam para outra inscrição
     e que o cancelamento não pode ser desfeito;
   - **"Voltar sem cancelar"** é o botão cheio, e "Continuar para confirmar" é o secundário;
   - os motivos são opcionais, com "Prefiro não informar" marcado.
4. Recarregue a página e volte a "Minha inscrição": **nada mudou** — a inscrição continua enviada.
5. Volte às consequências, escolha **"Escolhi o perfil errado"** e clique em "Continuar para
   confirmar". **Confira**:
   - a tela de confirmação diz "Enviamos um código para ana.cancelamento@exemplo.test";
   - mostra "Motivo: Escolhi o perfil errado";
   - em <http://localhost:8025> chegou **"Código para cancelar uma inscrição"**, sem protocolo nem nome
     da seleção, com o alerta de não compartilhar o código (FR-8912).
6. Digite o código, marque a declaração e clique em **"Cancelar minha inscrição"**. **Confira** (FR-8920):
   - a tela "Inscrição cancelada" com a data e a hora do cancelamento;
   - "Fazer nova inscrição" e o prazo;
   - "Baixar comprovante de cancelamento" baixa `Cancelamento INS-….pdf`. O PDF tem o título
     "COMPROVANTE DE CANCELAMENTO DE INSCRIÇÃO", o motivo e um código de verificação diferente do
     comprovante do envio (FR-8919);
   - "Ver comprovante do envio" mostra o comprovante antigo **com a faixa amarela "Inscrição
     cancelada em …"** e sem o botão de reenviar a confirmação;
   - em <http://localhost:8025> chegou **"Sua inscrição foi cancelada — Edital 01/2026"** (FR-8917).
7. **A cancelada não volta** (FR-8904, FR-8928). Com a URL da inscrição cancelada, tente abrir:
   - `/selecoes/inscricoes/<id>/` → leva a "Inscrição cancelada";
   - `/selecoes/inscricoes/<id>/revisao` → leva ao comprovante;
   - `/selecoes/inscricoes/<id>/acompanhamento` → leva a "Inscrição cancelada";
   - `/selecoes/inscricoes/<id>/cancelar` → leva a "Inscrição cancelada", sem pedir código de novo (FR-8929).
8. Em **Minhas inscrições**: o cartão mostra "Inscrição cancelada em dd/mm/aaaa", o protocolo e
   "Ver cancelamento".
9. **Nova inscrição no mesmo Perfil** (FR-8908, FR-8921): clique em "Fazer nova inscrição", escolha de
   novo "Técnico de Laboratório". Abre um **rascunho novo**, sem os documentos de antes. Anexe o
   documento, preencha o que faltar e envie: sai **outro protocolo**. A lista mostra as duas, a
   cancelada e a nova.

## Cenário 2 — Limite de inscrições e troca de Perfil (Bruno)

1. Entre como Bruno e abra a página da seleção do Edital 01/2026.
2. **Confira** (FR-8922): no Perfil "Professor de Informática" aparece "Limite atingido" e a frase
   "Para se inscrever nesta vaga, cancele antes…" com o link **"Ver como cancelar"**. O link leva
   direto às consequências da inscrição enviada.
3. Cancele a inscrição do Técnico (código em <http://localhost:8025>).
4. Volte à página da seleção: o Perfil "Professor de Informática" passa a oferecer a inscrição.
   Inscreva-se e envie. **O envio é aceito** — a cancelada não conta para o limite (SC-3103).

## Cenário 3 — Duas credenciais (Carla)

1. Entre com `carla.trabalho@exemplo.test`, que **não** é o e-mail principal da conta.
2. Peça o cancelamento. **Confira**: a tela diz que o código foi para
   `carla.cancelamento@exemplo.test`, e é lá que ele chega — nunca no e-mail com que se entrou (D-010).
3. Conclua o cancelamento. **Confira**: o aviso "Sua inscrição foi cancelada" chega **nos dois**
   e-mails (FR-8917).

## Cenário 4 — Recusas, nada é cancelado (Eva)

Depois de cada passo, volte a "Minha inscrição" e confira que ela continua enviada.

1. Peça o código e, na confirmação, clique em "Cancelar minha inscrição" **sem marcar a
   declaração**. A tela recusa com "Marque a declaração…". O mesmo código continua valendo no passo
   seguinte (FR-8913).
2. Marque a declaração e digite um **código errado**. A tela diz "Código incorreto. Restam N tentativas
   antes de este código ser cancelado." (UX-1102).
3. Peça um código com **outra conta** (por exemplo, Ana, antes de ela cancelar) e tente usá-lo na
   inscrição da Eva: é recusado. O código vale só para a inscrição para a qual foi pedido (D-013).
4. Clique em "peça outro código" duas vezes seguidas: a segunda vez pede para esperar (o mesmo
   intervalo do código de acesso).
5. Por fim, cancele de verdade com o código mais recente. Abra a tela em **duas abas** e confirme nas
   duas, uma logo após a outra: as duas levam a "Inscrição cancelada", e a gestão mostra **um** só
   cancelamento (FR-8914).

## Cenário 5 — Fora do prazo (inscrição do seed_demo)

1. Entre com `ana@exemplo.test` (Edital encerrado do `seed_demo`) e abra a inscrição enviada.
2. **Confira** (FR-8900): não há link "Cancelar esta inscrição", e a frase diz que o cancelamento era
   possível só durante o período de inscrições, até a data em que ele terminou.
3. Monte à mão `/selecoes/inscricoes/<id>/cancelar`: a tela volta para a inscrição com a recusa "O cancelamento
   só é possível enquanto as inscrições estão abertas. O prazo terminou em …".

## Cenário 6 — Titularidade

1. Copie a URL de cancelamento de uma inscrição da Eva.
2. Saia, entre como Bruno e abra a URL: **"não encontrado"**, a mesma resposta de uma inscrição que não
   existe (FR-8903).

## Cenário 7 — Gestão (Daniel já está cancelado)

Entre na gestão (<http://localhost:8000/gestao/>) com um perfil que consulte inscrições do Edital
01/2026.

1. **Inscrições do Edital** (FR-8924):
   - a seção **"Canceladas pela titular — N"** aparece depois de "Em preenchimento";
   - a coluna de situação diz "Cancelada pela titular em …";
   - nem o total de recebidas nem o de rascunhos contam as canceladas.
2. Abra a inscrição do Daniel. O dossiê mostra a faixa **"Cancelada pela titular em … · Motivo informado:
   Escolhi o perfil errado"** e continua listando os documentos enviados.
3. **Supervisão do Processo**: quando há canceladas, aparece a linha "N canceladas pela titular", à
   parte de recebidas e em preenchimento.
4. **Relatório do Edital** (FR-8925): a frase "N inscrições foram canceladas pela titular durante o
   período de inscrições, e não contam como recebidas" e o total de recebidas sem elas.

## O que não dá para ver à mão

Estes pontos têm teste automatizado e não aparecem na tela:

- **A imutabilidade no banco** (SC-3100), em
  `tests/integration/inscricoes/test_cancelamento_no_banco.py`.
- **A corrida de duas confirmações** em conexões diferentes (SC-3106), em
  `tests/integration/inscricoes/test_cancelamento.py`.
- **O caso de CPF coincidente dissolvido** (FR-8926, SC-3104), em
  `tests/integration/inscricoes/test_cancelamento_efeitos.py`. Os Editais de CPF coincidente da
  demonstração estão com as inscrições encerradas.
