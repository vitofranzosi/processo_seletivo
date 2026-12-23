# Parecer técnico: armazenamento de arquivos do GPS em produção

*22/12/2026. Para a equipe de infraestrutura da CGTI. Base: `main` em `37e1f8c0`. Investigação e parecer; nenhum
código, configuração ou arquitetura foi alterado durante a auditoria.*

> **Atualização, no mesmo dia.** Com a aprovação do usuário, a equipe do GPS corrigiu os impeditivos **I-3**, **I-4** e
> **I-5**. O texto abaixo descreve o que a auditoria encontrou; a coluna "Situação" da seção 8.1 diz o que mudou. O
> manual corrigido ainda precisa ser ensaiado numa VM Ubuntu.

**Como ler as afirmações.** Cada uma vem de uma destas fontes, e o texto diz qual quando importa:

- **Código**: lido no repositório, com arquivo e linha na seção 4.
- **Reproduzido**: falha provocada num teste temporário contra PostgreSQL, já removido.
- **Medido**: tamanho lido em bancos locais de demonstração.
- **Estimado**: premissa minha, a confirmar com o Cefor ou com a CGTI.

O GPS ainda não tem produção. Não existe, portanto, histórico de uso para medir demanda nem tamanho real de documento.

---

## 1. Resumo executivo

**A arquitetura de armazenamento é adequada para produção. As condições em volta dela ainda não estão prontas, e há
cinco impeditivos a resolver antes de receber o primeiro candidato** (seis, se a implantação for em contêiner).

O GPS guarda arquivos em dois lugares:

| Onde | O que guarda | Se for perdido |
|---|---|---|
| **Pasta privada no disco** (`ARQUIVOS_CANDIDATOS_RAIZ`) | Tudo o que o candidato envia, evidências de CPF e vídeos | **Irrecuperável.** O banco guarda só o caminho e o SHA-256, que acusa a perda e não a desfaz |
| **PostgreSQL** | Dados, trilha e todos os PDFs publicados: Editais, anexos, resultados, convocações e comunicados | Volta com a restauração do `pg_dump` |

**As duas preocupações que motivaram a auditoria:**

1. **Persistência dos arquivos dos candidatos: a preocupação procede.** Eles existem numa única cópia, no disco. O
   sistema não verifica se a pasta está num volume persistente: se o volume não montar, ele grava no disco errado sem
   avisar ninguém.
2. **Vídeos de heteroidentificação: hoje não ocupam nada em produção.** A função existe no código, mas a aplicação
   recusa iniciar em produção com ela ligada. Se for liberada, a estimativa é de mais 58% sobre o volume de documentos
   (vídeos de 3 minutos). O problema maior é outro: não há prazo de retenção definido, e o volume cresceria para sempre.

**Volume esperado**, no cenário intermediário (10 mil inscrições por ano, estimado): cerca de **108 GB de arquivos por
ano** e menos de 2 GB de banco no primeiro ano. O tamanho médio do documento é a maior incerteza: entre 0,5 MB e 3 MB,
o mesmo cenário vai de 36 a 216 GB por ano.

**Impeditivos** (detalhe na seção 8):

1. Não há política institucional de retenção e descarte.
2. Não há backup fora do servidor nem restauração ensaiada com ele.
3. A conferência pós-restauração do manual cobre uma de cinco origens de arquivo e diria "tudo certo" com arquivos
   faltando.
4. Nada garante nem detecta que a pasta de arquivos está no volume persistente.
5. O manual de implantação está desatualizado em pontos que interrompem a instalação.
6. Só para contêineres: não existe imagem nem composição de produção.

**Infraestrutura recomendada:** uma VM com 4 vCPU e 8 GB, disco de sistema de 80 GB, disco de dados de 500 GB em LVM e
cerca de 1 TB de backup em outro equipamento. A mínima está na seção 10. **S3 ou MinIO não se justificam agora.**

---

## 2. Inventário dos arquivos

### 2.1 No disco, em volume persistente

Todos sob `ARQUIVOS_CANDIDATOS_RAIZ`, privados, com nome aleatório (UUID) e SHA-256 no banco. **Nenhum é regenerável.**

| Categoria | Subpasta | Limite por arquivo | Versões | Quando é apagado |
|---|---|---|---|---|
| Documentos da inscrição (PDF) | `inscricoes/<inscrição>/` | 10 MiB | Uma por exigência; trocar substitui | Só no rascunho, ao trocar, remover ou mudar de modalidade. Depois do envio, nunca |
| Documentos da convocação e da formalização (PDF) | `convocacoes/<chamada>/` | 10 MiB | **Todas**, sem limite de quantidade | Nunca |
| Evidências de identificação, na coincidência de CPF (PDF) | `coincidencias/<caso>/` | 10 MiB | Todas | Nunca. A tabela de eliminação existe, mas nada a usa |
| Comprovantes de consulta cadastral, anexados por operador (PDF) | `coincidencias/<caso>/` | 10 MiB | Todas | Nunca |
| Vídeos de heteroidentificação (MP4 ou WebM) | `verificacao/<inscrição>/` | 64 MiB | Todas, inclusive as substituídas | Por comando, só com prazo configurado (hoje não há) |
| Partes de envio de vídeo (`envio-….parte`) | `verificacao/<inscrição>/` | 64 MiB | — | Ao concluir ou recomeçar. As abandonadas **ficam** |

As duas últimas linhas não ocorrem em produção enquanto a função estiver bloqueada.

### 2.2 No banco de dados

| Categoria | Público? | Versões | Regenerável? |
|---|---|---|---|
| PDF e conteúdo canônico do Edital e das retificações | Sim, depois de publicado | Cada publicação é uma linha nova e imutável | **Não.** Os bytes publicados são o ato; o programa de hoje pode gerar outros |
| Anexos do Edital, enviados por operador (PDF, até 5 MiB) | Sim, depois de publicados | Congelados na publicação; no rascunho, substituíveis | Não |
| Resultados, listas de inscrições, resultado de Etapa e validade (PDF) | Sim | Uma linha por publicação | Não |
| Publicação de convocados, agenda, comunicados, suspensão e retomada (PDF) | Sim | Uma linha por ato | Não |
| Recursos e respostas (texto) | Não | Atos imutáveis | Não. **O recurso não tem anexo próprio**: ele cita documentos já guardados |
| Trilha de auditoria | Não | Só acréscimo | Não |
| Base de CEP | — | Substituída a cada carga | **Sim**, a partir do ZIP institucional |

### 2.3 Gerados a cada pedido, nunca guardados

Comprovantes de inscrição, cancelamento e renúncia; relatórios; planilha de matrícula (XLSX); pacote ZIP de
formalização (até 400 MB); kit de divulgação; manifesto do sorteio; prévias; exportação para importação de Edital.

O código de autenticidade dos comprovantes depende da `SECRET_KEY`. **Restaurar o sistema com outra chave invalida os
códigos já emitidos.**

### 2.4 Temporários, logs e arquivos de configuração

| Item | Onde | Tamanho | Limpeza |
|---|---|---|---|
| Envio acima de 2,5 MB, durante a requisição | `/tmp` | Até 64 MiB por envio | Automática |
| Cópia conferida antes da entrega | Memória até 2 MiB; depois, `/tmp` | Até 10 MiB | Automática |
| ZIP de formalização | `/tmp`, arquivo sem nome | Até 400 MB por processo | Automática, até se o processo morrer |
| Corpo das requisições no nginx | `/var/lib/nginx` | Até o limite da rota | Automática |
| Log da aplicação | Saída padrão, em JSON | Definido pelo journald | O GPS **não grava arquivo de log** |
| ZIP da base de CEP | Fora do repositório | 379 MB | Descartável depois da carga |
| Certificado da CA e segredo do LDAP; tokenizer do assistente | Fora do repositório | Pequenos | Vão para o cofre ou a gestão de configuração |

---

## 3. Arquitetura atual

```mermaid
flowchart LR
    C[Candidato] --> N[nginx]
    P[Público] --> N
    O[Equipe] --> N
    N --> G["GPS (gunicorn / Django)<br/>autoriza, confere o SHA-256 e entrega"]
    G -->|"caminho + SHA-256<br/>PDFs publicados<br/>trilha"| DB[("PostgreSQL")]
    G -->|"documentos do candidato<br/>evidências de CPF<br/>vídeos (bloqueados em produção)"| FS[["Pasta privada<br/>ARQUIVOS_CANDIDATOS_RAIZ"]]
    G -.->|"envios grandes, ZIP"| T["/tmp"]
    G -.->|"JSON na saída padrão"| L["journald"]
    DB ==> B["Backup fora do servidor<br/>1º pg_dump · 2º arquivos<br/><b>ainda não existe</b>"]
    FS ==> B
```

**O nginx não serve a pasta privada.** Não existe `MEDIA_URL` nem rota de arquivo direto. Todo documento sai pela
aplicação, depois da autorização. Nenhum armazenamento externo é usado.

### 3.1 Sobrevive à recriação do contêiner?

| Situação | Banco | Arquivos |
|---|---|---|
| Instalação nativa (a do manual) | Sim | Sim |
| `docker compose` do repositório, `up` ou `down` | Sim, volume nomeado | Sim, volume nomeado |
| `docker compose down -v` | **Apagado** | **Apagado** |
| Outro nome de projeto no compose | Volume novo e vazio | Volume novo e vazio |
| Contêiner sem volume declarado | — | **Perdidos ao recriar, sem aviso**: a imagem cria a pasta, e o GPS inicia normalmente |

Leitura do `compose.yaml` e do `Dockerfile`; o comportamento não foi testado. Os dois arquivos são **de
desenvolvimento**, e o próprio `Dockerfile` diz que a imagem não é de produção.

### 3.2 Ciclo de vida

| Evento | O que acontece com os arquivos |
|---|---|
| Troca de documento no rascunho | O novo é gravado, o banco confirma e o antigo é apagado |
| Cancelamento da inscrição | **Tudo permanece.** Documento de inscrição enviada é imutável, cancelada ou não |
| Rascunho nunca enviado | **Permanece para sempre.** Nenhuma rotina o descarta |
| Nova versão na convocação | As anteriores permanecem. Reenviar o mesmo arquivo não cria versão |
| Retificação do Edital | Nova publicação no banco; as anteriores continuam acessíveis |
| Nova publicação de resultado | Nova linha no banco; a anterior é preservada |
| Encerramento do processo | Nada é apagado. Só inicia a contagem do prazo dos vídeos, se houver prazo |
| Exclusão de registro | Não existe para dado normativo: gatilho e privilégio do banco impedem |
| Falha ao gerar documento publicado | A transação é desfeita, e não sobra PDF: ele vive no banco |

### 3.3 Falhas reproduzidas

| Falha provocada | Resultado |
|---|---|
| Banco recusa a confirmação depois de o arquivo ser gravado | Nenhum registro e **um arquivo órfão** |
| Processo do gunicorn encerrado no meio do envio | Nenhum registro e **um arquivo órfão** |
| Disco cheio durante a gravação | Erro 500 sem mensagem ao candidato, nenhum registro e **um arquivo parcial** |
| Eliminação de vídeos com um envio abandonado | Os vídeos saem, e **a parte abandonada fica**, com imagem do rosto |

Nas três primeiras o erro é para o lado seguro: sobra arquivo, e nenhum registro fica sem arquivo. O custo é espaço e
dado pessoal sem dono, que nenhuma rotina encontra hoje.

**Há um caso inverso, lido e não reproduzido.** O Django não força a gravação física (`fsync`) antes de o banco
confirmar. Numa queda de energia logo após o envio, o registro pode sobreviver e o arquivo não.

---

## 4. Evidências no código e na configuração

Caminhos a partir de `backend/processo_seletivo/`, salvo os que começam por `config/` (de `backend/`) e os de
`Dockerfile`, `compose.yaml` e `doc/` (da raiz do repositório).

| Afirmação | Evidência |
|---|---|
| A raiz dos arquivos vem do ambiente e nasce vazia | `config/settings/base.py:566` |
| Limites: 10 MiB por documento, 5 MiB por anexo de Edital, 1 MiB por importação, 400 MB por exportação | `config/settings/base.py:569`, `:577`, `:582`, `:589` |
| Vídeo desligado por padrão, com limite de 64 MiB e sem prazo de retenção | `config/settings/base.py:473`, `:477`, `:484` |
| Produção exige raiz absoluta e fora do código, mas não confere se ela existe, aceita escrita ou é um volume | `config/settings/production.py:142` |
| Produção recusa iniciar com a verificação por vídeo ligada | `config/settings/production.py:277` |
| Armazenamento privado, sem URL pública e com nome aleatório | `inscricoes/storage.py:28`, `:50`, `:64` |
| Documento da inscrição, imutável depois do envio | `inscricoes/models.py:427`, `:475` |
| Apresentações da convocação guardam todas as versões; não há limite de quantidade | `convocacao/models.py:681`, `convocacao/application/documentos.py:619`, `:690` |
| Evidência e consulta cadastral no mesmo volume | `coincidencias/models.py:157`, `:193` |
| Vídeo gravado por caminho em texto (não é `FileField`), em partes de 8 MiB | `verificacao/models.py:75`, `verificacao/application/envio.py:31`, `:380` |
| Eliminação de vídeos recusa rodar sem prazo e só olha vídeos concluídos | `verificacao/application/retencao.py:52`, `:83` |
| Arquivo gravado antes da confirmação; a limpeza captura `Exception`, e não o encerramento do processo | `inscricoes/application/rascunho.py:557`, `:586`, `:606` |
| Antigo apagado só depois da confirmação do banco | `inscricoes/application/rascunho.py:544` |
| Só PDF, conferido por extensão, assinatura e tamanho; sem antivírus | `shared/arquivos.py:56` |
| PDFs publicados no banco | `publicacoes/models.py:111`, `divulgacao/models.py:67`, `convocacao/models.py:843`, `agendamento/models.py:229`, `comunicados/models.py:118` |
| Anexos do Edital no banco | `editais/models/anexos.py:43` |
| Entrega conferida, privada e sem cache | `portal/arquivos.py:24`, `:117` |
| Acesso da equipe autorizado, conferido pelo SHA-256 e registrado na trilha | `interface/views.py:6970`, `interface/views_formalizacao.py:282`, `coincidencias/interface/arquivos.py:24` |
| ZIP de formalização em arquivo temporário sem nome | `formalizacao/infrastructure/pacote.py:75` |
| Comprovante gerado a cada pedido; código derivado da `SECRET_KEY` | `portal/views.py:4189`, `inscricoes/domain/autenticidade.py:17` |
| `/readiness` confere banco e migrations, e não a pasta de arquivos | `shared/api/operacional.py` |
| Log em JSON na saída padrão | `config/settings/base.py:668` |
| Imagem de desenvolvimento, que cria a pasta de arquivos dentro dela | `Dockerfile:8`, `Dockerfile:56` |
| Volumes nomeados do compose de desenvolvimento | `compose.yaml:29`, `:80`, `:108` |
| Conferência pós-restauração lê só `inscricoes_documentosubmetido` | `doc/implantacao-em-producao-ubuntu.md`, §19.4 |

---

## 5. Projeção de crescimento

### 5.1 O que é comprovado e o que é premissa

| Dado | Valor usado | Origem |
|---|---|---|
| Limites por arquivo | 10, 5 e 64 MiB | Código |
| Banco por inscrição | 50 KB | Medido: até 40 KB em 213 inscrições de demonstração, com margem |
| PDF de Edital | 77 a 222 KB | Medido |
| PDF de resultado | 12 a 69 KB | Medido |
| Banco por Edital, com retificações, resultados e anexos | 10 MB | Estimado |
| Base de CEP | 310 MB; o dobro durante a recarga | Medido |
| Vídeo de 3 minutos | 24 MB | Calculado da taxa configurada no código (cerca de 1 Mbit/s) |
| **Tamanho médio do documento** | **1,5 MB** | **Estimado**; mesma premissa da spec 117 e do manual |
| Documentos por inscrição | 5 | Estimado; os modelos de Edital do GPS declaram de 2 a 12, nem todos exigidos de todos |
| Rascunhos nunca enviados | +20% | Estimado |
| Convocados que entregam documentos | 20%, 5 documentos, 1,2 versão | Estimado |
| Inscrições com vídeo, se liberado | 20%, com 30% de regravação | Estimado |
| Editais e candidatos por ano | Conforme o cenário | Estimado; o único indício no repositório é "dezenas de Editais por ano no Cefor" |

Resultado: **10,8 MB de arquivos por inscrição** (9,0 da inscrição e 1,8 da convocação).

### 5.2 Cenários

Volumes acumulados em 1, 3 e 5 anos, sem descarte, porque hoje nada é descartado.

| Cenário | Inscrições por ano | Arquivos (GB) | Banco (GB) | Vídeos, se liberados (GB) |
|---|---|---|---|---|
| **Pequeno**: 10 Editais × 100 | 1.000 | 11 / 32 / 54 | 0,8 / 1,1 / 1,4 | 6 / 19 / 31 |
| **Intermediário**: 40 × 250 | 10.000 | 108 / 324 / 540 | 1,5 / 3,3 / 5,1 | 62 / 187 / 312 |
| **Intensivo**: 100 × 300 | 30.000 | 324 / 972 / 1.620 | 3,1 / 8,1 / 13,1 | 187 / 562 / 936 |

Com todos os vídeos no teto de 64 MiB, a última coluna seria 2,8 vezes maior: 174 GB no primeiro ano do intermediário.

### 5.3 Sensibilidade ao tamanho do documento

Cenário intermediário, só arquivos:

| Tamanho médio | 1 ano | 3 anos | 5 anos |
|---|---|---|---|
| 0,5 MB (PDF digital) | 36 GB | 108 GB | 180 GB |
| **1,5 MB (premissa)** | **108 GB** | **324 GB** | **540 GB** |
| 3 MB (foto convertida em PDF) | 216 GB | 648 GB | 1.080 GB |
| 10 MiB (todos no teto) | 755 GB | 2.266 GB | 3.776 GB |

**Conclusões:**

- **O banco não é o problema de capacidade.** Mesmo com os PDFs dentro dele, fica abaixo de 15 GB em cinco anos no
  cenário intensivo.
- **O tamanho médio do documento decide o disco.** Deve ser medido no primeiro Edital real, para refazer esta conta.
- **O vídeo não muda a ordem de grandeza, mas exige prazo.** É também o dado mais sensível.
- **Logs são limitados por configuração**, e não crescem com o uso: 2 GB no journald, pelo manual.

---

## 6. Discos, volumes e pontos de montagem

**Dois discos, com LVM no de dados.** Separar o disco de sistema do de dados resolve o risco principal: uma pasta cheia
não derruba o sistema operacional, e o servidor pode ser refeito sem tocar nos dados. O LVM permite aumentar um volume
sem parar o serviço, útil porque a demanda é incerta. Se a virtualização da CGTI já expande discos com facilidade, três
discos virtuais sem LVM servem igualmente.

Valores do cenário intermediário:

| Finalidade | Diretório da aplicação | Ponto de montagem | Volume inicial | Crescimento por ano | Expansão | Criticidade | Backup |
|---|---|---|---|---|---|---|---|
| Sistema, código e configuração | `/opt/processoseletivo`, `/etc/processoseletivo` | `/` (disco de sistema) | 80 GB | Baixo | Improvável | Média | Reinstalação pelo manual; segredos no cofre |
| Logs | journald, `/var/log/nginx` | `/` | Dentro dos 80 GB | Limitado por configuração | Não | Média | Opcional; ver seção 7 |
| Temporários | `/tmp`, `/var/lib/nginx` | `/` | Reservar 5 GB livres | Não acumula | Não | Baixa | Nenhum |
| **Banco** | `/var/lib/postgresql` | **`/var/lib/postgresql`** (LV próprio) | 50 GB | 1 GB | Rara | **Alta** | `pg_dump` para fora do servidor |
| **Arquivos dos candidatos** | `/var/lib/processoseletivo/arquivos` | **`/var/lib/processoseletivo`** (LV próprio) | 300 GB | 108 GB | **Prevista** para o 2º ou 3º ano | **Máxima** | restic diário para fora do servidor |
| Cópias locais do banco | `/var/backups/processoseletivo` | O mesmo (LV próprio) | 50 GB | Acompanha o banco | Rara | Média | É conveniência; não conta como backup |
| Reserva do LVM | — | — | 100 GB livres | — | — | — | — |
| Imagens e camadas do Docker | `/var/lib/docker` | O mesmo (LV próprio) | 40 GB, **só com contêiner** | Baixo, com limpeza | Rara | Baixa | Nenhum |
| Vídeos | `/var/lib/processoseletivo/arquivos/verificacao` | LV próprio, **só se liberados** | 100 GB | 62 GB | Prevista | Máxima | restic, com prazo próprio |

**O que precisa de volume próprio:** banco e arquivos dos candidatos. Um não pode encher o disco do outro, e cada um tem
ritmo e backup diferentes. As cópias locais do banco ficam à parte porque são o que mais oscila.

**O que não precisa:**

- **Separar público de privado.** Os documentos públicos estão no banco; a pasta só tem conteúdo privado.
- **Volume para logs ou temporários**, desde que os limites do journald e do nginx estejam ativos.
- **Volume para vídeos hoje.** Se a função for liberada, o LV próprio impede que vídeos esgotem o espaço das inscrições.

**Três cuidados:**

1. **Não montar o disco de dados em `/var/lib` inteiro**, como sugeria a §4 do manual. Essa pasta também guarda o estado
   do sistema: pacotes, systemd e Docker.
2. **Impedir gravação sem o volume.** O diretório por baixo do ponto de montagem deve pertencer a `root` e estar vazio, e o
   serviço deve declarar `RequiresMountsFor=/var/lib/processoseletivo/arquivos`.
3. **Manter `/tmp` em disco**, e não em memória. No pior caso, cinco exportações simultâneas ocupam perto de 4 GB entre a
   aplicação e o nginx.

ext4 ou XFS servem. No volume de arquivos, usar `nodev,nosuid,noexec`. São cerca de 72 mil arquivos por ano no
intermediário, sem risco de esgotar inodes.

### 6.1 Contêineres

**Recomendo a primeira implantação nativa**, pelo manual que já existe e foi ensaiado em parte. Contêiner não traz ganho
de armazenamento, e a imagem de produção ainda teria de ser feita. Se a CGTI exigir contêineres:

- montar por *bind mount* os **mesmos** pontos da tabela; nunca volume anônimo, e nunca depender de `down` sem `-v`;
- dar a pasta de arquivos ao uid **10001**, o usuário da imagem atual;
- atenção à grafia: a imagem usa `/var/lib/processo-seletivo`, com hífen; o manual usa `/var/lib/processoseletivo`;
- montar o PostgreSQL 18 em `/var/lib/postgresql`, como no compose atual;
- limitar o log do Docker (`max-size` e `max-file`) e manter `/tmp` em disco.

---

## 7. Backup e recuperação

### 7.1 O que copiar

| Conteúdo | Backup? | Por quê |
|---|---|---|
| Pasta de arquivos dos candidatos | **Obrigatório** | Cópia única, irrecuperável |
| Banco | **Obrigatório** | Dados, trilha e PDFs publicados |
| `SECRET_KEY`, senha do restic, segredos do LDAP e do banco | **Cofre institucional** | Sem a senha, o backup não abre; sem a chave, os comprovantes emitidos perdem a validade |
| `/etc/processoseletivo` e configuração do nginx | Sim, sem segredos em claro | Acelera a reconstrução |
| Código, imagens, base de CEP, `/tmp` | Não | Regeneráveis |

**Backup só no mesmo servidor não protege** contra perda do servidor, do disco, invasão ou erro de administração. O
destino precisa ser outro equipamento, de preferência em outro local, e em modo que o GPS só possa **acrescentar**
(*append-only*), para que um servidor invadido não apague o histórico.

### 7.2 Consistência entre banco e arquivos

**Ordem obrigatória: primeiro o `pg_dump`, depois os arquivos.** Assim, a cópia dos arquivos contém tudo o que o banco
cita e, no máximo, alguns arquivos a mais. Isso vale porque documento enviado não é apagado. As exceções são pequenas:
documento de rascunho trocado entre as duas cópias e vídeo eliminado no intervalo. O manual já segue essa ordem.

### 7.3 Rotina proposta

| Item | Proposta | Situação |
|---|---|---|
| Frequência normal | Diária, 02:30 | No manual |
| Período de inscrições | A cada 4 h; **de hora em hora nos dois últimos dias** | 4 h no manual; 1 h é acréscimo |
| Retenção | 14 diários, 8 semanais, 12 mensais | No manual |
| Cópias locais do banco | 7 dias | No manual |
| Formato do dump | Avaliar `--compress=0`, para o restic reaproveitar blocos iguais | A validar |
| Perda máxima aceitável (RPO) | 24 h; 4 h em inscrições; 1 h no final | **A decidir** pelo Cefor e pela CGTI |
| Tempo de retorno (RTO) | Medir no ensaio | **A decidir** |

Sem reaproveitamento de blocos, as 34 cópias do banco somariam cerca de 52 GB no primeiro ano do intermediário. Os
arquivos não se multiplicam: o restic guarda cada um uma vez.

**Efeito na LGPD:** o que for descartado do sistema continua no backup por até 12 meses. A política de retenção precisa
dizer isso.

### 7.4 Restauração em outro servidor

1. Provisionar a VM e montar os volumes nos mesmos caminhos.
2. Instalar o GPS **na mesma versão** que gerou o backup.
3. Recuperar do cofre a `SECRET_KEY` e os segredos.
4. Criar os papéis do PostgreSQL e restaurar o dump.
5. Restaurar os arquivos **da mesma cópia** do dump, ou de uma posterior.
6. Ajustar dono e permissões. Rodar os três passos da preparação: papéis, migrações, papéis.
7. **Conferir as cinco origens de arquivo pelo SHA-256** (Anexo A).
8. Abrir pela interface um documento de cada tipo e validar um comprovante antigo.
9. Só então liberar o acesso.

**Ensaiar antes da entrada em produção e a cada semestre**, numa máquina separada, anotando tempo e resultado. Backup
que nunca foi restaurado não conta como backup.

### 7.5 Atualizações e migrações

- Fazer cópia completa antes de cada atualização com migração.
- Voltar só o código depois de uma migração pode não funcionar. A volta segura é restaurar banco **e** arquivos do mesmo
  momento, e isso perde o que entrou depois.
- Por isso, não atualizar com inscrições abertas perto do fim do prazo.
- Troca de versão principal do PostgreSQL pede dump e restauração ou `pg_upgrade`, com ensaio.

---

## 8. Riscos e recomendações

### 8.1 Impeditivos

| Nº | Achado | O que fazer | Responsável sugerido | Situação |
|---|---|---|---|---|
| I-1 | **Sem política de retenção e descarte.** O README já a coloca como condição para receber dado real. Rascunhos nunca enviados guardam documentos para sempre | Definir prazos por categoria, incluindo rascunhos, cancelados, não selecionados e backups | Cefor, com o encarregado de dados | Aberto |
| I-2 | **Sem backup externo nem restauração ensaiada** | Contratar o destino, ativar a rotina e restaurar uma vez em outra máquina | CGTI | Aberto |
| I-3 | **A conferência pós-restauração cobre 1 de 5 origens.** Daria "tudo certo" com documentos de convocação e evidências faltando | Adotar a consulta do Anexo A | Equipe do GPS | **Corrigido** no manual, §19.4 |
| I-4 | **Nada garante que a pasta está no volume persistente.** Produção confere só o texto do caminho, e o `/readiness` não olha a pasta | Na infraestrutura: `RequiresMountsFor` e pasta de baixo vazia, de `root`. No GPS: conferir se a pasta existe e aceita escrita | CGTI e equipe do GPS | **Corrigido** no `/readiness` e no manual (§5.5 e §12.2). A pasta é criada dentro do volume; sem ele, ela não existe |
| I-5 | **Manual desatualizado.** Diz que não é preciso compilador, mas o `python-ldap` só tem código-fonte na versão travada e exige `build-essential`, `libldap-dev` e `libsasl2-dev`. Não traz a configuração do LDAP, obrigatória em produção. Cita 40 tabelas protegidas, e são 91 | Revisar e ensaiar numa VM limpa | Equipe do GPS | **Revisado**; falta o ensaio |
| I-6 | **Só com contêineres:** não há imagem nem composição de produção | Construir e ensaiar, ou implantar nativo | Equipe do GPS e CGTI | Aberto |

A falha de compilação do I-5 foi deduzida do arquivo de versões; não foi executada num Ubuntu.

### 8.2 Correções recomendadas antes da implantação

| Nº | Achado | Recomendação |
|---|---|---|
| R-1 | Disco cheio vira erro 500, e a aplicação não acompanha espaço | Alertas em **70% e 85%** por volume, também para inodes, reserva do LVM e ponto de montagem ausente. O manual só alerta em 80% |
| R-2 | Arquivos órfãos não são detectados | Rotina que **lista** os arquivos sem registro e os registros sem arquivo. Não apagar automaticamente |
| R-3 | Queda de energia pode perder arquivo já confirmado | Forçar a gravação física antes de confirmar no banco |
| R-4 | Arquivos nascem com permissão `0644`; hoje a pasta raiz `0700` os protege | Configurar `0640`, como segunda barreira |
| R-5 | Reenvio na convocação não tem limite de versões: uma pessoa pode ocupar espaço à vontade | Limitar versões por documento e requisições por minuto no nginx |
| R-6 | Limites do nginx precisam acompanhar os da aplicação | 12 MB no portal e 60 MB na gestão, como no manual; revisar se o vídeo for liberado |
| R-7 | A página "Visão do Sistema" lê uma pasta que o pacote de implantação não leva | Incluir `docs/visao-sistema` no pacote |

### 8.3 Melhorias posteriores

- **Antes de liberar vídeos**: definir o prazo de retenção, limpar partes abandonadas e criar o volume próprio.
- Limpar os registros de idempotência, que só crescem, e agendar o `clearsessions`.
- Arquivamento contínuo do PostgreSQL (WAL), se o RPO decidido for menor que 1 hora. Só faz sentido com os arquivos
  copiados na mesma frequência.
- Antivírus nos envios, se a política institucional exigir. Hoje só entra PDF.

### 8.4 Segurança e LGPD

**O que já está certo:** pasta fora do alcance do nginx; entrega sempre autorizada; conferência do SHA-256 e registro na
trilha no acesso da equipe a documentos; nomes de arquivo aleatórios; limites de tamanho; respostas sem cache.

**O que a infraestrutura precisa garantir:**

- pasta raiz `0700`, do usuário do serviço, sem compartilhamento NFS ou SMB aberto e sem acesso interativo rotineiro;
- PostgreSQL e portas internas fora da rede pública;
- criptografia do volume ou do armazenamento. A pasta terá documentos de identidade, autodeclarações e laudos, que são
  **dados pessoais sensíveis**. O restic já cifra o backup;
- acesso ao backup tão restrito quanto o acesso ao servidor.

### 8.5 S3 ou MinIO

**Não recomendo agora.** Um servidor com disco local atende os três cenários, e um MinIO na mesma VM acrescentaria um
serviço para operar sem melhorar a proteção. Vale reavaliar se ocorrer uma destas situações:

- mais de um servidor de aplicação ao mesmo tempo;
- volume de arquivos perto de 2 TB;
- a CGTI já operar armazenamento de objetos institucional, com replicação e suporte.

A migração seria viável para documentos, que passam por uma classe única de armazenamento. **O módulo de vídeo teria de
ser adaptado**, porque manipula caminhos do disco diretamente. A ordem do backup também teria de ser repensada.

---

## 9. Checklist para a entrada em produção

**Decisões**

- [ ] Prazos de retenção e descarte aprovados (I-1)
- [ ] RPO e RTO definidos
- [ ] Instalação nativa ou em contêiner definida
- [ ] Estimativa de Editais, inscrições e documentos por ano confirmada pelo Cefor

**Servidor e discos**

- [ ] VM com disco de sistema e disco de dados separados
- [ ] Volumes montados em `/var/lib/postgresql`, `/var/lib/processoseletivo` e `/var/backups/processoseletivo`, por UUID no `fstab`
- [ ] Reserva de cerca de 20% livre no LVM
- [ ] `RequiresMountsFor` no serviço e pasta de baixo vazia, de `root`
- [ ] **Teste: desmontar o volume e confirmar que o GPS não inicia**
- [ ] Pasta de arquivos `0700`, do usuário do serviço
- [ ] Teste de reinício: os volumes montam e o GPS volta sozinho
- [ ] Limites de log ativos no journald e no nginx
- [ ] Criptografia em repouso definida

**Aplicação**

- [ ] Manual revisado e ensaiado numa VM limpa (I-5)
- [ ] LDAP configurado, com certificado e segredo fora do repositório
- [ ] `ARQUIVOS_CANDIDATOS_RAIZ=/var/lib/processoseletivo/arquivos`
- [ ] Preparação do banco com `N de M` diferente de zero
- [ ] Envio, consulta e download de um documento de teste
- [ ] Verificação por vídeo desligada

**Backup**

- [ ] Destino em outro equipamento, em modo que só acrescenta
- [ ] `SECRET_KEY` e senha do restic no cofre, com mais de uma pessoa autorizada
- [ ] Rotina diária e rotina de período de inscrições ativas
- [ ] Alerta quando a cópia falhar **ou deixar de rodar**
- [ ] Restauração completa em outra máquina, com as cinco origens conferidas (Anexo A)
- [ ] Tempo de restauração anotado

**Monitoramento**

- [ ] Espaço e inodes por volume, em 70% e 85%
- [ ] Ponto de montagem ausente
- [ ] `/health` e `/readiness`
- [ ] Idade da última cópia
- [ ] Tamanho médio dos documentos, medido no primeiro Edital, para refazer a projeção

---

## 10. Recomendação objetiva de infraestrutura

| | Mínima | **Recomendada** |
|---|---|---|
| Atende | Cenário pequeno, por cinco anos | Intermediário, por 2 a 3 anos sem expandir |
| Processamento e memória | 2 vCPU e 4 GB (preferir 4 e 8) | **4 vCPU e 8 GB** |
| Disco de sistema | 60 GB | **80 GB** |
| Disco de dados | 150 GB | **500 GB, em SSD, com LVM** |
| — banco | 30 GB | 50 GB |
| — arquivos | 80 GB | 300 GB |
| — cópias locais | 20 GB | 50 GB |
| — reserva livre | 20 GB | 100 GB |
| Backup em outro equipamento | 200 GB | **1 TB** |
| Implantação | Nativa: Ubuntu 24.04, systemd, nginx, PostgreSQL 18 | A mesma |
| Se usar contêineres | Mais 40 GB para `/var/lib/docker` | Mais 40 GB |
| Se liberar vídeos | Não recomendada | Mais 100 GB no 1º ano, e mais 62 GB a cada ano |

Processamento e memória são estimativa para um servidor único com cinco processos de aplicação, sem teste de carga neste
trabalho.

**A recomendada pressupõe 10 mil inscrições por ano com documentos de 1,5 MB.** Com alerta em 70%, ela avisa perto do
fim do segundo ano, com tempo para expandir. Se o Cefor confirmar a escala intensiva, começar com 1 TB de dados e 2 TB
de backup.

---

## 11. O que não foi verificado

- Recriação de contêineres: o Docker não estava ativo; a conclusão vem da leitura do compose.
- Instalação, systemd e restic em Ubuntu: nada foi executado num servidor.
- Tamanho real dos documentos e demanda real: o GPS ainda não tem uso em produção.
- Perda de arquivo por queda de energia: deduzida do código, e não reproduzida.
- Capacidade, rede e serviços já disponíveis na CGTI.

---

## Anexo A. Conferência das cinco origens de arquivo

É a consulta que a §19.4 do manual passou a usar; antes, ela lia só a primeira origem. Para cada linha, o arquivo
`<ARQUIVOS_CANDIDATOS_RAIZ>/<arquivo>` deve existir, e o SHA-256 dele deve ser igual ao da coluna. A consulta foi
executada em bancos de demonstração com o esquema atual.

```sql
select 'inscricao' as origem, content_hash as sha256, arquivo
  from inscricoes_documentosubmetido
union all
select 'convocacao', content_hash, arquivo
  from convocacao_apresentacaodedocumento where arquivo <> ''
union all
select 'cpf-evidencia', sha256, arquivo
  from coincidencias_evidenciadeidentificacao
union all
select 'cpf-consulta', sha256, comprovante
  from coincidencias_consultacadastral where coalesce(comprovante, '') <> ''
union all
select 'video', v.sha256, v.arquivo
  from verificacao_video v
 where not exists (select 1 from verificacao_eliminacao_do_video e where e.video_id = v.id);
```
