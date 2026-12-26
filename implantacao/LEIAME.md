# `implantacao/` — os scripts e as unidades do servidor

O que o [manual de implantação](../doc/implantacao-em-producao-ubuntu.md) manda instalar numa VM de
produção, como arquivo versionado. Até a `222` cada um destes arquivos existia só como bloco de
texto dentro do manual, copiado à mão para o servidor: nenhuma verificação automática os lia, e um
erro de sintaxe só aparecia no dia da implantação.

**Nenhum destes arquivos foi ensaiado numa VM.** A suíte confere a sintaxe e as referências entre
eles, e isso é tudo o que ela prova. O primeiro uso num servidor segue o manual com os "Como
verificar", e corrige aqui o que divergir.

## O que há

| Pasta | O quê | Vai para | Dono e modo |
|---|---|---|---|
| `sbin/` | os scripts `ps-*` | `/usr/local/sbin/` | `root:root`, `0750` |
| `systemd/` | a unidade da aplicação e as `ps-*` (`.service` e `.timer`) | `/etc/systemd/system/` | `root:root`, `0644` |

| Script | O que faz | Manual |
|---|---|---|
| `ps-construir` | constrói uma release a partir de um commit, sem ativá-la | §8.3 |
| `ps-manage` | o `manage.py` da release, com o ambiente de produção, como o usuário da aplicação | §8.3 |
| `ps-migrar` | provisionar, migrar, provisionar de novo, e as Unidades | §8.3 |
| `ps-ativar` | instala os scripts e as unidades da release, aponta `current`, reinicia e registra | §8.3 |
| `ps-backup` | banco, documentos e configuração para o restic, e a evidência `backup` | §18.4 |
| `ps-conferir-documentos` | cada arquivo citado no banco contra o disco, por SHA-256 | §19.4 |
| `ps-registrar-restauracao` | registra um ensaio de restauração: a evidência `restauracao` | §19.5 |
| `ps-alerta` | o e-mail de falha de uma unidade (`OnFailure=`) | §21.2 |
| `ps-verificar` | a verificação local, as evidências `certificado` e `verificacao-externa`, e o diagnóstico do ambiente | §21.3 |
| `ps-gravar-evidencia` | grava uma evidência no formato que a aplicação lê; os outros o chamam | §21.3 |

## Instalar

**Na primeira vez**, a partir do espelho do repositório que a §8.2 do manual cria. O `git` roda com
`sudo` porque o espelho é do root; o `tar` extrai num diretório de quem opera:

```bash
T=$(mktemp -d)
sudo git -C /opt/processoseletivo/repo.git archive --format=tar <SHA> implantacao | tar -x -C "$T"
sudo install -o root -g root -m 0750 "$T"/implantacao/sbin/ps-* /usr/local/sbin/
sudo install -o root -g root -m 0644 "$T"/implantacao/systemd/*.service "$T"/implantacao/systemd/*.timer \
  /etc/systemd/system/
sudo systemctl daemon-reload
rm -rf "$T"
```

**Daí em diante, ninguém instala à mão.** O `ps-construir` leva esta pasta para dentro da release,
ao lado de `backend/`, e o `ps-ativar` instala os scripts e as unidades da release que ativa, e
recarrega o systemd. A versão deles é sempre a do código no ar (`FR-12467`).

Três consequências, e as três já estão no manual:

- **Unidade nova não se liga sozinha.** O `ps-ativar` grava o arquivo; `systemctl enable --now
  <nome>.timer` é de quem implanta, uma vez.
- **Ajuste local não se faz editando o arquivo instalado**: a ativação seguinte o regrava, sem
  aviso. O ajuste de uma unidade vive num *drop-in* (`sudo systemctl edit ps-backup.timer`), e o de
  um script, numa variável de arquivo de ambiente — a tabela abaixo.
- **Rollback para uma release anterior a esta pasta** troca o código e não troca os scripts: o
  `ps-ativar` avisa. Uma unidade pode então chamar comando que a release antiga não tem, e falhar.

**Um ajuste ficou sem lugar, e está registrado.** A §10.4 do manual manda acrescentar
`--extra assistente` à linha do `uv sync` do `ps-construir`, na máquina que atende o piloto do
assistente. Editado no servidor, o script volta ao original na ativação seguinte, e a release
construída depois sai sem o grupo. A saída — o grupo sempre, ou por variável — é decisão em aberto
do usuário, em [`doc/achado-release-sem-o-grupo-do-assistente.md`](../doc/achado-release-sem-o-grupo-do-assistente.md).

| Arquivo de ambiente | Variável | Para quê |
|---|---|---|
| `/etc/processoseletivo/restic.env` | `PS_BACKUP_SEM_RETENCAO=1` | destino *append-only*: a retenção é do servidor de backup (§18.4) |
| `/etc/processoseletivo/evidencias.env` | `IP_MONITORAMENTO`, `RESPONSAVEL_INFRAESTRUTURA`, `RESPONSAVEL_MONITORAMENTO` | a origem do monitor externo e quem responde por cada evidência (§10.2) |

## As evidências

Quatro arquivos em `/var/lib/processoseletivo/evidencias`, que a aplicação **lê e não grava**. O
formato é contrato com a app `diagnostico`, e está em
[`specs/222-diagnostico-do-ambiente/contracts/evidencias-da-infraestrutura.md`](../specs/222-diagnostico-do-ambiente/contracts/evidencias-da-infraestrutura.md).

| Evidência | Quem grava | Quando |
|---|---|---|
| `backup` | `ps-backup` | ao concluir, depois do envio ao destino externo |
| `restauracao` | `ps-registrar-restauracao` | quando alguém termina um ensaio de restauração |
| `certificado` | `ps-verificar` | a cada execução em que consegue ler o certificado em uso |
| `verificacao-externa` | `ps-verificar` | a cada execução em que acha, no registro de acesso do nginx, uma consulta do monitor a `/health` ou a `/diagnostico` |

O diretório é criado pela implantação, com dono `root`, grupo da aplicação e modo `0750`. O
`ps-gravar-evidencia` não o cria: num lugar em que a aplicação pudesse gravar, ela recusaria a
evidência, e o motivo estaria longe do script.

## O que não está aqui, e por quê

- **A configuração do nginx e a do gunicorn continuam no manual** (§12.1, §13 e §14). Elas têm o
  domínio e os caminhos do servidor dentro, e versioná-las pede um mecanismo de modelo que a `222`
  não criou (`D-014`).
- **Os arquivos de ambiente e os segredos** nunca entram no repositório (§10).
- **Um temporizador para a verificação contínua do diagnóstico.** Quem a executa é o
  `ps-verificar`, que já roda de cinco em cinco minutos: dois temporizadores para a mesma execução
  disputariam a vez. A completa tem o dela, o `ps-diagnostico.timer`, uma vez por dia (`225`).

## Mudar um destes arquivos

- **Script e manual mudam juntos, no mesmo PR.** O manual não traz mais cópia dos arquivos, mas
  descreve o que cada um faz, o que o operador digita e o que deve ver. Um script que muda de
  comportamento sem o texto mudar devolve a divergência que esta pasta veio fechar.
- **A suíte confere** (`backend/tests/test_scripts_de_implantacao.py`): `bash -n` em cada script,
  o bit de execução e a primeira linha, que toda unidade chama um script que existe, que todo
  temporizador tem a sua unidade de serviço, e o que `ps-gravar-evidencia` e
  `ps-registrar-restauracao` gravam num diretório temporário.
- **O CI roda o `shellcheck -S warning`** sobre `sbin/`, no job de lint. Ele não está em toda
  máquina de desenvolvimento, e por isso não é teste da suíte.
- **Script novo que a aplicação precise ler** segue o `ps-gravar-evidencia`: aceita o diretório
  por variável, para a suíte poder rodá-lo sem root.
