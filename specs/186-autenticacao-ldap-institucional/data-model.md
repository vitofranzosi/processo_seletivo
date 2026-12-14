# Data Model: autenticação institucional por LDAP direto

A feature preserva `auth.User`, `IdentidadeExterna`, `Vinculo`, `RevogacaoDeVinculo`,
`SuspensaoDePessoa`, `ReativacaoDePessoa` e a sessão institucional. Nenhuma senha ou resposta LDAP
é persistida. A única tabela nova guarda reservas temporárias do limite de tentativas.

## Entidade nova

### ReservaDeTentativaInstitucional

Registro operacional de que uma tentativa recebeu cota e pôde alcançar o diretório. Não afirma que
a conta existe, não guarda resultado e não integra auditoria de atos administrativos.

| Campo | Tipo lógico | Regra |
|---|---|---|
| `id` | UUID | opaco, gerado pela aplicação, chave primária |
| `login_resumo` | 64 hex | HMAC-SHA-256 do login normalizado, com finalidade própria; obrigatório |
| `origem_resumo` | 64 hex | HMAC-SHA-256 da origem confiável ou da marca de origem ausente; obrigatório |
| `reservada_em` | instante com fuso | instante do servidor usado para a janela deslizante |

Índices:

- `(login_resumo, reservada_em)` para a cota por conta informada;
- `(origem_resumo, reservada_em)` para a cota por origem;
- `(reservada_em)` para limpeza global.

Não há unicidade: cada tentativa admitida é uma reserva. Não há `resultado`, `login`, IP, DN,
e-mail, pessoa, identidade externa, endpoint ou correlação com ato. A linha não é append-only e pode
ser fisicamente eliminada depois da janela; não é dado normativo, histórico de acesso nem evento de
auditoria.

## Operação atômica de reserva

Entrada: login normalizado, origem confiável, instante, janela e dois tetos.

1. Calcular HMACs com `SECRET_KEY` e contextos separados.
2. Derivar de cada resumo uma chave advisory de 64 bits.
3. Ordenar as duas chaves e adquirir `pg_advisory_xact_lock` dentro de uma transação.
4. Contar linhas com `reservada_em >= agora - janela` para cada resumo.
5. Se qualquer contagem alcançou o teto, não inserir e devolver bloqueio com o maior tempo restante.
6. Caso contrário, inserir uma linha e devolver reserva aceita.

A ordenação evita deadlock entre pedidos com pares invertidos. A reserva acontece antes de qualquer
conexão LDAP. Testes concorrentes usam PostgreSQL real e provam que a quantidade de linhas e de
chamadas ao cliente nunca excede a cota.

## Retenção e limpeza

Uma linha deixa de produzir efeito assim que sai da janela. O comando
`limpar_reservas_de_entrada --banco <nome>` calcula o corte a partir do maior prazo configurado,
remove somente linhas anteriores a ele, informa a quantidade e é idempotente. O operador não pode
escolher um corte arbitrário. A implantação agenda execução diária. Falha do comando não afrouxa o
limite, mas o crescimento da tabela é monitorado.

Rotacionar `SECRET_KEY` cria novos resumos e, portanto, reinicia as janelas em curso. A rotação já
encerra sessões e deve ocorrer em janela operacional; o roteiro registra essa consequência.

## Entidades existentes preservadas

### Pessoa institucional (`auth.User`)

- `username`: `pessoa-<uuid>`, identificador interno e autor dos atos;
- `first_name` e `email`: dados correntes atualizados depois de autenticação válida;
- senha local inutilizável;
- `is_active`: efeito local da suspensão, não espelho automático do AD.

Nenhum campo novo.

### IdentidadeExterna

- `provedor`: `ifes-ad`, fixo antes da primeira ativação;
- `identificador`: Base64 URL-safe sem preenchimento dos bytes do atributo estável;
- única por `(provedor, identificador)` e por `(pessoa, provedor)`;
- append-only e protegida como hoje.

Nome, e-mail, login e DN nunca são chave de associação. Duas primeiras entradas concorrentes
continuam resolvidas pela restrição e pelo tratamento já existente em `resolver_pessoa`.

### Vínculos e suspensão

LDAP não cria nem altera `Vinculo`, `RevogacaoDeVinculo`, `SuspensaoDePessoa` ou
`ReativacaoDePessoa`. Grupos e atributos não são persistidos. A entrada válida sem vínculo produz
pessoa autenticada sem `Actor`; a próxima requisição lê os vínculos locais vigentes.

### Sessão institucional

Forma já vigente:

| Chave | Conteúdo |
|---|---|
| `interface_identidade.origem` | `institucional` |
| `interface_identidade.unidade` | unidade ativa ou vazio |
| `interface_identidade.identidade_externa` | UUID da associação usada |
| `interface_prazo_institucional.entrada_em` | instante da autenticação |
| `interface_prazo_institucional.atividade_em` | última atividade humana válida |

O estado anterior ao login usa `interface_estado_institucional` com valor aleatório, `emitido_em` e
destino seguro. Login e senha não entram em nenhuma chave. Um POST consome o estado antes de validar
a credencial; ausência, divergência, repetição ou mais de 10 minutos desde `emitido_em` falham antes
da reserva e do LDAP. Uma nova tentativa humana recebe outro estado.

## Objetos transitórios, não persistidos

### ConfiguracaoLDAP

Valor imutável por chamada com URIs, modo TLS, CA, base, filtro, nomes de atributos, DN técnico,
caminho do segredo, timeouts e limites. Cada tentativa também carrega um deadline monotônico global
de 10 segundos, compartilhado por todas as operações e endpoints. A senha técnica é lida somente ao
abrir a conexão e não integra representação, exceção ou log.

### ContaLocalizada

DN e os quatro atributos da única linha localizada. Existe apenas durante a chamada. O DN vai ao
bind da pessoa e é descartado; os bytes do identificador são codificados; nome/e-mail só chegam a
`IdentidadeAutenticada` depois do bind válido.

### ResultadoLDAP

Categorias fechadas:

- `AUTENTICADA`, com `IdentidadeAutenticada`;
- `RECUSADA`, sem indicar inexistente, senha, bloqueio ou estado da conta;
- `INDISPONIVEL`, para rede/timeout/servidor;
- `CONFIANCA_RECUSADA`, para TLS;
- `CONFIGURACAO_RECUSADA`, para parâmetro/segredo/atributo inválido.

Exceções e respostas brutas da biblioteca não atravessam o provedor.

## Migration prevista

`seguranca/0003_reserva_de_tentativa_institucional.py` cria somente a tabela e os três índices.
Ela não entra em `TABELAS_APPEND_ONLY`, não altera o total protegido e não modifica migration
aplicada. A política de privilégios concede à role de runtime `SELECT`, `INSERT` e `DELETE` somente
nessa tabela; `UPDATE` não é necessário.

