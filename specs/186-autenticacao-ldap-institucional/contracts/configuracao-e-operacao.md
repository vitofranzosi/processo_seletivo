# Contrato: configuração e operação do LDAP institucional

## Configuração

| Variável | Obrigatória com LDAP em produção | Validação |
|---|---:|---|
| `GESTAO_PROVEDOR_INSTITUCIONAL` | sim | caminho exato de `ProvedorLDAPIfes` |
| `LDAP_IFES_URIS` | sim | uma ou mais URIs, sem credencial/query/fragmento |
| `LDAP_IFES_MODO_TLS` | sim | `ldaps` ou `starttls`; coerente com todas as URIs |
| `LDAP_IFES_CA_ARQUIVO` | sim | arquivo regular, legível e não vazio |
| `LDAP_IFES_BASE_DN` | sim | texto não vazio, somente configuração |
| `LDAP_IFES_FILTRO_CONTA` | sim | exatamente um `%s`; tamanho limitado |
| `LDAP_IFES_ATRIBUTO_IDENTIFICADOR` | sim | nome LDAP simples; em produção deve ser o atributo aprovado (`objectGUID`, se homologado) |
| `LDAP_IFES_ATRIBUTO_NOME` | sim | nome LDAP simples |
| `LDAP_IFES_ATRIBUTO_EMAIL` | sim | nome LDAP simples |
| `LDAP_IFES_BIND_DN` | sim | não aparece em erro/log |
| `LDAP_IFES_BIND_SENHA_ARQUIVO` | sim | arquivo regular, legível, não vazio e fora do repositório |
| `LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS` | sim | número positivo e não superior a 10; limitado pelo tempo global restante |
| `LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS` | sim | número positivo e não superior a 10; limitado pelo tempo global restante |
| `LDAP_IFES_LIMITE_LOGIN` | sim | inteiro positivo, abaixo do lockout comprovado |
| `LDAP_IFES_LIMITE_ORIGEM` | sim | inteiro positivo e maior que o limite por login |
| `LDAP_IFES_JANELA_SEGUNDOS` | sim | inteiro positivo, alinhado à janela do diretório |

Defaults fora de produção existem apenas para testes/desenvolvimento. Produção recusa iniciar se
qualquer valor obrigatório faltar ou contradizer outro. Não existe configuração para:

- desabilitar validação de certificado/hostname;
- aceitar LDAP em claro;
- ler senha técnica diretamente de variável;
- espelhar grupos ou permissões;
- habilitar senha local ou fallback;
- colocar LDAP no readiness.

Cada submissão recebe um deadline monotônico fixo de 10 segundos. Todos os endpoints, conexões,
negociações TLS, binds e buscas compartilham esse orçamento; os timeouts configurados apenas
encurtam etapas. O atributo candidato pode variar fora de produção, mas produção aceita somente a
constante aprovada no teste guiado. `production.py` valida a estrutura sem consultar rede ou banco.

Valores reais, DN, URI e segredos não entram em `.env.example`, exemplos, testes ou documentação
versionada. Exemplos usam `...` ou domínio reservado.

## Comando de diagnóstico

```bash
python manage.py verificar_ldap_institucional
```

Para cada endpoint, sem failover ocultar falha individual:

1. resolve e conecta dentro do timeout;
2. negocia o modo TLS e valida CA/hostname;
3. faz bind da conta de serviço;
4. executa busca `SCOPE_BASE` com `(objectClass=*)` e lista vazia de atributos;
5. desfaz o bind e fecha a conexão.

Saída permitida:

```text
LDAP institucional: configuração válida.
Endpoint 1: TLS válido; bind técnico válido; base acessível.
Endpoint 2: TLS válido; bind técnico válido; base acessível.
```

Saída de falha nomeia endpoint ordinal, etapa e categoria. Não imprime URI, hostname, DN, base,
atributo, filtro, mensagem do servidor, segredo nem dados de pessoa. Código de saída é diferente de
zero se um endpoint configurado falhar.

O comando não pede nem aceita senha de pessoa. A evidência de homologação registra somente o texto
sanitizado, instante, ambiente e hash do commit.

## Comando de limpeza

```bash
python manage.py limpar_reservas_de_entrada --banco processo_seletivo
```

- exige nome explícito do banco conectado, pelo padrão dos comandos sensíveis do projeto;
- remove somente reservas fora do prazo operacional definido;
- imprime contagem, não resumos;
- repetir devolve zero e não falha;
- não acessa LDAP, sessão, pessoa, identidade ou auditoria;
- execução diária é requisito da implantação.

O agendamento não integra a implementação anterior aos testes guiados. Depois do aceite, um plano
separado de implantação deve criar o timer diário e o alerta de falha/crescimento antes de liberar
tráfego.

## Logs e métricas

Campos permitidos:

| Campo | Exemplo sintético |
|---|---|
| `operation` | `gestao.entrada_ldap` |
| `code` | `credencial_recusada`, `limite`, `indisponivel`, `tls`, `configuracao` |
| `correlation_id` | identificador já gerado pela aplicação |
| `endpoint` | ordinal `1`, nunca URI |
| `login_ref` / `origin_ref` | no máximo prefixo do HMAC, somente no evento de limite |
| `retry_after` | segundos até a janela liberar |
| `duration_ms` | duração total categorizada |

Campos proibidos: senha, segredo, login bruto, IP bruto, nome, e-mail, DN, URI, base, filtro,
atributos, corpo do pedido, resposta LDAP, `repr`/`args` de exceção e stack ao usuário.

Entrada e saída bem-sucedidas continuam na trilha administrativa existente pela identidade interna.
Falhas de credencial não criam pessoa, `IdentidadeExterna` nem evento administrativo.

## Readiness, health e alertas

- `/health` e `/readiness` não chamam LDAP;
- readiness verde significa que aplicação/banco/migrations atendem sessões abertas, não que novas
  autenticações estão disponíveis;
- o diagnóstico LDAP é executado na implantação, depois de rotação e por monitor separado;
- alertar por indisponibilidade/TLS/configuração agregadas, nunca por senha incorreta individual;
- picos de limite por origem/login são eventos de segurança agregados;
- falha de limpeza alerta crescimento da tabela, mas não altera a decisão do limite.

## Matriz de ativação

| Gate | Homologação | Produção |
|---|---|---|
| configuração estrutural | obrigatória | obrigatória no boot |
| diagnóstico de todos os endpoints | obrigatório | obrigatório antes de liberar tráfego |
| atributo estável | presença e renome com conta designada; documentação/declaração institucional de unicidade e não reutilização, sem varredura/exclusão | constante aprovada, mudança somente por nova spec/migração |
| conta de serviço | quatro atributos exatos no cliente; escrita recusada no `slapd`; evidência institucional sem ensaio de escrita real | segredo próprio, leitura mínima declarada e rotação registrada |
| limites | concorrência local + política institucional | valores expressos e monitorados |
| contas reais | somente contas de teste designadas | nenhuma prova destrutiva |
| seletor | pode coexistir | recusado no boot e em execução |
| evidência | mascarada | referência à evidência de homologação, sem copiar segredo |
| limpeza | comando idempotente validado; sem timer de produção | timer diário e alerta obrigatórios antes do tráfego |

## Falha e retorno operacional

| Categoria | Nova entrada | Sessão aberta | Ação operacional |
|---|---|---|---|
| credencial recusada | 422 neutro | não se aplica | nenhuma; não alertar isoladamente |
| limite | 429 | não se aplica | observar agregado e política de abuso |
| DNS/TCP/timeout | 503 | continua | monitor e diagnóstico por endpoint |
| TLS/CA/hostname | 503 | continua | bloquear ativação; corrigir confiança, nunca ignorar |
| bind técnico | 503 | continua | conferir segredo/conta/rotação |
| esquema/atributo ambíguo | 422 externo, erro operacional categorizado | continua | bloquear ativação e corrigir configuração |
| LDAP removido da configuração | gestão 503 | sessão institucional encerrada na próxima leitura | restaurar somente após diagnóstico |

