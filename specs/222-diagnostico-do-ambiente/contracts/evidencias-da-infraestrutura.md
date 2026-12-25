# Contrato — as evidências da infraestrutura

O que o servidor entrega ao GPS para leitura (FR-12440 a FR-12444, D-008). É um contrato entre os
scripts de `implantacao/` e a app `diagnostico`: os dois lados estão no mesmo repositório, e um
teste grava com o script e lê com a aplicação.

## 1. Onde

```
DIAGNOSTICO_EVIDENCIAS_DIR=/var/lib/processoseletivo/evidencias
```

| O quê | Dono | Grupo | Modo |
|---|---|---|---|
| O diretório | `root` | o grupo da aplicação | `0750` |
| Cada arquivo | `root` | o grupo da aplicação | `0640` |

A aplicação lê e não grava. **Sem a variável declarada, as quatro evidências são "não
verificado"**, com o motivo "local das evidências não declarado".

## 2. Os arquivos

| Arquivo | Quem grava | Quando |
|---|---|---|
| `backup` | `ps-backup` | Ao concluir com sucesso, depois de enviar ao destino externo |
| `restauracao` | `ps-registrar-restauracao` | Quando alguém termina um ensaio de restauração |
| `certificado` | `ps-verificar` | A cada execução, com a data de expiração lida do certificado em uso |
| `verificacao-externa` | `ps-verificar` | A cada execução, com a última consulta do monitor achada no registro de acesso do proxy |

## 3. O formato

Texto, UTF-8, uma `chave=valor` por linha, sem aspas, como o `REVISION` da release. Linha em branco
e linha começada por `#` são ignoradas. Tamanho máximo de 4 KiB.

| Chave | Obrigatória | O que é |
|---|---|---|
| `obtida_em` | sim | Instante do fato, em ISO 8601 **com fuso** |
| `responsavel` | sim | Quem responde pela evidência: um setor ou uma função, e não o nome de uma pessoa |
| `resumo` | não | Uma frase, até 200 caracteres, sem segredo nem dado pessoal |
| `valida_ate` | só em `certificado` | Instante em que o certificado expira, em ISO 8601 com fuso |
| `registrada_por` | só em `restauracao` | O login de quem registrou o ensaio |

Exemplos:

```
# backup
obtida_em=2026-12-24T02:41:07-03:00
responsavel=CGTI — infraestrutura
resumo=banco e documentos enviados ao destino externo
```

```
# restauracao
obtida_em=2026-12-10T16:20:00-03:00
responsavel=CGTI — infraestrutura
registrada_por=fulano.admin
resumo=restauração em VM descartável, 47 min, conferência de documentos sem divergência
```

```
# certificado
obtida_em=2026-12-24T08:00:03-03:00
valida_ate=2027-02-18T23:59:59-03:00
responsavel=CGTI — infraestrutura
```

```
# verificacao-externa
obtida_em=2026-12-24T07:58:41-03:00
responsavel=CGTI — monitoramento
resumo=consulta de /health pela origem do monitoramento
```

**`registrada_por` fica no arquivo, e não vai ao resultado.** É o login de quem operou o servidor,
e serve à infraestrutura. O resultado diz só que o ensaio foi registrado por uma pessoa, porque
nenhuma saída desta feature identifica integrante da equipe (FR-12404).

## 4. Quando a evidência é recusada

Em todos os casos a situação é "não verificado", com o motivo (FR-12442).

| Caso | Motivo mostrado |
|---|---|
| Variável do local não declarada | local das evidências não declarado |
| Diretório inexistente ou ilegível | local das evidências inacessível |
| Arquivo ausente | nenhuma evidência no local declarado |
| Arquivo maior que 4 KiB | evidência fora do formato |
| Chave obrigatória ausente, ou data sem fuso | evidência fora do formato |
| `obtida_em` posterior ao relógio da aplicação em mais de 2 minutos | evidência com data futura |
| Diretório ou arquivo com escrita para o usuário da aplicação | evidência em local que a aplicação pode gravar |
| Arquivo que não é regular, ou é um atalho | evidência fora do formato |

A recusa por escrita vem **antes** da leitura do conteúdo: um arquivo que a aplicação poderia ter
gravado não é lido.

## 5. Da evidência à situação

Com a evidência aceita, a situação sai da tabela "Tolerâncias e limites" da spec:

| Evidência | Medida | Atenção | Falha |
|---|---|---|---|
| `backup` | idade de `obtida_em` | mais de 26 h | mais de 50 h |
| `restauracao` | idade de `obtida_em` | mais de 180 dias | — |
| `certificado` | tempo até `valida_ate` | menos de 21 dias | menos de 7 dias, ou vencido |
| `verificacao-externa` | idade de `obtida_em` | mais de 15 min | mais de 1 h |

No `certificado`, `obtida_em` com mais de 1 hora torna a evidência "não verificado": a data de
expiração é antiga demais para valer.

## 6. O que a evidência não prova

A frase de cada resultado diz o limite, como as demais verificações (FR-12410):

| Evidência | A frase termina com |
|---|---|
| `backup` | "Fornecido pela infraestrutura. Não prova que o backup pode ser restaurado." |
| `restauracao` | "Fornecido pela infraestrutura, por registro de quem fez o ensaio." |
| `certificado` | "Fornecido pela infraestrutura, do certificado em uso no servidor." |
| `verificacao-externa` | "Fornecido pela infraestrutura. Prova que o monitor consultou, e não que ele alertaria." |
