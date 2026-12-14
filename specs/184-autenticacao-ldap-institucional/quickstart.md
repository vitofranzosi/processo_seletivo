# Quickstart de validação: autenticação LDAP institucional

Este roteiro valida a implementação sem colocar credencial institucional em código, CI, captura ou
histórico de shell. Use Docker/WSL para o cliente LDAP; o projeto não adota binário não oficial no
Windows nativo.

## 1. Preparação local

```bash
cp backend/.env.example backend/.env
docker compose up --build --detach --wait
docker compose exec app python manage.py migrate --check
```

Confira que o provisionamento continua informando **78 de 78** tabelas append-only: a reserva de
tentativa é efêmera e não entra nesse total. `0 de 78` continua significando que faltou a segunda
passagem.

Portal: <http://localhost:8000/selecoes/>. Gestão: <http://localhost:8000/gestao/>.

Sem configuração LDAP, o seletor atual funciona como antes. Não use senha institucional no ambiente
local comum.

## 2. Regressão da demonstração em homologação/desenvolvimento

1. Mantenha `INTERFACE_SELETOR_IDENTIDADE=true` e deixe o provedor LDAP vazio.
2. Abra a gestão, escolha “Acessar ambiente de demonstração” e conclua uma jornada existente.
3. Confirme que nenhuma `Pessoa institucional`, `IdentidadeExterna` ou reserva LDAP nasce.
4. Configure o provedor LDAP de teste/falso e recarregue a página.
5. Confirme que aparecem as duas escolhas e que entrar pela demonstração continua sem tocar o
   provedor.

Resultado: a homologação atual permanece disponível e isolada.

## 3. Testes automatizados sem LDAP institucional

Recorte rápido durante o desenvolvimento:

```bash
docker compose exec app make lint check
docker compose exec app make test-pg DB_NAME=ps_184 PYTEST_WORKERS=0 \
  PYTEST_ADDOPTS="tests/seguranca/test_cliente_ldap.py tests/seguranca/test_entrada_ldap.py tests/seguranca/test_configuracao_ldap.py tests/integration/seguranca/test_limite_da_entrada_institucional.py tests/test_configuracao_producao.py"
```

Protocolo real com `slapd` descartável e certificados sintéticos:

```bash
docker compose exec app python -m pytest tests/ldap -q
```

Esse conjunto prova TLS, filtro, lista exata dos quatro atributos, ACL local com escrita recusada,
bind, deadline global de 10 segundos mesmo com vários endpoints, timeout e fechamento. Não prova o
esquema nem a política do AD do Ifes.

## 4. Cenário de navegador com provedor controlado

```bash
docker compose exec app make test-navegador \
  PYTEST_ADDOPTS="tests/navegador/test_jornada_ldap.py"
```

A jornada deve executar, somente pelo navegador:

1. abrir a página de acesso e escolher a conta institucional;
2. informar conta controlada sem vínculo e chegar a “Sem acesso”;
3. em outra sessão, o administrador conceder um vínculo pela tela existente;
4. a pessoa obter acesso na primeira requisição seguinte e praticar operação permitida;
5. o administrador revogar e depois suspender; a sessão perder o acesso como hoje;
6. sair por POST e não reutilizar a sessão;
7. repetir uma jornada pelo seletor, sem cruzar identidade ou papéis.

Resultado: o valor de produto e a separação autenticação/autorização ficam demonstrados sem shell
ou manipulação de banco durante as ações.

## 5. Concorrência e higiene

Use sentinelas sintéticas como login, senha, segredo e origem. Rode os casos PostgreSQL de duas ou
mais tentativas simultâneas para:

- mesmo login e origens distintas;
- logins distintos e mesma origem;
- mesmo par login/origem;
- uma cota restante;
- janela no instante exato de liberação.

Confirme que só uma reserva/chamada passa quando resta uma cota. Depois, procure as sentinelas em
sessão, banco, logs, auditoria e HTML: senha e segredo devem aparecer zero vezes; login/origem só
podem existir no pedido em memória e como HMAC persistido.

Execute a limpeza duas vezes:

```bash
docker compose exec app python manage.py limpar_reservas_de_entrada \
  --banco processo_seletivo
```

A primeira remove somente expiradas; a segunda informa zero.

## 6. Configuração de homologação real

Monte a CA e a senha técnica como arquivos fora do repositório. Exporte as demais configurações no
mecanismo do ambiente, sem colar valores neste roteiro, em issue ou em evidência.

Antes de usar conta de pessoa:

```bash
python manage.py verificar_ldap_institucional
```

O comando deve aprovar cada endpoint por número, sem imprimir URI, DN, base ou segredo. Evidência
mascarada registra data, ambiente e commit.

Checklist institucional:

- cada endpoint resolve e negocia TLS com CA/hostname válidos;
- CA inválida e hostname divergente falham fechados;
- o cliente solicita somente os quatro atributos; o responsável pelo diretório fornece evidência
  mascarada de que a conta de serviço lê somente a base necessária e não escreve — não se tenta
  escrever no LDAP institucional;
- filtro retorna exatamente uma conta designada;
- atributo estável está presente na conta designada, e documentação do esquema ou o responsável
  confirma que ele é único e não é reutilizado após exclusão/recriação;
- renomear/mover a conta e alterar login, nome e e-mail mantém o mesmo atributo;
- valores dos limites ficam abaixo da política de lockout;
- todos os endpoints, conexões e operações compartilham um deadline e falham em até 10 segundos;
- rotação do arquivo técnico restaura o bind sem mudar identidade.

## 7. Matriz manual de homologação

Execute no máximo uma tentativa por caso, com contas designadas:

| Caso | Resultado esperado |
|---|---|
| credencial válida com vínculo | sessão institucional e escopo local |
| credencial válida sem vínculo | “Sem acesso”, nenhuma permissão LDAP |
| senha errada | 422 neutro |
| login inexistente | mesma resposta externa da senha errada |
| conta desativada/bloqueada | mesma resposta externa da senha errada |
| senha vazia | mesma resposta, zero conexão LDAP |
| atributo obrigatório ausente/ambíguo | recusa externa neutra; erro operacional sanitizado |
| estado com mais de 10 minutos | 403, zero reserva e zero conexão LDAP |
| estado repetido/de outra sessão | 403, zero conexão LDAP |
| excesso de cota | 429 e `Retry-After`, zero conexão adicional |
| LDAP indisponível/TLS inválido | 503, nenhum fallback |
| sessão já aberta durante queda | operação local continua até prazo/suspensão |

Confira também que grupo privilegiado no AD sem vínculo local não concede papel.

## 8. Barreira de produção

Em settings isoladas/testes, prove que produção recusa iniciar com:

- seletor ligado;
- provedor vazio, de teste ou classe diferente da LDAP aprovada;
- backend adicional ou senha local;
- URI clara, CA ausente ou validação relaxada;
- arquivo técnico ausente/vazio;
- timeout ou limite ausente/não positivo;
- filtro ou atributo inválido.

Produção também recusa atributo identificador diferente da constante aprovada no teste guiado. A
validação estrutural de settings não consulta banco; compatibilidade com identidades existentes é
verificada pelo comando operacional antes da ativação.

Com configuração estrutural válida, o boot não acessa a rede. Sem LDAP alcançável, a página de
entrada responde 503; `/readiness` e sessões já abertas continuam funcionais. Uma sessão de
demonstração preexistente é encerrada na primeira leitura.

## 9. Verificação final antes do handoff

Execute uma única suíte integral contra PostgreSQL quando não houver outra suíte disputando o
cluster:

```bash
docker compose exec app make lint check
docker compose exec app make test-pg DB_NAME=ps_184
```

Em um ambiente descartável, preenchido com todas as variáveis obrigatórias de produção por valores
sintéticos seguros e com segredos em arquivos temporários, confira também:

```bash
docker compose build --no-cache app
docker compose up --detach --wait
docker compose exec app python manage.py check --deploy \
  --settings=config.settings.production
```

O `check --deploy` nunca usa a senha institucional. A liberação para produção exige o parecer de
segurança sobre o diff e a evidência de
homologação real; suíte verde sozinha não basta.

Depois dessas provas, prepare `validacao-guiada.md` e pare. Nenhum timer, segredo, configuração de
produção ou liberação de tráfego é criado antes dos testes guiados e do aceite explícito. O plano
posterior de implantação deve incluir diagnóstico pré-tráfego, timer diário da limpeza e alerta de
falha/crescimento.

