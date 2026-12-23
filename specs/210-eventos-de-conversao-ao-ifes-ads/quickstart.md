# Quickstart: Envio dos eventos de conversão ao ifes-ads

**Feature**: [spec.md](spec.md) | **Contrato**: [contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md)

## 1. Antes de ligar em produção (fora do GPS)

1. **Encarregado de dados:** levar ao encarregado de dados a finalidade (FR-11426) e a base legal sugerida (art. 7º, III,
   e art. 23 da LGPD) e registrar a resposta.
2. **Política de privacidade:** pedir à área responsável a menção, na política de privacidade institucional do
   Ifes, ao uso dos dados da inscrição para medir a divulgação dos processos seletivos (FR-11427, opção A).
   **A integração não é ligada em produção antes da publicação dessa menção.**
3. **Segredo:**
   - gerar 32 bytes aleatórios (`openssl rand -hex 32`);
   - entregar o valor à equipe do ifes-ads por canal seguro, nunca por e-mail nem em chamado;
   - lá ele vai em `CONVERSOES_HMAC_SEGREDO`.
4. **Rede:** pedir que o Apache do ifes-ads libere `/api/v1/conversoes/` para o IP de saída do servidor do GPS.
5. **NTP:** conferir a sincronia de relógio no servidor do GPS (`timedatectl` deve dizer
   `System clock synchronized: yes`). O ifes-ads recusa requisições com mais de 5 minutos de diferença.

## 2. Configuração no servidor do GPS

Guardar o segredo fora do repositório, legível só pelo usuário do serviço:

```bash
sudo install -m 0400 -o processoseletivo -g processoseletivo /dev/null /etc/processoseletivo/ifes-ads-conversoes.segredo
sudo sh -c 'printf %s "<SEGREDO>" > /etc/processoseletivo/ifes-ads-conversoes.segredo'
```

No `app.env`:

```bash
IFES_ADS_CONVERSOES=false                                   # liga só depois do passo 1
IFES_ADS_CONVERSOES_URL=https://<ifes-ads>/api/v1/conversoes/eventos/
IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO=/etc/processoseletivo/ifes-ads-conversoes.segredo
IFES_ADS_CONVERSOES_DESDE=<instante ANTERIOR à primeira publicação de edital em produção, ISO 8601 com fuso>
```

**O marco nasce antes da primeira publicação real** (D-012). Assim, os editais publicados enquanto a
integração ainda está desligada também chegam ao ifes-ads quando ela for ligada, e nada se perde (FR-11421).
Atos anteriores ao marco nunca são enviados (FR-11406).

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
sudo sed -i 's/^IFES_ADS_CONVERSOES=false/IFES_ADS_CONVERSOES=true/' /etc/processoseletivo/app.env
sudo systemctl start ps-ifes-ads.service; journalctl -u ps-ifes-ads -n 5 --no-pager
sudo -u processoseletivo /usr/local/sbin/ps-manage situacao_dos_eventos_ao_ifes_ads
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
sudo -u processoseletivo /usr/local/sbin/ps-manage liberar_eventos_ao_ifes_ads \
  --tipo inscricao_enviada --motivo "segredo alinhado em 23/12 (chamado 1234)" --por "<seu login>"
```

## 5. Trocar o segredo

1. A equipe do ifes-ads configura o novo segredo como atual e mantém o antigo como anterior.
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
