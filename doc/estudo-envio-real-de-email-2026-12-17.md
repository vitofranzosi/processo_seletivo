# Estudo e auditoria — envio real de e-mail pelo SMTP institucional — 17/12/2026

Pedido do usuário: estudar o que o sistema já tem sobre envio de e-mail e propor um jeito simples de
ligar o **SMTP institucional**, com duas formas ativas:

- **homologação**: poder enviar de verdade **e** continuar com o Mailpit;
- **produção**: só envio real.

Sem spec nova. Este documento traz o diagnóstico, as opções e, na **§5**, a decisão do usuário e o
que foi implementado.

> **Decisão (17/12):** o objetivo é **garantir que o e-mail real funciona**, e o SMTP institucional
> usa a porta 587. Foi adotado o **Caminho 2**: a aplicação envia ao servidor real pelo mesmo
> caminho da produção, e uma cópia vai ao Mailpit. O Caminho 1 fica registrado como alternativa.

---

## 1. O que existe hoje

### 1.1 Quem envia

Todas as mensagens saem por **um único ponto**: o mecanismo configurado em `EMAIL_BACKEND`. Nenhum
módulo abre conexão SMTP por conta própria, e a guarda `tests/test_avisos_sem_correio_real.py`
confere isso nos avisos. Portanto, **trocar o destino do correio é configuração, e não código**.

| Módulo | Situações (FR-084 revista) | Como envia | Falha |
|---|---|---|---|
| `identidade/application/mensagem.py` | código de acesso, código de vínculo, mudança de credencial | `EmailMultiAlternatives.send()`, síncrono, dentro da requisição | registra no log; o candidato não entra |
| `inscricoes/application/mensagem.py` | confirmação da inscrição (181), cancelamento (190) | idem, depois do commit | registra na trilha; botão "enviar de novo" |
| `convocacao/application/comunicar.py` | convocação e correção | idem; **conta o retorno de `send()`** (0 = falha) | comunicação registrada como `FALHA` |
| `avisos/application/despacho.py` | aviso 066, pendência 134, agenda 167 | `get_connection()` aberta uma vez e `send_messages()` por aviso; roda no comando `despachar_avisos` | **classifica a exceção do `smtplib`** em aceita, temporária, definitiva ou indeterminada (`avisos/domain/resposta.py`) |
| `coincidencias/application/notificacoes.py` | aviso operacional à comissão (182) | `send()` depois do commit | só log |

Duas consequências para qualquer desenho:

1. O **retorno** de `send_messages` e a **exceção** do servidor real têm significado no sistema
   (convocação e avisos). Uma solução que esconda o servidor real atrás de outro deixa de registrar
   recusas reais.
2. Todo envio é síncrono e limitado por `EMAIL_TIMEOUT` (20 s). Um SMTP real é mais lento que o
   Mailpit, mas cabe no limite.

### 1.2 Configuração

| Onde | O que faz |
|---|---|
| `config/settings/base.py:311-322` | lê `DJANGO_EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_TIMEOUT`. **Não lê `EMAIL_USE_SSL`.** |
| `config/settings/production.py:152-190` | recusa subir com mecanismo que não entrega (console, dummy, locmem, filebased), sem remetente, ou com o SMTP sem `EMAIL_HOST` |
| `backend/.env.example:78-101` | console por padrão; `localhost:1025` sem TLS |
| `compose.yaml:39-74` | serviço `correio` (Mailpit, UI em `:8025`); o `app` recebe **no bloco `environment:`** o backend SMTP apontado para `correio:1025` |
| guia de implantação §10.4 e §16 | roteiro completo de produção: preencher, pré-voo, testar conexão sem enviar, `sendtestemail` |

**A produção já está pronta para "só e-mail real".** Ela roda sem compose (systemd e gunicorn, §8 e
§12 do guia) e recusa qualquer mecanismo que não entregue. Falta só preencher o `app.env` com os
dados do setor de correio.

---

## 2. Achados

| # | Achado | Gravidade | Efeito |
|---|---|---|---|
| A-1 | **No compose, o `environment:` do `app` sobrescreve o `backend/.env`** para `DJANGO_EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT` e `EMAIL_USE_TLS`. | Alta para homologação | Na homologação (CEF-GPS, que roda o `compose.yaml`), **não dá para apontar ao SMTP real pelo `.env`**: ele é ignorado sem aviso. |
| A-2 | **Nada roda `despachar_avisos` no compose.** O entrypoint só sobe o `runserver`; o timer `ps-avisos` existe só na receita de produção (§16.4/§21.4). | Baixa (só desenvolvimento) | **Na homologação, o despacho roda por um cron do sistema operacional do CEF-GPS**, fora do repositório (conferido no `crontab` do root em 17/12): `* * * * * cd /opt/processo_seletivo && docker compose exec -T app python manage.py despachar_avisos`, com log em `/var/log/gps-despacho-avisos.log`. Por rodar **dentro do container `app`**, ele herda o ambiente do compose e usa o mesmo correio de homologação: o aviso a destinatário permitido sai de verdade, e uma falha da cópia ao Mailpit aparece nesse log. No compose local, sem o cron, o comando é rodado à mão. |
| A-3 | **Sem `EMAIL_USE_SSL`** (porta 465, SSL implícito). Gap já conhecido (P-5 da auditoria de configurações, I-4 do guia). | Média | Se o SMTP institucional só oferecer a 465, nem produção nem homologação conectam. O Django suporta isso nativamente: basta ler a variável e recusar `TLS` e `SSL` ligados juntos. |
| A-4 | **O guia (§10.3) diz que a homologação usa `config.settings.production` e SMTP real só para caixas da equipe**, mas a homologação real (CEF-GPS) roda o compose com settings de desenvolvimento. | Média (documental) | Quem segue o guia espera barreiras que a homologação não tem. Convém registrar o ambiente como ele é. |
| A-5 | **Remetente de exemplo.** O `.env` de exemplo usa `nao-responda@exemplo.test`. | Alta quando ligar o real | Com envio real, o servidor institucional recusa o remetente, ou a mensagem vai para o spam (SPF, DKIM, DMARC). A homologação precisa de um `DEFAULT_FROM_EMAIL` autorizado pela TI. |
| A-6 | **Dados fictícios com endereço "real".** O treinamento usa `locmem` e o domínio `.test`, mas pessoas da equipe digitam endereços quaisquer ao testar o portal. | Alta quando ligar o real | Sem lista de destinatários permitidos, a homologação manda código de acesso ou convocação a estranhos. **O envio real em homologação precisa de lista de permitidos.** |
| A-7 | **A UI do Mailpit mostra todos os códigos de acesso.** | Média | Na homologação, quem alcança a porta 8025 lê o código de qualquer caixa e entra como ela no portal de homologação. Confirme que a porta só abre no perímetro da equipe. |
| A-8 | **`axllent/mailpit:latest` sem versão fixa.** | Baixa | O relay por variável de ambiente depende de uma versão recente. Fixe a tag que for validada. |

---

## 3. As opções

### Caminho 1 — relay do Mailpit, sem código (recomendado para começar)

O Mailpit tem **relay SMTP embutido**: ele guarda a cópia de toda mensagem, como hoje, e
**repassa ao servidor real** as que casarem com uma expressão regular de destinatários. Tudo se
configura por variáveis de ambiente (`MP_SMTP_RELAY_*`), segundo a
[documentação oficial](https://mailpit.axllent.org/docs/configuration/smtp-relay/).

```
app ──SMTP──▶ Mailpit (guarda tudo, UI :8025) ──relay só p/ permitidos──▶ SMTP institucional
```

- **Desenvolvimento**: nada muda. Sem variável de relay, o Mailpit só captura.
- **Homologação**: o Mailpit captura tudo **e** entrega de verdade a quem estiver na lista. Na
  UI, o botão "Release" entrega qualquer mensagem capturada, limitado por `allowed-recipients`.
- **Produção**: não tem Mailpit. O app fala direto com o SMTP institucional, como o guia §10.4 já
  descreve, e `production.py` já recusa o resto.

**Mudança no `compose.yaml`** — só no serviço `correio`, com o arquivo opcional (Compose 2.24 ou
mais recente):

```yaml
  correio:
    image: axllent/mailpit:v1.XX   # fixar a versão validada (A-8)
    env_file:
      # Só a homologação tem este arquivo. Sem ele, o Mailpit só captura, como hoje.
      - path: backend/.env.correio
        required: false
```

**`backend/.env.correio`**, só no servidor de homologação. Já fica fora do Git: o `.gitignore`
cobre `.env.*`. **Use aspas simples** para o Compose não interpretar o `$` das regex:

```
MP_SMTP_RELAY_HOST='<SMTP_HOST da TI>'
MP_SMTP_RELAY_PORT='587'
MP_SMTP_RELAY_STARTTLS='true'
# Se a TI só oferecer a 465: MP_SMTP_RELAY_TLS='true' no lugar de STARTTLS
MP_SMTP_RELAY_AUTH='login'
MP_SMTP_RELAY_USERNAME='<conta>'
MP_SMTP_RELAY_PASSWORD='<senha>'
MP_SMTP_RELAY_RETURN_PATH='<remetente autorizado>'
# Entrega automática só a estes destinatários (equipe):
MP_SMTP_RELAY_MATCHING='(@ifes\.edu\.br|fulano@gmail\.com)$'
# O que a UI deixa liberar à mão:
MP_SMTP_RELAY_ALLOWED_RECIPIENTS='@ifes\.edu\.br$'
# Nunca, nem à mão:
MP_SMTP_RELAY_BLOCKED_RECIPIENTS='\.(test|example|invalid)$'
```

Além disso, no `backend/.env` da homologação: `DEFAULT_FROM_EMAIL` com o remetente autorizado (A-5).
Para desligar o envio real, basta apagar ou renomear o `.env.correio` e rodar o script de
atualização.

**Limites deste caminho**, que precisam ser aceitos de forma consciente:

- **O sistema registra "aceita" quando o Mailpit aceita**, e não quando o SMTP institucional aceita.
  Uma recusa 5xx do servidor real não chega à trilha da convocação nem do aviso: fica só no log do
  Mailpit (`docker compose logs correio`). A documentação não diz se o relay tenta de novo.
- **A homologação não ensaia o caminho do app até o SMTP real** (STARTTLS, conta e timeout vistos
  pelo Django). Dá para ensaiar à parte, sem mexer em nada, com
  `docker compose run --rm -e EMAIL_HOST=… -e EMAIL_PORT=587 -e EMAIL_USE_TLS=true -e EMAIL_HOST_USER=… -e EMAIL_HOST_PASSWORD=… app python manage.py sendtestemail <caixa da equipe>`.
  O `-e` do `run` vence o `environment:` do arquivo.
- A documentação diz "destinatários", mas não diz se o `MATCHING` olha o envelope ou o cabeçalho
  `To`. O sistema manda um destinatário por mensagem, então dá no mesmo, mas **confirme no primeiro
  teste**.
- `MP_SMTP_RELAY_ALL` **não deve ser usado**: entregaria a qualquer endereço digitado (A-6).

### Caminho 2 — backend "roteador" na aplicação (fiel, com pouco código)

Um `EMAIL_BACKEND` próprio, por exemplo `processo_seletivo.shared.correio_roteador.EmailBackend`,
que decide mensagem a mensagem:

- o destinatário **está na lista de permitidos** → vai ao SMTP real, e uma cópia vai ao Mailpit;
- o destinatário **não está** → vai só ao Mailpit.

O retorno e a exceção são **sempre os do destino principal**. Assim, o despacho dos avisos e a
convocação continuam classificando a resposta do servidor real. A cópia ao Mailpit é melhor
esforço: se falhar, registra no log e não muda o resultado.

| Variável | Desenvolvimento | Homologação | Produção |
|---|---|---|---|
| `DJANGO_EMAIL_BACKEND` | roteador (compose) ou console | roteador | **`smtp.EmailBackend`**; `production.py` recusa o roteador |
| `CORREIO_COLETOR_HOST` / `_PORTA` | `correio` / `1025` (compose) | idem | — |
| `CORREIO_ENVIO_REAL` | `false` | `true` | — |
| `CORREIO_ENVIO_REAL_PARA` | — | regex dos permitidos | — |
| `EMAIL_*` | ignorados com `ENVIO_REAL=false` | SMTP institucional | SMTP institucional |

O que entra:

- o módulo do backend (~80 linhas) e testes unitários com sub-backends `locmem` (sem rede, como
  `tests/fixtures/correio.py`);
- uma recusa a mais em `production.py`, e o teste dela em `tests/test_configuracao_producao.py`;
- no `compose.yaml`, **trocar a sobrescrita de `EMAIL_HOST` e afins** (A-1) por
  `DJANGO_EMAIL_BACKEND: <roteador>` e `CORREIO_COLETOR_HOST: correio`, para que os `EMAIL_*` do
  `.env` passem a valer;
- atualizar o `.env.example`, o README e o guia §10.3/§10.4.

Cuidados de implementação:

- `open()` abre o real e **deixa a exceção subir**, porque o despacho conta com `ConexaoNaoAbriu`.
  O coletor abre em melhor esforço.
- A conexão é aberta uma vez e reusada pelo despacho: o roteador mantém as duas conexões abertas até o
  `close()`.
- A guarda `test_situacoes_de_mensagem.py` não é afetada: o roteador não monta mensagem, só a
  encaminha.

### Comparação

| | Caminho 1 (relay do Mailpit) | Caminho 2 (roteador no app) |
|---|---|---|
| Código novo | nenhum; só compose e um `.env` no servidor | backend, testes e uma recusa em produção |
| Produção | já pronta | já pronta, mais uma recusa explícita |
| Mailpit guarda tudo na homologação | sim | sim (cópia) |
| Lista de permitidos | regex do Mailpit | regex no app |
| Recusa real (4xx/5xx) registrada no sistema | **não**; só no log do Mailpit | **sim** |
| Ensaia app → SMTP institucional | só pelo `sendtestemail` com `-e` | sim, em todo envio |
| Liberar à mão uma mensagem capturada | sim, pela UI | não |
| Onde fica a senha do SMTP na homologação | `backend/.env.correio` (container do Mailpit) | `backend/.env` (container do app) |

---

## 4. Recomendação

1. **Agora: Caminho 1 na homologação.** É a forma mais fácil de ter as duas coisas ativas ao mesmo
   tempo, sem tocar na aplicação. A produção segue o guia §10.4 como está.
2. **Junto com ele, mesmo sem código**:
   - fixar a versão do Mailpit (A-8);
   - `DEFAULT_FROM_EMAIL` autorizado no `.env` da homologação (A-5);
   - confirmar o perímetro da porta 8025 (A-7);
   - o despacho de avisos (A-2) já roda na homologação por cron do sistema operacional; nada a
     fazer no compose.
3. **Pequena mudança de código que vale para os dois caminhos**: ler `EMAIL_USE_SSL` (A-3), se a TI
   só oferecer a 465. `production.py` deve recusar `EMAIL_USE_TLS` e `EMAIL_USE_SSL` ligados juntos.
4. **Caminho 2 só se a homologação precisar provar**, de ponta a ponta, que uma recusa do servidor
   institucional aparece na trilha do aviso e da convocação. É o critério que separa os dois.

### Perguntas para a TI (setor de correio)

- servidor, porta e segurança: STARTTLS na 587, ou SSL implícito na 465?
- conta e senha do sistema, e o mecanismo de autenticação (`plain` ou `login`);
- remetente autorizado, e se SPF, DKIM e DMARC cobrem o servidor;
- limite de envio por minuto e por dia (vai em `AVISOS_LIMITE_POR_MINUTO`, guia §16.2);
- se a homologação pode usar a mesma conta da produção, ou se terá conta própria (recomendado).

### Verificação na homologação, depois de ligar o relay

1. Pedir o código de acesso no portal com uma caixa **permitida**: chega na caixa real **e** aparece
   no Mailpit.
2. Pedir com uma caixa **não permitida**: aparece só no Mailpit, e o log do `correio` não mostra
   relay.
3. Pedir com `qualquer@exemplo.test`: só no Mailpit.
4. Liberar uma mensagem capturada pela UI a um endereço fora do `ALLOWED_RECIPIENTS`: a UI recusa.
5. Conferir o cabeçalho da mensagem recebida: remetente, SPF e DKIM `pass`, e que não caiu no spam.

---

## 5. O que foi implementado (Caminho 2)

Formalizado na spec [`195`](../specs/195-correio-real-em-homologacao/spec.md), com os
requisitos, as decisões, a matriz de rastreabilidade e a ordem segura de atualização da homologação
([quickstart](../specs/195-correio-real-em-homologacao/quickstart.md)).

| Arquivo | Mudança |
|---|---|
| `backend/processo_seletivo/shared/correio_de_homologacao.py` (novo) | o backend: coletor sempre; SMTP real para o destinatário permitido, com o resultado e a exceção do servidor real |
| `backend/config/settings/base.py` | `CORREIO_COLETOR_HOST`, `CORREIO_COLETOR_PORTA`, `CORREIO_REAL_PERMITIDOS` |
| `backend/config/settings/production.py` | recusa o correio de homologação: em produção, só `smtp.EmailBackend` |
| `compose.yaml` | o `app` usa o correio de homologação e **deixa de sobrescrever os `EMAIL_*`** (A-1), que passam a ser o SMTP real do `backend/.env` |
| `backend/.env.example` | a variável `CORREIO_REAL_PERMITIDOS`, vazia, e o comentário corrigido |
| `backend/tests/unit/test_correio_de_homologacao.py` (novo) | a regra, o resultado, as falhas e a configuração, sem rede |
| `backend/tests/test_configuracao_producao.py` | o caso da recusa em produção |

**Com lista, a conexão real abre junto com a do coletor** (revisão de 17/12). O despacho abre a
conexão uma vez por execução: o servidor real fora do ar ou a conta recusada viram
`ConexaoNaoAbriu`, sem tentativa registrada e com nova tentativa no minuto seguinte, e a sessão
é uma só para a execução inteira, sem um login por mensagem — como em produção. A lista sem
`EMAIL_HOST`, o correio de homologação sem coletor e a porta do coletor inválida são recusados
**na subida**, com o nome da variável.

**Com a lista vazia, o comportamento é o de antes**: tudo vai ao Mailpit. Desenvolvimento e CI não
mudam.

**A lista.** São endereços inteiros e domínios começados por `@`, separados por vírgula, sem
diferença de maiúsculas. `@ifes.edu.br` não alcança `@cefor.ifes.edu.br`: um subdomínio precisa ser
listado. Uma mensagem com vários destinatários só vai ao servidor real se todos forem permitidos.

**Prova feita.** Testes unitários (22 casos, sem rede) e uma prova por SMTP de ponta a ponta no
compose local, com o lado "real" apontado também ao Mailpit. A mensagem a `@ifes.edu.br` chegou
**duas** vezes (cópia e envio real), e a mensagem a `@exemplo.test`, **uma**.

**Prova contra o servidor institucional** (17/12, compose local com o `.env` de quem testou):
porta 587 com STARTTLS e certificado válido, autenticação `LOGIN` aceita pela conta do sistema,
e o `sendtestemail` a uma caixa da lista foi aceito pelo servidor, copiado ao Mailpit e
**confirmado na caixa de entrada** pelo usuário.

### Ligar na homologação (CEF-GPS)

No `backend/.env` do servidor, antes de rodar `/root/cef-gps-update.sh --update`:

```
EMAIL_HOST=<servidor SMTP institucional>
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=<conta>
EMAIL_HOST_PASSWORD=<senha>
EMAIL_TIMEOUT=20
DEFAULT_FROM_EMAIL=<remetente autorizado pela TI>
CORREIO_REAL_PERMITIDOS=@ifes.edu.br,<caixas da equipe>
```

`DJANGO_EMAIL_BACKEND` não precisa mudar: o compose já define o backend. Para desligar o envio real,
esvazie `CORREIO_REAL_PERMITIDOS` e rode o script de novo.

**Verificação**, nesta ordem:

1. **Conexão, STARTTLS e conta, sem enviar** (como o passo 4 da §10.4 do guia):
   `docker compose exec app python manage.py shell -c "from processo_seletivo.shared.correio_de_homologacao import EmailBackend as B; c = B(); c.real.open(); c.real.close(); print('ok')"`.
2. `docker compose exec app python manage.py sendtestemail <caixa permitida>`: chega na caixa real
   **e** no Mailpit. Confira a caixa de entrada e o spam, o remetente, e se SPF e DKIM dão `pass`.
3. Peça o código de acesso no portal com uma caixa permitida: é o envio pelos workers, o mesmo da
   produção.
4. Peça com uma caixa **fora** da lista: só no Mailpit.
5. Para uma recusa real, envie a um endereço inexistente do domínio permitido. A convocação ou o
   aviso registra a falha definitiva, como faria em produção.

### O que continua em aberto

- **A-4**: o §10.3 do guia descreve uma homologação com settings de produção, diferente do CEF-GPS.
- **A-7** e **A-8**: o perímetro da porta 8025 e a versão fixa do Mailpit.
