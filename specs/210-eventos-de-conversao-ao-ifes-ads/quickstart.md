# Quickstart: Envio dos eventos de conversão ao ifes-ads

**Feature**: [spec.md](spec.md) | **Contrato**: [contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md)

> **Para implantar em produção, siga a §21.5 de
> [doc/implantacao-em-producao-ubuntu.md](../../doc/implantacao-em-producao-ubuntu.md#215-ligar-a-integração-com-o-ifes-ads)**,
> escrita para a equipe de infraestrutura, com a ordem dos passos nos dois servidores. As seções 1 a 5
> daqui são o resumo do desenvolvimento; em divergência, vale o guia.

## 1. Antes de ligar em produção (fora do GPS)

1. **Encarregado de dados:** levar ao encarregado de dados a finalidade (FR-11426) e a base legal sugerida (art. 7º, III,
   e art. 23 da LGPD) e registrar a resposta.
2. **Política de privacidade:** pedir à área responsável a menção, na política de privacidade institucional do
   Ifes, ao uso dos dados da inscrição para medir a divulgação dos processos seletivos (FR-11427, opção A).
   **A integração não é ligada em produção antes da publicação dessa menção.**
3. **Segredo:**
   - gerar 32 bytes aleatórios, uma vez só, direto no arquivo do GPS (seção 2);
   - entregar o valor à equipe do ifes-ads pelo cofre institucional, nunca por e-mail nem em chamado;
   - lá ele vai em `INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO`.
4. **Rede:** pedir que o Apache do ifes-ads libere `/api/v1/processo-seletivo/eventos/` para o IP de saída do servidor do GPS.
5. **NTP:** conferir a sincronia de relógio no servidor do GPS (`timedatectl` deve dizer
   `System clock synchronized: yes`). O ifes-ads recusa requisições com mais de 5 minutos de diferença.

## 2. Configuração no servidor do GPS

Guardar o segredo fora do repositório, legível só pelo usuário do serviço:

```bash
sudo sh -c 'f=/etc/processoseletivo/integracao-ifes-ads.segredo
  if [ -s "$f" ]; then echo "JÁ EXISTE: não gere outro"; exit 1; fi
  install -m 0400 -o processoseletivo -g processoseletivo /dev/null "$f"
  openssl rand -hex 32 > "$f" && echo "segredo gravado"'
```

O valor nunca vai na linha de comando: ficaria no histórico do shell e no registro do `sudo`.

No `app.env`:

```bash
INTEGRACAO_IFES_ADS=false                                   # liga só depois do passo 1
INTEGRACAO_IFES_ADS_URL=https://<ifes-ads>/api/v1/processo-seletivo/eventos/
INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO=/etc/processoseletivo/integracao-ifes-ads.segredo
INTEGRACAO_IFES_ADS_DESDE=                                  # a data do dia em que se liga, ISO 8601 com fuso
```

**O marco é a data do dia em que se liga** (D-012, emendada em 30/12/2026), por exemplo
`2027-01-04T00:00:00-03:00`. Atos anteriores a ele nunca são enviados (FR-11406). Numa pausa, ele não muda: o que
acontecer com a integração desligada segue quando ela for religada (FR-11421).

## 3. Timer

No molde do `ps-avisos` (§21.4 do guia):

```bash
sudo tee /etc/systemd/system/ps-ifes-ads.service >/dev/null <<'UNIT'
[Unit]
Description=Processo Seletivo — envio dos eventos de conversão ao ifes-ads
OnFailure=ps-alerta@%n.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/ps-manage enviar_eventos_ao_ifes_ads
UNIT
sudo tee /etc/systemd/system/ps-ifes-ads.timer >/dev/null <<'UNIT'
[Unit]
Description=Envio dos eventos de conversão, a cada minuto
[Timer]
OnCalendar=*-*-* *:*:00
AccuracySec=5s
[Install]
WantedBy=timers.target
UNIT
sudo systemctl daemon-reload && sudo systemctl enable --now ps-ifes-ads.timer
```

O comando sai com código diferente de 0 só nos casos da FR-11423. Integração desligada, nada a fazer, outra
execução em curso e falha temporária comum são estados normais.

## 4. Ligar e acompanhar

```bash
# depois do passo 1:
sudo sed -i "s/^INTEGRACAO_IFES_ADS_DESDE=.*/INTEGRACAO_IFES_ADS_DESDE=$(date +%FT00:00:00%:z)/" /etc/processoseletivo/app.env
sudo sed -i 's/^INTEGRACAO_IFES_ADS=false/INTEGRACAO_IFES_ADS=true/' /etc/processoseletivo/app.env
sudo systemctl start ps-ifes-ads.service; journalctl -u ps-ifes-ads -n 5 --no-pager
sudo ps-manage situacao_dos_eventos_ao_ifes_ads
```

Diante de um alerta:

| O que a situação mostra | Causa provável | O que fazer |
|---|---|---|
| `recusado` com `assinatura_invalida` | segredo diferente nos dois lados | alinhar o arquivo com o ifes-ads e liberar (abaixo) |
| `fora_da_janela` | relógio de algum servidor fora de sincronia | corrigir o NTP; os eventos seguem sozinhos |
| `recusado` com `payload_invalido` | divergência de contrato | abrir defeito com o `id_evento` e o código; liberar depois da correção |
| `nao_montado` | conteúdo publicado sem o dado esperado (por exemplo, o Perfil) | abrir defeito; liberar depois da correção |
| pendência antiga com `indisponivel` | ifes-ads fora do ar | acionar a equipe do ifes-ads; os eventos seguem sozinhos até o prazo |
| `expirado` | 7 dias tentando sem conseguir | resolver a causa e liberar |

Liberar para nova tentativa (FR-11425):

```bash
sudo ps-manage liberar_eventos_ao_ifes_ads \
  --tipo inscricao_enviada --motivo "segredo alinhado em 23/12 (chamado 1234)" --por "<seu login>"
```

## 5. Trocar o segredo

1. A equipe do ifes-ads configura o novo segredo como atual (`INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO`) e
   mantém o antigo como anterior (`INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO_ANTERIOR`).
2. Aqui, grava-se o novo segredo no arquivo. Ele é lido a cada execução, então não há reinício.
3. A equipe do ifes-ads remove o anterior.

## 6. Homologação de ponta a ponta com a H17 (SC-5204)

No CEF-GPS, com o ifes-ads de homologação e o marco no passado recente:

1. Publicar um edital de teste e conferir o retrato no ifes-ads. Ligar uma campanha de teste a ele.
2. Inscrever três candidatos sintéticos: um com CPF de um lead, um com e-mail de outro lead, um sem lead.
3. Cancelar uma inscrição, convocar duas e registrar um aceite e uma desistência.
4. Desligar o ifes-ads, praticar mais um envio e conferir que o candidato não percebe nada. Religar e conferir
   a entrega.
5. Conferir que os totais do edital batem nos dois sistemas e que o `situacao_dos_eventos_ao_ifes_ads` mostra
   tudo entregue.
6. Procurar os CPFs e e-mails sintéticos nos logs do `ps-ifes-ads` e nas tabelas `integracao_ifes_ads_*`. Não devem
   aparecer.

## 7. Teste de ponta a ponta local, antes do merge

Os dois sistemas na mesma máquina, com Windows e Docker Desktop:

- o **GPS** sobe no Docker Compose, em `localhost:8000`;
- o **ifes-ads**, na branch da H17, roda no host, em `localhost:8001`, para não disputar a porta 8000.

O contêiner do GPS chega ao host por `host.docker.internal`. Os comandos são do Git Bash.

**Não use envio real de campanha no ifes-ads.** O banco local dele pode ter leads de verdade. O contato da
campanha é criado direto no shell (passo 4).

### 7.1 O segredo

O segredo é gravado nos dois lados sem aparecer na tela:

```bash
SEGREDO=$(openssl rand -hex 32)          # 64 caracteres; os dois lados exigem 32 bytes ou mais

# GPS: arquivo em backend/.secrets/, ignorado pelo git e montado em /run/secrets no contêiner
printf %s "$SEGREDO" > /d/repositorios/processo_seletivo/backend/.secrets/integracao-ifes-ads.segredo

# ifes-ads: variável no .env
printf '\nINTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=%s\n' "$SEGREDO" >> /d/repositorios/ifes-ads/.env
unset SEGREDO
```

Confira se o `.env` do ifes-ads não ficou com a variável duplicada.

### 7.2 O ifes-ads

1. No `.env` do ifes-ads, acrescente `host.docker.internal` ao `ALLOWED_HOSTS`. Sem ele, o Django responde
   400, e o GPS registra `recusado` com `resposta_fora_do_contrato`.
2. Suba o banco e a fila, aplique as migrations da H17 e rode o servidor em todas as interfaces:
   ```bash
   cd /d/repositorios/ifes-ads
   docker compose up -d db rabbitmq
   python manage.py migrate
   python manage.py runserver 0.0.0.0:8001
   ```
3. Em outro terminal, confira a rota:
   ```bash
   curl -s -X POST http://localhost:8001/api/v1/processo-seletivo/eventos/ -d '{}'
   ```
   - `assinatura_invalida` (401): a rota está no ar e o segredo foi lido. A requisição não tem horário nem
     assinatura, e o ifes-ads trata o horário ausente como credencial errada.
   - `integracao_desligada` (503): o segredo não foi lido ou é curto demais.
4. Para conferir que o segredo é o mesmo nos dois lados, envie uma requisição assinada com o arquivo do GPS
   (Python do GPS, a partir da raiz do repositório). A resposta esperada é `400 payload_invalido`: a assinatura
   passou, e o corpo vazio é que foi recusado. Com segredos diferentes, a resposta é `401 assinatura_invalida`.
   ```bash
   .venv/Scripts/python.exe - <<'PY'
   import hashlib, hmac, time, urllib.request, urllib.error
   segredo = open("backend/.secrets/integracao-ifes-ads.segredo", "rb").read().strip()
   corpo, ts = b"{}", str(int(time.time()))
   assinatura = "v1=" + hmac.new(segredo, ts.encode() + b"." + corpo, hashlib.sha256).hexdigest()
   req = urllib.request.Request("http://localhost:8001/api/v1/processo-seletivo/eventos/", data=corpo,
       headers={"X-IfesAds-Timestamp": ts, "X-IfesAds-Assinatura": assinatura}, method="POST")
   try:
       print(urllib.request.urlopen(req, timeout=5).status)
   except urllib.error.HTTPError as erro:
       print(erro.code, erro.read())
   PY
   ```

### 7.3 O GPS

1. No `backend/.env`:
   ```bash
   INTEGRACAO_IFES_ADS=true
   INTEGRACAO_IFES_ADS_URL=http://host.docker.internal:8001/api/v1/processo-seletivo/eventos/
   INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO=/run/secrets/integracao-ifes-ads.segredo
   INTEGRACAO_IFES_ADS_DESDE=2026-01-01T00:00:00-03:00
   ```
   - `http://` só é aceito fora de produção.
   - Com um marco tão antigo, tudo o que a demonstração e os cenários criarem é enviado.
2. Recrie o app. O entrypoint aplica a migration da integração, e o log diz `97 de 97`:
   ```bash
   cd /d/repositorios/processo_seletivo
   docker compose up -d --force-recreate app
   docker compose logs app | grep "tabelas append-only"
   ```
3. Popule com editais publicados:
   - o `seed_demo` publica e retifica editais;
   - os cenários de treinamento acrescentam C02 (inscrições abertas), C10 (candidatos prontos para convocar)
     e C14 (resultado definitivo, pronto para encerrar).
   ```bash
   docker compose exec app python manage.py seed_demo
   docker compose exec -e CENARIOS_DE_TREINAMENTO=true app python manage.py carregar_cenarios_de_treinamento \
     --cenario C02 --cenario C10 --cenario C14 --banco <DB_NAME do backend/.env>
   ```
   - Num banco que já tem a demonstração, o `seed_demo` sem argumentos colide com o código e o número dela.
     Use outros, com o número de até dois dígitos: `seed_demo --codigo PS-DEMO-210 --numero 21`.
4. Envie e confira a situação. Repita até não haver pendentes: cada execução envia no máximo 200 eventos e
   para de iniciar tentativas aos 45 segundos.
   ```bash
   docker compose exec app python manage.py enviar_eventos_ao_ifes_ads
   docker compose exec app python manage.py situacao_dos_eventos_ao_ifes_ads
   ```
   No ifes-ads, o menu **Conversões por edital** passa a listar os editais.

### 7.4 A campanha no ifes-ads

1. No `python manage.py shell` do ifes-ads, crie a campanha, o anúncio, o lead e o contato. O contato é
   marcado como enviado ontem: a atribuição exige contato **antes** do envio da inscrição.
   ```python
   from datetime import timedelta
   from django.contrib.auth import get_user_model
   from django.utils import timezone
   from apps.ifes_ads_core.models import Anuncio, Campanha, Lead, SegmentacaoAnuncio

   u = get_user_model().objects.filter(is_superuser=True).first()
   c = Campanha.objects.create(titulo="E2E 210", descricao="teste local", usuario=u)
   a = Anuncio.objects.create(titulo="E2E 210", usuario=u, campanha=c)
   lead = Lead.objects.create(nome="Teste", sobrenome="E2E", email="e2e-210@exemplo.com", cpf="52998224725")
   SegmentacaoAnuncio.objects.create(anuncio=a, lead=lead, contato_utilizado=lead.email,
       status_envio="enviado", data_envio=timezone.now() - timedelta(days=1))
   print(c.id)
   ```
2. Na tela da campanha **E2E 210**, ligue-a ao edital com inscrições abertas. O campo de editais é uma busca, e o
   edital só aparece depois do primeiro envio (7.3, passo 4).

### 7.5 O funil

Depois de cada ato no GPS, rode `enviar_eventos_ao_ifes_ads` e confira no ifes-ads.

| # | No GPS | No ifes-ads |
|---|---|---|
| 1 | No portal (`/selecoes/`), entre com `e2e-210@exemplo.com` (o código chega no mailpit, `localhost:8025`) e envie uma inscrição no edital ligado, com o CPF `529.982.247-25` | Em **Conversões por edital**, 1 inscrição atribuída à campanha. Em `/conversoes/campanha/<id>/leads/`, o lead, vinculado pelo CPF |
| 2 | Retifique o título do edital | O retrato muda de título |
| 3 | Cancele a inscrição pelo portal | O total de cancelamentos sobe |
| 4 | Com uma segunda inscrição do lead, ou no C10: a Presidência convoca, e se registram um aceite e uma desistência depois do aceite | Convocados e "ocupou a vaga" corretos; o desfecho vigente é a desistência |
| 5 | Encerre ou cancele um edital (cenário C14, ou pela gestão) | A situação muda para ENCERRADO ou CANCELADO |

- **Passo 2.** A retificação só é enviada quando passa a valer. A de vigência futura fica fora do envio até a
  data, e o `seed_demo` cria uma assim.
- **Passo 4, no C10.** O Edital pede documentos na convocação: o aceite só passa com o diploma e o comprovante
  de residência conferidos como conformes. Na conferência, a Presidência abre cada arquivo antes de marcar
  "conforme"; sem a abertura, o "conforme" é recusado, e sem os dois conformes o aceite é recusado com
  `documentos_nao_conferidos`. Os documentos são entregues pelo convocado, no portal.

### 7.6 Resiliência

- **ifes-ads fora do ar.** Pare o `runserver`, envie uma inscrição e rode o comando.
  - Esperado: `indisponivel`, sem alerta (saída 0), e a inscrição concluída normalmente no portal.
  - Suba o ifes-ads de novo e rode o comando logo em seguida: 0 tentativas, porque os eventos esperam o primeiro
    degrau, de 1 minuto.
  - Rode o comando depois de 1 minuto: `aceito`, sem liberar nada.
- **Segredo errado.** Troque uma letra no arquivo do segredo do GPS e pratique um ato.
  - Esperado: `recusado` com `assinatura_invalida`, e o comando sai com erro. Em produção, é isso que dispara
    o `ps-alerta`.
  - Restaure o segredo e rode o comando: 0 tentativas. A falha definitiva espera a liberação, e a situação lista
    os eventos em `em_falha_definitiva`, por tipo.
  - Libere os eventos, com um comando para cada tipo em falha:
    ```bash
    docker compose exec app python manage.py liberar_eventos_ao_ifes_ads --tipo <tipo> \
      --motivo "segredo restaurado" --por "<seu login>"
    ```
  - Rode o comando de novo: `aceito`, sem duplicar nada no ifes-ads.
- **Repetição.** Rode o comando várias vezes seguidas. Nada é reenviado, e os totais do ifes-ads não mudam.

### 7.7 Conferência

- **Situação limpa:** `situacao_dos_eventos_ao_ifes_ads` sem pendentes nem falhas definitivas.
- **Nenhum dado pessoal nos logs do GPS:** `docker compose logs app | grep -cE "52998224725|e2e-210@"` dá 0.
- **No ifes-ads,** o CPF e os e-mails da inscrição não ficam gravados. Só o vínculo entre a inscrição e o
  lead é guardado.

| Sintoma no GPS | Causa provável |
|---|---|
| `indisponivel` com `URLError` | o ifes-ads não está em `0.0.0.0:8001`, ou a URL está errada |
| `recusado` com `resposta_fora_do_contrato` | falta `host.docker.internal` no `ALLOWED_HOSTS` do ifes-ads |
| `fora_da_janela` | o relógio da VM do Docker atrasou depois de suspender o Windows; reinicie o Docker Desktop |
| "integração desligada" | o `backend/.env` não foi relido; recrie o app (`--force-recreate`) |
| aceite recusado com `documentos_nao_conferidos` | falta conferir um documento obrigatório como conforme (7.5, passo 4) |
