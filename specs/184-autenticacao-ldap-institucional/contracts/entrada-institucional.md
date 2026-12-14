# Contrato: entrada institucional por LDAP

Todas as rotas ficam sob `/gestao/`. A página é same-origin, usa sessão por cookie, CSRF e a CSP
vigente. Nenhuma rota aceita credencial por query string, cabeçalho ou JSON.

## Página de escolha

### `GET /gestao/identificar`

Comportamento existente, acrescido apenas da disponibilidade real do LDAP:

| Ambiente/configuração | Métodos visíveis |
|---|---|
| homologação, seletor + LDAP | “Entrar com a conta institucional” e “Acessar ambiente de demonstração” |
| homologação, só seletor | somente demonstração, como hoje |
| homologação, só LDAP | somente conta institucional |
| produção, LDAP válido | somente conta institucional |
| produção, sem LDAP | página de autenticação indisponível, 503 |

Falha na entrada institucional nunca redireciona à demonstração. A pessoa precisa voltar e escolher
expressamente outro método, somente onde ele é admitido.

## Formulário LDAP

### `GET /gestao/entrar/institucional`

Precondição: provedor configurado em modo `credenciais` e admitido no ambiente.

Efeito:

1. gera estado aleatório de 256 bits;
2. guarda na sessão estado, instante de emissão e destino interno já validado;
3. renderiza o formulário com o estado em campo oculto.

O estado vale por 10 minutos desde a emissão. O prazo é fixo, não configurável e medido pelo relógio
da aplicação; o teste usa relógio controlado.

Campos visíveis:

| Campo | Tipo | Regras de interface |
|---|---|---|
| `login` | texto | rótulo “Login institucional”; obrigatório; autocomplete `username`; sem autocorreção |
| `senha` | senha | rótulo “Senha institucional”; obrigatório; autocomplete `current-password`; nunca preenchida na resposta |

Campos ocultos: `csrfmiddlewaretoken` e `state`. O destino não volta pelo navegador: permanece ligado
ao estado na sessão.

Resposta sem provedor: 503 com a página existente de autenticação indisponível.

### `POST /gestao/entrar/institucional`

Ordem obrigatória:

1. middleware confere CSRF;
2. a view remove o estado, o instante e o destino da sessão;
3. compara o `state` por tempo constante e confere a idade máxima de 10 minutos;
4. valida formato e senha não vazia;
5. reserva cota por login/origem no PostgreSQL;
6. chama o provedor LDAP uma vez;
7. em sucesso, chama a entrada institucional existente e redireciona ao destino seguro;
8. em falha recuperável, cria novo estado e renderiza formulário sem senha.

| Resultado | HTTP | Conteúdo externo |
|---|---:|---|
| autenticada | 302 | destino interno guardado ou Lista; sessão rotacionada |
| credencial/formato/conta recusados | 422 | “Não foi possível entrar com os dados informados.” |
| limite por login ou origem | 429 | orientação de espera calculada; `Retry-After`; não afirma existência da conta |
| LDAP indisponível/timeout | 503 | “A autenticação institucional está temporariamente indisponível. Tente novamente mais tarde.” |
| TLS não confiável | 503 | mesma mensagem de indisponibilidade; categoria distinta apenas no log |
| estado ausente/divergente/expirado/repetido | 403 | recusa institucional existente; nenhuma reserva nem chamada LDAP |
| provedor ausente/não admitido | 503 | página existente de autenticação indisponível |
| pessoa suspensa localmente | 403 | mensagem existente de acesso suspenso, sem motivo nem autor |

Conta inexistente, senha incorreta, conta desativada/bloqueada e busca sem conta admitida usam o
mesmo status, template, título e mensagem. O tempo é limitado pelos mesmos caminhos de busca/bind;
não se promete igualdade criptográfica de latência, mas nenhum ramo externo identifica a causa.

Login e senha não são ecoados na resposta. Uma nova tentativa começa com os dois campos vazios.

## Retorno de provedor redirecionado

### `GET /gestao/entrar/institucional/retorno`

Permanece com o contrato da `106` para o provedor simulado e sua regressão: estado de uso único,
identidade devolvida pelo adaptador e redirecionamento. `ProvedorLDAPIfes` não usa essa rota.
Produção recusa qualquer classe de provedor que não seja a LDAP aprovada.

## Saída e sessão

### `POST /gestao/sair`

Sem mudança: exige CSRF, registra `SAIDA` para a origem institucional, executa logout no servidor e
redireciona à página de acesso. GET não encerra nem altera sessão.

Uma sessão LDAP válida não consulta o diretório em novas requisições. Ela termina por:

- 30 minutos de inatividade;
- 8 horas de duração máxima;
- suspensão local, inclusive sessões anteriores à reativação;
- desativação local de `auth.User`;
- remoção do provedor admitido no ambiente;
- saída da pessoa.

Desativação somente no LDAP vale na próxima autenticação; a sessão corrente pode durar até oito
horas, risco residual registrado no plano de segurança.

## Regras de template e navegador

- template herda `interface/base_de_acesso.html` e usa `interface/grupos/acesso.css`;
- nenhum estilo, script, manipulador ou JSON inline;
- erros associados aos campos, foco no primeiro erro e resumo com `role="alert"`;
- percurso integral por teclado e leitor de tela;
- senha mascarada; eventual botão de revelar exigiria script externo e não integra o desenho
  mínimo;
- sem rolagem horizontal a 375 px;
- URL, título, histórico e HTML nunca contêm senha, DN, base, endpoint ou resposta LDAP.

## Contrato do provedor em modo de credenciais

```text
nome: "ifes-ad"
modo: "credenciais"
apenas_para_testes: False

autenticar(*, login: str, senha: str) -> ResultadoLDAP
```

A view aceita somente as categorias fechadas do `ResultadoLDAP`. Exceção imprevista é registrada
com correlação e categoria genérica, sem `repr` de argumentos, e responde como indisponibilidade.

